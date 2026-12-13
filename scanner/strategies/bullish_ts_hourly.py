import pandas as pd
from registry import register_screener
from asta_conditions import (
    is_macd_pco, is_macd_nco, is_macd_rising, is_macd_above_zero,
    is_bbuc, is_price_above_sma, is_bkp, is_rsi_above,
)

@register_screener("Bullish_TS_Hourly")
def check(df_daily: pd.DataFrame, df_weekly: pd.DataFrame, df_monthly: pd.DataFrame):
    try:
        # Daily history is always required (MACD 12/26/9 + RSI 14 need >= 35 bars)
        if df_daily is None or len(df_daily) < 35:
            return False

        # Monthly Constraints (Optional for new IPOs with < 30 months of history)
        if df_monthly is not None and len(df_monthly) >= 30:
            if len(df_monthly) >= 35:
                monthly_macd_ok = is_macd_pco(df_monthly) or (
                    is_macd_rising(df_monthly) and is_macd_above_zero(df_monthly)
                )
            else:
                # 30-34 months: MACD signal line (26+9) isn't ready yet; use uptick & > 0
                monthly_macd_ok = is_macd_rising(df_monthly) and is_macd_above_zero(df_monthly)

            if not monthly_macd_ok:
                return False

            monthly_bb_ok = (
                is_bbuc(df_monthly)
                or is_price_above_sma(df_monthly, 20)
                or is_bkp(df_monthly)
            )
            if not monthly_bb_ok:
                return False

            if not is_rsi_above(df_monthly, 50):
                return False

        # Weekly Constraints (Optional for very new IPOs with < 35 weeks of history)
        if df_weekly is not None and len(df_weekly) >= 35:
            if not is_macd_pco(df_weekly):
                return False
            if not is_rsi_above(df_weekly, 60):
                return False
            if not (is_bbuc(df_weekly) or is_price_above_sma(df_weekly, 20)):
                return False

        # Daily Constraints (Always required)
        if not is_macd_nco(df_daily):
            return False
        if not is_rsi_above(df_daily, 40):
            return False

        return (True, "High")

    except Exception:
        return False
