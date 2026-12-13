# -----------------------------------------------------
# GLOBAL UNIVERSE & LIQUIDITY FILTERS (Long-Only)
# -----------------------------------------------------
# Applied at CSV universe load (to minimize Yahoo Finance hits) and verified on OHLCV data.
ALLOWED_ZACKS_RANKS = [1, 2, 3]
MIN_PRICE = 10.0
MIN_AVG_VOLUME_20D = 1_000_000

# Minimum Average Daily Range (Volatility). Ignored for Bullish_Catalyst.
MIN_ADR_PERCENT = 3.0

# Max daily bars retained in local cache (~5.3 years / ~63 months, sufficient for 50-month MACD/RSI/SMA)
MAX_HISTORY_BARS = 1350

# Kept for asta_conditions.py compatibility
MACD_HOOK_COMPRESSION = 0.25

# -----------------------------------------------------
# MASTER STRATEGY TOGGLES (Long-Only)
# -----------------------------------------------------
STRATEGIES = {
    "Bullish_TS_Daily": True,
    "Bullish_TS_Hourly": True,
    "Bullish_Catalyst": True,
}
