"""
TABELA Mapping Audit Generator (Read-Only, LLM-Agnostic)
========================================================
Generates a single self-contained Markdown report (`market_data/mapping_audit.md`)
surfacing objective, raw gaps across all 4 TABELA mapping layers:
  1. Themes & ETFs  (data/theme_etf_mapping.csv, data/macro_theme_mapping.csv)
  2. Industries     (data/industry_theme_mapping.csv)
  3. Stocks & IPOs  (data/stock_theme_mapping.csv, data/unclassified_overrides.csv)

Zero hardcoded Wall Street narrative logic — designed to be pasted into ANY LLM
(ChatGPT, Claude, Gemini, Perplexity, Grok, or a coding agent) for human-reviewed
mapping updates. NEVER modifies any CSV file.
"""

import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import pandas as pd

from config.runtime_context import context
from scoring.etf_filter import filter_institutional_etfs, filter_valid_etfs
from scoring.scoring_engine import calculate_rs_raw, calculate_rs_rating
from themes.company_theme_engine import COMPANY_THEME
from themes.industry_theme_engine import INDUSTRY_THEME
from themes.stock_mapper import map_stock_theme
from themes.theme_translation_engine import THEME_ETF_MAPPING, THEME_TRANSLATION


DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = BASE_DIR / "market_data" / "mapping_audit.md"

SPDR_SECTORS = {"XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLC", "XLRE", "SPY", "QQQ", "IWM", "DIA"}


def _clean_num(series):
    return pd.to_numeric(
        series.astype(str)
        .str.replace(r"[%$,]", "", regex=True)
        .str.replace(r"^\((.+)\)$", r"-\1", regex=True)
        .str.strip(),
        errors="coerce",
    )


def _extract_etf_tokens(raw_str):
    if pd.isna(raw_str):
        return []
    text = str(raw_str)
    # Remove leading [XLK] bracket token
    text = re.sub(r"\[[^\]]+\]", "", text)
    return [tok.strip().upper() for tok in text.split(",") if tok.strip()]


def _md_table(headers, rows):
    if not rows:
        return "_None found._\n"
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for r in rows:
        safe = [str(v).replace("|", "/").replace("\n", " ").strip() for v in r]
        lines.append("| " + " | ".join(safe) + " |")
    return "\n".join(lines) + "\n"


def _fmt_pct(val):
    if pd.isna(val):
        return "N/A"
    return f"{val:+.1f}%"


def _fmt_vol(val):
    if pd.isna(val):
        return "N/A"
    if val >= 1_000_000:
        return f"{val / 1_000_000:.2f}M"
    if val >= 1_000:
        return f"{val / 1_000:.0f}K"
    return f"{val:.0f}"


def _fmt_price(val):
    if pd.isna(val):
        return "N/A"
    return f"${val:.2f}"


def run_audit():
    market_date = context.market_date
    stocks_path = Path(context.stocks_file)
    etf_path = Path(context.etf_file)

    if not stocks_path.exists():
        raise FileNotFoundError(f"Stocks CSV not found: {stocks_path}")
    if not etf_path.exists():
        raise FileNotFoundError(f"ETF CSV not found: {etf_path}")

    # Load mapping CSVs
    theme_etf_df = pd.read_csv(DATA_DIR / "theme_etf_mapping.csv")
    macro_df = pd.read_csv(DATA_DIR / "macro_theme_mapping.csv")
    industry_df = pd.read_csv(DATA_DIR / "industry_theme_mapping.csv")
    stock_df = pd.read_csv(DATA_DIR / "stock_theme_mapping.csv")
    overrides_path = DATA_DIR / "unclassified_overrides.csv"
    overrides_df = pd.read_csv(overrides_path) if overrides_path.exists() else pd.DataFrame(columns=["Ticker", "Theme"])

    # Load raw market feeds (read-only)
    raw_etfs = pd.read_csv(etf_path)
    raw_etfs["Ticker_Upper"] = raw_etfs["Ticker"].astype(str).str.strip().str.upper()

    raw_stocks = pd.read_csv(stocks_path)
    raw_stocks["Ticker_Upper"] = raw_stocks["Ticker"].astype(str).str.strip().str.upper()
    raw_stocks["_price"] = _clean_num(raw_stocks["Last Close"]) if "Last Close" in raw_stocks.columns else pd.Series(float("nan"), index=raw_stocks.index)
    raw_stocks["_vol"] = _clean_num(raw_stocks["Avg Volume"]) if "Avg Volume" in raw_stocks.columns else pd.Series(float("nan"), index=raw_stocks.index)
    raw_stocks["_beta"] = _clean_num(raw_stocks["Beta"]) if "Beta" in raw_stocks.columns else pd.Series(float("nan"), index=raw_stocks.index)

    # Compute RS on ranked stocks
    ranked_stocks = raw_stocks[
        raw_stocks["Zacks Rank"].astype(str).str.startswith(("1", "2", "3", "4", "5"))
    ].copy()
    try:
        ranked_stocks = calculate_rs_raw(ranked_stocks)
        ranked_stocks = calculate_rs_rating(ranked_stocks)
    except Exception:
        ranked_stocks["RS_Rating"] = float("nan")

    # Map each stock using TABELA's exact 3-tier resolution
    mapped_themes = []
    map_sources = []
    for _, row in ranked_stocks.iterrows():
        tkr = row["Ticker_Upper"]
        ind_key = str(row.get("Industry", "")).strip().lower()
        if tkr in COMPANY_THEME:
            mapped_themes.append(COMPANY_THEME[tkr])
            map_sources.append("stock_csv")
        elif ind_key in INDUSTRY_THEME:
            mapped_themes.append(INDUSTRY_THEME[ind_key])
            map_sources.append("industry_csv")
        else:
            mapped_themes.append(map_stock_theme(row.get("Industry", ""), row.get("Sector", "")))
            map_sources.append("fallback_mapper")
    ranked_stocks["_mapped_theme"] = mapped_themes
    ranked_stocks["_map_source"] = map_sources
    ranked_stocks["_etf_theme"] = ranked_stocks["_mapped_theme"].map(lambda t: THEME_TRANSLATION.get(t, t))

    # =========================================================================
    # LAYER 1: THEMES & ETFs
    # =========================================================================
    all_etf_tickers_in_feed = set(raw_etfs["Ticker_Upper"].dropna())
    mapped_etf_tokens = set()
    missing_etf_rows = []
    for _, row in theme_etf_df.iterrows():
        theme = str(row["Theme"]).strip()
        toks = _extract_etf_tokens(row["Top_ETFs"])
        for tok in toks:
            mapped_etf_tokens.add(tok)
            if tok not in all_etf_tickers_in_feed:
                missing_etf_rows.append([theme, tok, row["Top_ETFs"]])

    # Unmapped institutional ETFs
    try:
        valid_etfs = filter_valid_etfs(raw_etfs.copy())
        inst_etfs = filter_institutional_etfs(valid_etfs)
    except Exception:
        inst_etfs = raw_etfs.copy()

    inst_etfs["Ticker_Upper"] = inst_etfs["Ticker"].astype(str).str.strip().str.upper()
    name_col = next((c for c in ["Company Name", "ETF Name", "Name"] if c in inst_etfs.columns), None)
    perf_1m_col = next((c for c in ["Performance 1M (%)", "1 Month Performance (%)", "1 Month % Change", "1M %"] if c in inst_etfs.columns), None)
    perf_3m_col = next((c for c in ["Performance 3M (%)", "3 Month Performance (%)", "3 Month % Change", "3M %"] if c in inst_etfs.columns), None)
    aum_col = next((c for c in ["Market Value (mil)", "AUM", "Avg Volume", "Volume"] if c in inst_etfs.columns), None)

    inst_etfs["_1m"] = _clean_num(inst_etfs[perf_1m_col]) if perf_1m_col else float("nan")
    inst_etfs["_3m"] = _clean_num(inst_etfs[perf_3m_col]) if perf_3m_col else float("nan")
    inst_etfs["_aum"] = _clean_num(inst_etfs[aum_col]) if aum_col else float("nan")
    inst_etfs["_mom"] = inst_etfs["_1m"].fillna(0) + inst_etfs["_3m"].fillna(0)

    unmapped_etfs = inst_etfs[
        (~inst_etfs["Ticker_Upper"].isin(mapped_etf_tokens))
        & (~inst_etfs["Ticker_Upper"].isin(SPDR_SECTORS))
    ].copy()

    top_mom_etfs = unmapped_etfs.sort_values("_mom", ascending=False).head(25)
    bot_mom_etfs = unmapped_etfs.sort_values("_mom", ascending=True).head(15)
    top_aum_etfs = unmapped_etfs.sort_values("_aum", ascending=False).head(15)
    combined_unmapped = pd.concat([top_mom_etfs, bot_mom_etfs, top_aum_etfs]).drop_duplicates(subset=["Ticker_Upper"])
    combined_unmapped = combined_unmapped.sort_values("_mom", ascending=False)

    def _fmt_aum(val):
        if pd.isna(val):
            return "N/A"
        if val >= 1_000:
            return f"${val / 1_000:.1f}B"
        return f"${val:.0f}M"

    unmapped_etf_rows = [
        [
            r["Ticker_Upper"],
            str(r[name_col])[:55] if name_col and pd.notna(r.get(name_col)) else "",
            _fmt_pct(r["_1m"]),
            _fmt_pct(r["_3m"]),
            _fmt_aum(r["_aum"]),
        ]
        for _, r in combined_unmapped.iterrows()
    ]

    # 1C. Themes across ALL mapping files whose final ETF_Theme has no row in theme_etf_mapping.csv
    known_etf_themes = set(THEME_ETF_MAPPING.keys())
    themes_without_etf = []
    seen_orphan = set()
    source_sets = [
        ("macro_theme_mapping.csv", set(macro_df["Benchmark_ETF_Theme"].dropna().astype(str).str.strip())),
        ("industry_theme_mapping.csv", set(industry_df["Theme"].dropna().astype(str).str.strip().map(lambda t: THEME_TRANSLATION.get(t, t)))),
        ("stock_theme_mapping.csv", set(stock_df["Theme"].dropna().astype(str).str.strip().map(lambda t: THEME_TRANSLATION.get(t, t)))),
    ]
    for src_name, t_set in source_sets:
        for t in sorted(t_set):
            if t and t != "Unclassified" and t not in known_etf_themes and (t, src_name) not in seen_orphan:
                seen_orphan.add((t, src_name))
                cnt = int((ranked_stocks["_etf_theme"] == t).sum())
                themes_without_etf.append([t, src_name, cnt])

    # 1E. ETF Collision Check (ETFs shared across multiple distinct themes in theme_etf_mapping.csv)
    etf_to_themes = {}
    for _, row in theme_etf_df.iterrows():
        thm = str(row["Theme"]).strip()
        for tok in _extract_etf_tokens(row["Top_ETFs"]):
            etf_to_themes.setdefault(tok, []).append(thm)
    etf_collision_rows = [
        [tok, len(thms), ", ".join(thms)]
        for tok, thms in sorted(etf_to_themes.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        if len(thms) > 1
    ]
    macro_by_parent = {}
    for _, r in macro_df.iterrows():
        nt = str(r["Narrative_Theme"]).strip()
        bt = str(r["Benchmark_ETF_Theme"]).strip()
        if nt and bt:
            macro_by_parent.setdefault(bt, []).append(nt)
    macro_rollup_rows = [
        [bt, len(nts), ", ".join(nts)]
        for bt, nts in sorted(macro_by_parent.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    ]

    # =========================================================================
    # LAYER 2: INDUSTRIES
    # =========================================================================
    industry_csv_keys = set(industry_df["Industry"].dropna().astype(str).str.strip().str.lower())
    unmapped_ind_df = ranked_stocks[
        (~ranked_stocks["Industry"].astype(str).str.strip().str.lower().isin(industry_csv_keys))
        & (ranked_stocks["_mapped_theme"] == "Unclassified")
    ]
    unmapped_ind_rows = []
    if not unmapped_ind_df.empty:
        for ind, grp in unmapped_ind_df.groupby("Industry"):
            grp_sorted = grp.sort_values("RS_Rating", ascending=False)
            top_tkrs = ", ".join(grp_sorted["Ticker_Upper"].head(5).tolist())
            liq_cnt = int(((grp["_vol"] >= 500_000) & (grp["_price"] >= 10.0)).sum())
            unmapped_ind_rows.append([str(ind), len(grp), liq_cnt, top_tkrs])
        unmapped_ind_rows.sort(key=lambda x: (-x[2], -x[1]))

    low_med_ind_rows = []
    if "Confidence" in industry_df.columns:
        lm = industry_df[industry_df["Confidence"].astype(str).str.upper().isin(["LOW", "MEDIUM"])]
        for _, r in lm.iterrows():
            low_med_ind_rows.append([
                r["Industry"],
                r["Theme"],
                r["Confidence"],
                r.get("Last_Reviewed", ""),
            ])

    # 2C. Full Industry -> Theme Rollup (all rows grouped by Theme for drift review)
    ind_by_theme = {}
    for _, r in industry_df.iterrows():
        ind_name = str(r["Industry"]).strip()
        thm_name = str(r["Theme"]).strip()
        if ind_name and thm_name:
            ind_by_theme.setdefault(thm_name, []).append(ind_name)
    ind_rollup_rows = [
        [thm, len(inds), "; ".join(inds)]
        for thm, inds in sorted(ind_by_theme.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    ]

    # =========================================================================
    # LAYER 3: STOCKS & NEW IPOs
    # =========================================================================
    company_col = next((c for c in ["Company Name", "Name"] if c in ranked_stocks.columns), None)

    # 3A. Potential New IPOs (missing Beta, liquid, not in stock_theme_mapping.csv)
    ipo_candidates = ranked_stocks[
        ranked_stocks["_beta"].isna()
        & (ranked_stocks["_price"] >= 10.0)
        & (ranked_stocks["_vol"] >= 500_000)
        & (~ranked_stocks["Ticker_Upper"].isin(COMPANY_THEME))
    ].sort_values("_vol", ascending=False).head(30)

    ipo_rows = [
        [
            r["Ticker_Upper"],
            str(r[company_col])[:35] if company_col and pd.notna(r.get(company_col)) else "",
            str(r.get("Industry", ""))[:35],
            _fmt_price(r["_price"]),
            _fmt_vol(r["_vol"]),
            f"{r['RS_Rating']:.0f}" if pd.notna(r.get("RS_Rating")) else "N/A",
            r["_mapped_theme"],
        ]
        for _, r in ipo_candidates.iterrows()
    ]

    # 3B. High-RS Liquid Unclassified Stocks
    unclass_leaders = ranked_stocks[
        (ranked_stocks["_mapped_theme"] == "Unclassified")
        & (ranked_stocks["RS_Rating"] >= 70.0)
        & (ranked_stocks["_price"] >= 10.0)
        & (ranked_stocks["_vol"] >= 500_000)
    ].sort_values("RS_Rating", ascending=False).head(30)

    unclass_rows = [
        [
            r["Ticker_Upper"],
            str(r[company_col])[:35] if company_col and pd.notna(r.get(company_col)) else "",
            str(r.get("Industry", ""))[:35],
            _fmt_price(r["_price"]),
            _fmt_vol(r["_vol"]),
            f"{r['RS_Rating']:.0f}" if pd.notna(r.get("RS_Rating")) else "N/A",
        ]
        for _, r in unclass_leaders.iterrows()
    ]

    # 3C. Bullish Unpinned Leaders relying on Industry/Fallback (RS >= 90, Vol >= 1M)
    unpinned_leaders = ranked_stocks[
        (~ranked_stocks["Ticker_Upper"].isin(COMPANY_THEME))
        & (ranked_stocks["_mapped_theme"] != "Unclassified")
        & (ranked_stocks["RS_Rating"] >= 90.0)
        & (ranked_stocks["_price"] >= 10.0)
        & (ranked_stocks["_vol"] >= 1_000_000)
    ].sort_values("RS_Rating", ascending=False).head(30)

    unpinned_rows = [
        [
            r["Ticker_Upper"],
            str(r[company_col])[:35] if company_col and pd.notna(r.get(company_col)) else "",
            str(r.get("Industry", ""))[:35],
            r["_mapped_theme"],
            _fmt_price(r["_price"]),
            _fmt_vol(r["_vol"]),
            f"{r['RS_Rating']:.0f}" if pd.notna(r.get("RS_Rating")) else "N/A",
        ]
        for _, r in unpinned_leaders.iterrows()
    ]

    # 3D-Bearish. Bearish Unpinned Laggards relying on Industry/Fallback (RS <= 15, Vol >= 1M)
    unpinned_laggards = ranked_stocks[
        (~ranked_stocks["Ticker_Upper"].isin(COMPANY_THEME))
        & (ranked_stocks["_mapped_theme"] != "Unclassified")
        & (ranked_stocks["RS_Rating"] <= 15.0)
        & (ranked_stocks["_price"] >= 10.0)
        & (ranked_stocks["_vol"] >= 1_000_000)
    ].sort_values(["RS_Rating", "_vol"], ascending=[True, False]).head(30)

    unpinned_bear_rows = [
        [
            r["Ticker_Upper"],
            str(r[company_col])[:35] if company_col and pd.notna(r.get(company_col)) else "",
            str(r.get("Industry", ""))[:35],
            r["_mapped_theme"],
            _fmt_price(r["_price"]),
            _fmt_vol(r["_vol"]),
            f"{r['RS_Rating']:.0f}" if pd.notna(r.get("RS_Rating")) else "N/A",
        ]
        for _, r in unpinned_laggards.iterrows()
    ]

    # 3D. Stale / Delisted Tickers in stock_theme_mapping.csv or unclassified_overrides.csv
    all_stock_tickers_in_feed = set(raw_stocks["Ticker_Upper"].dropna())
    stale_stock_rows = []
    active_by_theme = {}
    for _, r in stock_df.iterrows():
        tkr = str(r["Ticker"]).strip().upper()
        thm = str(r["Theme"]).strip()
        if tkr and tkr not in all_stock_tickers_in_feed:
            stale_stock_rows.append([tkr, thm, "stock_theme_mapping.csv"])
        elif tkr:
            active_by_theme.setdefault(thm, []).append(tkr)
    for _, r in overrides_df.iterrows():
        tkr = str(r["Ticker"]).strip().upper()
        if tkr and tkr not in all_stock_tickers_in_feed:
            stale_stock_rows.append([tkr, str(r["Theme"]).strip(), "unclassified_overrides.csv"])

    # 3E. Active Existing Mappings Grouped by Theme (for Narrative Drift Review)
    narrative_drift_rows = [
        [thm, len(tkrs), ", ".join(tkrs)]
        for thm, tkrs in sorted(active_by_theme.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    ]

    # =========================================================================
    # ASSEMBLE SELF-CONTAINED MARKDOWN PACKET
    # =========================================================================
    current_etf_rows = [
        [str(r["Theme"]).strip(), str(r["Top_ETFs"]).strip(), str(r.get("Description", "")).strip()]
        for _, r in theme_etf_df.iterrows()
    ]

    md = f"""# TABELA Full-Stack Mapping Audit Packet
**Market Date:** `{market_date}`
**Coverage:** `theme_etf_mapping.csv` ({len(theme_etf_df)} themes) | `macro_theme_mapping.csv` ({len(macro_df)} mappings) | `industry_theme_mapping.csv` ({len(industry_df)} industries) | `stock_theme_mapping.csv` ({len(stock_df)} stocks) | `unclassified_overrides.csv` ({len(overrides_df)} overrides)

---

## Prompt for Any LLM / AI Agent (Copy-Paste This Whole File)

> You are reviewing the thematic mapping sheets for **TABELA**, a US equity swing-trading market scanner.
> Review the current mappings and raw data gaps below using your knowledge of **current Wall Street themes, major recent IPOs (e.g., SpaceX, Anthropic, Stripe, Databricks, etc.), and liquid US thematic ETFs**.
>
> **TABELA Mapping Rules:**
> 1. `data/theme_etf_mapping.csv` — format: `Theme,"[SPDR] ETF1, ETF2",Description`. Keep **1–2 liquid, pure-play ETFs** per theme (avoid redundant overlapping ETFs, leveraged/inverse ETFs, bond/dividend/country ETFs). Flag any major Wall Street theme that is missing entirely.
> 2. `data/macro_theme_mapping.csv` — format: `Narrative_Theme,Benchmark_ETF_Theme`. Maps granular micro-themes to a parent theme in `theme_etf_mapping.csv`.
> 3. `data/industry_theme_mapping.csv` — format: `Industry,Theme,Confidence,Last_Reviewed`. Maps Zacks Industry names to themes.
> 4. `data/stock_theme_mapping.csv` — format: `Ticker,Theme`. Explicit stock-level overrides for major narrative leaders, multi-theme stocks, or **new IPOs** whose Zacks industry is missing or too generic.
>
> **HARD CONSTRAINT (Input Feed Universe):**
> The user's Zacks Stocks and ETF input files are fixed and cannot be changed manually.
> - **ONLY suggest ETFs** that appear in the Current Snapshot or **Section 1B** (verified present in the Zacks ETF feed).
> - **ONLY suggest Stock tickers** that appear in **Sections 3A–3E** (verified present in the Zacks Stock feed).
> - Never propose ETFs or stock tickers outside the user's Zacks feed.
>
> **Please respond with:**
> 1. **Suggested Additions / Updates** grouped by CSV filename, with exact copy-paste CSV rows and a 1-line reason for each (strictly from the verified tickers in this packet).
> 2. **Narrative Drift & Rollup Audit (IMPORTANT):** Review **Section 1D** (`macro_theme_mapping.csv` rollups), **Section 2B–2C** (`industry_theme_mapping.csv`), **Section 3C–3D** (both Bullish & Bearish unpinned stocks), and **Section 3F** (existing `stock_theme_mapping.csv` grouped by theme). Flag any stock, industry, or micro-theme rollup whose **current Wall Street narrative has shifted** (e.g., EV → Robotics/AI, Crypto Miners → AI Data Centers, Utilities → AI Power/Nuclear, Legacy Tech → AI Infrastructure).
> 3. **Suggested Removals** for stale/delisted tickers (Section 3E) or missing ETFs (Section 1A).
> 4. If a major Wall Street theme (e.g., Quantum Computing) has stocks in Layer 3 but no pure-play ETF in Section 1B, map its `Narrative_Theme` to the closest existing `Benchmark_ETF_Theme` in `macro_theme_mapping.csv`.

---

## Current `data/theme_etf_mapping.csv` Snapshot
{_md_table(["Theme", "Top_ETFs", "Description"], current_etf_rows)}

---

## Layer 1: Themes & ETFs

### 1A. Missing / Broken ETFs in `theme_etf_mapping.csv` (Not Found in Latest Zacks ETF Feed)
{_md_table(["Theme", "Missing ETF", "Current Top_ETFs"], missing_etf_rows)}

### 1B. Unmapped Institutional ETFs in Zacks Feed (Top 25 Bullish + Bottom 15 Bearish + Top 15 AUM)
{_md_table(["Ticker", "ETF Name", "1M %", "3M %", "AUM"], unmapped_etf_rows)}

### 1C. Themes Across Mapping CSVs With No Row in `theme_etf_mapping.csv`
{_md_table(["Theme", "Source", "Stocks Mapped"], themes_without_etf)}

### 1D. `macro_theme_mapping.csv` Rollup Audit (Parent ETF Theme → Micro/Narrative Themes)
{_md_table(["Benchmark_ETF_Theme", "Count", "Narrative Themes Rolling Up Here"], macro_rollup_rows)}

### 1E. Shared / Colliding ETFs Across Multiple Themes in `theme_etf_mapping.csv`
{_md_table(["ETF", "Themes Using It", "Theme List"], etf_collision_rows)}

---

## Layer 2: Industries (`data/industry_theme_mapping.csv`)

### 2A. Unmapped Zacks Industries Currently Falling Into `Unclassified`
{_md_table(["Zacks Industry", "Total Stocks", "Liquid (>=500k, >=$10)", "Top RS Tickers"], unmapped_ind_rows[:30])}

### 2B. `LOW` / `MEDIUM` Confidence Industry Mappings (Due for Re-Review)
{_md_table(["Industry", "Current Theme", "Confidence", "Last_Reviewed"], low_med_ind_rows)}

### 2C. Full `industry_theme_mapping.csv` Rollup (All Industries Grouped by Theme)
{_md_table(["Theme", "Count", "Zacks Industries"], ind_rollup_rows)}

---

## Layer 3: Stocks & New IPOs (`data/stock_theme_mapping.csv`)

### 3A. Potential New IPOs (Missing Beta, Price >= $10, Vol >= 500k, Not in `stock_theme_mapping.csv`)
{_md_table(["Ticker", "Company Name", "Zacks Industry", "Price", "Avg Vol", "RS", "Current Theme"], ipo_rows)}

### 3B. High-RS Liquid `Unclassified` Stocks (RS >= 70, Price >= $10, Vol >= 500k)
{_md_table(["Ticker", "Company Name", "Zacks Industry", "Price", "Avg Vol", "RS"], unclass_rows)}

### 3C. Bullish Unpinned Leaders Not in `stock_theme_mapping.csv` (RS >= 90, Vol >= 1M)
{_md_table(["Ticker", "Company Name", "Zacks Industry", "Current Theme", "Price", "Avg Vol", "RS"], unpinned_rows)}

### 3D. Bearish Unpinned Laggards Not in `stock_theme_mapping.csv` (RS <= 15, Vol >= 1M)
{_md_table(["Ticker", "Company Name", "Zacks Industry", "Current Theme", "Price", "Avg Vol", "RS"], unpinned_bear_rows)}

### 3E. Stale / Delisted Tickers in `stock_theme_mapping.csv` or `unclassified_overrides.csv` (Not in Latest Zacks Feed)
{_md_table(["Ticker", "Mapped Theme", "Source File"], stale_stock_rows)}

### 3F. Active Existing Mappings in `stock_theme_mapping.csv` (For Narrative Drift Review)
{_md_table(["Current Theme", "Count", "Active Tickers"], narrative_drift_rows)}
"""

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(md, encoding="utf-8")

    print("=" * 64)
    print(f"TABELA MAPPING AUDIT GENERATED ({market_date})")
    print("=" * 64)
    print(f"  Output Packet : {OUTPUT_FILE}")
    print(f"  Layer 1 (ETF) : {len(missing_etf_rows)} missing ETFs | {len(unmapped_etf_rows)} unmapped inst. ETFs | {len(themes_without_etf)} themes w/o ETF")
    print(f"  Layer 2 (Ind) : {len(unmapped_ind_rows)} unmapped industries | {len(low_med_ind_rows)} LOW/MEDIUM confidence rows")
    print(f"  Layer 3 (Stk) : {len(ipo_rows)} potential new IPOs | {len(unclass_rows)} high-RS unclassified | {len(stale_stock_rows)} stale/delisted tickers")
    print("=" * 64)
    print("Next step: Open market_data\\mapping_audit.md and paste/upload into ANY LLM or coding agent.")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--verify":
        check_tickers = [t.strip().upper() for t in sys.argv[2].split(",") if t.strip()]
        etf_set = set(pd.read_csv(context.etf_file)["Ticker"].astype(str).str.strip().str.upper())
        stk_set = set(pd.read_csv(context.stocks_file)["Ticker"].astype(str).str.strip().str.upper())
        for t in check_tickers:
            print(f"{t}: in_etf_feed={t in etf_set}, in_stock_feed={t in stk_set}")
    else:
        run_audit()
