import pandas as pd
from config.config import LONG_ENTRY, PULLBACK_CONFIG

def build_long_watchlist(stocks, registry=None):
    stocks_clean = stocks.copy()

    # 1. NEW ENTRY (Get-In Criteria)
    allowed_entry_themes = LONG_ENTRY.get("THEMES", ["Leading", "Micro Leader"])
    blocked_zacks = LONG_ENTRY.get("BLOCKED_ZACKS", [])

    min_52w = PULLBACK_CONFIG.get("LONG_MIN_52W_RANGE", 85.0)
    col_52w = "Price as a % of 52 Wk H-L Range"
    range_52w = pd.to_numeric(stocks_clean[col_52w], errors="coerce").fillna(0.0) if col_52w in stocks_clean.columns else pd.Series(0.0, index=stocks_clean.index)
    zacks_numeric = pd.to_numeric(stocks_clean["Zacks Rank"], errors="coerce").fillna(0).astype(int) if "Zacks Rank" in stocks_clean.columns else pd.Series(0, index=stocks_clean.index)
    close_numeric = pd.to_numeric(stocks_clean["Last Close"].astype(str).str.replace(r'[%$,]', '', regex=True), errors="coerce").fillna(0.0) if "Last Close" in stocks_clean.columns else pd.Series(0.0, index=stocks_clean.index)
    vol_numeric = pd.to_numeric(stocks_clean["Avg Volume"].astype(str).str.replace(r'[%$,]', '', regex=True), errors="coerce").fillna(0.0) if "Avg Volume" in stocks_clean.columns else pd.Series(0.0, index=stocks_clean.index)
    dollar_vol = close_numeric * vol_numeric
    growth_score = stocks_clean["Growth Score"].astype(str).str.strip().str.upper() if "Growth Score" in stocks_clean.columns else pd.Series("", index=stocks_clean.index)

    # 1. STATELESS DAILY EVALUATION (Unified Long Screening)
    min_rs = LONG_ENTRY.get("MIN_RS", 0.0)
    min_pct_off_low = LONG_ENTRY.get("MIN_PCT_OFF_LOW", 0.0)
    min_52w = PULLBACK_CONFIG.get("LONG_MIN_52W_RANGE", 0.0)
    breakout_rs = LONG_ENTRY.get("BREAKOUT_MIN_RS", 90.0)
    breakout_range = PULLBACK_CONFIG.get("LONG_BREAKOUT_MIN_52W_RANGE", 85.0)
    allowed_zacks = LONG_ENTRY.get("ALLOWED_ZACKS", [1, 2])

    if "52 Week Low" in stocks_clean.columns and "Last Close" in stocks_clean.columns:
        low_clean = pd.to_numeric(stocks_clean["52 Week Low"].astype(str).str.replace(r'[%$,]', '', regex=True), errors="coerce").replace(0, float('nan'))
        pct_off_low = ((close_numeric - low_clean) / low_clean * 100.0).fillna(0.0)
    else:
        # Fallback for historical files missing raw 52 Week Low
        pct_off_low = range_52w.fillna(0.0)

    stocks_clean["% off Lo"] = pct_off_low

    # Sector Filter: Never swim upstream against lagging sectors,
    # unless a Leading theme's own dedicated sub-ETF independently clears the Fibonacci Leading gate.
    blocked_sector_statuses = LONG_ENTRY.get("BLOCKED_SECTOR_STATUSES", ["LAGGING"])
    sub_etf_long_override = (
        stocks_clean["Sub_ETF_Long_Override"].fillna(False).astype(bool)
        if "Sub_ETF_Long_Override" in stocks_clean.columns
        else pd.Series(False, index=stocks_clean.index)
    )
    sector_ok = (
        (~stocks_clean["Sector_Status"].isin(blocked_sector_statuses)) | sub_etf_long_override
        if "Sector_Status" in stocks_clean.columns
        else pd.Series(True, index=stocks_clean.index)
    )

    # Beta Filter: Exclude slow movers when Beta is present and populated (missing/NA Beta for new IPOs passes;
    # elite momentum leaders with RS >= BETA_BYPASS_MIN_RS bypass Beta so uncorrelated leaders like REGN/REPL pass)
    min_beta = LONG_ENTRY.get("MIN_BETA")
    beta_bypass_rs = LONG_ENTRY.get("BETA_BYPASS_MIN_RS")
    if min_beta is not None and "Beta" in stocks_clean.columns:
        beta_numeric = pd.to_numeric(
            stocks_clean["Beta"].astype(str).str.replace(r'[%$,]', '', regex=True),
            errors="coerce"
        )
        beta_ok = beta_numeric.isna() | (beta_numeric >= float(min_beta))
        if beta_bypass_rs is not None:
            beta_ok = beta_ok | (stocks_clean["RS_Rating"] >= float(beta_bypass_rs))
    else:
        beta_ok = pd.Series(True, index=stocks_clean.index)

    # Standard Entry: Leading theme + Non-lagging sector + Zacks 1-2 + RS >= MIN_RS + 52W Range >= MIN_52W_RANGE + Price >= $10 + Liquidity + Beta >= MIN_BETA
    min_52w_std = LONG_ENTRY.get("MIN_52W_RANGE", min_52w)
    min_vol = LONG_ENTRY.get("MIN_VOLUME", 1_000_000)
    alt_min_vol = LONG_ENTRY.get("ALT_MIN_VOLUME")
    alt_min_dvol = LONG_ENTRY.get("ALT_MIN_DOLLAR_VOL")
    if alt_min_vol is not None and alt_min_dvol is not None:
        vol_ok = (vol_numeric >= min_vol) | ((vol_numeric >= alt_min_vol) & (dollar_vol >= alt_min_dvol))
    else:
        vol_ok = vol_numeric >= min_vol

    standard_entry_mask = (
        stocks_clean["Theme_Class"].isin(allowed_entry_themes)
        & sector_ok
        & beta_ok
        & (stocks_clean["RS_Rating"] >= min_rs)
        & (range_52w >= min_52w_std)
        & (zacks_numeric.isin(allowed_zacks))
        & (pct_off_low >= min_pct_off_low)
        & (close_numeric >= LONG_ENTRY.get("MIN_PRICE", 10.0))
        & vol_ok
    )

    # Zacks 3 Exception: Leading theme + Sector/Sub-ETF Gate + Exceptional RS >= 95 + Non-negative 1M Zacks Rank Change
    z3_exception_enabled = LONG_ENTRY.get("ZACKS_3_EXCEPTION_ENABLED", False)
    z3_min_rs = LONG_ENTRY.get("ZACKS_3_ALLOWED_MIN_RS", 95.0)
    z3_min_rank_change = LONG_ENTRY.get("ZACKS_3_MIN_RANK_CHANGE")
    z3_rank_change_col = "Zacks Rank Change Indicator"
    if z3_min_rank_change is not None and z3_rank_change_col in stocks_clean.columns:
        z3_rc_numeric = pd.to_numeric(
            stocks_clean[z3_rank_change_col].astype(str).str.replace(r'[%$,+]', '', regex=True).str.strip(),
            errors="coerce"
        )
        z3_rank_change_ok = z3_rc_numeric.isna() | (z3_rc_numeric >= float(z3_min_rank_change))
    else:
        z3_rank_change_ok = pd.Series(True, index=stocks_clean.index)

    z3_exception_mask = pd.Series(False, index=stocks_clean.index)
    if z3_exception_enabled:
        z3_exception_mask = (
            stocks_clean["Theme_Class"].isin(allowed_entry_themes)
            & sector_ok
            & beta_ok
            & (stocks_clean["RS_Rating"] >= z3_min_rs)
            & (zacks_numeric == 3)
            & z3_rank_change_ok
            & (range_52w >= min_52w)
            & (close_numeric >= LONG_ENTRY.get("MIN_PRICE", 10.0))
            & vol_ok
        )

    stocks_clean["Is_Elite_Exception"] = False
    new_elite_mask = z3_exception_mask & (~standard_entry_mask)
    if new_elite_mask.any():
        stocks_clean.loc[new_elite_mask, "Is_Elite_Exception"] = True

    # Independent Leader Theme Exemption (Early-Leader Valve for neutral themes in LEADING/IMPROVING sectors):
    # LEADING/IMPROVING Sector + Non-Lagging Theme + RS >= 90.0, Range >= 80%, Zacks 1-2
    theme_exemption_enabled = LONG_ENTRY.get("THEME_EXEMPTION_ENABLED", True)
    theme_exempt_min_rs = LONG_ENTRY.get("THEME_EXEMPTION_MIN_RS", 90.0)
    theme_exempt_min_range = LONG_ENTRY.get("THEME_EXEMPTION_MIN_RANGE", 80.0)
    theme_exempt_zacks = LONG_ENTRY.get("THEME_EXEMPTION_ALLOWED_ZACKS", [1, 2])

    leading_sector_ok = (
        stocks_clean["Sector_Status"].isin(["LEADING", "IMPROVING"])
        if "Sector_Status" in stocks_clean.columns
        else pd.Series(False, index=stocks_clean.index)
    )
    non_lagging_theme_ok = (
        (stocks_clean["Theme_Class"] != "Lagging")
        if "Theme_Class" in stocks_clean.columns
        else pd.Series(True, index=stocks_clean.index)
    )

    theme_exempt_mask = pd.Series(False, index=stocks_clean.index)
    if theme_exemption_enabled:
        theme_exempt_mask = (
            leading_sector_ok
            & non_lagging_theme_ok
            & beta_ok
            & (stocks_clean["RS_Rating"] >= theme_exempt_min_rs)
            & (range_52w >= theme_exempt_min_range)
            & (zacks_numeric.isin(theme_exempt_zacks))
            & (close_numeric >= LONG_ENTRY.get("MIN_PRICE", 10.0))
            & vol_ok
        )

    # Apex Outlier Exemption (Tier A — top-1% Zacks 1 near-ATH counter-trend breakouts):
    apex_enabled = LONG_ENTRY.get("APEX_OUTLIER_ENABLED", False)
    apex_min_rs = LONG_ENTRY.get("APEX_OUTLIER_MIN_RS", 99.0)
    apex_min_range = LONG_ENTRY.get("APEX_OUTLIER_MIN_RANGE", 95.0)
    apex_zacks = LONG_ENTRY.get("APEX_OUTLIER_ALLOWED_ZACKS", [1])

    apex_outlier_mask = pd.Series(False, index=stocks_clean.index)
    if apex_enabled:
        apex_outlier_mask = (
            beta_ok
            & (stocks_clean["RS_Rating"] >= apex_min_rs)
            & (range_52w >= apex_min_range)
            & (zacks_numeric.isin(apex_zacks))
            & (close_numeric >= LONG_ENTRY.get("MIN_PRICE", 10.0))
            & vol_ok
        )

    stocks_clean["Is_Theme_Exempt"] = False
    new_exempt_mask = (theme_exempt_mask | apex_outlier_mask) & (~standard_entry_mask) & (~z3_exception_mask)
    if new_exempt_mask.any():
        stocks_clean.loc[new_exempt_mask, "Is_Theme_Exempt"] = True

    qualifying_mask = standard_entry_mask | z3_exception_mask | theme_exempt_mask | apex_outlier_mask

    # Tag setup type: Breakout vs Pullback
    is_breakout = (stocks_clean["RS_Rating"] >= breakout_rs) & (range_52w >= breakout_range)
    stocks_clean["Setup_Type"] = is_breakout.map({True: "Breakout", False: "Pullback"})

    long_watchlist = stocks_clean[qualifying_mask].copy()
    
    if long_watchlist.empty:
        return long_watchlist
        
    long_watchlist = long_watchlist.sort_values(
        ["RS_Rating"],
        ascending=[False]
    )

    # Deduplicate to prevent a duplicate stock from appearing multiple times
    long_watchlist = long_watchlist.drop_duplicates(subset=["Ticker"])
    
    # Re-sort natively post-grouping to ensure it drops into presentation smoothly
    long_watchlist = long_watchlist.sort_values(
        ["RS_Rating"],
        ascending=[False]
    )


    return long_watchlist
