"""
Bottom-Up & Composite Theme Engine
Calculates institutional theme leadership using a dual-engine architecture:
  1. Top-Down Macro Score: ETF relative momentum (1W, 1M, 3M vs SPY)
  2. Bottom-Up Breadth Score: Constituent stock participation (% near 52W Highs with RS >= 75)
Blends both into a unified Composite Theme Score to classify Leading (30%), Neutral (40%), Lagging (30%).
"""

import pandas as pd
import numpy as np
from config.config import BOTTOM_UP_THEME_CONFIG
from themes.theme_translation_engine import THEME_TRANSLATION


def calculate_bottom_up_theme_classification(stocks, top_down_theme_strength=None, config=None, etf_master=None, td_class_map=None):
    """
    Ranks themes using dual-engine composite scoring:
      - Top-Down ETF momentum (WEIGHT_TOP_DOWN_ETF, default 50%)
      - Bottom-Up stock breadth with Bayesian shrinkage (WEIGHT_BOTTOM_UP_BREADTH, default 50%)
      
    Classification:
      Top TOP_TIER_PCT (default 20%) = Leading
      Bottom BOTTOM_TIER_PCT (default 20%) = Lagging
      Middle (default 60%) = Neutral
    """
    if config is None:
        config = BOTTOM_UP_THEME_CONFIG

    enabled = config.get("ENABLED", True)
    min_rs = float(config.get("LEADER_MIN_RS", 75.0))
    min_52w_range = float(config.get("LEADER_MIN_52W_RANGE", 90.0))
    min_price = float(config.get("LEADER_MIN_PRICE", 10.0))
    min_volume = float(config.get("LEADER_MIN_VOLUME", 1_000_000))
    max_off_hi = float(config.get("LEADER_MAX_OFF_HIGH_PCT", 15.0))
    C = float(config.get("SHRINKAGE_C", 10.0))
    top_pct = float(config.get("TOP_TIER_PCT", 0.20))
    bot_pct = float(config.get("BOTTOM_TIER_PCT", 0.20))
    fib_lead_floor = float(config.get("FIBONACCI_LEADING_FLOOR", 61.8))
    fib_lag_ceil = float(config.get("FIBONACCI_LAGGING_CEILING", 38.2))
    w_td = float(config.get("WEIGHT_TOP_DOWN_ETF", 0.50))
    w_bu = float(config.get("WEIGHT_BOTTOM_UP_BREADTH", 0.50))

    df = stocks.copy()

    # Filter to institutional liquid pool (Price >= $10, Avg Volume >= 1M) when columns exist
    if "Last Close" in df.columns:
        px_liq = pd.to_numeric(
            df["Last Close"].astype(str).str.replace(r"[%$,]", "", regex=True),
            errors="coerce"
        ).fillna(0.0)
        df = df[px_liq >= min_price].copy()
    if "Avg Volume" in df.columns:
        vol_liq = pd.to_numeric(
            df["Avg Volume"].astype(str).str.replace(r"[%$,]", "", regex=True),
            errors="coerce"
        ).fillna(0.0)
        df = df[vol_liq >= min_volume].copy()

    # Calculate 52W H-L Range (primary) for constituent leadership near 52W highs
    if "Price as a % of 52 Wk H-L Range" in df.columns:
        range_val = pd.to_numeric(
            df["Price as a % of 52 Wk H-L Range"].astype(str).str.replace(r"[%$,]", "", regex=True),
            errors="coerce"
        ).fillna(0.0)
    elif "52W Range" in df.columns:
        range_val = pd.to_numeric(
            df["52W Range"].astype(str).str.replace(r"[%$,]", "", regex=True),
            errors="coerce"
        ).fillna(0.0)
    elif "52 Week High" in df.columns and "Last Close" in df.columns:
        clean_close = pd.to_numeric(
            df["Last Close"].astype(str).str.replace(r"[%$,]", "", regex=True),
            errors="coerce"
        )
        clean_high = pd.to_numeric(
            df["52 Week High"].astype(str).str.replace(r"[%$,]", "", regex=True),
            errors="coerce"
        )
        pct_off_hi = ((clean_high - clean_close) / clean_high * 100.0).fillna(999.0)
        range_val = (100.0 - pct_off_hi).clip(lower=0.0)
    elif "% off Hi" in df.columns:
        pct_off_hi = pd.to_numeric(
            df["% off Hi"].astype(str).str.replace(r"[%$,]", "", regex=True),
            errors="coerce"
        ).abs().fillna(999.0)
        range_val = (100.0 - pct_off_hi).clip(lower=0.0)
    else:
        range_val = pd.Series(100.0, index=df.index)

    # Individual constituent leadership condition: RS >= 75 and 52W Range >= 90%
    rs_col = pd.to_numeric(df.get("RS_Rating", 0), errors="coerce").fillna(0)
    is_leader = (rs_col >= min_rs) & (range_val >= min_52w_range)
    df["_is_constituent_leader"] = is_leader

    # Filter out Unknown / empty themes for the statistical aggregation
    valid_mask = (
        df["Mapped_Theme"].notna()
        & (df["Mapped_Theme"].astype(str).str.strip() != "")
        & (df["Mapped_Theme"].astype(str).str.strip().str.lower() != "unknown")
    )
    valid_stocks = df[valid_mask]

    if valid_stocks.empty:
        return {}, {}, {}, pd.DataFrame()

    global_leader_rate = valid_stocks["_is_constituent_leader"].mean()
    if pd.isna(global_leader_rate) or global_leader_rate <= 0:
        global_leader_rate = 0.15

    # 1. Group by granular theme for Bottom-Up Breadth
    stats = valid_stocks.groupby("Mapped_Theme").agg(
        total=("Ticker", "count"),
        leaders=("_is_constituent_leader", "sum")
    ).reset_index()

    stats["raw_breadth"] = stats["leaders"] / stats["total"]
    stats["weighted_score"] = (stats["leaders"] + C * global_leader_rate) / (stats["total"] + C)

    max_bu = stats["weighted_score"].max()
    min_bu = stats["weighted_score"].min()
    if max_bu > min_bu:
        stats["BU_Normalized_Score"] = ((stats["weighted_score"] - min_bu) / (max_bu - min_bu)) * 100.0
    else:
        stats["BU_Normalized_Score"] = 50.0

    # 2. Extract Top-Down ETF Macro Score if available
    if top_down_theme_strength is not None and not top_down_theme_strength.empty:
        td_map = dict(zip(
            top_down_theme_strength["Theme"].astype(str).str.strip(),
            pd.to_numeric(top_down_theme_strength["Theme_Strength_Normalized"], errors="coerce").fillna(50.0)
        ))
        
        td_scores = []
        for th in stats["Mapped_Theme"]:
            th_clean = str(th).strip()
            # Direct match
            if th_clean in td_map:
                td_scores.append(td_map[th_clean])
            else:
                # Parent translation match
                parent = str(THEME_TRANSLATION.get(th_clean, th_clean)).strip()
                if parent in td_map:
                    td_scores.append(td_map[parent])
                else:
                    td_scores.append(None)
                    
        stats["TD_Score"] = td_scores
        # Fill missing with BU score so unmapped niche themes still rank purely on their own merits
        stats["TD_Score"] = stats["TD_Score"].fillna(stats["BU_Normalized_Score"])
    else:
        stats["TD_Score"] = stats["BU_Normalized_Score"]
        w_td = 0.0
        w_bu = 1.0

    # 3. Dual-Engine Composite Score
    # Normalize weights if sum != 1.0
    total_w = w_td + w_bu
    if total_w > 0:
        w_td_norm = w_td / total_w
        w_bu_norm = w_bu / total_w
    else:
        w_td_norm, w_bu_norm = 0.5, 0.5

    stats["Composite_Score"] = (w_td_norm * stats["TD_Score"]) + (w_bu_norm * stats["BU_Normalized_Score"])

    # 4. Sort and Classify
    stats = stats.sort_values("Composite_Score", ascending=False).reset_index(drop=True)
    stats["Rank"] = stats.index + 1

    total_themes = len(stats)
    n_leading = max(1, int(round(total_themes * top_pct)))
    n_lagging = max(1, int(round(total_themes * bot_pct)))
    lagging_start_idx = total_themes - n_lagging

    rng_map = {}
    abs_map = {}
    if top_down_theme_strength is not None and not top_down_theme_strength.empty:
        if "52W_Range" in top_down_theme_strength.columns:
            rng_map = dict(zip(
                top_down_theme_strength["Theme"].astype(str).str.strip(),
                pd.to_numeric(top_down_theme_strength["52W_Range"], errors="coerce").fillna(50.0)
            ))
        if "Theme_Abs_Score" in top_down_theme_strength.columns:
            abs_map = dict(zip(
                top_down_theme_strength["Theme"].astype(str).str.strip(),
                pd.to_numeric(top_down_theme_strength["Theme_Abs_Score"], errors="coerce")
            ))

    from themes.theme_translation_engine import THEME_ETF_MAPPING
    from config.config import THEME_STRENGTH_CONFIG
    import re

    period_weights = THEME_STRENGTH_CONFIG.get("PERIOD_WEIGHTS", {})
    etf_range_lookup = {}
    etf_abs_lookup = {}
    if etf_master is not None and not etf_master.empty:
        for _, erow in etf_master.iterrows():
            tkr = str(erow.get("Ticker", "")).strip().upper()
            if not tkr:
                continue
            if "Price as a % of 52 Wk H-L Range" in etf_master.columns:
                r_val = pd.to_numeric(
                    str(erow.get("Price as a % of 52 Wk H-L Range", "")).replace("%", "").replace("$", "").replace(",", "").strip(),
                    errors="coerce"
                )
                if pd.notna(r_val):
                    etf_range_lookup[tkr] = float(r_val)
            wsum, wtot = 0.0, 0.0
            for p, w in period_weights.items():
                if not w or p not in etf_master.columns:
                    continue
                s_val = str(erow.get(p, "")).replace("%", "").replace("$", "").replace(",", "").strip()
                if s_val.startswith("(") and s_val.endswith(")"):
                    s_val = "-" + s_val[1:-1]
                v = pd.to_numeric(s_val, errors="coerce")
                if pd.notna(v):
                    wsum += float(v) * float(w)
                    wtot += float(w)
            if wtot > 0:
                etf_abs_lookup[tkr] = wsum / wtot

    # Precompute median constituent stock 52W Range per theme (fallback when ETF.csv is absent)
    stock_rng_map = {}
    range_src_col = None
    if "Price as a % of 52 Wk H-L Range" in valid_stocks.columns:
        range_src_col = "Price as a % of 52 Wk H-L Range"
    elif "52W Range" in valid_stocks.columns:
        range_src_col = "52W Range"
    if range_src_col is not None:
        _rng_vals = pd.to_numeric(
            valid_stocks[range_src_col].astype(str).str.replace(r"[%$,]", "", regex=True),
            errors="coerce"
        )
        _tmp_rng = pd.DataFrame({"Mapped_Theme": valid_stocks["Mapped_Theme"].astype(str).str.strip(), "_rng": _rng_vals}).dropna(subset=["_rng"])
        stock_rng_map = _tmp_rng.groupby("Mapped_Theme")["_rng"].median().dropna().to_dict()

    def _resolve_52w_range(theme_name):
        th_str = str(theme_name).strip()
        # 1. Direct primary pure-play ETF lookup from THEME_ETF_MAPPING
        if etf_range_lookup:
            raw_etfs = THEME_ETF_MAPPING.get(th_str)
            if raw_etfs:
                cleaned = re.sub(r"\[.*?\]", "", str(raw_etfs)).strip()
                tokens = [t.strip().upper() for t in cleaned.split(",") if t.strip()]
                valid_ranges = [etf_range_lookup[t] for t in tokens if t in etf_range_lookup]
                if valid_ranges:
                    return valid_ranges[0]

        # 2. Direct lookup in macro rng_map
        if th_str in rng_map:
            return rng_map[th_str]

        # 3. Parent translation primary ETF lookup in THEME_ETF_MAPPING or rng_map
        parent_th = str(THEME_TRANSLATION.get(th_str, th_str)).strip()
        if etf_range_lookup:
            raw_parent_etfs = THEME_ETF_MAPPING.get(parent_th)
            if raw_parent_etfs:
                cleaned = re.sub(r"\[.*?\]", "", str(raw_parent_etfs)).strip()
                tokens = [t.strip().upper() for t in cleaned.split(",") if t.strip()]
                valid_ranges = [etf_range_lookup[t] for t in tokens if t in etf_range_lookup]
                if valid_ranges:
                    return valid_ranges[0]

        if parent_th in rng_map:
            return rng_map[parent_th]

        # 4. Constituent stocks median 52W Range fallback (e.g. stocks-only mode)
        if th_str in stock_rng_map:
            return float(stock_rng_map[th_str])

        return 50.0

    def _resolve_abs_mom(theme_name):
        th_str = str(theme_name).strip()
        if etf_abs_lookup:
            raw_etfs = THEME_ETF_MAPPING.get(th_str)
            if raw_etfs:
                cleaned = re.sub(r"\[.*?\]", "", str(raw_etfs)).strip()
                tokens = [t.strip().upper() for t in cleaned.split(",") if t.strip()]
                valid = [etf_abs_lookup[t] for t in tokens if t in etf_abs_lookup]
                if valid:
                    return valid[0]
        if th_str in abs_map and pd.notna(abs_map[th_str]):
            return float(abs_map[th_str])
        parent_th = str(THEME_TRANSLATION.get(th_str, th_str)).strip()
        if etf_abs_lookup:
            raw_parent_etfs = THEME_ETF_MAPPING.get(parent_th)
            if raw_parent_etfs:
                cleaned = re.sub(r"\[.*?\]", "", str(raw_parent_etfs)).strip()
                tokens = [t.strip().upper() for t in cleaned.split(",") if t.strip()]
                valid = [etf_abs_lookup[t] for t in tokens if t in etf_abs_lookup]
                if valid:
                    return valid[0]
        if parent_th in abs_map and pd.notna(abs_map[parent_th]):
            return float(abs_map[parent_th])
        return None

    # Pure Bottom-Up rank for source attribution (Both vs BU vs TD)
    stats["BU_Rank"] = stats["BU_Normalized_Score"].rank(ascending=False, method="min")
    bu_median_rank = total_themes / 2.0
    td_cls_lookup = td_class_map or {}

    theme_classes = []
    theme_sources = []
    for idx in range(total_themes):
        th_clean = str(stats.loc[idx, "Mapped_Theme"]).strip()
        parent_th = str(THEME_TRANSLATION.get(th_clean, th_clean)).strip()
        th_rng = _resolve_52w_range(th_clean)
        th_abs = _resolve_abs_mom(th_clean)
        bu_rank = float(stats.loc[idx, "BU_Rank"])
        bu_score = float(stats.loc[idx, "BU_Normalized_Score"])
        td_score = float(stats.loc[idx, "TD_Score"])

        td_cls = td_cls_lookup.get(th_clean)
        if td_cls is None:
            td_cls = td_cls_lookup.get(parent_th)

        abs_bull_ok = (th_abs is None) or (th_abs > 0)
        abs_bear_ok = (th_abs is None) or (th_abs < 0)

        is_bu_lead = (bu_rank <= n_leading) and (th_rng >= fib_lead_floor) and abs_bull_ok
        is_bu_lag = (bu_rank > lagging_start_idx) and (th_rng <= fib_lag_ceil) and abs_bear_ok

        # Require above-median Bottom-Up breadth and at least 1 constituent leader for Leading
        # (and below-median for Lagging) so a macro ETF score alone cannot mask hollow stock participation.
        n_leaders = int(stats.loc[idx, "leaders"])
        if idx < n_leading and th_rng >= fib_lead_floor and abs_bull_ok and bu_rank <= bu_median_rank and n_leaders >= 1:
            theme_classes.append("Leading")
            if is_bu_lead and td_cls == "Leading":
                theme_sources.append("Both")
            elif is_bu_lead:
                theme_sources.append("BU")
            elif td_cls == "Leading":
                theme_sources.append("TD")
            else:
                theme_sources.append("BU" if bu_score >= td_score else "TD")
        elif idx >= lagging_start_idx and th_rng <= fib_lag_ceil and abs_bear_ok and bu_rank > bu_median_rank:
            theme_classes.append("Lagging")
            if is_bu_lag and td_cls == "Lagging":
                theme_sources.append("Both")
            elif is_bu_lag:
                theme_sources.append("BU")
            elif td_cls == "Lagging":
                theme_sources.append("TD")
            else:
                theme_sources.append("BU" if bu_score <= td_score else "TD")
        else:
            theme_classes.append("Neutral")
            theme_sources.append("Neutral")

    stats["Class"] = theme_classes
    stats["Source"] = theme_sources

    theme_class_map = dict(zip(stats["Mapped_Theme"], stats["Class"]))
    theme_score_map = dict(zip(stats["Mapped_Theme"], stats["Composite_Score"]))
    theme_rank_map = dict(zip(stats["Mapped_Theme"], stats["Rank"]))

    return theme_class_map, theme_score_map, theme_rank_map, stats
