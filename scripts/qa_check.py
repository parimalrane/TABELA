"""
TABELA Automated Daily Scan QA Checker (Read-Only)
===================================================
Validates the latest generated TABELA daily scan report against 12 structural
invariants (sort order, Long/Short mutual exclusion, duplicate tickers/ETFs,
1:1 header parity, duplicate theme labels, and breadth-to-watchlist coverage).

Exits with code 0 if 0 CRITICAL issues; exits with code 1 if any CRITICAL issue.
"""

import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = BASE_DIR / "market_data" / "daily_reports"


def run_qa(report_path=None):
    if report_path is None:
        reports = sorted(REPORT_DIR.rglob("*.txt")) if REPORT_DIR.exists() else []
        if not reports:
            print("QA ERROR: No daily reports found in market_data/daily_reports/")
            return 1
        report_path = reports[-1]
    else:
        report_path = Path(report_path)

    lines = report_path.read_text(encoding="utf-8", errors="replace").splitlines()
    critical = []
    minor = []

    # 1. THEME BREADTH ANALYSIS sort order & row integrity
    breadth_rows = []
    breadth_block_lines = []
    in_breadth = False
    for i, line in enumerate(lines, 1):
        if "THEME BREADTH ANALYSIS" in line:
            in_breadth = True
            continue
        if in_breadth:
            if "1. LONG UNIVERSE" in line:
                in_breadth = False
                continue
            breadth_block_lines.append(line)
            if line.startswith("======") or line.startswith("Macro Theme") or line.startswith("---") or line.startswith("Legend:"):
                continue
            if line.strip() and not line.startswith(" " * 20):
                is_bull = any(k in line for k in ("Leading", "Micro Leader"))
                is_bear = any(k in line for k in ("Lagging", "Micro Lagging"))
                has_short_tkr = "#" in line.split("]")[-1] if "]" in line else False
                breadth_rows.append((i, line.strip(), is_bull, is_bear, has_short_tkr))

    seen_bear = False
    for ln, txt, is_bull, is_bear, has_short in breadth_rows:
        if is_bear:
            seen_bear = True
        elif is_bull and seen_bear:
            critical.append(f"Breadth sort order broken (line {ln}): Bullish row after Bearish -> {txt[:70]}")
        if is_bull and has_short:
            critical.append(f"Breadth row (line {ln}) is Bullish but has #Short ticker -> {txt[:70]}")

    # 2. LONG UNIVERSE and SHORT UNIVERSE tickers
    long_tkrs, short_tkrs = [], []
    mode = None
    for line in lines:
        if "1. LONG UNIVERSE" in line:
            mode = "long"
            continue
        elif "2. SHORT UNIVERSE" in line:
            mode = "short"
            continue
        elif line.startswith("TRADINGVIEW WATCHLIST"):
            mode = None
            continue
        if mode in ("long", "short"):
            m = re.match(r"^\s*[\^~*+]*([A-Z][A-Z0-9.]{0,5})\s+\$[\d.,]+", line)
            if m:
                t = m.group(1).upper()
                if mode == "long":
                    long_tkrs.append(t)
                else:
                    short_tkrs.append(t)

    overlap_ls = set(long_tkrs) & set(short_tkrs)
    if overlap_ls:
        critical.append(f"Ticker(s) in BOTH Long and Short lists: {sorted(overlap_ls)}")
    if len(long_tkrs) != len(set(long_tkrs)):
        critical.append("Duplicate ticker(s) inside LONG UNIVERSE")
    if len(short_tkrs) != len(set(short_tkrs)):
        critical.append("Duplicate ticker(s) inside SHORT UNIVERSE")

    # 3. TradingView Bullish & Bearish sections
    tv_mode = None
    lead_hdr, lag_hdr = [], []
    bull_sections, bear_sections = [], []
    bull_tv_all, bear_tv_all = [], []

    for line in lines:
        s = line.strip()
        if s == "TRADINGVIEW WATCHLIST : BULLISH":
            tv_mode = "bull"
            continue
        elif s == "TRADINGVIEW WATCHLIST : BEARISH":
            tv_mode = "bear"
            continue
        elif s.startswith("###New_Leading_ETF") or s.startswith("======"):
            tv_mode = None
            continue
        if tv_mode and s.startswith("###"):
            parts = [p.strip() for p in s.split(",") if p.strip()]
            hdr, tkrs = parts[0], parts[1:]
            if tv_mode == "bull":
                if hdr.lower() == "###leading_etf":
                    lead_hdr = tkrs
                else:
                    bull_sections.append((hdr, tkrs))
                    bull_tv_all.extend(tkrs)
            else:
                if hdr.lower() == "###lagging_etf":
                    lag_hdr = tkrs
                else:
                    bear_sections.append((hdr, tkrs))
                    bear_tv_all.extend(tkrs)

    bull_sec_etfs = [h.replace("###", "").split("|")[0].strip() for h, _ in bull_sections if "Unassigned" not in h]
    bear_sec_etfs = [h.replace("###", "").split("|")[0].strip() for h, _ in bear_sections if "Unassigned" not in h]
    if set(lead_hdr) != set(bull_sec_etfs):
        critical.append(f"leading_ETF header mismatch vs Bullish sections: {lead_hdr} vs {bull_sec_etfs}")
    if set(lag_hdr) != set(bear_sec_etfs):
        critical.append(f"lagging_ETF header mismatch vs Bearish sections: {lag_hdr} vs {bear_sec_etfs}")

    for side, sections in (("BULLISH", bull_sections), ("BEARISH", bear_sections)):
        lbl_map = {}
        for h, _ in sections:
            if "|" in h:
                lbl = h.split("|", 1)[1].strip()
                lbl_map.setdefault(lbl, []).append(h)
        for lbl, hs in lbl_map.items():
            if len(hs) > 1:
                critical.append(f"Duplicate theme label '{lbl}' in {side} TradingView sections: {hs}")

    if len(bull_tv_all) != len(set(bull_tv_all)):
        dups = sorted({t for t in bull_tv_all if bull_tv_all.count(t) > 1})
        critical.append(f"Duplicate ticker(s) across BULLISH TV sections: {dups}")
    if len(bear_tv_all) != len(set(bear_tv_all)):
        dups = sorted({t for t in bear_tv_all if bear_tv_all.count(t) > 1})
        critical.append(f"Duplicate ticker(s) across BEARISH TV sections: {dups}")

    etf_overlap = set(lead_hdr) & set(lag_hdr)
    if etf_overlap:
        critical.append(f"ETF(s) in BOTH Bullish and Bearish headers: {sorted(etf_overlap)}")

    missing_long_tv = set(long_tkrs) - set(bull_tv_all)
    missing_short_tv = set(short_tkrs) - set(bear_tv_all)
    if missing_long_tv:
        critical.append(f"Long stock(s) missing from Bullish TV watchlist: {sorted(missing_long_tv)}")
    if missing_short_tv:
        critical.append(f"Short stock(s) missing from Bearish TV watchlist: {sorted(missing_short_tv)}")

    breadth_block = "\n".join(breadth_block_lines)
    missing_b_l = [t for t in long_tkrs if not re.search(rf"\b{re.escape(t)}\b", breadth_block)]
    missing_b_s = [t for t in short_tkrs if not re.search(rf"#{re.escape(t)}\b", breadth_block)]
    if missing_b_l:
        critical.append(f"Long stock(s) missing from Theme Breadth: {missing_b_l}")
    if missing_b_s:
        critical.append(f"Short stock(s) missing from Theme Breadth: {missing_b_s}")

    for h, tkrs in bull_sections + bear_sections:
        if "Unassigned" in h:
            minor.append(f"Unassigned stocks in TV watchlist: {h} -> {tkrs}")

    print(f"TABELA QA CHECK ({report_path.name}): Longs={len(long_tkrs)}, Shorts={len(short_tkrs)} | CRITICAL={len(critical)} | MINOR={len(minor)}")
    for c in critical:
        print(f"  [CRITICAL] {c}")
    for m in minor:
        print(f"  [MINOR]    {m}")
    return 1 if critical else 0


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    sys.exit(run_qa(arg))
