import datetime
import math
import os

import pandas as pd
from themes.company_theme_engine import COMPANY_THEME
from config.config import THEME_STRENGTH_CONFIG
from themes.industry_theme_engine import INDUSTRY_THEME
from themes.stock_mapper import map_stock_theme
from themes.theme_parser import parse_theme
from themes.theme_translation_engine import THEME_TRANSLATION
from scoring.breadth_engine import build_theme_breadth
from scoring.etf_engine import assign_theme_score, calculate_etf_rs
from scoring.etf_filter import (
    filter_etfs_with_sufficient_history,
    filter_institutional_etfs,
    filter_valid_etfs,
)
from reporting.watchlist_delta_engine import (
    compare_watchlists,
    load_previous_long_watchlist,
)

from data_layer.historical_intelligence_engine import build_theme_performance_table
from reporting.presentation_engine import (
    print_daily_scan,
    print_etf_eligibility,
    print_intelligence_layer_error,
    print_market_context_summary,
    print_scan_epilogue,
    print_scan_preamble,
    print_stock_history_error,
    print_unknown_classification_error,
)

from scoring.rotation_engine import (
    calculate_rotation_delta,
    save_rotation_delta,
)
from scoring.scoring_engine import (
    calculate_rs_raw,
    calculate_rs_rating,
    calculate_short_rs_raw,
    calculate_short_rs_rating,
)

from data_layer.snapshot_engine import save_daily_snapshot
from data_layer.stock_history_engine import save_stock_history
from data_layer.unknown_classification_persistence import save_unknown_classification
from lifecycle.watchlist_engine import build_long_watchlist
from config.runtime_context import context

DATA_DIR = "market_data"
ETF_FILE = context.etf_file
STOCK_FILE = context.stocks_file


def normalize_theme(theme):

    if pd.isna(theme):
        return None

    theme = str(theme).strip()

    normalization_map = {

        "natural gas": "Natural Gas",
        "Natural Gas": "Natural Gas",

        "broad": "Broad",
        "Broad": "Broad",

        "mlp": "MLP",
        "MLP": "MLP",

        "reits": "REITs",
        "REITs": "REITs"

    }

    return normalization_map.get(theme, theme)


def _period_label(period_name):
    return (
        str(period_name)
        .replace("Performance", "")
        .replace("(%)", "")
        .strip()
        .replace(" ", "")
    )


def get_theme_strength_settings():
    config = dict(THEME_STRENGTH_CONFIG)

    benchmark_ticker = str(config.get("BENCHMARK_TICKER", "")).strip().upper()
    period_weights = dict(config.get("PERIOD_WEIGHTS", {}))
    aggregation_mode = str(config.get("AGGREGATION_MODE", "")).strip().lower()
    enable_normalization = bool(config.get("ENABLE_NORMALIZATION", True))

    if not benchmark_ticker:
        raise ValueError("THEME_STRENGTH_CONFIG.BENCHMARK_TICKER must be set.")

    if not period_weights:
        raise ValueError("THEME_STRENGTH_CONFIG.PERIOD_WEIGHTS must be set.")

    if aggregation_mode not in {"aum_weighted", "equal_weight"}:
        raise ValueError(
            "THEME_STRENGTH_CONFIG.AGGREGATION_MODE must be 'aum_weighted' or 'equal_weight'."
        )

    period_labels = {
        period: _period_label(period)
        for period in period_weights
    }

    return {
        "benchmark_ticker": benchmark_ticker,
        "period_weights": period_weights,
        "period_labels": period_labels,
        "aggregation_mode": aggregation_mode,
        "enable_normalization": enable_normalization,
    }


def build_theme_classification(theme_strength):
    total_themes = len(theme_strength)
    theme_class_map = {}
    theme_score_map = {}
    theme_rank_map = {}
    theme_raw_score_map = {}
    leading_count = 1 if total_themes > 0 else 0
    lagging_count = 1 if total_themes > 0 else 0

    if total_themes > 1:
        leading_pct = THEME_STRENGTH_CONFIG.get("CLASSIFICATION_PERCENTAGE_LEADING", 0.20)
        lagging_pct = THEME_STRENGTH_CONFIG.get("CLASSIFICATION_PERCENTAGE_LAGGING", 0.20)
        leading_count = max(1, math.ceil(total_themes * leading_pct))
        lagging_count = max(1, math.ceil(total_themes * lagging_pct))
    lagging_start = total_themes - lagging_count + 1

    from config.config import BOTTOM_UP_THEME_CONFIG
    fib_lead_floor = float(BOTTOM_UP_THEME_CONFIG.get("FIBONACCI_LEADING_FLOOR", 61.8))
    fib_lag_ceil = float(BOTTOM_UP_THEME_CONFIG.get("FIBONACCI_LAGGING_CEILING", 42.0))

    for i, row in theme_strength.iterrows():
        theme = row["Theme"]
        rank_position = i + 1
        theme_rank_map[theme] = rank_position
        theme_raw_score_map[theme] = round(row["ETF_RS_Raw"], 2)

        rng_52w = float(row.get("52W_Range", 50.0))
        abs_mom = float(row.get("Theme_Abs_Score", 0.0)) if "Theme_Abs_Score" in row.index and pd.notna(row.get("Theme_Abs_Score")) else None

        if total_themes == 1:
            theme_class = "Leading"
        elif rank_position <= leading_count and row["ETF_RS_Raw"] > 0 and rng_52w >= fib_lead_floor and (abs_mom is None or abs_mom > 0):
            theme_class = "Leading"
        elif rank_position >= lagging_start and row["ETF_RS_Raw"] < 0 and rng_52w <= fib_lag_ceil and (abs_mom is None or abs_mom < 0):
            theme_class = "Lagging"
        else:
            theme_class = "Neutral"

        if total_themes == 1:
            theme_score = 100.0
        else:
            # Use true mathematical magnitude spacing, not artificial rank-based interpolation
            theme_score = float(row.get("Theme_Strength_Normalized", 0.0))

        theme_class_map[theme] = theme_class
        theme_score_map[theme] = theme_score

    # Calculate exactly what the current market averages for true "Leading" sectors
    leading_scores = [score for cls, score in zip(theme_class_map.values(), theme_score_map.values()) if cls == "Leading"]
    avg_leading_score = sum(leading_scores) / len(leading_scores) if leading_scores else 80.0

    return theme_class_map, theme_score_map, theme_rank_map, theme_raw_score_map, avg_leading_score


def assign_stock_theme_classification(stocks, theme_class_map, theme_score_map, theme_raw_score_map, avg_leading_score):
    theme_classes = []
    is_unclassified_leaders = []
    theme_scores = []
    theme_states = []
    etf_raw_scores = []

    for _, row in stocks.iterrows():
        # Respect manually injected overrides to prevent overwriting
        if row.get("Is_Unclassified_Leader") == False and row.get("Theme_Class") == "Leading":
            theme_classes.append(row["Theme_Class"])
            theme_scores.append(row["Theme_Score"])
            theme_states.append(row["Theme_State"])
            etf_raw_scores.append(row.get("ETF_Raw_Score"))
            is_unclassified_leaders.append(False)
            continue
            
        etf_theme = row["ETF_Theme"]
        mapped_theme = row["Mapped_Theme"]

        # Support granular bottom-up theme key first, falling back to ETF theme
        theme_key = mapped_theme if mapped_theme in theme_class_map else etf_theme

        if theme_key in theme_class_map:
            theme_class = theme_class_map[theme_key]
            theme_score = theme_score_map.get(theme_key, 80) # Fallback incase it was injected without score
            theme_state = theme_class_map.get(theme_key)
            etf_raw_score = theme_raw_score_map.get(theme_key)
            is_unclassified = False
        else:
            theme_class = "Unknown"
            theme_score = 0.0
            theme_state = None
            etf_raw_score = None
            is_unclassified = False

        theme_classes.append(theme_class)
        theme_scores.append(theme_score)
        theme_states.append(theme_state)
        etf_raw_scores.append(etf_raw_score)
        is_unclassified_leaders.append(is_unclassified)


    stocks["Theme_Class"] = theme_classes
    stocks["Theme_Score"] = theme_scores
    stocks["Theme_State"] = theme_states
    stocks["ETF_Raw_Score"] = etf_raw_scores
    stocks["Is_Unclassified_Leader"] = is_unclassified_leaders
    return stocks


def resolve_unclassified_leaders(stocks, theme_class_map):
    """
    Targeted Override Layer (Whitelist)
    Fixes classification for specific known leaders whose ETFs are structurally filtered.
    Ensures they are accurately mapped without opening floodgates for broad ETFs.
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    override_file = os.path.join(base_dir, "data", "unclassified_overrides.csv")
    
    overrides = {}
    if os.path.exists(override_file):
        try:
            df_overrides = pd.read_csv(override_file)
            for _, row in df_overrides.iterrows():
                overrides[str(row["Ticker"]).strip().upper()] = str(row["Theme"]).strip()
        except Exception:
            pass
    
    for ticker, theme in overrides.items():

        mask = stocks["Ticker"] == ticker
        if mask.any():
            # Apply strict override
            stocks.loc[mask, "Mapped_Theme"] = theme
            stocks.loc[mask, "ETF_Theme"] = theme
            stocks.loc[mask, "Theme_Class"] = "Leading"
            stocks.loc[mask, "Theme_Score"] = 80
            stocks.loc[mask, "Theme_State"] = "Leading"
            stocks.loc[mask, "Is_Unclassified_Leader"] = False
            
    return stocks

def extract_benchmark_returns(raw_etf_df, theme_strength_settings):
    benchmark_ticker = theme_strength_settings["benchmark_ticker"]
    period_weights = theme_strength_settings["period_weights"]

    benchmark_rows = raw_etf_df[
        raw_etf_df["Ticker"].astype(str).str.upper() == benchmark_ticker
    ]

    if benchmark_rows.empty:
        raise ValueError(
            f"Benchmark ETF '{benchmark_ticker}' not found in ETF.csv."
        )

    benchmark_row = benchmark_rows.iloc[0]
    benchmark_returns = {}

    for period in period_weights:
        val_str = str(benchmark_row.get(period)).replace('%', '').replace('$', '').replace(',', '').strip()
        if val_str.startswith('(') and val_str.endswith(')'):
            val_str = '-' + val_str[1:-1]
        val = pd.to_numeric(val_str, errors="coerce")
        if pd.isna(val):
            # Fallback to zero rather than dropping NaNs into the universal relative strength calculator
            # This protects the global scoring engine from a complete zero-out if SPY data skips a day
            benchmark_returns[period] = 0.0
        else:
            benchmark_returns[period] = val

    return benchmark_returns


def load_inputs(theme_strength_settings):
    stocks = pd.read_csv(context.stocks_file)
    stocks = stocks[
        stocks["Zacks Rank"].astype(str).str.startswith(("1", "2", "3", "4", "5"))
    ].copy()

    # Self-heal vendor blanks in 52-week range when Close, High, and Low exist
    range_col = "Price as a % of 52 Wk H-L Range"
    if range_col in stocks.columns and "Last Close" in stocks.columns and "52 Week High" in stocks.columns and "52 Week Low" in stocks.columns:
        px = pd.to_numeric(stocks["Last Close"].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce')
        hi = pd.to_numeric(stocks["52 Week High"].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce')
        lo = pd.to_numeric(stocks["52 Week Low"].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce')
        valid_hl = (hi > lo)
        computed_range = ((px - lo) / (hi - lo) * 100).clip(0, 100)
        stocks[range_col] = pd.to_numeric(stocks[range_col], errors='coerce').fillna(computed_range.where(valid_hl))

    if context.etf_file is None or not os.path.exists(context.etf_file):
        return stocks, pd.DataFrame(), {}

    raw_etf_df = pd.read_csv(context.etf_file)
    benchmark_returns = extract_benchmark_returns(raw_etf_df, theme_strength_settings)

    etf_df = raw_etf_df.copy()
    etf_df = filter_valid_etfs(etf_df)
    etf_df = filter_institutional_etfs(etf_df)
    total_etfs = len(etf_df)
    etf_df, excluded_insufficient_history = filter_etfs_with_sufficient_history(etf_df)
    etf_df[["Sector", "Theme", "Subtheme"]] = etf_df["Investment Strategy"].apply(
    lambda x: pd.Series(parse_theme(x))
)

# ETF Theme normalization (mandatory)

    etf_df["Theme"] = etf_df["Theme"].replace({

        "natural gas": "Natural Gas",
        "Natural Gas": "Natural Gas",

        "broad": "Broad",
        "Broad": "Broad",

        "mlp": "MLP",
        "MLP": "MLP",

        "reits": "REITs",
        "REITs": "REITs"

    })

    return stocks, etf_df, benchmark_returns


def _capped_cap_weighted_avg(values: pd.Series, caps: pd.Series, max_weight: float = 0.25) -> float | None:
    """
    Market-cap-weighted average with single-issuer weight cap (mimics regulated ETF 25% cap).
    Falls back to equal-weight median if market caps are unavailable or zero.
    """
    df_tmp = pd.DataFrame({"v": values, "c": caps}).dropna(subset=["v"])
    if df_tmp.empty:
        return None
    valid_c = df_tmp["c"].where(df_tmp["c"] > 0)
    if valid_c.notna().any() and valid_c.fillna(0).sum() > 0:
        w = valid_c.fillna(0.0).copy()
        w = w / w.sum()
        # Iteratively enforce single-stock weight cap (e.g. 25%) when enough constituents exist
        if len(w) > int(1.0 / max_weight):
            for _ in range(5):
                over = w > max_weight
                if not over.any():
                    break
                excess = (w[over] - max_weight).sum()
                w[over] = max_weight
                under = ~over
                under_sum = w[under].sum()
                if under_sum > 0:
                    w[under] += excess * (w[under] / under_sum)
                else:
                    break
            w = w / w.sum()
        return float((df_tmp["v"] * w).sum())
    return float(df_tmp["v"].median())


def build_synthetic_theme_strength(stocks, theme_strength_settings, group_col="ETF_Theme"):
    """
    Replicates theme_strength and benchmark_returns directly from stocks.csv
    when ETF.csv is not provided.
    - Groups by macro ETF_Theme by default (~35 macro themes, matching ETF.csv granularity)
    - Filters out microcap/penny-stock noise ($500M+ Market Cap, >= $5 price; falls back per-theme if <3 qualify)
    - Uses top-500 cap-weighted returns as SPY benchmark proxy
    - Uses capped market-cap-weighted constituent returns & 52W Range per theme
    """
    period_weights = theme_strength_settings["period_weights"]
    period_alias_map = theme_strength_settings["period_labels"]
    enable_normalization = theme_strength_settings["enable_normalization"]

    stock_period_col_map = {
        "Performance 1D (%)": "% Price Change (1 Day)",
        "Performance 1W (%)": "% Price Change (1 Week)",
        "Performance 1M (%)": "% Price Change (4 Weeks)",
        "Performance 3M (%)": "% Price Change (12 Weeks)",
        "Performance 6M (%)": "% Price Change (24 Weeks)",
        "Performance 1Y (%)": "% Price Change (YTD)" if "% Price Change (YTD)" in stocks.columns else "Relative Price Change (YTD)",
    }

    def _clean_num(series):
        s = series.astype(str).str.replace(r'[%$,]', '', regex=True).str.strip()
        s = s.str.replace(r'^\((.*)\)$', r'-\1', regex=True)
        return pd.to_numeric(s, errors="coerce")

    work = stocks.copy()
    work["_syn_mcap"] = _clean_num(work["Market Cap (mil)"]) if "Market Cap (mil)" in work.columns else pd.Series(pd.NA, index=work.index)
    work["_syn_px"] = _clean_num(work["Last Close"]) if "Last Close" in work.columns else pd.Series(pd.NA, index=work.index)

    for period in period_weights:
        scol = stock_period_col_map.get(period)
        if scol and scol in work.columns:
            work[f"_syn_{period}"] = _clean_num(work[scol])
        else:
            work[f"_syn_{period}"] = pd.NA

    # SPY proxy: cap-weighted return of top 500 liquid stocks by Market Cap (falls back to all stocks if no mcap)
    inst_pool = work[(work["_syn_mcap"].fillna(0) >= 500.0) & (work["_syn_px"].fillna(0) >= 5.0)]
    if len(inst_pool) >= 50:
        spy_proxy = inst_pool.nlargest(500, "_syn_mcap")
    else:
        spy_proxy = work

    benchmark_returns = {}
    for period in period_weights:
        val = _capped_cap_weighted_avg(spy_proxy[f"_syn_{period}"], spy_proxy["_syn_mcap"], max_weight=0.10)
        benchmark_returns[period] = float(val) if val is not None else 0.0

    range_col = "Price as a % of 52 Wk H-L Range"
    if range_col in work.columns:
        work["_syn_52w"] = _clean_num(work[range_col])
    else:
        work["_syn_52w"] = 50.0

    theme_col = group_col if group_col in work.columns else "Mapped_Theme"
    valid_mask = (
        work[theme_col].notna()
        & (work[theme_col].astype(str).str.strip() != "")
        & (work[theme_col].astype(str).str.strip().str.lower() != "unknown")
    )
    valid = work[valid_mask]

    rows = []
    for theme, grp in valid.groupby(theme_col):
        # Prefer institutional constituents ($500M+ mcap, >= $5) to match institutional ETF holdings
        grp_inst = grp[(grp["_syn_mcap"].fillna(0) >= 500.0) & (grp["_syn_px"].fillna(0) >= 5.0)]
        use_grp = grp_inst if len(grp_inst) >= 3 else grp

        wsum, wtot = 0.0, 0.0
        abs_wsum = 0.0
        rel_vals = {}
        for period, weight in period_weights.items():
            alias = period_alias_map.get(period, period)
            bench = benchmark_returns.get(period, 0.0)
            wt_ret = _capped_cap_weighted_avg(use_grp[f"_syn_{period}"], use_grp["_syn_mcap"], max_weight=0.25)
            if wt_ret is None:
                rel_vals[alias] = 0.0
            else:
                rel = wt_ret - bench
                rel_vals[alias] = rel
                if weight:
                    wsum += rel * weight
                    abs_wsum += wt_ret * weight
                    wtot += weight

        score = (wsum / wtot) if wtot > 0 else 0.0
        abs_score = (abs_wsum / wtot) if wtot > 0 else 0.0
        wt_rng = _capped_cap_weighted_avg(use_grp["_syn_52w"], use_grp["_syn_mcap"], max_weight=0.25)
        avg_rng = float(wt_rng) if wt_rng is not None else 50.0

        rec = {
            "Theme": str(theme).strip(),
            "Theme_Relative_Score": score,
            "Theme_Abs_Score": round(abs_score, 4),
            "52W_Range": avg_rng,
        }
        for period, weight in period_weights.items():
            alias = period_alias_map.get(period, period)
            r = rel_vals.get(alias, 0.0)
            rec[f"Rel_{alias}"] = r
            rec[f"WgtContr_{alias}"] = (r * (weight / wtot)) if wtot > 0 else 0.0
        rows.append(rec)

    if not rows:
        empty_cols = [
            "Theme", "ETF_RS_Raw", "Theme_Strength_Normalized", "52W_Range",
            "Rel_1D", "Rel_1W", "Rel_1M", "Rel_3M",
            "WgtContr_1D", "WgtContr_1W", "WgtContr_1M", "WgtContr_3M", "Theme_Rank",
        ]
        return pd.DataFrame(columns=empty_cols), benchmark_returns

    theme_strength = pd.DataFrame(rows)
    min_score = theme_strength["Theme_Relative_Score"].min()
    max_score = theme_strength["Theme_Relative_Score"].max()
    theme_strength["ETF_RS_Raw"] = theme_strength["Theme_Relative_Score"].round(4)

    if not enable_normalization:
        theme_strength["Theme_Strength_Normalized"] = pd.NA
    elif pd.isna(min_score) or pd.isna(max_score):
        theme_strength["Theme_Strength_Normalized"] = 0.0
    elif max_score == min_score:
        theme_strength["Theme_Strength_Normalized"] = 100.0
    else:
        theme_strength["Theme_Strength_Normalized"] = (
            (theme_strength["Theme_Relative_Score"] - min_score)
            / (max_score - min_score)
            * 100.0
        ).round(2)

    for col in ["Rel_1D", "Rel_1W", "Rel_1M", "Rel_3M", "WgtContr_1D", "WgtContr_1W", "WgtContr_1M", "WgtContr_3M"]:
        if col not in theme_strength.columns:
            theme_strength[col] = 0.0

    theme_strength = theme_strength[[
        "Theme",
        "ETF_RS_Raw",
        "Theme_Abs_Score",
        "Theme_Strength_Normalized",
        "52W_Range",
        "Rel_1D",
        "Rel_1W",
        "Rel_1M",
        "Rel_3M",
        "WgtContr_1D",
        "WgtContr_1W",
        "WgtContr_1M",
        "WgtContr_3M",
    ]]
    theme_strength = theme_strength.sort_values("ETF_RS_Raw", ascending=False).reset_index(drop=True)
    theme_strength["Theme_Rank"] = range(1, len(theme_strength) + 1)
    return theme_strength, benchmark_returns


def build_theme_strength(etf_master, benchmark_returns, theme_strength_settings):
    benchmark_ticker = theme_strength_settings["benchmark_ticker"]
    period_weights = theme_strength_settings["period_weights"]
    period_alias_map = theme_strength_settings["period_labels"]
    aggregation_mode = theme_strength_settings["aggregation_mode"]
    enable_normalization = theme_strength_settings["enable_normalization"]

    etf_master = etf_master.copy()

    # Prevent benchmark ETF membership from biasing any theme score.
    etf_master = etf_master[
        etf_master["Ticker"].astype(str).str.upper() != benchmark_ticker
    ].copy()

    def compute_relative_components(row):
        weighted_sum = 0.0
        abs_weighted_sum = 0.0
        total_weight = 0.0
        result = {}

        for period, weight in period_weights.items():
            etf_ret_str = str(row.get(period)).replace('%', '').replace('$', '').replace(',', '').strip()
            if etf_ret_str.startswith('(') and etf_ret_str.endswith(')'):
                etf_ret_str = '-' + etf_ret_str[1:-1]
            etf_return = pd.to_numeric(etf_ret_str, errors="coerce")
            benchmark_return = benchmark_returns.get(period)
            period_alias = period_alias_map.get(period, period)

            if pd.isna(etf_return) or pd.isna(benchmark_return):
                result[f"Rel_{period_alias}"] = None
                result[f"WgtContr_{period_alias}"] = 0.0
                continue

            relative_return = etf_return - benchmark_return
            result[f"Rel_{period_alias}"] = relative_return
            weighted_sum += relative_return * weight
            abs_weighted_sum += etf_return * weight
            total_weight += weight

        if total_weight == 0:
            for period in period_weights:
                period_alias = period_alias_map.get(period, period)
                result[f"WgtContr_{period_alias}"] = 0.0
            result["Relative_ETF_Score"] = 0.0
            result["Abs_ETF_Score"] = 0.0
            return pd.Series(result)

        for period, weight in period_weights.items():
            period_alias = period_alias_map.get(period, period)
            relative_value = result.get(f"Rel_{period_alias}")
            if relative_value is None or pd.isna(relative_value):
                result[f"WgtContr_{period_alias}"] = 0.0
            else:
                result[f"WgtContr_{period_alias}"] = relative_value * (weight / total_weight)

        result["Relative_ETF_Score"] = weighted_sum / total_weight
        result["Abs_ETF_Score"] = abs_weighted_sum / total_weight
        return pd.Series(result)

    relative_components = etf_master.apply(compute_relative_components, axis=1)
    etf_master = pd.concat([etf_master, relative_components], axis=1)

    # Use the exact same period alias map logic that the calculator used above to guarantee column alignment
    diagnostics_columns = ["Relative_ETF_Score", "Abs_ETF_Score"] + [
        f"Rel_{period_alias_map.get(k, k)}" for k in period_weights.keys()
    ] + [
        f"WgtContr_{period_alias_map.get(k, k)}" for k in period_weights.keys()
    ]

    def aggregate_theme_relative_score(group):
        aum = pd.to_numeric(group["Market Value (mil)"], errors="coerce")
        valid_aum = aum.where(aum > 0)
        total_aum = valid_aum.fillna(0).sum()
        diagnostics_df = group[diagnostics_columns].apply(pd.to_numeric, errors="coerce").fillna(0)

        if aggregation_mode == "equal_weight":
            aggregate_values = diagnostics_df.mean()
        elif aggregation_mode == "aum_weighted":
            if total_aum > 0:
                weights = valid_aum.fillna(0) / total_aum
                aggregate_values = diagnostics_df.mul(weights, axis=0).sum()
            else:
                aggregate_values = diagnostics_df.mean()
        else:
            raise ValueError(
                f"Unsupported THEME_STRENGTH_CONFIG aggregation mode: '{aggregation_mode}'."
            )

        # 52-Week Range aggregation
        range_col = "Price as a % of 52 Wk H-L Range"
        if range_col in group.columns:
            clean_rng = pd.to_numeric(group[range_col].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce')
            if aggregation_mode == "aum_weighted" and total_aum > 0:
                avg_rng = (clean_rng.fillna(50.0) * weights).sum()
            else:
                avg_rng = clean_rng.mean()
        else:
            avg_rng = 50.0

        ret_dict = {
            "Theme_Relative_Score": aggregate_values.get("Relative_ETF_Score", 0.0),
            "Theme_Abs_Score": aggregate_values.get("Abs_ETF_Score", 0.0),
            "Total_AUM_Mil": total_aum,
            "52W_Range": avg_rng,
        }
        for col in diagnostics_columns:
            if col not in ("Relative_ETF_Score", "Abs_ETF_Score"):
                ret_dict[col] = aggregate_values.get(col, 0.0)
                
        return pd.Series(ret_dict)

    theme_strength = (
        etf_master.groupby("Theme").apply(aggregate_theme_relative_score, include_groups=False).reset_index()
    )
    theme_strength = theme_strength[theme_strength["Theme"] != "Filtered"].copy()

    min_score = theme_strength["Theme_Relative_Score"].min()
    max_score = theme_strength["Theme_Relative_Score"].max()

    theme_strength["ETF_RS_Raw"] = theme_strength["Theme_Relative_Score"].round(4)

    if not enable_normalization:
        theme_strength["Theme_Strength_Normalized"] = pd.NA
    elif pd.isna(min_score) or pd.isna(max_score):
        theme_strength["Theme_Strength_Normalized"] = 0.0
    elif max_score == min_score:
        theme_strength["Theme_Strength_Normalized"] = 100.0
    else:
        theme_strength["Theme_Strength_Normalized"] = (
            (theme_strength["Theme_Relative_Score"] - min_score)
            / (max_score - min_score)
            * 100.0
        )

    theme_strength["Theme_Strength_Normalized"] = theme_strength[
        "Theme_Strength_Normalized"
    ].round(2)
    theme_strength["Theme_Abs_Score"] = theme_strength["Theme_Abs_Score"].round(4)

    theme_strength = theme_strength[[
        "Theme",
        "ETF_RS_Raw",
        "Theme_Abs_Score",
        "Theme_Strength_Normalized",
        "52W_Range",
        "Rel_1D",
        "Rel_1W",
        "Rel_1M",
        "Rel_3M",
        "WgtContr_1D",
        "WgtContr_1W",
        "WgtContr_1M",
        "WgtContr_3M",
    ]]
    theme_strength = theme_strength.sort_values("ETF_RS_Raw", ascending=False).reset_index(drop=True)
    theme_strength["Theme_Rank"] = range(1, len(theme_strength) + 1)
    return theme_strength

def map_stock_themes(stocks):
    mapped_themes = []
    etf_themes = []

    for _, row in stocks.iterrows():

        ticker = str(row["Ticker"]).strip().upper()
        
        industry_key = str(row["Industry"]).strip().lower()

        #
        # Priority
        # 1. Explicit stock mapping
        # 2. Industry mapping
        # 3. Automatic mapper
        #
        if ticker in COMPANY_THEME:
            stock_theme = COMPANY_THEME[ticker]

        elif industry_key in INDUSTRY_THEME:
            stock_theme = INDUSTRY_THEME[industry_key]

        else:
            stock_theme = map_stock_theme(
                row["Industry"],
                row["Sector"],
            )

        etf_theme = THEME_TRANSLATION.get(
            stock_theme,
            stock_theme,
        )

        mapped_themes.append(stock_theme)
        etf_themes.append(normalize_theme(etf_theme))

    stocks = stocks.copy()
    stocks["Mapped_Theme"] = mapped_themes
    stocks["ETF_Theme"] = etf_themes

    return stocks

def score_stocks(stocks):
    # Calculate Short RS metrics for breakdown candidates
    stocks = calculate_short_rs_raw(stocks)
    stocks = calculate_short_rs_rating(stocks)
    return stocks



def build_candidates(stocks, etf_master=None, benchmark_returns=None, theme_strength_settings=None, theme_strength=None):
    # Sector Gate: derive Sector (SPDR) and Sector_Status (LEADING, LAGGING, NEUTRAL)
    from config.config import ZACKS_TO_SPDR, BOTTOM_UP_THEME_CONFIG
    from scoring.sector_intelligence import (
        SectorIntelligence,
        get_historical_etf_path,
        get_historical_stocks_path,
    )
    
    sector_status_map = {}
    try:
        report_data = None
        if context.etf_file is not None and os.path.exists(context.etf_file):
            curr_etf = str(context.etf_file)
            hist_etf = get_historical_etf_path(curr_etf, days_back=7)
            si = SectorIntelligence(curr_etf, hist_etf)
            report_data = si.generate_intelligence_report()
        if not report_data or "sectors" not in report_data:
            hist_stocks = get_historical_stocks_path(str(context.stocks_file), days_back=7)
            report_data = SectorIntelligence.generate_synthetic_report(stocks, hist_stocks)
        if report_data and "sectors" in report_data:
            sector_status_map = {s["Ticker"]: s["Status"] for s in report_data["sectors"]}
    except Exception:
        pass

    if "Sector" in stocks.columns:
        stocks["Sector (SPDR)"] = stocks["Sector"].map(ZACKS_TO_SPDR).fillna("N/A")
        if "Mapped_Theme" in stocks.columns:
            stocks.loc[stocks["Mapped_Theme"].astype(str).str.strip() == "REITs", "Sector (SPDR)"] = "XLRE"
        stocks["Sector_Status"] = stocks["Sector (SPDR)"].map(sector_status_map).fillna("NEUTRAL")

    # Diverging Sub-ETF Sector Override (Option 1):
    # A Leading/Lagging theme with its own dedicated sub-ETF (distinct from the broad SPDR)
    # that independently clears the strict Fibonacci Golden Ratio gate overrides a conflicting broad SPDR sector.
    stocks["Sub_ETF_Long_Override"] = False
    stocks["Sub_ETF_Short_Override"] = False
    _has_real_etf = etf_master is not None and not etf_master.empty
    _has_syn_theme = theme_strength is not None and not theme_strength.empty
    if (
        (_has_real_etf or _has_syn_theme)
        and benchmark_returns is not None
        and theme_strength_settings is not None
        and "Mapped_Theme" in stocks.columns
        and "Sector (SPDR)" in stocks.columns
    ):
        try:
            from scoring.micro_theme_engine import _etf_relative_scores, _parse_etf_tokens
            from themes.theme_translation_engine import THEME_ETF_MAPPING

            fib_lead_floor = float(BOTTOM_UP_THEME_CONFIG.get("FIBONACCI_LEADING_FLOOR", 61.8))
            fib_lag_ceil = float(BOTTOM_UP_THEME_CONFIG.get("FIBONACCI_LAGGING_CEILING", 38.2))
            etf_scores, etf_aum, etf_ranges, etf_abs = (
                _etf_relative_scores(etf_master, benchmark_returns, theme_strength_settings["period_weights"])
                if _has_real_etf else ({}, {}, {}, {})
            )
            syn_theme_lookup = {}
            if not _has_real_etf and _has_syn_theme:
                for _, ts_row in theme_strength.iterrows():
                    th_k = str(ts_row.get("Theme", "")).strip()
                    r_v = pd.to_numeric(ts_row.get("ETF_RS_Raw"), errors="coerce")
                    a_v = pd.to_numeric(ts_row.get("Theme_Abs_Score"), errors="coerce")
                    rng_v = pd.to_numeric(ts_row.get("52W_Range"), errors="coerce")
                    if th_k and pd.notna(r_v) and pd.notna(rng_v):
                        syn_theme_lookup[th_k] = (
                            float(r_v),
                            float(a_v) if pd.notna(a_v) else float(r_v),
                            float(rng_v),
                        )

            theme_override_long = {}
            theme_override_short = {}
            pairs = stocks[["Mapped_Theme", "Sector (SPDR)"]].drop_duplicates()
            for _, pair_row in pairs.iterrows():
                m_th = str(pair_row["Mapped_Theme"]).strip()
                spdr = str(pair_row["Sector (SPDR)"]).strip().upper()
                all_tokens = _parse_etf_tokens(THEME_ETF_MAPPING.get(m_th))
                # Must be a dedicated sub-ETF distinct from the broad SPDR sector itself
                if not all_tokens or spdr in all_tokens:
                    continue
                if _has_real_etf:
                    valid_tokens = [t for t in all_tokens if t in etf_scores]
                    if not valid_tokens:
                        continue
                    tot_aum = sum(etf_aum.get(t, 0.0) for t in valid_tokens)
                    if tot_aum > 0:
                        sub_rs = sum(etf_scores[t] * etf_aum.get(t, 0.0) for t in valid_tokens) / tot_aum
                        sub_abs = sum(etf_abs[t] * etf_aum.get(t, 0.0) for t in valid_tokens) / tot_aum
                    else:
                        sub_rs = sum(etf_scores[t] for t in valid_tokens) / len(valid_tokens)
                        sub_abs = sum(etf_abs[t] for t in valid_tokens) / len(valid_tokens)
                    sub_rng = etf_ranges.get(valid_tokens[0], 50.0)
                else:
                    if m_th not in syn_theme_lookup:
                        continue
                    sub_rs, sub_abs, sub_rng = syn_theme_lookup[m_th]

                if sub_rs > 0 and sub_abs > 0 and sub_rng >= fib_lead_floor:
                    theme_override_long[(m_th, spdr)] = True
                elif sub_rs < 0 and sub_abs < 0 and sub_rng <= fib_lag_ceil:
                    theme_override_short[(m_th, spdr)] = True

            if theme_override_long:
                long_keys = list(zip(stocks["Mapped_Theme"].astype(str).str.strip(), stocks["Sector (SPDR)"].astype(str).str.strip().str.upper()))
                stocks["Sub_ETF_Long_Override"] = [theme_override_long.get(k, False) for k in long_keys]
            if theme_override_short:
                short_keys = list(zip(stocks["Mapped_Theme"].astype(str).str.strip(), stocks["Sector (SPDR)"].astype(str).str.strip().str.upper()))
                stocks["Sub_ETF_Short_Override"] = [theme_override_short.get(k, False) for k in short_keys]
        except Exception:
            pass

    long_watchlist = build_long_watchlist(stocks)

    long_candidates = (
        long_watchlist
        .drop_duplicates(subset="Ticker")
        .sort_values("RS_Rating", ascending=False)
        .reset_index(drop=True)
    )

    from lifecycle.stock_transition_engine import get_distribution_candidates
    distribution_candidates = get_distribution_candidates(
        registry={},
        stocks=stocks,
    )
    
    if not distribution_candidates.empty:
        distribution_candidates = distribution_candidates.drop_duplicates(subset=["Ticker"])
        sort_col = "Short_RS_Rating" if "Short_RS_Rating" in distribution_candidates.columns else "RS_Rating"
        distribution_candidates = distribution_candidates.sort_values([sort_col], ascending=[True])

    distribution_watchlist = distribution_candidates


    current_long_tickers = {
        ticker.replace("*", "")
        for ticker in long_candidates["Ticker"]
    }

    distribution_watchlist = distribution_watchlist[
        ~distribution_watchlist["Ticker"].isin(current_long_tickers)
    ].copy()

    stocks["Long_Rank"] = None
    stocks["Short_Rank"] = None
    stocks["Is_Long_Candidate"] = False
    stocks["Is_Short_Candidate"] = False
    stocks["Tracking_State"] = "UNTRACKED"

    for rank, (idx, candidate_row) in enumerate(long_candidates.iterrows(), start=1):
        clean_ticker = candidate_row["Ticker"].replace("*", "")

        stocks.loc[stocks["Ticker"] == clean_ticker, "Long_Rank"] = rank
        stocks.loc[stocks["Ticker"] == clean_ticker, "Is_Long_Candidate"] = True
        stocks.loc[stocks["Ticker"] == clean_ticker, "Tracking_State"] = "LONG"

    for rank, ticker in enumerate(
        distribution_watchlist["Ticker"],
        start=1,
    ):

        stocks.loc[
            stocks["Ticker"] == ticker,
            "Short_Rank",
        ] = rank

        stocks.loc[
            stocks["Ticker"] == ticker,
            "Is_Short_Candidate",
        ] = True
        
        stocks.loc[
            stocks["Ticker"] == ticker,
            "Tracking_State",
        ] = "DISTRIBUTION"

    recovered = {"observation": [], "distribution": [], "long": []}

    theme_breadth = build_theme_breadth(stocks, long_candidates, distribution_watchlist)

    # ==========================
    # VALIDATE CROSS-SECTION INVARIANTS
    # ==========================
    long_table_tickers = set(long_candidates["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper())
    dist_table_tickers = set(distribution_watchlist["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper())
    obs_table_tickers = set(stocks[stocks["Tracking_State"] == "OBSERVATION"]["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper())
    
    breadth_leaders = set()
    for leaders_str in theme_breadth["Leaders"]:
        if pd.notna(leaders_str) and leaders_str != "":
            for t in leaders_str.split(","):
                val = t.strip().upper()
                while val and val[0] in ["#", "~", "-", "^"]:
                    val = val[1:]
                breadth_leaders.add(val)
                
    valid_universe = long_table_tickers | dist_table_tickers | obs_table_tickers
    if not breadth_leaders.issubset(valid_universe):
        diff = breadth_leaders - valid_universe
        raise ValueError(f"Build validation failed: Tickers {diff} found in THEME BREADTH leaders but missing from PIPELINE shared state.")

    return (
        stocks,
        long_candidates,
        distribution_watchlist,
        theme_breadth,
        recovered,
    )

def save_history(stocks):
    try:
        save_stock_history(stocks)
    except Exception as e:
        print_stock_history_error(e)


def save_intelligence_outputs(leading_themes, neutral_themes, lagging_themes, stocks, theme_breadth):
    total_stock_count = len(stocks)
    classified_stock_count = len(stocks[stocks["Theme_Class"] != "Unknown"])
    unclassified_stock_count = len(stocks[stocks["Theme_Class"] == "Unknown"])

    try:
        save_daily_snapshot(
            leading_themes,
            neutral_themes,
            lagging_themes,
            total_stock_count,
            classified_stock_count,
            unclassified_stock_count,
            theme_breadth,
        )

        rotation_data = calculate_rotation_delta()
        save_rotation_delta(rotation_data)
        

        # Historical intelligence is now consumed by
        # Theme Performance. No standalone report.
        pass


    except Exception as e:
        print_intelligence_layer_error(e)

    try:
        save_unknown_classification(stocks)
    except Exception as e:
        print_unknown_classification_error(e)


def run_tabela_pipeline():
    from scoring.market_context_engine import run_market_context_engine

    market_context = run_market_context_engine(
        context.market_date
    )
    print_scan_preamble()


    theme_strength_settings = get_theme_strength_settings()

    stocks, etf_df, benchmark_returns = load_inputs(theme_strength_settings)
    has_etf_data = not etf_df.empty

    if has_etf_data:
        etf_df = calculate_etf_rs(etf_df)
        etf_df = assign_theme_score(etf_df)
        etf_master = etf_df.copy()

        theme_strength = build_theme_strength(
            etf_master,
            benchmark_returns,
            theme_strength_settings,
        )
        syn_micro_theme_strength = None
        stocks = map_stock_themes(stocks)
    else:
        print("[INFO] ETF.csv not provided — running in Synthetic Stocks-Only mode (using stocks.csv).")
        etf_master = pd.DataFrame()
        stocks = map_stock_themes(stocks)
        theme_strength, benchmark_returns = build_synthetic_theme_strength(
            stocks,
            theme_strength_settings,
            group_col="ETF_Theme",
        )
        syn_micro_theme_strength, _ = build_synthetic_theme_strength(
            stocks,
            theme_strength_settings,
            group_col="Mapped_Theme",
        )

    theme_class_map, theme_score_map, theme_rank_map, theme_raw_score_map, avg_leading_score = build_theme_classification(theme_strength)
    td_class_map = dict(theme_class_map)
    theme_source_map = {}

    stocks = calculate_rs_raw(stocks)
    stocks = calculate_rs_rating(stocks)

    from config.config import BOTTOM_UP_THEME_CONFIG
    if BOTTOM_UP_THEME_CONFIG.get("ENABLED", False):
        from scoring.bottom_up_theme_engine import calculate_bottom_up_theme_classification
        bu_class_map, bu_score_map, bu_rank_map, bu_stats = calculate_bottom_up_theme_classification(
            stocks,
            top_down_theme_strength=theme_strength,
            etf_master=etf_master,
            td_class_map=td_class_map,
        )
        theme_class_map.update(bu_class_map)
        theme_score_map.update(bu_score_map)
        theme_rank_map.update(bu_rank_map)
        if not bu_stats.empty and "Source" in bu_stats.columns:
            theme_source_map = dict(zip(bu_stats["Mapped_Theme"], bu_stats["Source"]))
        bu_leading = [score for theme, score in bu_score_map.items() if bu_class_map.get(theme) == "Leading"]
        if bu_leading:
            avg_leading_score = sum(bu_leading) / len(bu_leading)

    stocks["Theme_Source"] = stocks["Mapped_Theme"].astype(str).str.strip().map(theme_source_map).fillna("")
    stocks["Theme_Rank"] = stocks["Mapped_Theme"].map(theme_rank_map).fillna(stocks["ETF_Theme"].map(theme_rank_map))
    stocks = resolve_unclassified_leaders(stocks, theme_class_map)

    stocks = assign_stock_theme_classification(
        stocks,
        theme_class_map,
        theme_score_map,
        theme_raw_score_map,
        avg_leading_score
    )

    stocks = score_stocks(stocks)

    # Dynamic Micro-Leader / Micro-Lagging promotion (unlocks the theme gate only)
    from scoring.micro_theme_engine import apply_micro_theme_promotion
    stocks, _micro_info = apply_micro_theme_promotion(
        stocks,
        etf_master,
        benchmark_returns,
        theme_strength_settings,
        theme_class_map,
        avg_leading_score,
        top_down_themes=set(theme_strength["Theme"]) if not theme_strength.empty else set(),
        theme_strength=syn_micro_theme_strength if syn_micro_theme_strength is not None else theme_strength,
    )

    stocks, long_candidates, distribution_watchlist, theme_breadth, recovered = build_candidates(
        stocks,
        etf_master=etf_master,
        benchmark_returns=benchmark_returns,
        theme_strength_settings=theme_strength_settings,
        theme_strength=syn_micro_theme_strength if syn_micro_theme_strength is not None else theme_strength,
    )

    today = context.market_date
    save_history(stocks)

    theme_performance = build_theme_performance_table(
        theme_strength
    )

    print_daily_scan(
        today,
        theme_strength,
        theme_class_map,
        long_candidates,
        distribution_watchlist,
        theme_breadth,
        theme_strength_settings,
        stocks,
        theme_performance,
        recovered,
        theme_source_map=theme_source_map,
        syn_micro_theme_strength=syn_micro_theme_strength,
    )

    leading_themes = theme_strength[
        theme_strength["Theme"].isin([k for k, v in theme_class_map.items() if v == "Leading"])
    ][["Theme", "Theme_Rank", "ETF_RS_Raw"]].to_dict("records")

    neutral_themes = theme_strength[
        theme_strength["Theme"].isin([k for k, v in theme_class_map.items() if v == "Neutral"])
    ][["Theme", "Theme_Rank", "ETF_RS_Raw"]].to_dict("records")

    lagging_themes = theme_strength[
        theme_strength["Theme"].isin([k for k, v in theme_class_map.items() if v == "Lagging"])
    ][["Theme", "Theme_Rank", "ETF_RS_Raw"]].to_dict("records")

    save_intelligence_outputs(
        leading_themes,
        neutral_themes,
        lagging_themes,
        stocks,
        theme_breadth,
    )

    print_scan_epilogue()


if __name__ == "__main__":
    run_tabela_pipeline()
