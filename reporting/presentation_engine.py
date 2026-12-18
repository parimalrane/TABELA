import os
import json
from pathlib import Path
from datetime import datetime, date
import pandas as pd
import sys
import io
import re
import scoring.rotation_engine

import textwrap

scoring.rotation_engine.print_rotation_report = lambda *args, **kwargs: None

from reporting.watchlist_delta_engine import compare_watchlists
from themes.theme_translation_engine import THEME_TRANSLATION, THEME_ETF_MAPPING
from config.runtime_context import context



class OutputCapturer:
    def __init__(self):
        self.original_stdout = sys.stdout
        self.buffer = io.StringIO()

    def write(self, data):
        self.buffer.write(data)

    def flush(self):
        pass

_capturer = None


def print_scan_preamble():
    global _capturer
    _capturer = OutputCapturer()
    sys.stdout = _capturer
    print("\n")


def find_section_start(text, title_pos):
    lines = text[:title_pos].splitlines(keepends=True)
    if not lines:
        return 0
    start_line_idx = len(lines)
    for i in range(len(lines) - 1, -1, -1):
        line_strip = lines[i].strip()
        if all(c in "=- " for c in line_strip):
            start_line_idx = i
        else:
            break
    return sum(len(line) for line in lines[:start_line_idx])


def clean_saved_messages(text):
    lines = text.splitlines(keepends=True)
    cleaned_lines = []
    for line in lines:
        clean = line.strip()
        if any(msg in clean for msg in (
            "STOCK HISTORY SAVED",
            "MARKET SNAPSHOT SAVED",
            "ROTATION DELTA SAVED",
            "UNKNOWN CLASSIFICATION SAVED"
        )):
            continue
        cleaned_lines.append(line)
    return "".join(cleaned_lines)


def collapse_newlines(text):
    return re.sub(r'\n{3,}', '\n\n', text)


def print_scan_epilogue():
    global _capturer
    if _capturer is not None:
        sys.stdout = _capturer.original_stdout
        captured_text = _capturer.buffer.getvalue()
        _capturer = None
    else:
        captured_text = ""

    titles = [
        ("MARKET_CONTEXT", "MARKET STATISTICS"),
        ("HEADER", "TABELA DAILY MARKET SCAN"),
        ("THEME_PERFORMANCE", "THEME PERFORMANCE"),
        ("THEME_BREADTH", "THEME BREADTH ANALYSIS"),
        ("LONG_UNIVERSE", "1. LONG UNIVERSE"),
        ("SHORT_UNIVERSE", "2. SHORT UNIVERSE"),
        ("TRADINGVIEW_EXPORT", "TRADINGVIEW WATCHLIST"),
        ("DROPPED_EXPORT", "DROPPED WATCHLIST EXPORT"),
        ("WATCHLIST_DELTA", "WATCHLIST DELTA REPORT"),
        ("END_BANNER", "END OF TABELA SCAN")
    ]
    
    sections_found = []
    for key, title in titles:
        pos = captured_text.find(title)
        if pos != -1:
            start_idx = find_section_start(captured_text, pos)
            sections_found.append((key, start_idx))
            
    sections_found.sort(key=lambda x: x[1])
    
    section_texts = {}
    for i in range(len(sections_found)):
        key, start = sections_found[i]
        if i + 1 < len(sections_found):
            end = sections_found[i+1][1]
        else:
            end = len(captured_text)
        section_texts[key] = captured_text[start:end]
        
    pre_header = ""
    if sections_found:
        first_start = sections_found[0][1]
        pre_header = captured_text[:first_start]

    pre_header = clean_saved_messages(pre_header)
    for key in list(section_texts.keys()):
        section_texts[key] = clean_saved_messages(section_texts[key])

    order = [
        "HEADER",
        "MARKET_CONTEXT",
        "THEME_PERFORMANCE",
        "THEME_BREADTH",
        "LONG_UNIVERSE",
        "SHORT_UNIVERSE",
        "TRADINGVIEW_EXPORT",
        "DROPPED_EXPORT",
        "WATCHLIST_DELTA"
    ]

    final_output = []

    if pre_header.strip():
        final_output.append(pre_header)

    if "HEADER" in section_texts:
        final_output.append(section_texts["HEADER"])

    for key in order:
        if key == "HEADER":
            continue

        if key in section_texts:
            final_output.append(section_texts[key])


    if "END_BANNER" in section_texts:
        final_output.append(section_texts["END_BANNER"])
    else:
        from config.runtime_context import context
        market_date_str = str(context.market_date) if context.market_date else ""
        final_output.append(
            "\n"
            "==============================================\n"
            f"END OF TABELA SCAN - {market_date_str}\n"
            "==============================================\n"
        )

    print_string = "".join(final_output)
    print_string = collapse_newlines(print_string)
    
    sys.stdout.write(print_string)
    sys.stdout.flush()


def print_etf_eligibility(total_etfs, eligible_etfs, excluded_insufficient_history):
    print(
        f"ETF Eligibility: Total ETFs={total_etfs}, "
        f"Eligible ETFs={eligible_etfs}, "
        f"Excluded ETFs (Insufficient History)={excluded_insufficient_history}"
    )


def print_stock_history_error(error):
    print()
    print("STOCK HISTORY ERROR:", error)


def print_intelligence_layer_error(error):
    print()
    print("INTELLIGENCE LAYER ERROR:", error)


def print_historical_intelligence_error(error):
    print()
    print("HISTORICAL INTELLIGENCE ERROR:", error)


def print_unknown_classification_error(error):
    print()
    print("UNKNOWN CLASSIFICATION ERROR:", error)


def print_theme_performance(theme_performance):
    print()
    print("==============================================")
    print("THEME PERFORMANCE")
    print("Legend: [] = Top 3   () = Bottom 3")
    print("==============================================")
    print()

    df = theme_performance.copy()

    expected_columns = [
        "Rank",
        "Theme",
        "Strength",
        "D",
        "W",
        "M",
        "Q",
        "Rank Δ",
        "Score Δ",
        "Transition",
    ]

    for col in expected_columns:
        if col not in df.columns:
            df[col] = None
            
    for col in ["Rank", "Strength", "D", "W", "M", "Q"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    def fmt_delta(value, top3=False, bottom3=False):
        if pd.isna(value):
            return "—"

        text = f"{value:.2f}"

        if top3:
            return f"[{text}]"

        if bottom3:
            return f"({text})"

        return text

    def fmt_text(value, signed=True):
        if pd.isna(value) or value == "":
            return "—"

        if isinstance(value, (int, float)):

            if float(value).is_integer():

                if int(value) == 0:
                    return "0"

                return f"{int(value):+d}" if signed else f"{int(value)}"

            return f"{value:+.2f}" if signed else f"{value:.2f}"

        return str(value)

    print(
        f"{'Rank':>4}  "
        f"{'Theme':<35}"
        f"{'Strength':>9}"
        f"{'D':>9}"
        f"{'W':>9}"
        f"{'M':>9}"
        f"{'Q':>9}"
        f"{'Rank Δ':>9}"
        f"{'Score Δ':>10}"
        f"  Transition"
    )

    print("-" * 120)

    top3_strength = set(df.nlargest(3, "Strength")["Theme"])
    bottom3_strength = set(df.nsmallest(3, "Strength")["Theme"])

    top3_d = set(df.nlargest(3, "D")["Theme"])
    bottom3_d = set(df.nsmallest(3, "D")["Theme"])

    top3_w = set(df.nlargest(3, "W")["Theme"])
    bottom3_w = set(df.nsmallest(3, "W")["Theme"])

    top3_rank = set(df.nsmallest(3, "Rank")["Theme"])
    bottom3_rank = set(df.nlargest(3, "Rank")["Theme"])

    for _, row in df.sort_values("Rank").iterrows():
        is_transition = pd.notna(row['Transition']) and str(row['Transition']).strip() != "" and str(row['Transition']).strip() != "—"
        if row['Theme'] not in top3_rank and row['Theme'] not in bottom3_rank and not is_transition:
            continue

        print(
            f"{int(row['Rank']):>4}  "
            f"{row['Theme']:<35}"
            f"{fmt_delta(row['Strength'], row['Theme'] in top3_strength, row['Theme'] in bottom3_strength):>9}"
            f"{fmt_delta(row['D'], row['Theme'] in top3_d, row['Theme'] in bottom3_d):>9}"
            f"{fmt_delta(row['W'], row['Theme'] in top3_w, row['Theme'] in bottom3_w):>9}"
            f"{fmt_delta(row['M']):>9}"
            f"{fmt_delta(row['Q']):>9}"
            f"{fmt_text(row['Rank Δ']):>9}"
            f"{fmt_text(row['Score Δ'], signed=False):>10}"
            f"  {fmt_text(row['Transition'])}"
        )

def print_theme_strength_diagnostics(theme_strength):
    # Temporary diagnostics block for Theme Strength transparency.
    diagnostics_columns = [
        "Theme",
        "Rel_1D",
        "Rel_1W",
        "Rel_1M",
        "Rel_3M",
        "WgtContr_1D",
        "WgtContr_1W",
        "WgtContr_1M",
        "WgtContr_3M",
        "ContrPct_1D",
        "ContrPct_1W",
        "ContrPct_1M",
        "ContrPct_3M",
        "Dominant_Driver",
        "ETF_RS_Raw",
        "Theme_Strength_Normalized",
        "Theme_Rank",
    ]

    available_columns = [
        column for column in diagnostics_columns
        if column in theme_strength.columns
    ]

    if not available_columns:
        return

    diagnostics_df = theme_strength.sort_values("Theme_Rank").copy()

    contribution_periods = ["1D", "1W", "1M", "3M"]

    for period in contribution_periods:
        wgt_column = f"WgtContr_{period}"
        pct_column = f"ContrPct_{period}"

        if wgt_column in diagnostics_df.columns:
            diagnostics_df[pct_column] = diagnostics_df.apply(
                lambda row: (
                    (pd.to_numeric(row.get(wgt_column), errors="coerce")
                     / pd.to_numeric(row.get("ETF_RS_Raw"), errors="coerce")) * 100.0
                )
                if pd.notna(pd.to_numeric(row.get("ETF_RS_Raw"), errors="coerce"))
                and pd.to_numeric(row.get("ETF_RS_Raw"), errors="coerce") != 0
                and pd.notna(pd.to_numeric(row.get(wgt_column), errors="coerce"))
                else 0.0,
                axis=1,
            )

    def resolve_dominant_driver(row):
        period_contributions = {}
        for period in contribution_periods:
            wgt_value = pd.to_numeric(row.get(f"WgtContr_{period}"), errors="coerce")
            period_contributions[period] = 0.0 if pd.isna(wgt_value) else float(wgt_value)

        if not period_contributions:
            return "N/A"

        return max(period_contributions, key=lambda period: abs(period_contributions[period]))

    diagnostics_df["Dominant_Driver"] = diagnostics_df.apply(resolve_dominant_driver, axis=1)

    available_columns = [
        column for column in diagnostics_columns
        if column in diagnostics_df.columns
    ]
    diagnostics_df = diagnostics_df[available_columns]

    numeric_columns = [
        "Rel_1D",
        "Rel_1W",
        "Rel_1M",
        "Rel_3M",
        "WgtContr_1D",
        "WgtContr_1W",
        "WgtContr_1M",
        "WgtContr_3M",
        "ContrPct_1D",
        "ContrPct_1W",
        "ContrPct_1M",
        "ContrPct_3M",
        "ETF_RS_Raw",
        "Theme_Strength_Normalized",
    ]

    for column in numeric_columns:
        if column in diagnostics_df.columns:
            diagnostics_df[column] = pd.to_numeric(
                diagnostics_df[column], errors="coerce"
            ).round(4)

    print("\n")
  #  print("THEME STRENGTH DIAGNOSTICS (TEMP - ALL THEMES)")
  #  print("----------------------------------------")
  #  print(diagnostics_df.to_string(index=False))


def print_market_context_summary(market_context):
    """
    Display Market Context summary.
    """
    pass



def load_todays_registry():
    import os
    import json
    from config.runtime_context import context, get_monthly_path
    REGISTRY_DIR = "market_data/stock_transition"
    today = str(context.market_date)
    
    target_dir = get_monthly_path(REGISTRY_DIR, today)
    path = os.path.join(target_dir, f"{today}_registry.json")
    
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def _load_historical_breadth_nets(limit=10):
    from pathlib import Path
    from config.runtime_context import context
    data_dir = Path("market_data") / "input_files"
    cur_date = str(context.market_date).replace("-", "")
    by_date = {}
    for p in data_dir.rglob("*_stocks.csv"):
        d_str = p.stem.replace("_stocks", "").replace("-", "")
        if d_str < cur_date:
            by_date[d_str] = p
    stock_files = [by_date[d] for d in sorted(by_date.keys())[-limit:]]
    nets = []
    for f in stock_files:
        try:
            try:
                df = pd.read_csv(f)
            except UnicodeError:
                df = pd.read_csv(f, encoding="utf-16")
            if "Price as a % of 52 Wk H-L Range" in df.columns:
                valid_range = pd.to_numeric(
                    df["Price as a % of 52 Wk H-L Range"],
                    errors='coerce'
                ).dropna()
                nh = len(valid_range[valid_range >= 98])
                nl = len(valid_range[valid_range <= 2])
                nets.append(nh - nl)
        except Exception:
            continue
    return nets


def _load_historical_advance_decline(limit=10):
    from pathlib import Path
    from config.runtime_context import context
    data_dir = Path("market_data") / "input_files"
    cur_date = str(context.market_date).replace("-", "")
    by_date = {}
    for p in data_dir.rglob("*_stocks.csv"):
        d_str = p.stem.replace("_stocks", "").replace("-", "")
        if d_str <= cur_date:
            by_date[d_str] = p

    # Need limit + 1 files to calculate limit transitions
    stock_files = [by_date[d] for d in sorted(by_date.keys())[-(limit + 1):]]
    if len(stock_files) < 2:
        return 0, 0, 0.0, []

    series_list = []
    for f in stock_files:
        try:
            try:
                df = pd.read_csv(f, usecols=["Ticker", "Last Close"])
            except UnicodeError:
                df = pd.read_csv(f, usecols=["Ticker", "Last Close"], encoding="utf-16")
            px = pd.to_numeric(df["Last Close"].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce')
            s = pd.Series(px.values, index=df["Ticker"].astype(str).str.upper()).dropna()
            s = s.groupby(level=0).first()
            series_list.append(s)
        except Exception:
            continue

    if len(series_list) < 2:
        return 0, 0, 0.0, []

    ad_nets = []
    today_adv = today_dec = 0
    for i in range(1, len(series_list)):
        s_prev = series_list[i - 1]
        s_curr = series_list[i]
        common = s_curr.index.intersection(s_prev.index)
        diff = s_curr.loc[common] - s_prev.loc[common]
        adv = int((diff > 0).sum())
        dec = int((diff < 0).sum())
        net = adv - dec
        ad_nets.append(net)
        if i == len(series_list) - 1:
            today_adv = adv
            today_dec = dec

    ratio = round(today_adv / today_dec, 2) if today_dec > 0 else 0.0
    return today_adv, today_dec, ratio, ad_nets


def _range_data_quality_warning(stocks, blank_jump_pct=5.0, min_lost_near_lows=200):
    """
    Data-QA guard for the 52-week-range column that feeds New Highs / New Lows.
    Blank values are counted as neither a high nor a low, so a sudden jump in
    blanks (especially among names that were near lows the prior day) silently
    understates New Lows. Returns a warning string, or "" when data looks sane.
    """
    col = "Price as a % of 52 Wk H-L Range"
    try:
        from config.runtime_context import context
        if stocks is None or stocks.empty or col not in stocks.columns:
            return ""
        cur_date = str(context.market_date)
        prev_files = sorted(
            [p for p in (Path("market_data") / "input_files").rglob("*_stocks.csv")
             if p.stem.replace("_stocks", "") < cur_date.replace("-", "")],
            key=lambda p: p.stem,
        )
        if not prev_files:
            return ""
        prev = pd.read_csv(prev_files[-1])
        if col not in prev.columns:
            return ""

        cur_vals = pd.to_numeric(stocks[col], errors="coerce")
        prev_vals = pd.to_numeric(prev[col], errors="coerce")
        cur_blank_pct = cur_vals.isna().mean() * 100
        prev_blank_pct = prev_vals.isna().mean() * 100

        def _clean(df):
            t = df["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper()
            return t

        cur_s = pd.Series(cur_vals.values, index=_clean(stocks)).groupby(level=0).first()
        prev_s = pd.Series(prev_vals.values, index=_clean(prev)).groupby(level=0).first()
        common = cur_s.index.intersection(prev_s.index)
        lost = prev_s.loc[common].notna() & cur_s.loc[common].isna()
        lost_near_lows = int((lost & (prev_s.loc[common] <= 10)).sum())

        jump = cur_blank_pct - prev_blank_pct
        if jump >= blank_jump_pct or lost_near_lows >= min_lost_near_lows:
            return (
                f"    ! DATA WARNING: 52-wk range blank {cur_blank_pct:.1f}% "
                f"(prior file {prev_blank_pct:.1f}%, {jump:+.1f} pts); "
                f"{lost_near_lows} names that were <=10 on prior file are now blank. "
                f"New Lows are likely UNDERSTATED - verify the source export."
            )
    except Exception:
        pass
    return ""


def _compute_breadth_streaks(nets):
    if len(nets) < 2:
        return []
    trends = []
    for i in range(1, len(nets)):
        prev_net = nets[i - 1]
        curr_net = nets[i]
        if curr_net > prev_net:
            trends.append("\u2191")
        elif curr_net < prev_net:
            trends.append("\u2193")
        else:
            trends.append("\u2192")
    streaks = []
    curr_trend = trends[0]
    count = 1
    for t in trends[1:]:
        if t == curr_trend:
            count += 1
        else:
            streaks.append((curr_trend, count))
            curr_trend = t
            count = 1
    streaks.append((curr_trend, count))
    return streaks


def print_macro_weather(stocks, theme_strength_settings):
    import os
    import math
    from config.runtime_context import context

    etf_df = None
    if context.etf_file is not None and os.path.exists(context.etf_file):
        try:
            try:
                etf_df = pd.read_csv(context.etf_file, encoding='utf-16')
            except UnicodeError:
                etf_df = pd.read_csv(context.etf_file, encoding='utf-8')
        except Exception:
            etf_df = None

    sector_rs_map = {}
    legacy_data_list = []
    w_pos = 0; w_neg = 0
    m_pos = 0; m_neg = 0
    q_pos = 0; q_neg = 0
    idx_strs = []
    idx_header_note = ""

    spdr_map = {
        'XLK': 'Technology', 'XLY': 'Discretionary', 'XLC': 'Communications',
        'XLF': 'Financials', 'XLP': 'Staples', 'XLU': 'Utilities',
        'XLV': 'Health Care', 'XLE': 'Energy', 'XLB': 'Materials',
        'XLI': 'Industrials', 'XLRE': 'Real Estate'
    }
    idx_map = {'QQQ': 'Nasdaq', 'SPY': 'S&P 500', 'DIA': 'Dow Jones', 'IWM': 'Russell 2k'}

    if etf_df is not None and not etf_df.empty:
        period_weights = theme_strength_settings.get("period_weights", {})
        etf_df["Raw_Mom"] = 0.0
        total_w = 0.0
        for p, w in period_weights.items():
            if p in etf_df.columns:
                etf_df["Raw_Mom"] += pd.to_numeric(etf_df[p], errors='coerce').fillna(0) * w
                total_w += w

        if total_w > 0:
            focus = etf_df[etf_df['Ticker'].isin(list(spdr_map.keys()) + list(idx_map.keys()))].copy()
            spdrs_only = focus[focus['Ticker'].isin(spdr_map.keys())].copy()

            # Calculate Log-AUM Conviction Multiplier
            spdrs_only["AUM"] = pd.to_numeric(spdrs_only["Market Value (mil)"], errors='coerce').fillna(0)
            spdrs_only["Log_AUM"] = spdrs_only["AUM"].apply(lambda x: math.log10(x) if x > 10 else 1)

            # Institutional Impact Score (Momentum * Gravity)
            spdrs_only["Impact_Mom"] = spdrs_only["Raw_Mom"] * spdrs_only["Log_AUM"]

            # Rank 1 to 11 exactly (1 = Highest Institutional Impact)
            spdrs_only["Sector_Rank"] = spdrs_only["Impact_Mom"].rank(ascending=False, method='min')
            spdrs_only = spdrs_only.sort_values("Impact_Mom", ascending=False)

            for _, row in spdrs_only.iterrows():
                t = row["Ticker"]
                rank_val = int(row["Sector_Rank"])
                sector_rs_map[t] = rank_val
                legacy_data_list.append({"Ticker": t, "Impact_Mom": row.get("Impact_Mom", 0)})

                perf_1w = pd.to_numeric(row.get("Performance 1W (%)", 0), errors='coerce')
                perf_1m = pd.to_numeric(row.get("Performance 1M (%)", 0), errors='coerce')
                perf_3m = pd.to_numeric(row.get("Performance 3M (%)", 0), errors='coerce')

                perf_1w = perf_1w if pd.notna(perf_1w) else 0.0
                perf_1m = perf_1m if pd.notna(perf_1m) else 0.0
                perf_3m = perf_3m if pd.notna(perf_3m) else 0.0

                if perf_1w >= 0: w_pos += 1
                else: w_neg += 1

                if perf_1m >= 0: m_pos += 1
                else: m_neg += 1

                if perf_3m >= 0: q_pos += 1
                else: q_neg += 1

            idx_only = focus[focus['Ticker'].isin(idx_map.keys())].copy()
            for t in ['QQQ', 'SPY', 'IWM', 'DIA']:
                row_eval = idx_only[idx_only["Ticker"] == t]
                if not row_eval.empty:
                    r = row_eval.iloc[0]
                    p1d = pd.to_numeric(r.get("Performance 1D (%)", 0), errors='coerce')
                    p1w = pd.to_numeric(r.get("Performance 1W (%)", 0), errors='coerce')
                    p1m = pd.to_numeric(r.get("Performance 1M (%)", 0), errors='coerce')
                    p3m = pd.to_numeric(r.get("Performance 3M (%)", 0), errors='coerce')
                    pytd = pd.to_numeric(r.get("Performance YTD (%)", r.get("Performance 1Y (%)", 0)), errors='coerce')

                    p1d = p1d if pd.notna(p1d) else 0.0
                    p1w = p1w if pd.notna(p1w) else 0.0
                    p1m = p1m if pd.notna(p1m) else 0.0
                    p3m = p3m if pd.notna(p3m) else 0.0
                    pytd = pytd if pd.notna(pytd) else 0.0

                    name = f"{idx_map[t]} ({t})"
                    idx_strs.append(f"    {name:<17} {p1d:>+7.2f}% {p1w:>+8.2f}% {p1m:>+9.2f}% {p3m:>+10.2f}% {pytd:>+13.2f}%")
    else:
        # Fallback when ETF.csv is absent: try Market.csv first, else Universe Median from stocks.csv
        if context.market_file is not None and os.path.exists(context.market_file):
            try:
                mdf = pd.read_csv(context.market_file)
                mdf["ETF"] = mdf["ETF"].astype(str).str.upper().str.strip()
                for t in ['QQQ', 'SPY', 'IWM', 'DIA']:
                    mrow = mdf[mdf["ETF"] == t]
                    if not mrow.empty:
                        r = mrow.iloc[0]
                        p1d = pd.to_numeric(r.get("1D Perf %", None), errors='coerce')
                        p1w = pd.to_numeric(r.get("5D Perf %", None), errors='coerce')
                        p1m = pd.to_numeric(r.get("20D Perf %", None), errors='coerce')
                        s1d = f"{p1d:>+7.2f}%" if pd.notna(p1d) else f"{'---':>8}"
                        s1w = f"{p1w:>+8.2f}%" if pd.notna(p1w) else f"{'---':>9}"
                        s1m = f"{p1m:>+9.2f}%" if pd.notna(p1m) else f"{'---':>10}"
                        name = f"{idx_map[t]} ({t})"
                        idx_strs.append(f"    {name:<17} {s1d} {s1w} {s1m} {'---':>11} {'---':>14}")
                if idx_strs:
                    idx_header_note = " [from Market.csv — ETF.csv not provided]"
            except Exception:
                idx_strs = []

        if not idx_strs and stocks is not None and not stocks.empty:
            def _med_col(col_name):
                if col_name not in stocks.columns:
                    return None
                vals = pd.to_numeric(
                    stocks[col_name].astype(str).str.replace(r'[%$,]', '', regex=True).str.replace(r'^\((.*)\)$', r'-\1', regex=True).str.strip(),
                    errors='coerce'
                ).dropna()
                return float(vals.median()) if not vals.empty else None

            m1w = _med_col("% Price Change (1 Week)")
            m1m = _med_col("% Price Change (4 Weeks)")
            m3m = _med_col("% Price Change (12 Weeks)")
            mytd = _med_col("Relative Price Change (YTD)")
            s1w = f"{m1w:>+8.2f}%" if m1w is not None else f"{'---':>9}"
            s1m = f"{m1m:>+9.2f}%" if m1m is not None else f"{'---':>10}"
            s3m = f"{m3m:>+10.2f}%" if m3m is not None else f"{'---':>11}"
            sytd = f"{mytd:>+13.2f}%" if mytd is not None else f"{'---':>14}"
            idx_strs.append(f"    {'Universe Median':<17} {'---':>8} {s1w} {s1m} {s3m} {sytd}")
            idx_header_note = " [Synthetic Proxy from stocks.csv — ETF.csv not provided]"

    nh = nl = net = 0
    if "Price as a % of 52 Wk H-L Range" in stocks.columns:
        valid_range = pd.to_numeric(stocks["Price as a % of 52 Wk H-L Range"], errors='coerce').dropna()
        nh = len(valid_range[valid_range >= 98])
        nl = len(valid_range[valid_range <= 2])
        net = nh - nl

    print("\n========================================================================")
    print("              MACRO WEATHER REPORT & BREADTH X-RAY")
    print("========================================================================")
    print(f"[1] MARKET INDEXES (Multi-Timeframe Performance){idx_header_note}")
    print(f"    {'Index':<17} {'1-Day':>8} {'1-Week':>9} {'1-Month':>10} {'1-Quarter':>11} {'Year-To-Date':>14}")
    print("    " + "-"*65)
    for line in idx_strs:
        print(line)
    print("")
    
    # --- Breadth & Sentiment Calculations ---
    adv_today, dec_today, ad_ratio, ad_nets = _load_historical_advance_decline(limit=10)
    historical_nets = _load_historical_breadth_nets(limit=10)

    total_ad = adv_today + dec_today
    stock_count_str = f"{total_ad:,} Equities" if total_ad > 0 else (f"{len(stocks):,} Equities" if stocks is not None and not stocks.empty else "3,000+ Equities")
    print(f"[2] STRUCTURAL BREADTH ({stock_count_str})")

    b_5d = None
    b_20d = None
    pulse_lbl = "BALANCED"
    trend_lbl = "HEALTHY"
    if stocks is not None and not stocks.empty:
        px = pd.to_numeric(stocks["Last Close"].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce')
        vol = pd.to_numeric(stocks["Avg Volume"].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce')
        liquid = (px >= 10) & (vol >= 500_000)
        eval_stocks = stocks[liquid] if liquid.sum() >= 100 else stocks

        if "% Price Change (1 Week)" in eval_stocks.columns:
            p1w = pd.to_numeric(eval_stocks["% Price Change (1 Week)"].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').dropna()
            if not p1w.empty:
                b_5d = int(round((p1w > 0).mean() * 100))

        if "% Price Change (4 Weeks)" in eval_stocks.columns:
            p4w = pd.to_numeric(eval_stocks["% Price Change (4 Weeks)"].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').dropna()
            if not p4w.empty:
                b_20d = int(round((p4w > 0).mean() * 100))

    # --- Structural Breadth Output Rows (Stateless Minimal Table + Read Column) ---
    adv_pct = (adv_today / total_ad * 100) if total_ad > 0 else 50.0
    tot_ext = nh + nl
    pct_highs = (nh / tot_ext * 100) if tot_ext > 0 else 50.0

    if adv_pct >= 75.0:
        ad_read = "Broad Thrust"
    elif adv_pct >= 60.0:
        ad_read = "Bullish Breadth"
    elif adv_pct >= 45.0:
        ad_read = "Neutral / Mixed"
    elif adv_pct >= 30.0:
        ad_read = "Bearish Pressure"
    else:
        ad_read = "Broad Washout"

    if pct_highs >= 75.0:
        ext_read = "Strong Expansion"
    elif pct_highs >= 60.0:
        ext_read = "Healthy Uptrend"
    elif pct_highs >= 45.0:
        ext_read = "Balanced / Choppy"
    elif pct_highs >= 25.0:
        ext_read = "Lows Dominating"
    else:
        ext_read = "Broad Breakdown"

    mom_read = "Mixed / Rotating"
    if b_5d is not None and b_20d is not None:
        if b_5d >= 75 and b_20d >= 70:
            mom_read = "Overbought / Stretched"
        elif b_5d >= 60 and b_20d >= 55:
            mom_read = "Broad Participation" if pct_highs >= 50.0 else "Rotation / Divergent"
        elif b_5d >= 60 and b_20d < 45:
            mom_read = "Oversold Bounce"
        elif b_5d <= 35 and b_20d >= 55:
            mom_read = "Short-Term Pullback"
        elif b_5d <= 30 and b_20d <= 30:
            mom_read = "Washed Out"
        elif b_5d < 45 and b_20d < 45:
            mom_read = "Broad Weakness"

    # Cross-timeframe Tape Read synthesis (10 mutually exclusive regimes, priority-ordered)
    tape_read = "Mixed / Choppy Tape — no broad tailwind; stick strictly to top-tier themes, smaller size."
    if b_5d is not None and b_20d is not None:
        if adv_pct < 25.0 and b_5d <= 30 and b_20d <= 30:
            tape_read = "Capitulation / Washout — panic selling; late to chase fresh shorts, watch for snapback."
        elif adv_pct >= 75.0 and b_5d >= 60:
            tape_read = "Broad Thrust / Follow-Through — institutional accumulation day; high-conviction breakout tape."
        elif b_5d >= 75 and b_20d >= 70 and pct_highs >= 65.0:
            tape_read = "Extended / Overbought — stretched rally; avoid chasing extended entries, trail stops."
        elif pct_highs >= 60.0 and b_5d >= 55 and b_20d >= 55 and adv_pct >= 50.0:
            tape_read = "Aligned Bullish — all timeframes aligned up; offensive posture in leading themes."
        elif pct_highs >= 60.0 and b_20d >= 55 and (adv_pct < 50.0 or b_5d < 45):
            tape_read = "Pullback in Uptrend — normal dip inside healthy uptrend; dip-buy leading themes."
        elif pct_highs >= 55.0 and b_20d < 45:
            tape_read = "Distribution Under Surface — highs hold up, but average stocks rolling over; tighten risk."
        elif pct_highs < 40.0 and b_5d < 45 and b_20d < 45:
            tape_read = "Broad Risk-Off / Bearish — broad weakness across timeframes; favor shorts & cash."
        elif pct_highs < 45.0 and b_5d >= 60 and b_20d < 45:
            tape_read = "Oversold Bounce in Weak Tape — short-covering rally in damaged tape; avoid chasing breakouts."
        elif pct_highs < 45.0 and b_5d >= 55 and b_20d >= 50:
            tape_read = "Split / Rotation Tape — lagging pockets breaking down while median stocks hold up; selective longs + targeted shorts."

    print(f"    {'Category':<24} {'Breakdown':<28} {'Metric':<18} {'Share':<14} {'Read'}")
    print("    " + "-" * 107)
    print(f"    {'Advance / Decline (1D)':<24} {f'{adv_today:,} Adv / {dec_today:,} Dec':<28} {f'Ratio: {ad_ratio:.2f}':<18} {f'{adv_pct:.1f}% Adv':<14} {ad_read}")
    print(f"    {'52-Week Extremes (1Y)':<24} {f'{nh:,} Highs / {nl:,} Lows':<28} {f'Net: {net:+d}':<18} {f'{pct_highs:.1f}% Highs':<14} {ext_read}")
    if b_5d is not None and b_20d is not None:
        print(f"    {'Breadth Momentum (5/20D)':<24} {f'5-Day Pos: {b_5d}%':<28} {f'20-Day Pos: {b_20d}%':<18} {'-':<14} {mom_read}")
        print(f"    > Tape Read: {tape_read}")
    _qa_warn = _range_data_quality_warning(stocks)
    if _qa_warn:
        print(_qa_warn)
    print("========================================================================\n")

    return sector_rs_map, legacy_data_list, {"w": (w_pos, w_neg), "m": (m_pos, m_neg), "q": (q_pos, q_neg)}


def print_daily_scan(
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
    theme_source_map=None,
    syn_micro_theme_strength=None,
):
    import os
    ignore_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "ignore_stocks.csv")
    ignore_tickers = set()
    if os.path.exists(ignore_file):
        try:
            with open(ignore_file, "r") as f:
                for line in f:
                    ticker = line.strip().upper()
                    if ticker and not ticker.startswith(","):
                        # Handling possible csv format
                        ticker = ticker.split(",")[0].strip()
                        ignore_tickers.add(ticker)
        except:
            pass

    if ignore_tickers:
        if not long_candidates.empty:
            long_candidates = long_candidates[~long_candidates["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper().isin(ignore_tickers)].copy()
        if not distribution_watchlist.empty:
            distribution_watchlist = distribution_watchlist[~distribution_watchlist["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper().isin(ignore_tickers)].copy()
        if not stocks.empty:
            stocks = stocks[~stocks["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper().isin(ignore_tickers)].copy()
            
        # Scrub Breadth Leaders safely
        theme_breadth = theme_breadth.copy()
        def scrub_leaders(leaders_str):
            if pd.isna(leaders_str) or not str(leaders_str).strip():
                return leaders_str
            tokens = []
            for t in str(leaders_str).split(","):
                clean = t.strip()
                bare_ticker = clean.replace("^", "").replace("-", "").replace("#", "").replace("~", "").upper()
                if bare_ticker not in ignore_tickers:
                    tokens.append(clean)
            return ", ".join(tokens)
            
        theme_breadth["Leaders"] = theme_breadth["Leaders"].apply(scrub_leaders)

    leading_themes = theme_strength[
        theme_strength["Theme"].isin([k for k, v in theme_class_map.items() if v == "Leading"])
    ][["Theme", "Theme_Rank", "ETF_RS_Raw"]].to_dict("records")

    neutral_themes = theme_strength[
        theme_strength["Theme"].isin([k for k, v in theme_class_map.items() if v == "Neutral"])
    ][["Theme", "Theme_Rank", "ETF_RS_Raw"]].to_dict("records")

    lagging_themes = theme_strength[
        theme_strength["Theme"].isin([k for k, v in theme_class_map.items() if v == "Lagging"])
    ][["Theme", "Theme_Rank", "ETF_RS_Raw"]].to_dict("records")

    print("\n")
    print("==============================================")
    print("TABELA DAILY MARKET SCAN")
    print("MARKET DATE:", today)
    print("==============================================")
    # The pipeline prints MARKET STATISTICS externally somewhere, we slip this in 
    # to render right before Theme Breadth.
    sector_rs_map = {}
    legacy_data_list = []
    breadth = {"w": (0,0), "m": (0,0), "q": (0,0)}
    
    try:
        macro_results = print_macro_weather(stocks, theme_strength_settings)
        if isinstance(macro_results, tuple) and len(macro_results) == 3:
            sector_rs_map, legacy_data_list, breadth = macro_results
        elif isinstance(macro_results, dict):
            sector_rs_map = macro_results
    except Exception:
        # Log the exception if necessary, but proceed with empty data
        pass

    # --- Inject Sector Intelligence Output ---
    try:
        from scoring.sector_intelligence import (
            SectorIntelligence,
            get_historical_etf_path,
            get_historical_stocks_path,
        )
        from config.runtime_context import context
        report_data = None
        if context.etf_file is not None and os.path.exists(context.etf_file):
            curr_etf = str(context.etf_file)
            hist_etf = get_historical_etf_path(curr_etf, days_back=7)
            si = SectorIntelligence(curr_etf, hist_etf)
            report_data = si.generate_intelligence_report()
            eff_breadth = breadth
        else:
            hist_stocks = get_historical_stocks_path(str(context.stocks_file), days_back=7)
            report_data = SectorIntelligence.generate_synthetic_report(stocks, hist_stocks)
            eff_breadth = report_data.get("breadth") if report_data else None
        report_str = SectorIntelligence.format_terminal_output(report_data, legacy_data_list, eff_breadth)
        if report_data and "sectors" in report_data:
            for s_rec in report_data["sectors"]:
                sector_rs_map[s_rec["Ticker"]] = int(s_rec["Rank"])
            print(report_str)
    except Exception:
        pass
    # ---------------------------------------
    import math
    theme_breadth["Strong_Stocks"] = pd.to_numeric(theme_breadth["Strong_Stocks"], errors="coerce").fillna(0).astype(int)
    theme_breadth["Avg_Strong_RS"] = pd.to_numeric(theme_breadth["Avg_Strong_RS"], errors="coerce").fillna(0.0)
    theme_breadth["Breadth_Percent"] = round((theme_breadth["Strong_Stocks"] / theme_breadth["Total_Stocks"]) * 100, 2)
    theme_breadth["Weighted_Breadth_Score"] = round(
        theme_breadth["Breadth_Percent"] * (theme_breadth["Avg_Strong_RS"] / 100) * theme_breadth["Total_Stocks"].apply(lambda x: math.log(x + 1)), 2
    )
    theme_breadth = theme_breadth.sort_values("Weighted_Breadth_Score", ascending=False)

    print("========================================")
    print("THEME BREADTH ANALYSIS")
    print("========================================")

    # --- INJECT RE-ENTRY STOCKS INTO BREADTH (replacing legacy Mild) ---
    import os
    import json as _json
    tracker_file_breadth = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "market_data", "reentry_tracker.json"
    )
    reentry_breadth = {"long_reentered": {}, "short_reentered": {}}
    if os.path.exists(tracker_file_breadth):
        try:
            with open(tracker_file_breadth, "r", encoding="utf-8") as _f:
                loaded_tr = _json.load(_f)
                if isinstance(loaded_tr, dict):
                    reentry_breadth = loaded_tr
        except Exception:
            pass

    for ticker in reentry_breadth.get("long_reentered", {}).keys():
        match = stocks[stocks["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper() == ticker]
        if not match.empty:
            theme = match.iloc[0].get("Mapped_Theme")
            if theme in theme_breadth["Mapped_Theme"].values:
                curr = theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Leaders"].iloc[0]
                existing = [t.strip().lstrip("#") for t in str(curr).split(",") if t.strip()]
                if ticker not in existing:
                    new_val = f"{ticker}" if pd.isna(curr) or str(curr).strip() in ("", "None", "nan") else f"{curr}, {ticker}"
                    c_strong = theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Strong_Stocks"].iloc[0]
                    c_rs = theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Avg_Strong_RS"].iloc[0]
                    st_rs = float(pd.to_numeric(match.iloc[0].get("RS_Rating", 70), errors="coerce") or 70)
                    theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Strong_Stocks"] = c_strong + 1
                    theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Avg_Strong_RS"] = (c_rs * c_strong + st_rs) / (c_strong + 1)
                    theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Leaders"] = new_val

    for ticker in reentry_breadth.get("short_reentered", {}).keys():
        match = stocks[stocks["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper() == ticker]
        if not match.empty:
            theme = match.iloc[0].get("Mapped_Theme")
            if theme in theme_breadth["Mapped_Theme"].values:
                curr = theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Leaders"].iloc[0]
                existing = [t.strip().lstrip("#") for t in str(curr).split(",") if t.strip()]
                if ticker not in existing:
                    new_val = f"#{ticker}" if pd.isna(curr) or str(curr).strip() in ("", "None", "nan") else f"{curr}, #{ticker}"
                    c_strong = theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Strong_Stocks"].iloc[0]
                    c_rs = theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Avg_Strong_RS"].iloc[0]
                    st_short_rs = float(pd.to_numeric(match.iloc[0].get("Short_RS_Rating", 50), errors="coerce") or 50)
                    st_rs = max(1.0, 100.0 - st_short_rs)
                    theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Strong_Stocks"] = c_strong + 1
                    theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Avg_Strong_RS"] = (c_rs * c_strong + st_rs) / (c_strong + 1)
                    theme_breadth.loc[theme_breadth["Mapped_Theme"] == theme, "Leaders"] = new_val

    # --- INJECT SHORT CANDIDATES INTO BREADTH LEADERS ---
    import math
    theme_breadth["Strong_Stocks"] = pd.to_numeric(theme_breadth["Strong_Stocks"], errors="coerce").fillna(0).astype(int)
    theme_breadth["Avg_Strong_RS"] = pd.to_numeric(theme_breadth["Avg_Strong_RS"], errors="coerce").fillna(0.0)
    theme_breadth["Breadth_Percent"] = round((theme_breadth["Strong_Stocks"] / theme_breadth["Total_Stocks"]) * 100, 2)
    theme_breadth["Weighted_Breadth_Score"] = round(
        theme_breadth["Breadth_Percent"] * (theme_breadth["Avg_Strong_RS"] / 100) * theme_breadth["Total_Stocks"].apply(lambda x: math.log(x + 1)), 2
    )
    theme_breadth = theme_breadth.sort_values("Weighted_Breadth_Score", ascending=False)
    
    breadth_display_df = (
        theme_breadth[
            [
                "Mapped_Theme",
                "Total_Stocks",
                "Strong_Stocks",
                "Breadth_Percent",
                "Weighted_Breadth_Score",
                "Leaders",
            ]
        ]
    )

    true_long_tickers = []
    for clean_ticker in long_candidates["Ticker"].astype(str).str.replace("*", "", regex=False).str.upper():
        match = stocks[stocks["Ticker"].astype(str).str.upper() == clean_ticker]
        if not match.empty and not match.iloc[0].get("Is_Pre_Observation_Candidate", False):
            if clean_ticker not in true_long_tickers:
                true_long_tickers.append(clean_ticker)

    # Micro Leader / Micro Lagging lookup: {micro_theme: (tier, etf, etf_rs)}
    micro_tier_by_theme = {}
    try:
        if stocks is not None and "Micro_Tier" in stocks.columns:
            _mt = stocks[stocks["Micro_Tier"].astype(str) != ""]
            for _th, _g in _mt.groupby("Mapped_Theme"):
                _rs_vals = pd.to_numeric(_g["Micro_ETF_RS"], errors="coerce").dropna()
                micro_tier_by_theme[str(_th)] = (
                    str(_g["Micro_Tier"].iloc[0]),
                    str(_g["Micro_ETF"].iloc[0]),
                    float(_rs_vals.iloc[0]) if not _rs_vals.empty else None,
                )
    except Exception:
        micro_tier_by_theme = {}

    def should_display(row):
        # Require at least one active stock candidate to display
        leaders_val = row.get("Leaders")
        if pd.isna(leaders_val) or str(leaders_val).strip() in ("", "None", "nan"):
            return False
            
        return True
        
    breadth_display_df = breadth_display_df[breadth_display_df.apply(should_display, axis=1)].copy()

    # Sort from Most Bullish at the top to Most Bearish at the bottom:
    # 1. Macro Rank ascending (Rank 1 Most Bullish -> Rank 42 Most Bearish)
    # 2. For same macro rank:
    #    - Leading: highest Weighted_Breadth_Score first
    #    - Lagging: highest Weighted_Breadth_Score (most active breakdown) at bottom
    def _get_theme_macro_rank(mapped_theme):
        # Micro Leader / Micro Lagging themes sit right at the boundary of the
        # Leading / Lagging blocks so they are visible without distorting macro order.
        if mapped_theme in micro_tier_by_theme:
            tier = micro_tier_by_theme[mapped_theme][0]
            if not theme_strength.empty and "Theme" in theme_strength.columns:
                lead_ranks = [float(r) for t, r in zip(theme_strength["Theme"], theme_strength["Theme_Rank"]) if theme_class_map.get(t) == "Leading"]
                lag_ranks = [float(r) for t, r in zip(theme_strength["Theme"], theme_strength["Theme_Rank"]) if theme_class_map.get(t) == "Lagging"]
                if tier == "Micro Leader":
                    return (max(lead_ranks) + 0.5) if lead_ranks else 1.0
                return (min(lag_ranks) - 0.5) if lag_ranks else 40.0
        p_theme = THEME_TRANSLATION.get(str(mapped_theme), str(mapped_theme))
        if not theme_strength.empty and "Theme" in theme_strength.columns:
            m_direct = theme_strength[theme_strength["Theme"] == str(mapped_theme)]
            if not m_direct.empty:
                return float(m_direct.iloc[0].get("Theme_Rank", 25.0))
            m_row = theme_strength[theme_strength["Theme"] == p_theme]
            if not m_row.empty:
                return float(m_row.iloc[0].get("Theme_Rank", 25.0))
        # Fallback for Unknown / unclassified: place right after Leading (rank 13.5)
        cls = theme_class_map.get(p_theme, "Unknown")
        if cls == "Leading": return 1.0
        if cls == "Lagging": return 40.0
        return 20.0

    def _get_theme_side_group(mapped_theme):
        if mapped_theme in micro_tier_by_theme:
            return 0 if micro_tier_by_theme[mapped_theme][0] == "Micro Leader" else 1
        p_theme = THEME_TRANSLATION.get(str(mapped_theme), str(mapped_theme))
        cls_m = theme_class_map.get(mapped_theme)
        cls_p = theme_class_map.get(p_theme)
        if cls_m == "Leading" or (cls_m is None and cls_p == "Leading"):
            return 0
        if cls_m == "Lagging" or (cls_m is None and cls_p == "Lagging"):
            return 1
        return 0 if _get_theme_macro_rank(mapped_theme) <= 20.0 else 1

    source_lookup = theme_source_map or {}

    def _get_theme_source_priority(mapped_theme):
        # Priority: 0 = Both (TD+BU), 1 = BU only, 2 = TD only, 3 = Micro promotion
        if mapped_theme in micro_tier_by_theme:
            return 3
        src = source_lookup.get(str(mapped_theme).strip())
        if src == "Both":
            return 0
        if src == "BU":
            return 1
        if src == "TD":
            return 2
        return 2

    breadth_display_df["_side_group"] = breadth_display_df["Mapped_Theme"].apply(_get_theme_side_group)
    breadth_display_df["_source_prio"] = breadth_display_df["Mapped_Theme"].apply(_get_theme_source_priority)
    breadth_display_df["_macro_rank"] = breadth_display_df["Mapped_Theme"].apply(_get_theme_macro_rank)
    breadth_display_df["_score_num"] = pd.to_numeric(breadth_display_df["Weighted_Breadth_Score"], errors="coerce").fillna(0.0)
    breadth_display_df["_tot_stocks"] = pd.to_numeric(breadth_display_df["Total_Stocks"], errors="coerce").fillna(0)
    
    # Sort: All Bullish (0) before Bearish (1), then Both (0) -> BU (1) -> TD (2) -> Micro (3), then Macro Rank, then Weighted Breadth Score
    breadth_display_df = breadth_display_df.sort_values(
        ["_side_group", "_source_prio", "_macro_rank", "_score_num", "_tot_stocks"],
        ascending=[True, True, True, False, False]
    ).drop(columns=["_side_group", "_source_prio", "_macro_rank", "_score_num", "_tot_stocks"])

    tot_macro = len(theme_strength) if not theme_strength.empty else 42
    leading_cut = math.ceil(tot_macro * 0.20)
    lagging_cut = tot_macro - math.ceil(tot_macro * 0.20) + 1

    leading_lines = []
    lagging_lines = []

    for _, row in breadth_display_df.iterrows():
        mapped_theme = str(row['Mapped_Theme'])
        parent_theme = THEME_TRANSLATION.get(mapped_theme, mapped_theme)
        
        macro_rank = None
        if not theme_strength.empty:
            m_direct = theme_strength[theme_strength["Theme"] == mapped_theme]
            if not m_direct.empty:
                macro_rank = int(m_direct.iloc[0]["Theme_Rank"])
            elif not theme_strength[theme_strength["Theme"] == parent_theme].empty:
                macro_rank = int(theme_strength[theme_strength["Theme"] == parent_theme].iloc[0]["Theme_Rank"])

        micro_info = micro_tier_by_theme.get(mapped_theme)
        th_cls = theme_class_map.get(mapped_theme) or theme_class_map.get(parent_theme)
        th_src = source_lookup.get(mapped_theme.strip())

        if micro_info:
            rank_tier = str(micro_info[0])
        elif th_cls in ("Leading", "Lagging"):
            short_cls = "Lead" if th_cls == "Leading" else "Lag"
            if th_src == "Both":
                rank_tier = f"#{macro_rank} {short_cls} (TD+BU)" if macro_rank is not None else f"{short_cls} (TD+BU)"
            elif th_src == "BU":
                rank_tier = f"{th_cls} (BU)"
            elif th_src == "TD":
                rank_tier = f"#{macro_rank} {th_cls} (TD)" if macro_rank is not None else f"{th_cls} (TD)"
            elif macro_rank is not None and (macro_rank <= leading_cut or macro_rank >= lagging_cut):
                rank_tier = f"#{macro_rank} {th_cls}"
            else:
                rank_tier = f"{th_cls} (BU)"
        else:
            rank_tier = "Neutral"

        # Strictly exclude Neutral themes from display (Bullish and Bearish only)
        if "Neutral" in rank_tier:
            continue

        is_leading = (
            (micro_info is not None and str(micro_info[0]) == "Micro Leader")
            or (micro_info is None and th_cls == "Leading")
        )
        target_lines = leading_lines if is_leading else lagging_lines

        macro = (parent_theme[:14] + "..") if len(parent_theme) > 16 else parent_theme.ljust(16)
        micro = (mapped_theme[:22] + "..") if len(mapped_theme) > 24 else mapped_theme.ljust(24)
        rt_col = (rank_tier[:16] + "..") if len(rank_tier) > 18 else rank_tier.ljust(18)

        etfs_val = THEME_ETF_MAPPING.get(mapped_theme) or THEME_ETF_MAPPING.get(parent_theme, "")
        etfs_col = (etfs_val[:16] + "..") if len(etfs_val) > 18 else etfs_val.ljust(18)

        prefix = f"{macro} {micro} {rt_col} {etfs_col} "
        prefix_len = len(prefix)

        leaders_raw = str(row['Leaders']).strip()
        clean_tokens = [t.strip().lstrip("#") for t in leaders_raw.split(",") if t.strip()]
        leaders_str = ", ".join(clean_tokens)
        if not leaders_str:
            target_lines.append(prefix)
            continue

        wrapped = textwrap.wrap(
            leaders_str, 
            width=max(35, 120 - prefix_len),
            break_long_words=False,
            break_on_hyphens=False
        )

        for i, line in enumerate(wrapped):
            if i == 0:
                target_lines.append(f"{prefix}{line}")
            else:
                target_lines.append(" " * prefix_len + line)

    # Append Solo Leader / Apex Outlier stocks (Is_Theme_Exempt) so 100% of Long Watchlist is visible
    if long_candidates is not None and not long_candidates.empty and "Is_Theme_Exempt" in long_candidates.columns:
        exempt_longs = long_candidates[long_candidates["Is_Theme_Exempt"].fillna(False).astype(bool)]
        if not exempt_longs.empty:
            for m_th, grp in exempt_longs.groupby("Mapped_Theme", sort=False):
                m_th_str = str(m_th).strip()
                p_th_str = THEME_TRANSLATION.get(m_th_str, m_th_str)
                th_cls_ex = str(grp["Theme_Class"].iloc[0]) if "Theme_Class" in grp.columns else "Neutral"
                tier_lbl = "Apex Outlier" if th_cls_ex == "Lagging" else "Solo Leader"
                macro = (p_th_str[:14] + "..") if len(p_th_str) > 16 else p_th_str.ljust(16)
                micro = (m_th_str[:22] + "..") if len(m_th_str) > 24 else m_th_str.ljust(24)
                rt_col = tier_lbl.ljust(18)
                etfs_val = THEME_ETF_MAPPING.get(m_th_str) or THEME_ETF_MAPPING.get(p_th_str, "")
                etfs_col = (etfs_val[:16] + "..") if len(etfs_val) > 18 else etfs_val.ljust(18)
                prefix = f"{macro} {micro} {rt_col} {etfs_col} "
                prefix_len = len(prefix)
                tkrs = [
                    "~" + str(t).replace("*", "").replace("~", "").strip().upper()
                    for t in grp["Ticker"].tolist()
                ]
                wrapped = textwrap.wrap(
                    ", ".join(tkrs),
                    width=max(35, 120 - prefix_len),
                    break_long_words=False,
                    break_on_hyphens=False,
                )
                for i, line in enumerate(wrapped):
                    if i == 0:
                        leading_lines.append(f"{prefix}{line}")
                    else:
                        leading_lines.append(" " * prefix_len + line)

    col_hdr = f"{'Macro Theme':<16} {'Micro Theme':<24} {'Rank / Tier':<18} {'ETFs':<18} {'Stocks'}"
    col_rule = "-" * 115

    print("LEADING / BULLISH THEMES")
    print(col_hdr)
    print(col_rule)
    if leading_lines:
        for line in leading_lines:
            print(line)
    else:
        print("No active leading themes.")

    print()
    print("LAGGING / BEARISH THEMES")
    print(col_hdr)
    print(col_rule)
    if lagging_lines:
        for line in lagging_lines:
            print(line)
    else:
        print("No active lagging themes.")

    print()

    print("\n\n")

    ZACKS_TO_SPDR = {
        "Computer and Technology": "XLK", "Business Services": "XLK",
        "Finance": "XLF", "Medical": "XLV", "Oils-Energy": "XLE",
        "Consumer Discretionary": "XLY", "Retail-Wholesale": "XLY", "Auto-Tires-Trucks": "XLY",
        "Consumer Staples": "XLP", "Utilities": "XLU", "Basic Materials": "XLB",
        "Construction": "XLI", "Industrial Products": "XLI", "Aerospace": "XLI",
        "Transportation": "XLI", "Conglomerates": "XLI", "Multi-Sector Conglomerates": "XLI"
    }

    if long_candidates is not None:
        if "Sector" in long_candidates.columns:
            long_candidates["Sector (SPDR)"] = long_candidates["Sector"].map(ZACKS_TO_SPDR).fillna("N/A")
            long_candidates["Sector Rank"] = long_candidates["Sector (SPDR)"].map(sector_rs_map).fillna(0).astype(int)

    if distribution_watchlist is not None:
        if "Sector" in distribution_watchlist.columns:
            distribution_watchlist["Sector (SPDR)"] = distribution_watchlist["Sector"].map(ZACKS_TO_SPDR).fillna("N/A")
            distribution_watchlist["Sector Rank"] = distribution_watchlist["Sector (SPDR)"].map(sector_rs_map).fillna(0).astype(int)

    strong_bullish_out = "========================================\nSTRONG BULLISH (Trend Continuation)\nLegend: ~ = Unknown/Unclassified\n========================================\n"

    long_candidates_df = long_candidates.copy()
    if 'Last Close' in long_candidates_df.columns:
        clean_close_l = pd.to_numeric(long_candidates_df['Last Close'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce')
        long_candidates_df['Price'] = clean_close_l.apply(lambda v: f"${v:.2f}" if pd.notna(v) else "NA")
    else:
        long_candidates_df['Price'] = "NA"

    if '52 Week High' in long_candidates_df.columns and 'Last Close' in long_candidates_df.columns:
        clean_hi_l = pd.to_numeric(long_candidates_df['52 Week High'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').replace(0, float('nan'))
        long_candidates_df['52H %'] = ((clean_close_l - clean_hi_l) / clean_hi_l * 100.0).clip(upper=0.0).apply(
            lambda v: f"{v:.1f}%" if pd.notna(v) else "NA"
        )
    elif 'Price as a % of 52 Wk H-L Range' in long_candidates_df.columns:
        long_candidates_df['52H %'] = pd.to_numeric(long_candidates_df['Price as a % of 52 Wk H-L Range'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').clip(0.0, 100.0).apply(
            lambda v: f"-{100.0 - v:.1f}%" if pd.notna(v) else "NA"
        )
    else:
        long_candidates_df['52H %'] = "NA"

    if '52 Week Low' in long_candidates_df.columns and 'Last Close' in long_candidates_df.columns:
        clean_lo_l = pd.to_numeric(long_candidates_df['52 Week Low'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').replace(0, float('nan'))
        long_candidates_df['52L %'] = ((clean_close_l - clean_lo_l) / clean_lo_l * 100.0).clip(lower=0.0).apply(
            lambda v: f"+{v:.1f}%" if pd.notna(v) and v > 0 else (f"{v:.1f}%" if pd.notna(v) else "NA")
        )
    elif 'Price as a % of 52 Wk H-L Range' in long_candidates_df.columns:
        long_candidates_df['52L %'] = pd.to_numeric(long_candidates_df['Price as a % of 52 Wk H-L Range'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').apply(
            lambda v: f"{v:.1f}%" if pd.notna(v) else "NA"
        )
    else:
        long_candidates_df['52L %'] = "NA"

    def _fmt_z_delta(df_src):
        col = "Zacks Rank Change Indicator"
        if col not in df_src.columns:
            return pd.Series("-", index=df_src.index)
        nums = pd.to_numeric(
            df_src[col].astype(str).str.replace(r'[%$,+]', '', regex=True).str.strip(),
            errors='coerce'
        )
        def _f(v):
            if pd.isna(v):
                return "-"
            iv = int(round(v))
            return f"+{iv}" if iv > 0 else str(iv)
        return nums.apply(_f)

    long_candidates_df['Zacks'] = pd.to_numeric(long_candidates_df['Zacks Rank'], errors='coerce').fillna(0).astype(int).astype(str)
    long_candidates_df['ZΔ'] = _fmt_z_delta(long_candidates_df)

    display_df = long_candidates_df[
        [
            "Ticker",
            "Price",
            "Mapped_Theme",
            "Theme_Class",
            "Zacks",
            "ZΔ",
            "RS_Rating",
            "52H %",
            "52L %",
            "Sector (SPDR)",
            "Sector Rank"
        ]
    ].copy()
    display_df["Ticker"] = display_df["Ticker"].astype(str).str.replace("*", "", regex=False)
    
    # Prepend tag directly to the Ticker string for clean left-side reading
    display_df.loc[display_df["Theme_Class"].isin(["Unknown", "Unclassified Leader"]), "Ticker"] = "~" + display_df["Ticker"]
    if "Is_Elite_Exception" in long_candidates_df.columns:
        is_elite = long_candidates_df["Is_Elite_Exception"].reindex(display_df.index).fillna(False)
        display_df.loc[is_elite, "Ticker"] = "^" + display_df.loc[is_elite, "Ticker"]

    if "Is_Theme_Exempt" in long_candidates_df.columns:
        is_exempt = long_candidates_df["Is_Theme_Exempt"].reindex(display_df.index).fillna(False)
        display_df.loc[is_exempt, "Ticker"] = "*" + display_df.loc[is_exempt, "Ticker"]
        display_df["Is_Theme_Exempt"] = is_exempt.astype(bool)
    else:
        display_df["Is_Theme_Exempt"] = False

    if "Micro_Tier" in long_candidates_df.columns:
        display_df["Micro_Tier"] = long_candidates_df["Micro_Tier"].reindex(display_df.index).fillna("")
    true_longs = display_df
    true_long_tickers = true_longs["Ticker"].tolist()

    deltas = compare_watchlists(
        current_true_long=true_long_tickers,
        current_pre_obs=[],
        current_observation=[],
        current_distribution=distribution_watchlist["Ticker"].tolist(),
        recovered=recovered,
        stocks=stocks,
    )

    movements = deltas.get("movements", {})
    days = deltas.get("days_on_list", {})
    if not true_longs.empty:
        true_longs["Sector (Rk)"] = true_longs["Sector (SPDR)"].astype(str) + " (" + true_longs["Sector Rank"].astype(str) + ")"
        true_longs["Ticker"] = true_longs["Ticker"].apply(lambda t: f" {str(t).strip()}")
        true_longs = true_longs.drop(columns=["Sector (SPDR)", "Sector Rank"])

    if not distribution_watchlist.empty:
        dist_df = distribution_watchlist.copy()
        if 'Last Close' in dist_df.columns:
            clean_close_s = pd.to_numeric(dist_df['Last Close'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce')
            dist_df['Price'] = clean_close_s.apply(lambda v: f"${v:.2f}" if pd.notna(v) else "NA")
        else:
            dist_df['Price'] = "NA"

        if '52 Week High' in dist_df.columns and 'Last Close' in dist_df.columns:
            clean_hi_s = pd.to_numeric(dist_df['52 Week High'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').replace(0, float('nan'))
            dist_df['52H %'] = ((clean_close_s - clean_hi_s) / clean_hi_s * 100.0).clip(upper=0.0).apply(
                lambda v: f"{v:.1f}%" if pd.notna(v) else "NA"
            )
        elif 'Price as a % of 52 Wk H-L Range' in dist_df.columns:
            dist_df['52H %'] = pd.to_numeric(dist_df['Price as a % of 52 Wk H-L Range'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').clip(0.0, 100.0).apply(
                lambda v: f"-{100.0 - v:.1f}%" if pd.notna(v) else "NA"
            )
        else:
            dist_df['52H %'] = "NA"

        if '52 Week Low' in dist_df.columns and 'Last Close' in dist_df.columns:
            clean_lo_s = pd.to_numeric(dist_df['52 Week Low'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').replace(0, float('nan'))
            dist_df['52L %'] = ((clean_close_s - clean_lo_s) / clean_lo_s * 100.0).clip(lower=0.0).apply(
                lambda v: f"+{v:.1f}%" if pd.notna(v) and v > 0 else (f"{v:.1f}%" if pd.notna(v) else "NA")
            )
        elif 'Price as a % of 52 Wk H-L Range' in dist_df.columns:
            dist_df['52L %'] = pd.to_numeric(dist_df['Price as a % of 52 Wk H-L Range'].astype(str).str.replace(r'[%$,]', '', regex=True), errors='coerce').apply(
                lambda v: f"{v:.1f}%" if pd.notna(v) else "NA"
            )
        else:
            dist_df['52L %'] = "NA"

        dist_df['Zacks'] = pd.to_numeric(dist_df['Zacks Rank'], errors='coerce').fillna(0).astype(int).astype(str)
        dist_df['ZΔ'] = _fmt_z_delta(dist_df)

        display_df = dist_df[
            [
                "Ticker",
                "Price",
                "Mapped_Theme",
                "Theme_Class",
                "Zacks",
                "ZΔ",
                "Short_RS_Rating",
                "52H %",
                "52L %",
                "Sector (SPDR)",
                "Sector Rank"
            ]
        ].copy()
        display_df["Ticker"] = display_df["Ticker"].astype(str).str.replace("*", "", regex=False)

        display_df["Sector (Rk)"] = display_df["Sector (SPDR)"].astype(str) + " (" + display_df["Sector Rank"].astype(str) + ")"
        display_df["Ticker"] = display_df["Ticker"].apply(lambda t: f" {str(t).strip()}")
        display_df = display_df.drop(columns=["Sector (SPDR)", "Sector Rank"])
        if "Micro_Tier" in dist_df.columns:
            display_df["Micro_Tier"] = dist_df["Micro_Tier"].reindex(display_df.index).fillna("")

    def clean_all_tickers(df):
        if df.empty:
            return ""
        return ",".join(
            df["Ticker"].astype(str)
            .str.replace("*", "", regex=False)
            .str.replace("+", "", regex=False)
            .str.replace("^", "", regex=False)
            .str.replace("~", "", regex=False)
            .str.strip().tolist()
        )

    full_long_list = clean_all_tickers(true_longs)
    full_short_list = clean_all_tickers(distribution_watchlist)

    # --- COMBINED BULLISH & BEARISH UNIVERSE (INLINE COLUMN ALIGNMENT) ---
    bullish_list = []
    if not true_longs.empty:
        bullish_df = true_longs.copy()
        cols = ['Ticker', 'Price', 'Mapped_Theme', 'Zacks', 'ZΔ', 'RS_Rating', '52H %', '52L %', 'Sector (Rk)', 'Micro_Tier']
        cols = [c for c in cols if c in bullish_df.columns]
        bullish_df = bullish_df[cols]
        bullish_df['_score_num'] = pd.to_numeric(bullish_df['RS_Rating'], errors='coerce').fillna(0)
        bullish_df = bullish_df.sort_values(['_score_num'], ascending=[False]).drop(columns=['_score_num'])
        bullish_list = bullish_df.to_dict('records')

    bearish_list = []
    if not distribution_watchlist.empty and not display_df.empty:
        bearish_df = display_df.copy()
        cols = ['Ticker', 'Price', 'Mapped_Theme', 'Zacks', 'ZΔ', 'Short_RS_Rating', '52H %', '52L %', 'Sector (Rk)', 'Micro_Tier']
        cols = [c for c in cols if c in bearish_df.columns]
        bearish_df = bearish_df[cols]
        bullish_short_rs = 'Short_RS_Rating' if 'Short_RS_Rating' in bearish_df.columns else 'RS_Rating'
        bearish_df['_score_num'] = pd.to_numeric(bearish_df[bullish_short_rs], errors='coerce').fillna(999)
        bearish_df = bearish_df.sort_values(['_score_num'], ascending=[True]).drop(columns=['_score_num'])
        bearish_list = bearish_df.to_dict('records')

    def _micro_tag(theme_name, tier):
        tier = str(tier or "")
        if tier == "Micro Leader":
            return str(theme_name)[:21] + " [ML]"
        if tier == "Micro Lagging":
            return str(theme_name)[:20] + " [MLg]"
        return str(theme_name)[:26]

    def format_bullish_row(r):
        t = str(r.get("Ticker", "")).strip()[:6]
        pr = str(r.get("Price", ""))[:8]
        theme = _micro_tag(r.get("Mapped_Theme", ""), r.get("Micro_Tier"))
        zk = str(r.get("Zacks", ""))[:2]
        zd = str(r.get("ZΔ", "-"))[:3]
        rs = str(r.get("RS_Rating", ""))[:4]
        hi = str(r.get("52H %", ""))[:8]
        lo = str(r.get("52L %", ""))[:9]
        sec = str(r.get("Sector (Rk)", ""))[:11]
        return f"{t:<6}   {pr:>8}   {theme:<28}  {zk:>5}  {zd:>3}  {rs:>5}   {hi:>8}   {lo:>9}  {sec:<11}"

    def format_bearish_row(r):
        t = str(r.get("Ticker", "")).strip()[:6]
        pr = str(r.get("Price", ""))[:8]
        theme = _micro_tag(r.get("Mapped_Theme", ""), r.get("Micro_Tier"))
        zk = str(r.get("Zacks", ""))[:2]
        zd = str(r.get("ZΔ", "-"))[:3]
        shrs = str(r.get("Short_RS_Rating", r.get("RS_Rating", "")))[:4]
        hi = str(r.get("52H %", ""))[:8]
        lo = str(r.get("52L %", ""))[:9]
        sec = str(r.get("Sector (Rk)", ""))[:11]
        return f"{t:<6}   {pr:>8}   {theme:<28}  {zk:>5}  {zd:>3}  {shrs:>5}   {hi:>8}   {lo:>9}  {sec:<11}"

    b_hdr = f"{'Ticker':<6}   {'Price':>8}   {'Theme':<28}  {'Zacks':>5}  {'ZΔ':>3}  {'RS':>5}   {'52H %':>8}   {'52L %':>9}  {'Sector (Rk)':<11}"
    s_hdr = f"{'Ticker':<6}   {'Price':>8}   {'Theme':<28}  {'Zacks':>5}  {'ZΔ':>3}  {'Sh_RS':>5}   {'52H %':>8}   {'52L %':>9}  {'Sector (Rk)':<11}"
    sep_line = '=' * len(b_hdr) + '\n'

    # Extract all active strong bullish & bearish tickers
    all_bullish_tickers = []
    for t in true_long_tickers:
        clean = str(t).replace('*', '').replace('~', '').replace('^', '').strip().upper()
        if clean and clean not in all_bullish_tickers:
            all_bullish_tickers.append(clean)

    all_bearish_tickers = []
    if not distribution_watchlist.empty:
        for t in distribution_watchlist['Ticker'].tolist():
            clean = str(t).replace('*', '').replace('~', '').replace('^', '').strip().upper()
            if clean and clean not in all_bearish_tickers:
                all_bearish_tickers.append(clean)

    active_bullish_set = set(all_bullish_tickers)
    active_bearish_set = set(all_bearish_tickers)

    # 1. LONG UNIVERSE
    long_out = sep_line
    long_out += '1. LONG UNIVERSE (Screened Institutional Leaders)\n'
    long_out += 'Criteria: Leading Themes | Non-Lagging Sectors (or Diverging Sub-ETF) | Zacks 1-2 (or Z3 RS>=95 52W>=50% ZΔ>=0) | RS >= 50 | Price >= $10 | Vol >= 1M (or 500k+$50M$) | Beta >= 0.8 (or RS>=85)\n'
    long_out += 'Legend: [ML] = Micro Leader | ^ = Zacks 3 Elite | ~ = Unclassified Leader\n'
    long_out += sep_line

    if bullish_list:
        b_lines = [b_hdr]
        for r in bullish_list:
            b_lines.append(format_bullish_row(r))
        long_out += '\n'.join(b_lines) + '\n'
    else:
        long_out += 'No active long candidates today.\n'

    # 2. SHORT UNIVERSE (Stage 4 Candidates)
    short_out = sep_line
    short_out += '2. SHORT UNIVERSE (Screened Stage 4 Candidates)\n'
    short_out += 'Criteria: Lagging Themes | Non-Leading Sectors (or Diverging Sub-ETF) | Zacks 4-5 (or Z3 Sh_RS<=25 / 52H<=-30% ZΔ<=0) | Price >= $10 | Vol >= 1M | Beta >= 0.8\n'
    short_out += 'Legend: [MLg] = Micro Lagging\n'
    short_out += sep_line

    if bearish_list:
        s_lines = [s_hdr]
        for r in bearish_list:
            s_lines.append(format_bearish_row(r))
        short_out += '\n'.join(s_lines) + '\n'
    else:
        short_out += 'No active short candidates today.\n'

    print('\n' + long_out)
    print('\n' + short_out)

    # =========================================================================
    # THEMATIC & SECTOR ETF WATCHLISTS (ALL THEME ETFS SCORED VS SPY)
    # =========================================================================
    def extract_all_theme_etfs(etf_raw):
        if not etf_raw or pd.isna(etf_raw):
            return []
        cleaned = re.sub(r'\[.*?\]', '', str(etf_raw)).strip()
        if not cleaned:
            return []
        tokens = [t.strip() for t in cleaned.split(',') if t.strip()]
        res = []
        for t in tokens:
            ticker = t.split()[0].replace('/', '').strip().upper()
            if ticker and ticker.isalpha():
                res.append(ticker)
        return res

    def extract_primary_theme_etf(etf_raw):
        tokens = extract_all_theme_etfs(etf_raw)
        return tokens[0] if tokens else None

    # Load ETF pricing data for individual relative scoring vs SPY
    etf_pricing_df = None
    if context.etf_file is not None and os.path.exists(context.etf_file):
        try:
            etf_pricing_df = pd.read_csv(context.etf_file, encoding='utf-16')
        except Exception:
            try:
                etf_pricing_df = pd.read_csv(context.etf_file, encoding='utf-8')
            except Exception:
                etf_pricing_df = None

    etf_rel_score_map = {}
    etf_abs_score_map = {}
    etf_52w_range_map = {}
    if etf_pricing_df is not None and not etf_pricing_df.empty:
        # Enforce institutional liquidity floor ($500M+ AUM) so thin ETFs never enter ###leading_ETF / ###lagging_ETF
        if 'Market Value (mil)' in etf_pricing_df.columns:
            _aum_col = pd.to_numeric(etf_pricing_df['Market Value (mil)'], errors='coerce').fillna(0)
            etf_pricing_df = etf_pricing_df[_aum_col >= 500].copy()
        etf_pricing_df['Ticker_clean'] = etf_pricing_df['Ticker'].astype(str).str.strip().str.upper()
        etf_pricing_lookup = etf_pricing_df.set_index('Ticker_clean')

        _cfg_weights = theme_strength_settings.get("period_weights", {}) if theme_strength_settings else {}
        etf_weights = {p: float(w) for p, w in _cfg_weights.items() if w and float(w) > 0}
        if not etf_weights:
            etf_weights = {'Performance 3M (%)': 0.6, 'Performance 1M (%)': 0.3, 'Performance 1W (%)': 0.1}

        def _clean_pct_val(v):
            v_str = str(v).replace('%', '').replace('$', '').replace(',', '').strip()
            if v_str.startswith('(') and v_str.endswith(')'):
                v_str = '-' + v_str[1:-1]
            return pd.to_numeric(v_str, errors='coerce')

        spy_row_match = etf_pricing_df[etf_pricing_df['Ticker_clean'] == 'SPY']
        if not spy_row_match.empty:
            spy_row = spy_row_match.iloc[0]
            spy_rets = {p: _clean_pct_val(spy_row.get(p)) for p in etf_weights}

            for tkr, row in etf_pricing_lookup.iterrows():
                if isinstance(row, pd.DataFrame):
                    row = row.iloc[0]
                s = 0.0
                abs_s = 0.0
                valid = True
                for p, w in etf_weights.items():
                    val = _clean_pct_val(row.get(p))
                    if pd.isna(val) or pd.isna(spy_rets.get(p)):
                        valid = False
                        break
                    s += w * (val - spy_rets[p])
                    abs_s += w * val
                if valid:
                    etf_rel_score_map[tkr] = s
                    etf_abs_score_map[tkr] = abs_s
                    etf_52w_range_map[tkr] = _clean_pct_val(row.get("Price as a % of 52 Wk H-L Range"))

    # Stocks-only fallback: populate synthetic ETF metrics from cap-weighted theme_strength
    # (and granular micro-theme strength for dedicated sub-ETFs like CIBR/OIH/TAN)
    # so ###leading_ETF / ###lagging_ETF enforce the exact same Fibonacci Triple-Gate.
    if not etf_rel_score_map:
        _syn_src = syn_micro_theme_strength if (syn_micro_theme_strength is not None and not syn_micro_theme_strength.empty) else theme_strength
        if _syn_src is not None and not _syn_src.empty:
            _syn_buckets = {}
            for _, ts_row in _syn_src.iterrows():
                th = str(ts_row.get("Theme", "")).strip()
                if not th:
                    continue
                rel_v = pd.to_numeric(ts_row.get("ETF_RS_Raw"), errors="coerce")
                abs_v = pd.to_numeric(ts_row.get("Theme_Abs_Score"), errors="coerce")
                rng_v = pd.to_numeric(ts_row.get("52W_Range"), errors="coerce")
                if pd.isna(rel_v) or pd.isna(rng_v):
                    continue
                if pd.isna(abs_v):
                    abs_v = rel_v
                p_th = THEME_TRANSLATION.get(th, th)
                etf_raw = THEME_ETF_MAPPING.get(th) or THEME_ETF_MAPPING.get(p_th)
                for e_tok in extract_all_theme_etfs(etf_raw):
                    _syn_buckets.setdefault(e_tok, []).append((float(rel_v), float(abs_v), float(rng_v)))
            for e_tok, vals in _syn_buckets.items():
                etf_rel_score_map[e_tok] = sum(v[0] for v in vals) / len(vals)
                etf_abs_score_map[e_tok] = sum(v[1] for v in vals) / len(vals)
                etf_52w_range_map[e_tok] = sum(v[2] for v in vals) / len(vals)

    # 1. Collect all ETFs displayed in the Theme Breadth Analysis table
    all_table_etfs = []
    for _, b_row in breadth_display_df.iterrows():
        m_theme = str(b_row.get('Mapped_Theme', ''))
        p_theme = THEME_TRANSLATION.get(m_theme, m_theme)
        etf_raw = THEME_ETF_MAPPING.get(m_theme) or THEME_ETF_MAPPING.get(p_theme)
        for e in extract_all_theme_etfs(etf_raw):
            if e not in all_table_etfs:
                all_table_etfs.append(e)

    # Also include sub-ETFs from micro_tier_by_theme
    for _th, (_tier, _metf, _mrs) in micro_tier_by_theme.items():
        if _metf and _metf not in all_table_etfs:
            all_table_etfs.append(_metf)

    # 2. Score each ETF individually against SPY (exclude if no price data)
    from config.config import BOTTOM_UP_THEME_CONFIG
    fib_lead_floor = float(BOTTOM_UP_THEME_CONFIG.get("FIBONACCI_LEADING_FLOOR", 61.8))
    fib_lag_ceil = float(BOTTOM_UP_THEME_CONFIG.get("FIBONACCI_LAGGING_CEILING", 38.2))

    leading_etfs = []
    lagging_etfs = []

    for e in all_table_etfs:
        if e in etf_rel_score_map:
            score = etf_rel_score_map[e]
            abs_s = etf_abs_score_map.get(e, 0.0)
            rng_pos = etf_52w_range_map.get(e, 0.0)
            # Triple-gate classification (Relative + Absolute Momentum + Fibonacci 52W Range):
            # 1. Leading (Bullish): Outperforming SPY (score >= 0) AND positive absolute trend (abs_s > 0) AND 52W Range >= fib_lead_floor
            # 2. Lagging (Bearish): Underperforming SPY (score < 0) AND negative absolute trend (abs_s < 0) AND 52W Range <= fib_lag_ceil
            # 3. Neutral: Disqualified from both
            if score >= 0 and abs_s > 0 and pd.notna(rng_pos) and rng_pos >= fib_lead_floor:
                if e not in leading_etfs:
                    leading_etfs.append(e)
            elif score < 0 and abs_s < 0 and pd.notna(rng_pos) and rng_pos <= fib_lag_ceil:
                if e not in lagging_etfs:
                    lagging_etfs.append(e)

    # =========================================================================
    # HIERARCHICAL ETF-TO-STOCK WATCHLIST COLLECTION (SINGLE GRANULAR ETF PER STOCK)
    # =========================================================================
    leading_etf_stocks = {}
    leading_etf_companions = {}
    unassigned_long_stocks = []
    if not true_longs.empty:
        t_longs = true_longs.copy()
        t_longs['_rs_num'] = pd.to_numeric(t_longs.get('RS_Rating'), errors='coerce').fillna(0)
        t_longs = t_longs.sort_values(by='_rs_num', ascending=False).drop(columns=['_rs_num'])
        for _, row in t_longs.iterrows():
            tkr = str(row.get('Ticker', '')).replace('*', '').replace('~', '').replace('^', '').replace('+', '').strip().upper()
            if not tkr:
                continue
            # Solo Leaders / Apex Outliers in non-Leading themes go to Unassigned_Long (never crown a Neutral ETF)
            if bool(row.get('Is_Theme_Exempt', False)) and str(row.get('Theme_Class', '')).strip() != 'Leading':
                if tkr not in unassigned_long_stocks:
                    unassigned_long_stocks.append(tkr)
                continue
            micro_theme = str(row.get('Mapped_Theme', '')).strip()
            macro_theme = THEME_TRANSLATION.get(micro_theme, micro_theme)
            target_etf = None

            # 1. Micro-theme primary ETF
            if micro_theme in micro_tier_by_theme:
                _tier, _metf, _ = micro_tier_by_theme[micro_theme]
                if _tier == 'Micro Leader' and _metf and _metf in leading_etfs:
                    target_etf = _metf
            if not target_etf:
                etf_raw_micro = THEME_ETF_MAPPING.get(micro_theme)
                cand_etf = extract_primary_theme_etf(etf_raw_micro)
                if cand_etf and cand_etf in leading_etfs:
                    target_etf = cand_etf

            # 2. Macro-theme primary ETF fallback
            if not target_etf:
                etf_raw_macro = THEME_ETF_MAPPING.get(macro_theme)
                cand_etf = extract_primary_theme_etf(etf_raw_macro)
                if cand_etf and cand_etf in leading_etfs:
                    target_etf = cand_etf

            # 3. Micro-theme any ETF in leading_etfs
            if not target_etf:
                etf_raw_micro = THEME_ETF_MAPPING.get(micro_theme)
                for cand in extract_all_theme_etfs(etf_raw_micro):
                    if cand in leading_etfs:
                        target_etf = cand
                        break

            # 4. Macro-theme any ETF in leading_etfs
            if not target_etf:
                etf_raw_macro = THEME_ETF_MAPPING.get(macro_theme)
                for cand in extract_all_theme_etfs(etf_raw_macro):
                    if cand in leading_etfs:
                        target_etf = cand
                        break

            # 5. Row-level ETF_Theme fallback
            if not target_etf:
                cand_etf = extract_primary_theme_etf(row.get('ETF_Theme'))
                if cand_etf and cand_etf in leading_etfs:
                    target_etf = cand_etf

            # 6. Mapped primary ETF fallback (group under theme ETF even if ETF didn't clear header gate,
            #    while enforcing strict mutual exclusion against opposite-side lagging_etfs)
            if not target_etf:
                cand_fb = (
                    extract_primary_theme_etf(THEME_ETF_MAPPING.get(micro_theme))
                    or extract_primary_theme_etf(THEME_ETF_MAPPING.get(macro_theme))
                    or extract_primary_theme_etf(row.get('ETF_Theme'))
                )
                if cand_fb and cand_fb not in lagging_etfs:
                    target_etf = cand_fb

            if target_etf:
                leading_etf_stocks.setdefault(target_etf, [])
                if tkr not in leading_etf_stocks[target_etf]:
                    leading_etf_stocks[target_etf].append(tkr)
                comp = leading_etf_companions.setdefault(target_etf, [target_etf])
                theme_etfs_raw = THEME_ETF_MAPPING.get(micro_theme) or THEME_ETF_MAPPING.get(macro_theme)
                theme_etf_toks = extract_all_theme_etfs(theme_etfs_raw)
                if target_etf in theme_etf_toks:
                    for _e in theme_etf_toks:
                        # Only append companion ETF if it also cleared the bullish ETF gate (or ETF pricing absent)
                        if _e not in comp and (not etf_rel_score_map or _e in leading_etfs):
                            comp.append(_e)
            else:
                if tkr not in unassigned_long_stocks:
                    unassigned_long_stocks.append(tkr)

    # Require >= 2 stocks to form a Bullish ETF bucket (single-stock hits route to Unassigned_Long)
    for _etf in [e for e, s in leading_etf_stocks.items() if len(s) < 2]:
        for _s in leading_etf_stocks.pop(_etf, []):
            if _s not in unassigned_long_stocks:
                unassigned_long_stocks.append(_s)
        leading_etf_companions.pop(_etf, None)

    lagging_etf_stocks = {}
    lagging_etf_companions = {}
    unassigned_short_stocks = []
    unassigned_short_conflicts = {}
    if not distribution_watchlist.empty:
        d_watch = distribution_watchlist.copy()
        sh_col = 'Short_RS_Rating' if 'Short_RS_Rating' in d_watch.columns else 'RS_Rating'
        d_watch['_rs_num'] = pd.to_numeric(d_watch.get(sh_col), errors='coerce').fillna(999)
        d_watch = d_watch.sort_values(by='_rs_num', ascending=True).drop(columns=['_rs_num'])
        for _, row in d_watch.iterrows():
            tkr = str(row.get('Ticker', '')).replace('*', '').replace('~', '').replace('^', '').replace('+', '').strip().upper()
            if not tkr:
                continue
            micro_theme = str(row.get('Mapped_Theme', '')).strip()
            macro_theme = THEME_TRANSLATION.get(micro_theme, micro_theme)
            target_etf = None

            # 1. Micro-theme primary ETF
            if micro_theme in micro_tier_by_theme:
                _tier, _metf, _ = micro_tier_by_theme[micro_theme]
                if _tier == 'Micro Lagging' and _metf and _metf in lagging_etfs:
                    target_etf = _metf
            if not target_etf:
                etf_raw_micro = THEME_ETF_MAPPING.get(micro_theme)
                cand_etf = extract_primary_theme_etf(etf_raw_micro)
                if cand_etf and cand_etf in lagging_etfs:
                    target_etf = cand_etf

            # 2. Macro-theme primary ETF fallback
            if not target_etf:
                etf_raw_macro = THEME_ETF_MAPPING.get(macro_theme)
                cand_etf = extract_primary_theme_etf(etf_raw_macro)
                if cand_etf and cand_etf in lagging_etfs:
                    target_etf = cand_etf

            # 3. Micro-theme any ETF in lagging_etfs
            if not target_etf:
                etf_raw_micro = THEME_ETF_MAPPING.get(micro_theme)
                for cand in extract_all_theme_etfs(etf_raw_micro):
                    if cand in lagging_etfs:
                        target_etf = cand
                        break

            # 4. Macro-theme any ETF in lagging_etfs
            if not target_etf:
                etf_raw_macro = THEME_ETF_MAPPING.get(macro_theme)
                for cand in extract_all_theme_etfs(etf_raw_macro):
                    if cand in lagging_etfs:
                        target_etf = cand
                        break

            # 5. Row-level ETF_Theme fallback
            if not target_etf:
                cand_etf = extract_primary_theme_etf(row.get('ETF_Theme'))
                if cand_etf and cand_etf in lagging_etfs:
                    target_etf = cand_etf

            # 6. Mapped primary ETF fallback (group under theme ETF even if ETF didn't clear header gate,
            #    while enforcing strict mutual exclusion against opposite-side leading_etfs / bullish buckets)
            if not target_etf:
                cand_fb = (
                    extract_primary_theme_etf(THEME_ETF_MAPPING.get(micro_theme))
                    or extract_primary_theme_etf(THEME_ETF_MAPPING.get(macro_theme))
                    or extract_primary_theme_etf(row.get('ETF_Theme'))
                )
                if cand_fb and cand_fb not in leading_etfs and cand_fb not in leading_etf_stocks:
                    target_etf = cand_fb
                elif cand_fb and (cand_fb in leading_etfs or cand_fb in leading_etf_stocks):
                    unassigned_short_conflicts.setdefault(cand_fb, [])
                    if tkr not in unassigned_short_conflicts[cand_fb]:
                        unassigned_short_conflicts[cand_fb].append(tkr)

            if target_etf:
                lagging_etf_stocks.setdefault(target_etf, [])
                if tkr not in lagging_etf_stocks[target_etf]:
                    lagging_etf_stocks[target_etf].append(tkr)
                comp = lagging_etf_companions.setdefault(target_etf, [target_etf])
                theme_etfs_raw = THEME_ETF_MAPPING.get(micro_theme) or THEME_ETF_MAPPING.get(macro_theme)
                theme_etf_toks = extract_all_theme_etfs(theme_etfs_raw)
                if target_etf in theme_etf_toks:
                    for _e in theme_etf_toks:
                        # Only append companion ETF if it also cleared the bearish ETF gate (or ETF pricing absent)
                        if _e not in comp and (not etf_rel_score_map or _e in lagging_etfs):
                            comp.append(_e)
            else:
                if tkr not in unassigned_short_stocks:
                    unassigned_short_stocks.append(tkr)
                    if not any(tkr in v for v in unassigned_short_conflicts.values()):
                        unassigned_short_conflicts.setdefault("Unmapped", []).append(tkr)

    # Conflicted Bullish ETF Neutralization:
    # If a Bullish ETF has >= 3 Stage 4 breakdown shorts AND more shorts than longs,
    # neutralize the ETF (drop from bullish_ETF, route its longs to Unassigned_Long).
    for _c_etf in list(leading_etf_stocks.keys()):
        _n_shorts = len(unassigned_short_conflicts.get(_c_etf, []))
        _n_longs = len(leading_etf_stocks.get(_c_etf, []))
        if _n_shorts >= 3 and _n_shorts > _n_longs:
            for _s in leading_etf_stocks.pop(_c_etf, []):
                if _s not in unassigned_long_stocks:
                    unassigned_long_stocks.append(_s)
            leading_etf_companions.pop(_c_etf, None)
            if _c_etf in leading_etfs:
                leading_etfs.remove(_c_etf)

    # Require >= 2 stocks to form a Bearish ETF bucket (single-stock hits route to Unassigned_Short)
    for _etf in [e for e, s in lagging_etf_stocks.items() if len(s) < 2]:
        for _s in lagging_etf_stocks.pop(_etf, []):
            if _s not in unassigned_short_stocks:
                unassigned_short_stocks.append(_s)
        lagging_etf_companions.pop(_etf, None)

    # Active ETF filter: Only include ETFs in ###leading_ETF / ###lagging_ETF if they cleared the ETF dual-gate
    # (when ETF.csv pricing is available). In stocks-only mode (no etf_rel_score_map), include active buckets.
    active_leading_etfs = [e for e in leading_etfs if len(leading_etf_stocks.get(e, [])) > 0]
    if not etf_rel_score_map:
        for _e, _stks in leading_etf_stocks.items():
            if _stks and _e not in active_leading_etfs:
                active_leading_etfs.append(_e)

    active_lagging_etfs = [e for e in lagging_etfs if len(lagging_etf_stocks.get(e, [])) > 0]
    if not etf_rel_score_map:
        for _e, _stks in lagging_etf_stocks.items():
            if _stks and _e not in active_lagging_etfs:
                active_lagging_etfs.append(_e)

    long_etf_header = list(active_leading_etfs)
    for _e, _stks in leading_etf_stocks.items():
        if _stks and _e not in long_etf_header:
            long_etf_header.append(_e)
    if unassigned_long_stocks:
        long_etf_header.append('Unassigned_Long')
    leading_etf_str = ','.join(long_etf_header)
    bearish_etf_header = list(active_lagging_etfs)
    for _e, _stks in lagging_etf_stocks.items():
        if _stks and _e not in bearish_etf_header:
            bearish_etf_header.append(_e)
    if unassigned_short_stocks:
        bearish_etf_header.append('Unassigned_Short')
    lagging_etf_str = ','.join(bearish_etf_header)

    # =========================================================================
    # NEW & DROPPED WATCHLIST CALCULATION
    # =========================================================================
    prev_leading_etfs = []
    prev_lagging_etfs = []
    has_prev_report = False
    try:
        report_dir = Path('market_data') / 'daily_reports'
        current_date_str = str(context.market_date)
        reports = sorted([f for f in report_dir.rglob('*.txt') if f.stem < current_date_str])
        if reports:
            has_prev_report = True
            prev_lines = reports[-1].read_text(encoding='utf-8').splitlines()
            for line in prev_lines:
                if line.startswith('###Leading_ETF,') or line.startswith('###leading_ETF,') or line.startswith('###long_ETF,') or line.startswith('###bullish_ETF,'):
                    prev_leading_etfs = [
                        x.strip()
                        for x in line.replace('###Leading_ETF,', '').replace('###leading_ETF,', '').replace('###long_ETF,', '').replace('###bullish_ETF,', '').split(',')
                        if x.strip() and x.strip() != 'Unassigned_Long'
                    ]
                elif line.startswith('###Lagging_ETF,') or line.startswith('###lagging_ETF,') or line.startswith('###short_ETF,') or line.startswith('###bearish_ETF,'):
                    prev_lagging_etfs = [
                        x.strip()
                        for x in line.replace('###Lagging_ETF,', '').replace('###lagging_ETF,', '').replace('###short_ETF,', '').replace('###bearish_ETF,', '').split(',')
                        if x.strip() and x.strip() != 'Unassigned_Short'
                    ]
    except Exception:
        pass

    curr_bullish_etfs = [e for e in long_etf_header if e != 'Unassigned_Long']
    curr_bearish_etfs = [e for e in bearish_etf_header if e != 'Unassigned_Short']

    new_leading_etfs = [e for e in curr_bullish_etfs if e not in prev_leading_etfs] if has_prev_report else []
    new_lagging_etfs = [e for e in curr_bearish_etfs if e not in prev_lagging_etfs] if has_prev_report else []
    dropped_leading_etfs = [e for e in prev_leading_etfs if e not in curr_bullish_etfs]
    dropped_lagging_etfs = [e for e in prev_lagging_etfs if e not in curr_bearish_etfs]

    n_lead_etf_str = ','.join(new_leading_etfs)
    n_lag_etf_str = ','.join(new_lagging_etfs)
    d_lead_etf_str = ','.join(dropped_leading_etfs)
    d_lag_etf_str = ','.join(dropped_lagging_etfs)

    # =========================================================================
    # TRADINGVIEW WATCHLIST EXPORTS: BULLISH & BEARISH
    # =========================================================================
    # Build ETF -> clean theme label map for TradingView section headers (e.g., XBI -> ###XBI | Biotech)
    etf_label_map = {}
    for _th_name, _raw_etfs in THEME_ETF_MAPPING.items():
        toks = extract_all_theme_etfs(_raw_etfs)
        if not toks:
            continue
        clean_lbl = re.sub(r'\s+', ' ', str(_th_name).replace(',', '').strip())
        if toks[0] not in etf_label_map and clean_lbl:
            etf_label_map[toks[0]] = clean_lbl
    # Second pass for secondary ETFs (e.g., BOTZ -> Artificial Intelligence)
    for _th_name, _raw_etfs in THEME_ETF_MAPPING.items():
        toks = extract_all_theme_etfs(_raw_etfs)
        clean_lbl = re.sub(r'\s+', ' ', str(_th_name).replace(',', '').strip())
        for _tok in toks:
            if _tok not in etf_label_map and clean_lbl:
                etf_label_map[_tok] = clean_lbl

    def _format_tv_bucket(etf, stks, companions_map, section_etfs):
        raw_prefix = companions_map.get(etf, [etf])
        # Omit companion ETFs that already have their own dedicated section on the same side
        prefix_etfs = [e for e in raw_prefix if e == etf or e not in section_etfs]
        items = list(prefix_etfs) + [s for s in stks if s not in prefix_etfs]
        lbl = etf_label_map.get(etf, '')
        hdr = f'###{etf} | {lbl}' if lbl else f'###{etf}'
        return hdr + ',' + ','.join(items) + ','

    lead_section_etfs = {e for e, s in leading_etf_stocks.items() if s}
    lag_section_etfs = {e for e, s in lagging_etf_stocks.items() if s}

    print('TRADINGVIEW WATCHLIST : BULLISH')
    print('###bullish_ETF,' + leading_etf_str + ',') if leading_etf_str else print('###bullish_ETF,')
    printed_lead = set()
    for etf in active_leading_etfs:
        stks = leading_etf_stocks.get(etf, [])
        if stks:
            print(_format_tv_bucket(etf, stks, leading_etf_companions, lead_section_etfs))
            printed_lead.add(etf)
    for etf, stks in leading_etf_stocks.items():
        if etf not in printed_lead and stks:
            print(_format_tv_bucket(etf, stks, leading_etf_companions, lead_section_etfs))
    if unassigned_long_stocks:
        print('###Unassigned_Long,' + ','.join(unassigned_long_stocks) + ',')
    print()
    print()

    print('TRADINGVIEW WATCHLIST : BEARISH')
    print('###bearish_ETF,' + lagging_etf_str + ',') if lagging_etf_str else print('###bearish_ETF,')
    printed_lag = set()
    for etf in active_lagging_etfs:
        stks = lagging_etf_stocks.get(etf, [])
        if stks:
            print(_format_tv_bucket(etf, stks, lagging_etf_companions, lag_section_etfs))
            printed_lag.add(etf)
    for etf, stks in lagging_etf_stocks.items():
        if etf not in printed_lag and stks:
            print(_format_tv_bucket(etf, stks, lagging_etf_companions, lag_section_etfs))
    if unassigned_short_stocks:
        print('###Unassigned_Short,' + ','.join(unassigned_short_stocks) + ',')
        if unassigned_short_conflicts:
            print()
            print('[DIVERGENCE RADAR] ###Unassigned_Short = Stage 4 breakdowns inside currently Bullish ETFs:')
            for _cetf, _ctkrs in sorted(unassigned_short_conflicts.items(), key=lambda kv: (-len(kv[1]), kv[0])):
                if _cetf == "Unmapped":
                    _tag = "(unmapped theme)"
                elif len(_ctkrs) >= 3:
                    _tag = "[!] EARLY DISTRIBUTION / ROTATION WARNING (3+ breakdowns)"
                else:
                    _tag = "(isolated breakdown)"
                print(f"  - {_cetf} ({len(_ctkrs)}): {', '.join(_ctkrs)}  {_tag}")
            print("  Legend: 1-2 = isolated blowup | 3+ in one Bullish ETF = early rotation warning (tighten long stops; watch LEADING -> DETERIORATING)")
    print()
    print()

    print('###New_Bullish_ETF,' + n_lead_etf_str + ',') if n_lead_etf_str else print('###New_Bullish_ETF,')
    print('###New_Bearish_ETF,' + n_lag_etf_str + ',') if n_lag_etf_str else print('###New_Bearish_ETF,')
    print('###Dropped_Bullish_ETF,' + d_lead_etf_str + ',') if d_lead_etf_str else print('###Dropped_Bullish_ETF,')
    print('###Dropped_Bearish_ETF,' + d_lag_etf_str + ',') if d_lag_etf_str else print('###Dropped_Bearish_ETF,')
    print()

    # --- SAVE OUTPUT FILE TO market_data/dropped_list/ ---
    try:
        dropped_dir = Path("market_data") / "dropped_list"
        dropped_dir.mkdir(parents=True, exist_ok=True)

        # Clean up legacy txt and json files
        for old_f in ["dropped_list.json", "dropped_list.txt", "dropped list.txt"]:
            old_p = dropped_dir / old_f
            if old_p.exists():
                try: old_p.unlink()
                except Exception: pass

        csv_path = dropped_dir / "dropped_history.csv"
        market_date_val = str(context.market_date)

        etf_theme_map = {}
        for m_theme, e_str in THEME_ETF_MAPPING.items():
            if pd.notna(e_str):
                for tok in str(e_str).split(","):
                    c_tok = tok.strip().upper()
                    if c_tok and c_tok not in etf_theme_map:
                        etf_theme_map[c_tok] = m_theme

        stock_lookup = {}
        if stocks is not None and not stocks.empty:
            for _, s_row in stocks.iterrows():
                tkr = str(s_row.get("Ticker", "")).replace("*", "").replace("~", "").strip().upper()
                if tkr: stock_lookup[tkr] = s_row

        new_records = []
        # Only true drops from Strong Long are recorded as "Dropped Long" in the historical ledger
        # to ensure the re-entry qualification window only measures genuine pedigree breakdown drops.
        true_strong_drops_long = sorted([t for t in deltas.get("dropped_longs", []) if t not in active_bullish_set])
        for tkr in true_strong_drops_long:
            s_data = stock_lookup.get(tkr)
            if s_data is not None:
                z_val = pd.to_numeric(s_data.get("Zacks Rank"), errors="coerce")
                z_str = str(int(z_val)) if pd.notna(z_val) else "-"
                rs_val = pd.to_numeric(s_data.get("RS_Rating"), errors="coerce")
                rs_str = str(int(rs_val)) if pd.notna(rs_val) else "-"
                s_rs = pd.to_numeric(s_data.get("Short_RS_Rating"), errors="coerce")
                s_rs_str = str(int(s_rs)) if pd.notna(s_rs) else "-"
                close_v = pd.to_numeric(s_data.get("Last Close"), errors="coerce")
                close_str = f"{float(close_v):.2f}" if pd.notna(close_v) else "-"
                vol_v = pd.to_numeric(s_data.get("Avg Volume"), errors="coerce")
                vol_str = str(int(vol_v)) if pd.notna(vol_v) else "-"
                theme_val = str(s_data.get("Mapped_Theme", "-"))
            else:
                z_str = rs_str = s_rs_str = close_str = vol_str = theme_val = "-"
            new_records.append({
                "Date": market_date_val, "Type": "Dropped Long", "Ticker": tkr, "Theme": theme_val,
                "Zacks_Rank": z_str, "RS_Rating": rs_str,
                "Short_RS_Rating": s_rs_str, "Last_Close": close_str, "Volume": vol_str
            })

        # Only true drops from Strong Short are recorded as "Dropped Short" in the historical ledger
        true_strong_drops_short = sorted([t for t in deltas.get("left_distribution", []) if t not in active_bearish_set])
        for tkr in true_strong_drops_short:
            s_data = stock_lookup.get(tkr)
            if s_data is not None:
                z_val = pd.to_numeric(s_data.get("Zacks Rank"), errors="coerce")
                z_str = str(int(z_val)) if pd.notna(z_val) else "-"
                rs_val = pd.to_numeric(s_data.get("RS_Rating"), errors="coerce")
                rs_str = str(int(rs_val)) if pd.notna(rs_val) else "-"
                s_rs = pd.to_numeric(s_data.get("Short_RS_Rating"), errors="coerce")
                s_rs_str = str(int(s_rs)) if pd.notna(s_rs) else "-"
                close_v = pd.to_numeric(s_data.get("Last Close"), errors="coerce")
                close_str = f"{float(close_v):.2f}" if pd.notna(close_v) else "-"
                vol_v = pd.to_numeric(s_data.get("Avg Volume"), errors="coerce")
                vol_str = str(int(vol_v)) if pd.notna(vol_v) else "-"
                theme_val = str(s_data.get("Mapped_Theme", "-"))
            else:
                z_str = rs_str = s_rs_str = close_str = vol_str = theme_val = "-"
            new_records.append({
                "Date": market_date_val, "Type": "Dropped Short", "Ticker": tkr, "Theme": theme_val,
                "Zacks_Rank": z_str, "RS_Rating": rs_str,
                "Short_RS_Rating": s_rs_str, "Last_Close": close_str, "Volume": vol_str
            })

        for etf_tkr in dropped_leading_etfs:
            new_records.append({
                "Date": market_date_val, "Type": "Dropped Leading ETF", "Ticker": etf_tkr,
                "Theme": etf_theme_map.get(etf_tkr, "-"), "Zacks_Rank": "-", "RS_Rating": "-",
                "Short_RS_Rating": "-", "Last_Close": "-", "Volume": "-"
            })

        for etf_tkr in dropped_lagging_etfs:
            new_records.append({
                "Date": market_date_val, "Type": "Dropped Lagging ETF", "Ticker": etf_tkr,
                "Theme": etf_theme_map.get(etf_tkr, "-"), "Zacks_Rank": "-", "RS_Rating": "-",
                "Short_RS_Rating": "-", "Last_Close": "-", "Volume": "-"
            })

        cols = ["Date", "Type", "Ticker", "Theme", "Zacks_Rank", "RS_Rating", "Short_RS_Rating", "Last_Close", "Volume"]
        new_df = pd.DataFrame(new_records, columns=cols)

        if csv_path.exists():
            try:
                existing_df = pd.read_csv(csv_path, dtype=str)
                existing_df = existing_df[existing_df["Date"] != market_date_val]
                combined_df = pd.concat([existing_df, new_df], ignore_index=True)
            except Exception:
                combined_df = new_df
        else:
            combined_df = new_df

        combined_df.to_csv(csv_path, index=False, encoding="utf-8")
        # Legacy file exports removed
        if False:
            pass
            json_data = {
            "date": str(context.market_date),
            "dropped_bullish_stocks": dropped_bullish,
            "dropped_bearish_stocks": dropped_bearish,
            "dropped_leading_etfs": dropped_leading_etfs,
            "dropped_lagging_etfs": dropped_lagging_etfs
        }
        if False: # with open json
            json.dump(json_data, f, indent=4)

        txt_lines = [
            f"###Dropped_Bullish_ETF,{d_lead_etf_str}," if d_lead_etf_str else "###Dropped_Bullish_ETF,",
            f"###Dropped_Bearish_ETF,{d_lag_etf_str}," if d_lag_etf_str else "###Dropped_Bearish_ETF,",
        ]
        txt_content = "\n".join(txt_lines) + "\n"
        if False: pass # write dropped_list.txt
        if False: pass # write dropped list.txt
    except Exception as e:
        print(f"Error saving dropped list: {e}")