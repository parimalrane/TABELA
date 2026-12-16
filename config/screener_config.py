# -----------------------------------------------------
# GLOBAL UNIVERSE & LIQUIDITY FILTERS (Long-Only)
# -----------------------------------------------------
# Applied at CSV universe load (to minimize Yahoo Finance hits) and verified on OHLCV data.
ALLOWED_ZACKS_RANKS = [1, 2, 3]
BLOCK_ZACKS_RANKS = [4, 5]       # Blocked globally across ALL scanners (including Catalyst)
BLOCK_NEGATIVE_REVISION = True   # Block any stock with negative Zacks Rank Change Indicator (< 0)
BLOCK_LAGGING_THEMES = True      # Block any stock whose Theme ETF is LAGGING in latest TABELA report
MIN_PRICE = 10.0
MIN_AVG_VOLUME_20D = 1_000_000

# Minimum Average Daily Range (Volatility). Ignored for Bullish_Catalyst.
MIN_ADR_PERCENT = 3.0

# Max daily bars retained in local cache (~5.3 years / ~63 months, sufficient for 50-month MACD/RSI/SMA)
MAX_HISTORY_BARS = 1350

# BBC (Bollinger Band Compression -> Expansion) Parameters
BBC_COMPRESSION_LOOKBACK = 60     # Window (days) to measure BB Width compression
BBC_COMPRESSION_PERCENTILE = 0.35 # Yesterday's BB Width must be in bottom 35% of lookback range
BBC_MIN_BODY_RATIO = 0.40         # Minimum green candle body / total range ratio
BBC_MIN_PERCENT_B = 0.75          # Close must be in top 25% of Bollinger Band channel (near Upper BB)
BBC_MIN_RVOL = 1.00               # Today's volume >= 1.0x 20-day avg volume

# Kept for asta_conditions.py compatibility
MACD_HOOK_COMPRESSION = 0.25

# -----------------------------------------------------
# MASTER STRATEGY TOGGLES (Long-Only)
# -----------------------------------------------------
STRATEGIES = {
    "Bullish_TS_Daily": True,
    "Bullish_TS_Hourly": False,
    "BBC": True,
    "Bullish_Catalyst": True,
}
