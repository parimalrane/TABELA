THEME_STRENGTH_CONFIG = {
    # Benchmark ETF used for relative-return subtraction.
    "BENCHMARK_TICKER": "SPY",

    # Relative-return weights by ETF performance period (Tide / Wave / Ripple).
    # 30% 3M (Tide) + 50% 1M (Wave) + 20% 1W (Ripple) (0% 1D noise)
    "PERIOD_WEIGHTS": {
        "Performance 3M (%)": 0.30,
        "Performance 1M (%)": 0.50,
        "Performance 1W (%)": 0.20,
        "Performance 6M (%)": 0.00,
        "Performance 1Y (%)": 0.00,
        "Performance 1D (%)": 0.00,
    },

    # Theme aggregation mode: "aum_weighted" or "equal_weight".
    "AGGREGATION_MODE": "aum_weighted",

    # Controls whether the 0-100 normalized diagnostic score is computed.
    "ENABLE_NORMALIZATION": True,

    # Theme breakdown. Leading/Lagging percentages.
    # Backtest Winner (Theme Tier Optimization): 20% Leading / 60% Neutral / 20% Lagging
    "CLASSIFICATION_PERCENTAGE_LEADING": 0.20,
    "CLASSIFICATION_PERCENTAGE_LAGGING": 0.20
}

# ==========================
# BOTTOM-UP THEME BREADTH CONFIG
# ==========================
BOTTOM_UP_THEME_CONFIG = {
    "ENABLED": True,
    "LEADER_MIN_RS": 75.0,              # Minimum RS for a stock to qualify as a group leader
    "LEADER_MAX_OFF_HIGH_PCT": 15.0,    # Must be within 15% of 52-week high
    "SHRINKAGE_C": 10.0,                # Confidence weighting parameter (smooths small themes)
    "TOP_TIER_PCT": 0.20,               # Top 20% of themes = Leading (Pareto 20/20)
    "BOTTOM_TIER_PCT": 0.20,            # Bottom 20% of themes = Lagging (Pareto 20/20)
    "FIBONACCI_LEADING_FLOOR": 78.6,  # Must hold >= 78.6% 52W Range to qualify as Leading (Fibonacci 78.6% level)
    "FIBONACCI_LAGGING_CEILING": 42.0,  # Must be <= 42.0% 52W Range to qualify as Lagging (allows bear-rally short entries)
    # Dual-Engine Composite Weights:
    "WEIGHT_TOP_DOWN_ETF": 0.50,        # 50% Macro Top-Down ETF momentum
    "WEIGHT_BOTTOM_UP_BREADTH": 0.50,   # 50% Organic Bottom-Up stock breadth
}

# ==========================
# RELATIVE STRENGTH (RS) WEIGHTS
# ==========================
RS_RAW_WEIGHTS = {
    "% Price Change (4 Weeks)": 0.60,      # High velocity near-term
    "% Price Change (12 Weeks)": 0.20,     # Core trend confirmation
    "% Price Change (1 Week)": 0.20,       # Slight weight on immediate term
    "Relative Price Change (YTD)": 0.00,   # Block severe structural downtrends
    "Price as a % of 52 Wk H-L Range": 0.00 # 52W position enforced via PULLBACK_CONFIG gate
}

# Dedicated Short-specific RS raw weights (YTD peak-to-trough reversal)
SHORT_RS_RAW_WEIGHTS = {
    "% Price Change (4 Weeks)": 0.30,
    "% Price Change (12 Weeks)": 0.20,
    "% Price Change (1 Week)": 0.10,
    "Relative Price Change (YTD)": 0.40,
    "Price as a % of 52 Wk H-L Range": 0.00,
}


# Weights for the sector composite strength score (Tide / Wave / Ripple)
SECTOR_COMPOSITE_WEIGHTS = {
    "Performance 1W (%)": 0.20,   # Ripple (20%)
    "Performance 1M (%)": 0.50,   # Wave (50%)
    "Performance 3M (%)": 0.30,   # Tide (30%)
    "Performance YTD (%)": 0.00,  # Disabled (avoids stale 1Y distortion)
}

# Configuration for sector classification
SECTOR_CLASSIFICATION_CONFIG = {
    "SPDR_MAP": {
        'XLK': 'Technology', 'XLY': 'Discretionary', 'XLC': 'Communications',
        'XLF': 'Financials', 'XLP': 'Staples', 'XLU': 'Utilities',
        'XLV': 'Health Care', 'XLE': 'Energy', 'XLB': 'Materials',
        'XLI': 'Industrials', 'XLRE': 'Real Estate'
    },
    "TOP_N_LEADERS": 3,  # Number of top sectors to classify as LEADING
    "BOTTOM_N_LAGGARDS": 3, # Number of bottom sectors to classify as LAGGING
    "IMPROVING_RANK_DELTA": 2, # Rank delta for a sector to be classified as IMPROVING
    "DETERIORATING_RANK_DELTA": -2 # Rank delta for a sector to be classified as DETERIORATING
}

# ==========================
# SECTOR MAPPINGS & GATES
# ==========================
ZACKS_TO_SPDR = {
    "Computer and Technology": "XLK",
    "Business Services": "XLK",
    "Finance": "XLF",
    "Medical": "XLV",
    "Oils-Energy": "XLE",
    "Consumer Discretionary": "XLY",
    "Retail-Wholesale": "XLY",
    "Auto-Tires-Trucks": "XLY",
    "Consumer Staples": "XLP",
    "Utilities": "XLU",
    "Basic Materials": "XLB",
    "Construction": "XLI",
    "Industrial Products": "XLI",
    "Aerospace": "XLI",
    "Transportation": "XLI",
    "Conglomerates": "XLI",
    "Multi-Sector Conglomerates": "XLI",
}

# ==========================
# THRESHOLDS (STATE-BASED)
# ==========================

LONG_ENTRY = {
    "MIN_RS": 75.0,                    # Must be in top 25% of market (aligns with LEADER_MIN_RS & filters coattail laggards)
    "BREAKOUT_MIN_RS": 90.0,           # Minimum RS for Breakout classification (top 10%)
    "THEMES": ["Leading", "Unclassified Leader"],
    "BLOCKED_SECTOR_STATUSES": ["LAGGING"], # Never swim upstream against lagging sectors
    "ALLOWED_ZACKS": [1, 2],
    "BLOCKED_ZACKS": [3, 4, 5],
    "MIN_PRICE": 10.0,
    "MIN_VOLUME": 1_000_000,
    "ALT_MIN_VOLUME": 500_000,         # High-priced institutional exception (requires ALT_MIN_DOLLAR_VOL)
    "ALT_MIN_DOLLAR_VOL": 50_000_000,  # >= $50M/day dollar volume for 500k-999k share stocks
    "MIN_BETA": 0.8,                   # Exclude slow movers (missing/NA Beta for IPOs passes; skipped if col absent)
    "BETA_BYPASS_MIN_RS": 85.0,        # Uncorrelated momentum leaders (RS >= 85, e.g. REGN/REPL) bypass MIN_BETA
    "MIN_PCT_OFF_LOW": 0.0,            # 52W distance unconstrained (evaluated on chart)
    "MIN_52W_RANGE": 50.0,             # 52W range floor >= 50% (blocks damaged bottom-half bounces; matches Z3)
    "BREAKOUT_MIN_52W_RANGE": 85.0,    # Minimum 52W range for breakout classification (near highs)
    # Zacks 3 Exception:
    "ZACKS_3_EXCEPTION_ENABLED": True,
    "ZACKS_3_ALLOWED_MIN_RS": 95.0,
    "ZACKS_3_MIN_RANK_CHANGE": 0,      # Block negative 1M Zacks revisions (-1..-4); 0/+1..+4/NA pass (skipped if col absent)
    # Independent Leader Theme Exemption (Early-Leader Valve in LEADING/IMPROVING sectors):
    "THEME_EXEMPTION_ENABLED": True,
    "THEME_EXEMPTION_MIN_RS": 90.0,
    "THEME_EXEMPTION_MIN_RANGE": 80.0,
    "THEME_EXEMPTION_ALLOWED_ZACKS": [1, 2],
    # Apex Outlier Exemption (Tier A — top-1% Zacks 1 near-ATH counter-trend breakouts):
    "APEX_OUTLIER_ENABLED": True,
    "APEX_OUTLIER_MIN_RS": 99.0,
    "APEX_OUTLIER_MIN_RANGE": 95.0,
    "APEX_OUTLIER_ALLOWED_ZACKS": [1],
}

SHORT_ENTRY = {
    "MIN_SHORT_RS": 0.0,
    "MAX_SHORT_RS": 100.0,             # Sh_RS unconstrained for Zacks 4-5 (evaluated on chart)
    "THEMES": ["Lagging"],
    "BLOCKED_SECTOR_STATUSES": ["LEADING"], # Never short into a leading sector tide
    "ALLOWED_ZACKS": [4, 5],           # Standard Short: Zacks 4-5 (mirrors Long Zacks 1-2)
    "BLOCKED_ZACKS": [1, 2],
    # Zacks 3 Short Exception (mirrors Long Z3 Elite): allow Z3 only on real breakdown
    "ZACKS_3_EXCEPTION_ENABLED": True,
    "ZACKS_3_MAX_SHORT_RS": 25.0,      # Sh_RS <= 25
    "ZACKS_3_MAX_PCT_OFF_HIGH": -30.0, # OR at least 30% below 52W High
    "ZACKS_3_MAX_RANK_CHANGE": 0,      # Block positive 1M Zacks upgrades (+1..+4); 0/-1..-4/NA pass (skipped if col absent)
    "MIN_PRICE": 10.0,
    "MIN_VOLUME": 1_000_000,
    "MIN_BETA": 0.8,                   # Exclude slow movers (missing/NA Beta for IPOs passes; skipped if col absent)
    "MAX_PCT_OFF_HIGH": 0.0,           # 52W distance unconstrained for Z4-5 (evaluated on chart)
    "MAX_52W_RANGE": 50.0,             # 52W range ceiling <= 50% (blocks upper-half stocks; mirrors Long MIN_52W_RANGE)
}

# ==========================
# 52W RANGE GATES (LIVE PIPELINE)
# ==========================
PULLBACK_CONFIG = {
    "LONG_MIN_52W_RANGE": 50.0,
    "LONG_BREAKOUT_MIN_52W_RANGE": 85.0,
}



