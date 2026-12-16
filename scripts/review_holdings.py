"""
TABELA Ad-Hoc Portfolio Holdings Early-Alert Review (Standalone, Read-Only)
===========================================================================
Reads `holding.txt` (`long:` and `short:` lines), cross-checks every stock/ETF
against the latest TABELA daily scan report and Zacks input feeds, and outputs:
  1. Long Holdings (2-column Ticker | Assessment, alerts sorted to top)
  2. Short Holdings (2-column Ticker | Assessment, alerts sorted to top)
  3. Portfolio Risk Alerts (Concentration, Revision Drift, Opposite-Side Flips)

Completely standalone and read-only — never modifies `holding.txt`, `config.py`,
or any TABELA history/snapshot files. Saves a copy to `market_data/portfolio_review.md`.
"""

import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import pandas as pd

from config.config import LONG_ENTRY, SHORT_ENTRY, ZACKS_TO_SPDR
from config.runtime_context import context
from scoring.scoring_engine import (
    calculate_rs_rating,
    calculate_rs_raw,
    calculate_short_rs_rating,
    calculate_short_rs_raw,
)
from themes.company_theme_engine import COMPANY_THEME
from themes.industry_theme_engine import INDUSTRY_THEME
from themes.stock_mapper import map_stock_theme
from themes.theme_translation_engine import THEME_ETF_MAPPING, THEME_TRANSLATION


HOLDING_FILE = BASE_DIR / "holding.txt"
REPORT_DIR = BASE_DIR / "market_data" / "daily_reports"
OUTPUT_MD = BASE_DIR / "market_data" / "portfolio_review.md"


def _clean_num(series):
    return pd.to_numeric(
        series.astype(str)
        .str.replace(r"[%$,+]", "", regex=True)
        .str.replace(r"^\((.+)\)$", r"-\1", regex=True)
        .str.strip(),
        errors="coerce",
    )


def _extract_etf_tokens(raw_str):
    if pd.isna(raw_str):
        return []
    text = re.sub(r"\[[^\]]+\]", "", str(raw_str))
    return [t.strip().upper() for t in text.split(",") if t.strip()]


def parse_holdings(path: Path):
    if not path.exists():
        raise FileNotFoundError(f"Holdings file not found: {path}")
    longs, shorts = [], []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        side, body = line.split(":", 1)
        side = side.strip().lower()
        tickers = []
        for tok in body.split(","):
            t = tok.strip().upper()
            if t and t not in tickers:
                tickers.append(t)
        if side == "long":
            longs.extend([t for t in tickers if t not in longs])
        elif side == "short":
            shorts.extend([t for t in tickers if t not in shorts])
    return longs, shorts


def parse_latest_daily_report():
    reports = sorted(REPORT_DIR.rglob("*.txt")) if REPORT_DIR.exists() else []
    if not reports:
        return {
            "report_date": str(context.market_date),
            "tape_read": "No daily report found (run main.bat first).",
            "sector_status": {},
            "leading_etfs": set(),
            "lagging_etfs": set(),
            "bullish_stocks": set(),
            "bearish_stocks": set(),
        }

    latest = reports[-1]
    report_date = latest.stem
    lines = latest.read_text(encoding="utf-8", errors="replace").splitlines()

    tape_read = ""
    sector_status = {}
    leading_etfs = set()
    lagging_etfs = set()
    bullish_stocks = set()
    bearish_stocks = set()

    mode = None
    sector_re = re.compile(
        r"^\s*\d+\s+.+?\s+(XL[A-Z]{1,2})\s+.*?\s+(LEADING|LAGGING|NEUTRAL|IMPROVING|DETERIORATING)\s*$"
    )

    for line in lines:
        s = line.strip()
        if s.startswith("> Tape Read:"):
            tape_read = s.replace("> Tape Read:", "").strip()

        m_sec = sector_re.match(line)
        if m_sec:
            sector_status[m_sec.group(1)] = m_sec.group(2)

        if s == "TRADINGVIEW WATCHLIST : BULLISH":
            mode = "bullish"
            continue
        elif s == "TRADINGVIEW WATCHLIST : BEARISH":
            mode = "bearish"
            continue
        elif s.startswith("###New_Leading_ETF") or s.startswith("###New_Bullish_ETF") or s.startswith("======"):
            mode = None
            continue

        if mode == "bullish" and s.startswith("###"):
            parts = [p.strip() for p in s.split(",") if p.strip()]
            if not parts:
                continue
            hdr = parts[0]
            tickers = [t.upper() for t in parts[1:]]
            if hdr.lower() in ("###leading_etf", "###long_etf", "###bullish_etf"):
                leading_etfs.update(t for t in tickers if t != "UNASSIGNED_LONG")
            else:
                for t in tickers:
                    if t not in leading_etfs:
                        bullish_stocks.add(t)
        elif mode == "bearish" and s.startswith("###"):
            parts = [p.strip() for p in s.split(",") if p.strip()]
            if not parts:
                continue
            hdr = parts[0]
            tickers = [t.upper() for t in parts[1:]]
            if hdr.lower() in ("###lagging_etf", "###short_etf", "###bearish_etf"):
                lagging_etfs.update(t for t in tickers if t != "UNASSIGNED_SHORT")
            else:
                for t in tickers:
                    if t not in lagging_etfs:
                        bearish_stocks.add(t)

    all_mapped_etfs = set()
    for v in THEME_ETF_MAPPING.values():
        all_mapped_etfs.update(_extract_etf_tokens(v))
    bullish_stocks -= all_mapped_etfs
    bearish_stocks -= all_mapped_etfs

    return {
        "report_date": report_date,
        "tape_read": tape_read or "N/A",
        "sector_status": sector_status,
        "leading_etfs": leading_etfs,
        "lagging_etfs": lagging_etfs,
        "bullish_stocks": bullish_stocks,
        "bearish_stocks": bearish_stocks,
    }


def _fmt_zd(val):
    if pd.isna(val):
        return ""
    iv = int(round(val))
    return f"+{iv}" if iv > 0 else str(iv)


def _fmt_pct(val, clamp_max=None):
    if pd.isna(val):
        return "NA"
    if clamp_max is not None:
        val = min(val, clamp_max)
    return f"{val:+.1f}%" if val > 0 else f"{val:.1f}%"


def _fmt_52h_phrase(pct_hi):
    if pd.isna(pct_hi):
        return ""
    clamped = min(pct_hi, 0.0)
    if clamped >= -0.5:
        return "at 52W High"
    return f"{clamped:.1f}% off 52W High"


def build_review_context():
    """Load latest TABELA daily report + Zacks/ETF feeds and return (report, inspect_position)."""
    report = parse_latest_daily_report()

    raw_stocks = pd.read_csv(context.stocks_file)
    raw_stocks["Ticker_Upper"] = raw_stocks["Ticker"].astype(str).str.strip().str.upper()

    ranked_stocks = raw_stocks[
        raw_stocks["Zacks Rank"].astype(str).str.startswith(("1", "2", "3", "4", "5"))
    ].copy()
    ranked_stocks = calculate_rs_raw(ranked_stocks)
    ranked_stocks = calculate_rs_rating(ranked_stocks)
    ranked_stocks = calculate_short_rs_raw(ranked_stocks)
    ranked_stocks = calculate_short_rs_rating(ranked_stocks)

    stock_map = {}
    for _, r in raw_stocks.iterrows():
        stock_map[r["Ticker_Upper"]] = r
    ranked_stock_set = set()
    for _, r in ranked_stocks.iterrows():
        stock_map[r["Ticker_Upper"]] = r
        ranked_stock_set.add(r["Ticker_Upper"])

    raw_etfs = pd.read_csv(context.etf_file)
    raw_etfs["Ticker_Upper"] = raw_etfs["Ticker"].astype(str).str.strip().str.upper()
    etf_map = {r["Ticker_Upper"]: r for _, r in raw_etfs.iterrows()}

    def _inspect_position(tkr, side):
        # Check ETF feed first (Zacks stocks.csv also includes unranked ETF rows like QQQ)
        if tkr in etf_map and tkr not in ranked_stock_set:
            r = etf_map[tkr]
            p1d = float(_clean_num(pd.Series([r.get("Performance 1D (%)")])).iloc[0]) if "Performance 1D (%)" in r else float("nan")
            p1w = float(_clean_num(pd.Series([r.get("Performance 1W (%)")])).iloc[0]) if "Performance 1W (%)" in r else float("nan")
            p1m = float(_clean_num(pd.Series([r.get("Performance 1M (%)")])).iloc[0]) if "Performance 1M (%)" in r else float("nan")
            p3m = float(_clean_num(pd.Series([r.get("Performance 3M (%)")])).iloc[0]) if "Performance 3M (%)" in r else float("nan")

            in_lead = tkr in report["leading_etfs"]
            in_lag = tkr in report["lagging_etfs"]
            perf_str = f"1D {_fmt_pct(p1d)}, 1M {_fmt_pct(p1m)}, 3M {_fmt_pct(p3m)}"

            if side == "long":
                if in_lead or (pd.notna(p1m) and p1m > 0 and pd.notna(p3m) and p3m > 0):
                    severity = 4
                    assessment = f"ALIGNED (ETF: {perf_str})"
                elif in_lag or (pd.notna(p1m) and p1m < 0 and pd.notna(p3m) and p3m < 0):
                    severity = 1
                    assessment = f"RISK — ETF downtrend ({perf_str})"
                else:
                    severity = 2
                    assessment = f"WATCH — ETF mixed ({perf_str})"
            else:
                if in_lag or (pd.notna(p1m) and p1m < 0 and pd.notna(p3m) and p3m < 0):
                    severity = 4
                    assessment = f"ALIGNED (Index Hedge: {perf_str})"
                elif in_lead or (pd.notna(p1m) and p1m > 0 and pd.notna(p3m) and p3m > 0):
                    severity = 1
                    assessment = f"SQUEEZE RISK — ETF uptrend ({perf_str})"
                else:
                    severity = 2
                    assessment = f"WATCH — ETF mixed ({perf_str})"

            return {
                "Ticker": tkr,
                "Kind": "ETF",
                "Theme": "Index / ETF",
                "Sector": "ETF",
                "Sec_Status": "-",
                "Beta_Num": float("nan"),
                "ZD_Num": float("nan"),
                "Severity": severity,
                "Assessment": assessment,
            }

        if tkr in stock_map:
            r = stock_map[tkr]
            px = float(_clean_num(pd.Series([r.get("Last Close")])).iloc[0])
            hi = float(_clean_num(pd.Series([r.get("52 Week High")])).iloc[0]) if "52 Week High" in r else float("nan")
            lo = float(_clean_num(pd.Series([r.get("52 Week Low")])).iloc[0]) if "52 Week Low" in r else float("nan")
            vol = float(_clean_num(pd.Series([r.get("Avg Volume")])).iloc[0]) if "Avg Volume" in r else float("nan")
            beta = float(_clean_num(pd.Series([r.get("Beta")])).iloc[0]) if "Beta" in r else float("nan")
            rng = float(_clean_num(pd.Series([r.get("Price as a % of 52 Wk H-L Range")])).iloc[0]) if "Price as a % of 52 Wk H-L Range" in r else float("nan")
            if pd.isna(rng) and pd.notna(px) and pd.notna(hi) and pd.notna(lo) and hi > lo:
                rng = max(0.0, min(100.0, (px - lo) / (hi - lo) * 100.0))

            pct_hi = ((px - hi) / hi * 100.0) if (pd.notna(px) and pd.notna(hi) and hi > 0) else float("nan")
            p1w_stk = (
                float(_clean_num(pd.Series([r.get("% Price Change (1 Week)")])).iloc[0])
                if "% Price Change (1 Week)" in r
                else float("nan")
            )
            z_raw = _clean_num(pd.Series([r.get("Zacks Rank")])).iloc[0]
            z_val = int(z_raw) if pd.notna(z_raw) else 0
            zd_val = (
                float(_clean_num(pd.Series([r.get("Zacks Rank Change Indicator")])).iloc[0])
                if "Zacks Rank Change Indicator" in r
                else float("nan")
            )
            rs_val = float(r["RS_Rating"]) if "RS_Rating" in r and pd.notna(r["RS_Rating"]) else float("nan")
            srs_val = float(r["Short_RS_Rating"]) if "Short_RS_Rating" in r and pd.notna(r["Short_RS_Rating"]) else float("nan")

            ind_key = str(r.get("Industry", "")).strip().lower()
            if tkr in COMPANY_THEME:
                m_theme = COMPANY_THEME[tkr]
            elif ind_key in INDUSTRY_THEME:
                m_theme = INDUSTRY_THEME[ind_key]
            else:
                m_theme = map_stock_theme(r.get("Industry", ""), r.get("Sector", ""))
            etf_theme = THEME_TRANSLATION.get(m_theme, m_theme)
            theme_etfs = _extract_etf_tokens(THEME_ETF_MAPPING.get(m_theme) or THEME_ETF_MAPPING.get(etf_theme))

            spdr = ZACKS_TO_SPDR.get(str(r.get("Sector", "")).strip(), "N/A")
            sec_status = report["sector_status"].get(spdr, "N/A")

            on_bull = tkr in report["bullish_stocks"]
            on_bear = tkr in report["bearish_stocks"]
            theme_is_lead = any(e in report["leading_etfs"] for e in theme_etfs)
            theme_is_lag = any(e in report["lagging_etfs"] for e in theme_etfs)

            zd_str = f" ({_fmt_zd(zd_val)})" if pd.notna(zd_val) else ""
            z_ctx = f"Zacks {z_val}{zd_str}" if z_val else "Unranked"
            sec_ctx = f"{spdr} {sec_status}" if sec_status not in ("N/A", "-") else spdr
            hi_ctx = _fmt_52h_phrase(pct_hi)
            score_ctx = (
                f"RS {rs_val:.0f}" if (side == "long" and pd.notna(rs_val))
                else (f"Sh_RS {srs_val:.0f}" if (side == "short" and pd.notna(srs_val)) else "")
            )
            context_parts = [p for p in [m_theme, sec_ctx, z_ctx, score_ctx, hi_ctx] if p]
            context_str = ", ".join(context_parts)

            if side == "long":
                if on_bull:
                    notes = []
                    if pd.notna(zd_val) and zd_val < 0:
                        notes.append(f"Zacks slipped ({_fmt_zd(zd_val)})")
                    if pd.notna(p1w_stk) and p1w_stk <= -12.0:
                        notes.append(f"sharp 1W drop ({p1w_stk:.1f}%)")
                    if sec_status == "LAGGING":
                        notes.append(f"{spdr} LAGGING, sub-ETF override")
                    if notes:
                        severity = 3
                        assessment = f"ALIGNED (note: {'; '.join(notes)})"
                    else:
                        severity = 4
                        assessment = "ALIGNED"
                elif on_bear:
                    severity = 0
                    assessment = f"RISK (FLIPPED) — On TABELA Bearish list | {context_str}"
                else:
                    issues = []
                    if z_val in (4, 5):
                        issues.append(f"Zacks {z_val} (Sell)")
                    elif z_val == 3:
                        if pd.notna(zd_val) and zd_val < 0:
                            issues.append(f"Zacks 3 negative revision ({_fmt_zd(zd_val)})")
                        if pd.notna(rs_val) and rs_val < LONG_ENTRY.get("ZACKS_3_ALLOWED_MIN_RS", 95.0):
                            issues.append(f"Zacks 3 RS {rs_val:.0f} (below 95)")
                    elif z_val == 0:
                        issues.append("Unranked in Zacks")
                    if pd.notna(rs_val) and rs_val < LONG_ENTRY.get("MIN_RS", 50.0):
                        issues.append(f"RS {rs_val:.0f} (below 50)")
                    if pd.notna(rng) and rng < LONG_ENTRY.get("MIN_52W_RANGE", 50.0):
                        issues.append(f"52W Range {rng:.0f}% (below 50%)")
                    if pd.notna(px) and px < LONG_ENTRY.get("MIN_PRICE", 10.0):
                        issues.append(f"Price ${px:.2f} (below $10)")
                    dvol = (px * vol) if (pd.notna(px) and pd.notna(vol)) else 0.0
                    min_v = LONG_ENTRY.get("MIN_VOLUME", 1_000_000)
                    alt_v = LONG_ENTRY.get("ALT_MIN_VOLUME", 500_000)
                    alt_dv = LONG_ENTRY.get("ALT_MIN_DOLLAR_VOL", 50_000_000)
                    if pd.notna(vol) and not (vol >= min_v or (vol >= alt_v and dvol >= alt_dv)):
                        issues.append(f"Volume {vol/1e6:.2f}M (below 1M / $50M)")
                    beta_bypass = LONG_ENTRY.get("BETA_BYPASS_MIN_RS")
                    beta_bypassed = (beta_bypass is not None and pd.notna(rs_val) and rs_val >= float(beta_bypass))
                    if pd.notna(beta) and beta < LONG_ENTRY.get("MIN_BETA", 0.8) and not beta_bypassed:
                        issues.append(f"Beta {beta:.2f} (below 0.8)")
                    if pd.notna(p1w_stk) and p1w_stk <= -12.0:
                        issues.append(f"sharp 1W drop ({p1w_stk:.1f}%)")
                    if theme_is_lag:
                        issues.append("Theme is LAGGING")
                    elif not theme_is_lead:
                        issues.append("Theme not Leading")
                    if sec_status == "LAGGING" and not theme_is_lead:
                        issues.append(f"{spdr} LAGGING")

                    is_risk = (
                        (z_val in (4, 5))
                        or theme_is_lag
                        or (pd.notna(rng) and rng < 40.0)
                        or (pd.notna(p1w_stk) and p1w_stk <= -15.0)
                        or (z_val == 0 and pd.notna(pct_hi) and pct_hi <= -30.0)
                    )
                    severity = 1 if is_risk else 2
                    tag = "RISK" if is_risk else "WATCH"
                    issue_str = "; ".join(issues) if issues else "Not on Bullish list"
                    assessment = f"{tag} — {issue_str} | {context_str}"

            else:  # short
                if on_bear:
                    notes = []
                    if pd.notna(zd_val) and zd_val > 0:
                        notes.append(f"Zacks upgraded ({_fmt_zd(zd_val)})")
                    if pd.notna(p1w_stk) and p1w_stk >= 15.0:
                        notes.append(f"sharp 1W squeeze ({p1w_stk:+.1f}%)")
                    if sec_status == "LEADING":
                        notes.append(f"{spdr} LEADING, sub-ETF override")
                    if notes:
                        severity = 3
                        assessment = f"ALIGNED (note: {'; '.join(notes)})"
                    else:
                        severity = 4
                        assessment = "ALIGNED"
                elif on_bull:
                    severity = 0
                    assessment = f"SQUEEZE (FLIPPED) — On TABELA Bullish list | {context_str}"
                else:
                    issues = []
                    if z_val in (1, 2):
                        issues.append(f"Zacks {z_val} (Buy)")
                    elif z_val == 3:
                        if pd.notna(zd_val) and zd_val > 0:
                            issues.append(f"Zacks 3 positive revision ({_fmt_zd(zd_val)})")
                        if pd.notna(srs_val) and srs_val > SHORT_ENTRY.get("ZACKS_3_MAX_SHORT_RS", 25.0) and (pd.isna(pct_hi) or pct_hi > -30.0):
                            issues.append(f"Zacks 3 Sh_RS {srs_val:.0f} (above 25) & above -30% off High")
                    elif z_val == 0:
                        issues.append("Unranked in Zacks")
                    if pd.notna(px) and px < SHORT_ENTRY.get("MIN_PRICE", 10.0):
                        issues.append(f"Price ${px:.2f} (below $10)")
                    if pd.notna(vol) and vol < SHORT_ENTRY.get("MIN_VOLUME", 1_000_000):
                        issues.append(f"Volume {vol/1e6:.2f}M (below 1M)")
                    if pd.notna(beta) and beta < SHORT_ENTRY.get("MIN_BETA", 0.8):
                        issues.append(f"Beta {beta:.2f} (below 0.8)")
                    if pd.notna(pct_hi) and pct_hi >= -10.0:
                        issues.append(f"near 52W High ({pct_hi:.1f}%)")
                    if pd.notna(p1w_stk) and p1w_stk >= 15.0:
                        issues.append(f"sharp 1W squeeze ({p1w_stk:+.1f}%)")
                    if theme_is_lead:
                        issues.append("Theme is LEADING")
                    elif not theme_is_lag:
                        issues.append("Theme not Lagging")
                    if sec_status == "LEADING" and not theme_is_lag:
                        issues.append(f"{spdr} LEADING")

                    is_squeeze = (
                        (z_val in (1, 2))
                        or theme_is_lead
                        or (pd.notna(zd_val) and zd_val > 0)
                        or (pd.notna(pct_hi) and pct_hi >= -10.0)
                        or (pd.notna(p1w_stk) and p1w_stk >= 15.0)
                    )
                    severity = 1 if is_squeeze else 2
                    tag = "SQUEEZE RISK" if is_squeeze else "WATCH"
                    issue_str = "; ".join(issues) if issues else "Not on Bearish list"
                    assessment = f"{tag} — {issue_str} | {context_str}"

            return {
                "Ticker": tkr,
                "Kind": "Stock",
                "Theme": m_theme,
                "Sector": spdr,
                "Sec_Status": sec_status,
                "Beta_Num": beta,
                "ZD_Num": zd_val,
                "Severity": severity,
                "Assessment": assessment,
            }

        return {
            "Ticker": tkr,
            "Kind": "Unknown",
            "Theme": "Unknown",
            "Sector": "N/A",
            "Sec_Status": "N/A",
            "Beta_Num": float("nan"),
            "ZD_Num": float("nan"),
            "Severity": 1,
            "Assessment": "NOT FOUND — Ticker absent from latest Zacks stock/ETF feed",
        }

    return report, _inspect_position


def evaluate_portfolio():
    long_tickers, short_tickers = parse_holdings(HOLDING_FILE)
    report, _inspect_position = build_review_context()

    long_rows = sorted([_inspect_position(t, "long") for t in long_tickers], key=lambda r: r["Severity"])
    short_rows = sorted([_inspect_position(t, "short") for t in short_tickers], key=lambda r: r["Severity"])

    # =========================================================================
    # PORTFOLIO RISK ALERTS
    # =========================================================================
    alerts = []

    # 0A. Stale daily report check
    if str(report["report_date"]) != str(context.market_date):
        alerts.append(
            f"STALE SCAN REPORT: Latest report is {report['report_date']} vs Zacks feed {context.market_date} — run main.bat first!"
        )

    # 0B. Duplicate ticker on both Long and Short sides
    both_sides = sorted(set(long_tickers) & set(short_tickers))
    if both_sides:
        alerts.append(f"HOLDING CONFLICT: {', '.join(both_sides)} listed in BOTH long and short in holding.txt")

    # 0C. Macro Tape vs Book Tilt mismatch
    tape_lower = str(report["tape_read"]).lower()
    if ("broad risk-off" in tape_lower or "capitulation" in tape_lower) and len(long_rows) >= 3 and len(short_rows) == 0:
        alerts.append(f"TAPE MISMATCH: Book is 100% Long ({len(long_rows)}/0) in a {report['tape_read'].split('—')[0].strip()} tape")
    elif ("aligned bullish" in tape_lower or "broad thrust" in tape_lower) and len(short_rows) > len(long_rows):
        alerts.append(f"TAPE MISMATCH: Net Short ({len(long_rows)} Long / {len(short_rows)} Short) in an {report['tape_read'].split('—')[0].strip()} tape")

    def _check_concentration(rows, label):
        stock_rows = [r for r in rows if r["Kind"] == "Stock"]
        n = len(stock_rows)
        if n < 3:
            return
        sec_counts, thm_counts = {}, {}
        for r in stock_rows:
            sec_counts[r["Sector"]] = sec_counts.get(r["Sector"], []) + [r["Ticker"]]
            thm_counts[r["Theme"]] = thm_counts.get(r["Theme"], []) + [r["Ticker"]]
        for sec, tkrs in sorted(sec_counts.items(), key=lambda kv: -len(kv[1])):
            pct = len(tkrs) / n * 100.0
            if pct >= 40.0 and sec != "N/A":
                alerts.append(f"CONCENTRATION ({label}): Sector {sec} holds {len(tkrs)}/{n} ({pct:.0f}%) — {', '.join(tkrs)}")
        for thm, tkrs in sorted(thm_counts.items(), key=lambda kv: -len(kv[1])):
            pct = len(tkrs) / n * 100.0
            if pct >= 40.0:
                alerts.append(f"CONCENTRATION ({label}): Theme {thm} holds {len(tkrs)}/{n} ({pct:.0f}%) — {', '.join(tkrs)}")

    _check_concentration(long_rows, "LONG")
    _check_concentration(short_rows, "SHORT")

    # 1. Book Mix summary line (Long/Short % + Long Sector distribution)
    total_pos = len(long_rows) + len(short_rows)
    if total_pos > 0:
        l_pct = len(long_rows) / total_pos * 100.0
        s_pct = len(short_rows) / total_pos * 100.0
        l_stocks = [r for r in long_rows if r["Kind"] == "Stock"]
        l_sec_map = {}
        for r in l_stocks:
            l_sec_map[r["Sector"]] = l_sec_map.get(r["Sector"], 0) + 1
        sec_mix = ", ".join(
            f"{sec} {cnt / len(l_stocks) * 100:.0f}%"
            for sec, cnt in sorted(l_sec_map.items(), key=lambda kv: (-kv[1], kv[0]))
        ) if l_stocks else "none"
        book_mix_line = f"{l_pct:.0f}% Long / {s_pct:.0f}% Short  |  Long Sectors: {sec_mix}"
    else:
        book_mix_line = "Empty book"

    # 2. Upstream Sector Exposure (>= 40% of Longs in LAGGING/DETERIORATING, or Shorts in LEADING/IMPROVING)
    l_stocks = [r for r in long_rows if r["Kind"] == "Stock"]
    if len(l_stocks) >= 3:
        upstream_l = [r["Ticker"] for r in l_stocks if r["Sec_Status"] in ("LAGGING", "DETERIORATING")]
        if len(upstream_l) / len(l_stocks) >= 0.40:
            alerts.append(
                f"UPSTREAM SECTORS (LONG): {len(upstream_l)}/{len(l_stocks)} ({len(upstream_l)/len(l_stocks)*100:.0f}%) "
                f"in LAGGING/DETERIORATING sectors — {', '.join(upstream_l)}"
            )
    s_stocks = [r for r in short_rows if r["Kind"] == "Stock"]
    if len(s_stocks) >= 2:
        upstream_s = [r["Ticker"] for r in s_stocks if r["Sec_Status"] in ("LEADING", "IMPROVING")]
        if len(upstream_s) / len(s_stocks) >= 0.40:
            alerts.append(
                f"UPSTREAM SECTORS (SHORT): {len(upstream_s)}/{len(s_stocks)} ({len(upstream_s)/len(s_stocks)*100:.0f}%) "
                f"in LEADING/IMPROVING sectors — {', '.join(upstream_s)}"
            )

    # 3. High-Beta Short Asymmetry (any Short Beta >= 2.0 or Avg Short Beta > 1.5x Avg Long Beta)
    l_betas = [r["Beta_Num"] for r in l_stocks if pd.notna(r["Beta_Num"])]
    s_betas = [r["Beta_Num"] for r in s_stocks if pd.notna(r["Beta_Num"])]
    high_beta_shorts = [f"{r['Ticker']} ({r['Beta_Num']:.2f})" for r in s_stocks if pd.notna(r["Beta_Num"]) and r["Beta_Num"] >= 2.0]
    if high_beta_shorts:
        alerts.append(f"HIGH-BETA SHORT: Squeeze volatility risk on {', '.join(high_beta_shorts)} (Beta >= 2.0)")
    elif l_betas and s_betas:
        avg_lb = sum(l_betas) / len(l_betas)
        avg_sb = sum(s_betas) / len(s_betas)
        if avg_lb > 0 and avg_sb > avg_lb * 1.5:
            alerts.append(f"BETA ASYMMETRY: Avg Short Beta ({avg_sb:.2f}) > 1.5x Avg Long Beta ({avg_lb:.2f})")

    for r in long_rows:
        if r["Severity"] <= 1:
            alerts.append(f"HIGH RISK (LONG): {r['Ticker']} — {r['Assessment']}")
        elif pd.notna(r["ZD_Num"]) and r["ZD_Num"] < 0:
            alerts.append(f"REVISION DRIFT (LONG): {r['Ticker']} has negative 1M Zacks revision ({_fmt_zd(r['ZD_Num'])})")
    for r in short_rows:
        if r["Severity"] <= 1:
            alerts.append(f"HIGH RISK (SHORT): {r['Ticker']} — {r['Assessment']}")
        elif pd.notna(r["ZD_Num"]) and r["ZD_Num"] > 0:
            alerts.append(f"REVISION DRIFT (SHORT): {r['Ticker']} has positive 1M Zacks revision ({_fmt_zd(r['ZD_Num'])})")

    # =========================================================================
    # FORMAT TERMINAL & MARKDOWN OUTPUT (2 COLUMNS ONLY: Ticker | Assessment)
    # =========================================================================
    long_aligned = sum(1 for r in long_rows if r["Severity"] >= 3)
    short_aligned = sum(1 for r in short_rows if r["Severity"] >= 3)

    lines_out = []
    lines_out.append("=" * 104)
    lines_out.append(
        f"TABELA PORTFOLIO EARLY-ALERT REVIEW  |  {report['report_date']}  |  "
        f"LONG {long_aligned}/{len(long_rows)} ALIGNED  |  SHORT {short_aligned}/{len(short_rows)} ALIGNED"
    )
    lines_out.append(f"Tape Read: {report['tape_read']}")
    lines_out.append("=" * 104)

    def _render_section(title, rows):
        lines_out.append(f"\n[{title}] ({len(rows)} positions)")
        lines_out.append(f"  {'Ticker':<8} Assessment")
        lines_out.append("  " + "-" * 100)
        if not rows:
            lines_out.append("  (none)")
            return
        for r in rows:
            lines_out.append(f"  {r['Ticker']:<8} {r['Assessment']}")

    _render_section("1. LONG HOLDINGS", long_rows)
    _render_section("2. SHORT HOLDINGS", short_rows)

    lines_out.append("\n[3. PORTFOLIO RISK ALERTS]")
    lines_out.append(f"  Book Mix: {book_mix_line}")
    if alerts:
        for a in alerts:
            lines_out.append(f"  ! {a}")
    else:
        lines_out.append("  All clear — no concentration, upstream-sector, beta, or drift alerts.")

    lines_out.append("\n" + "=" * 104)
    lines_out.append(f"Saved Markdown copy -> {OUTPUT_MD}")
    lines_out.append("=" * 104)

    terminal_text = "\n".join(lines_out)

    def _md_tbl(rows):
        if not rows:
            return "_None._\n"
        out = ["| Ticker | Assessment |", "| --- | --- |"]
        for r in rows:
            out.append(f"| {r['Ticker']} | {r['Assessment'].replace('|', '/')} |")
        return "\n".join(out) + "\n"

    md_alerts = "\n".join(f"- {a}" for a in alerts) if alerts else "- All clear — no concentration, revision-drift, or opposite-side alerts."
    md_text = (
        f"# TABELA Portfolio Early-Alert Review (`{report['report_date']}`)\n"
        f"**Alignment:** Long `{long_aligned}/{len(long_rows)}` | Short `{short_aligned}/{len(short_rows)}`\n"
        f"**Book Mix:** {book_mix_line}\n"
        f"**Tape Read:** {report['tape_read']}\n\n"
        f"## 1. Long Holdings\n{_md_tbl(long_rows)}\n"
        f"## 2. Short Holdings\n{_md_tbl(short_rows)}\n"
        f"## 3. Portfolio Risk Alerts\n{md_alerts}\n"
    )
    OUTPUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_MD.write_text(md_text, encoding="utf-8")

    try:
        print(terminal_text)
    except UnicodeEncodeError:
        print(terminal_text.encode("ascii", "replace").decode("ascii"))


if __name__ == "__main__":
    evaluate_portfolio()
