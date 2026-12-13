import pandas as pd
from registry import register_screener
from asta_conditions import _get_indicators
from config import screener_config as config

@register_screener("BBC")
def check(df_daily: pd.DataFrame, df_weekly: pd.DataFrame, df_monthly: pd.DataFrame):
    """
    Bollinger Band Compression -> Bullish Expansion (Daily):
    1. Prior Compression: Yesterday's BB Width was in the bottom N% of its recent range
    2. Outward Band Flare: Upper BB turning UP today AND Lower BB turning DOWN today
    3. Bullish Breakout Candle: Solid green candle (Close > Open, body >= 50% of range, upper-half close)
    4. Challenging Upper Band: Close in top 20% of BB channel (%B >= 0.80)
    5. Volume Confirmation: Today's volume >= 1.25x prior 20-day average volume
    """
    try:
        comp_lookback = int(getattr(config, "BBC_COMPRESSION_LOOKBACK", 60))
        comp_pct = float(getattr(config, "BBC_COMPRESSION_PERCENTILE", 0.35))
        min_body_ratio = float(getattr(config, "BBC_MIN_BODY_RATIO", 0.40))
        min_pct_b = float(getattr(config, "BBC_MIN_PERCENT_B", 0.75))
        min_rvol = float(getattr(config, "BBC_MIN_RVOL", 1.00))

        if df_daily is None or len(df_daily) < 35:
            return False

        bands, sma = _get_indicators(df_daily, length=20, std=2.0)
        if not bands or sma is None:
            return False

        bbu = bands["bbu"]
        bbl = bands["bbl"]
        bb_width = (bbu - bbl) / sma

        if (
            pd.isna(bbu.iloc[-1]) or pd.isna(bbu.iloc[-2])
            or pd.isna(bbl.iloc[-1]) or pd.isna(bbl.iloc[-2])
            or pd.isna(sma.iloc[-1]) or sma.iloc[-1] <= 0
        ):
            return False

        # 1. Outward Band Flare (both bands opening outward today)
        if not (bbu.iloc[-1] > bbu.iloc[-2] and bbl.iloc[-1] < bbl.iloc[-2]):
            return False
        if not (bb_width.iloc[-1] > bb_width.iloc[-2]):
            return False

        # 2. Prior Compression (yesterday's BB Width was tight relative to recent history)
        valid_width = bb_width.iloc[:-1].dropna().tail(comp_lookback)
        if len(valid_width) >= 15:
            w_min = valid_width.min()
            w_max = valid_width.max()
            if w_max > w_min:
                prev_pos = (bb_width.iloc[-2] - w_min) / (w_max - w_min)
                if prev_pos > comp_pct:
                    return False

        # 3. Solid Green Breakout Candle (kills red candles like APP / ABSI)
        curr_open = float(df_daily["Open"].iloc[-1])
        curr_high = float(df_daily["High"].iloc[-1])
        curr_low = float(df_daily["Low"].iloc[-1])
        curr_close = float(df_daily["Close"].iloc[-1])
        candle_range = curr_high - curr_low

        if curr_close <= curr_open or candle_range <= 0:
            return False
        if (curr_close - curr_open) / candle_range < min_body_ratio:
            return False
        if (curr_close - curr_low) / candle_range < 0.50:
            return False

        # 4. Price Challenging Upper BB (%B >= 0.80 — kills mid-band chop like ABSI)
        band_span = float(bbu.iloc[-1] - bbl.iloc[-1])
        if band_span <= 0:
            return False
        percent_b = (curr_close - float(bbl.iloc[-1])) / band_span
        if percent_b < min_pct_b:
            return False

        # 5. Volume Confirmation (today >= 1.25x prior 20-day avg)
        avg_vol_20 = df_daily["Volume"].rolling(window=20).mean().iloc[-2]
        curr_vol = float(df_daily["Volume"].iloc[-1])
        if pd.isna(avg_vol_20) or avg_vol_20 <= 0 or curr_vol < (avg_vol_20 * min_rvol):
            return False

        return (True, "High")

    except Exception:
        return False
