# TABELA — Change Log
**Last Updated:** December 17, 2026

All notable architecture, screening, mapping, scanner, and presentation changes since the December 1, 2026 documentation baseline.

---

## 2026-12-17 — Tide / Wave / Ripple Weight Unification & Ticker Mapping Fixes

### Unified Tide / Wave / Ripple Weights (`config/config.py`, `reporting/presentation_engine.py`)
- **`SECTOR_COMPOSITE_WEIGHTS`**: Updated from `25% 1W / 25% 1M / 25% 3M / 25% YTD` (which silently fell back to stale `Performance 1Y (%)` in `ETF.csv`) to **`60% 3M (Tide) + 30% 1M (Wave) + 10% 1W (Ripple)`** (`0%` YTD/1Y). Eliminated stale 1-year distortion that propped crashing `XLE` (`-9%` 1W / `-10%` 1M / `-10%` 3M) to `#4` and dragged outperforming `XLY` (`+3.1%` 3M) into `#9 LAGGING`.
- **`THEME_STRENGTH_CONFIG["PERIOD_WEIGHTS"]`**: Unified to **`60% 3M (Tide) + 30% 1M (Wave) + 10% 1W (Ripple)`** (`0%` 1D noise) so Sectors and Top-Down Themes share the exact same Tide-anchored math.
- **`reporting/presentation_engine.py`**: Replaced hardcoded `etf_weights` (`0.2/0.4/0.4`) with dynamic lookup from `THEME_STRENGTH_CONFIG["PERIOD_WEIGHTS"]`.

### Stock Theme Mappings (`data/stock_theme_mapping.csv`)
- Added **`CVLT` $\rightarrow$ `Cybersecurity`** (CommVault Systems — now live in `###CIBR | Cybersecurity`), **`QNT` $\rightarrow$ `Quantum Computing`** (Quantinuum Inc.), and **`MMED` $\rightarrow$ `Medical Devices`** (MiniMed Group, Inc.).

### Early-Leader Detection & Rotation Radar (`config/config.py`, `lifecycle/watchlist_engine.py`, `reporting/presentation_engine.py`)
- **Option B Solo Leader Valve**: Expanded `THEME_EXEMPTION` to `Sector_Status.isin(["LEADING", "IMPROVING"])` (keeping `Theme_Class != "Lagging"`), with `THEME_EXEMPTION_MIN_RS = 90.0` and `THEME_EXEMPTION_MIN_RANGE = 80.0` (`Zacks 1–2`) to capture early-rotation leaders (`ANF, FIGS, SG, SWBI, TKO, DIS, PRVA, HNGE, JAN, AHR`) ahead of theme `61.8%` confirmation.
- **Stateless Early Rotation Radar**: Added a read-only `EARLY ROTATION RADAR (Neutral -> Improving)` line beneath `THEME BREADTH ANALYSIS` computed directly from today's single `ETF.csv` (`Rel_1W > 0`, `Rel_1M > 0`, `52W >= 45%`, and `Rel_1W > Rel_1M / 4` or `Rel_1M > Rel_3M`).

---

## 2026-12-16 — Watchlist Alignment, Solo Leader / Apex Outlier Valves & Offline Synthetic Fixes

### Screening & Entry Valves (`config/config.py`, `lifecycle/watchlist_engine.py`)
- **Solo Leader Exemption (`THEME_EXEMPTION_ENABLED = True`)**: Hardened `theme_exempt_mask` with `Sector_Status == "LEADING"` and `Theme_Class != "Lagging"` (on top of `RS >= 95`, `52W >= 85%`, `Zacks 1–2`, liquidity & beta gates) so near-ATH leaders inside confirmed Leading sectors (e.g. `~AXGN`, `~GKOS` in `XLV LEADING`) qualify without letting in lagging-sector noise.
- **Tier A Apex Outlier Exemption (`APEX_OUTLIER_ENABLED = True`)**: Added ultra-strict top-1% counter-trend breakout valve (`RS >= 99`, `52W >= 95%`, `Zacks == 1`, `Price >= $10`, `Vol >= 1M` / `$50M` dvol, `Beta >= 0.8`) to capture rare monsters like `~LSCC` even against a Lagging sector/theme.

### Theme & Sector Mapping Corrections (`data/macro_theme_mapping.csv`, `pipeline/pipeline.py`)
- Re-mapped **`Diagnostics` $\rightarrow$ `Biotech`** (`XBI, IBB`) instead of `Medical Devices` (`IHI`), bringing `CDNA` and `ADPT` onto the Long Watchlist.
- Re-mapped **`Steel Production` / `Materials/Metals` / `Chemicals` $\rightarrow$ `Materials/Metals`** (`XME, PICK`), **`Solar Infrastructure` / `Alternative Energy` $\rightarrow$ `Solar Infrastructure`** (`TAN`), and **`Leisure and Entertainment` $\rightarrow$ `Leisure and Entertainment`** (`XLY`).
- Routed **`REITs` $\rightarrow$ `XLRE`** in `pipeline.py` so Zacks `"Finance"` REITs are evaluated against `XLRE` instead of `XLF`.

### Offline Synthetic Stocks-Only Mode (`pipeline/pipeline.py`, `scoring/sector_intelligence.py`, `scoring/micro_theme_engine.py`, `reporting/presentation_engine.py`)
- **Rule 11 added to `docs/AGENT_RULES.md`**: TABELA stays **100% offline / Zacks-CSV driven** — never use Yahoo Finance (`yfinance`) inside TABELA.
- Replaced unweighted all-stock medians with **institutional-filtered (`Market Cap >= $500M`, `Price >= $5`), capped market-cap-weighted (`25%` max weight)** returns and 52W ranges, using a top-500 cap-weighted `SPY` proxy and `% Price Change (YTD)` (fixing the `Relative Price Change (YTD)` mix-up).
- Separated macro `ETF_Theme` (~35 themes) top-down ranking from granular `Mapped_Theme` sub-ETF/micro gates so synthetic ranking matches `ETF.csv` granularity.
- Enabled synthetic ETF Triple-Gate in `presentation_engine.py`, synthetic `Sub_ETF_Long_Override` / `Sub_ETF_Short_Override` in `pipeline.py`, and synthetic Pillar-1 confirmation in `micro_theme_engine.py`.

### Presentation & TradingView Watchlist Exports (`reporting/presentation_engine.py`, `scripts/review_holdings.py`)
- Renamed and aligned watchlist index headers to **`###bullish_ETF,...`** and **`###bearish_ETF,...`**, listing every active section ETF underneath (including `Unassigned_Long` / `Unassigned_Short` when present), with full backward compatibility for past `###leading_ETF` / `###lagging_ETF` reports.
- Renamed daily ETF rotation delta lines to **`###New_Bullish_ETF,`**, **`###New_Bearish_ETF,`**, **`###Dropped_Bullish_ETF,`**, and **`###Dropped_Bearish_ETF,`**.
- Added **`[DIVERGENCE RADAR]`** legend below `###Unassigned_Short` grouping Stage 4 breakdowns inside currently Bullish ETFs (`1–2` = isolated blowup; `3+` in one ETF = early distribution/rotation warning).
- Added **`Solo Leader`** and **`Apex Outlier`** rows (`~` prefix) to the bottom of `LEADING / BULLISH THEMES` in `THEME BREADTH ANALYSIS` so 100% of Long Watchlist stocks are visible.

### Standalone ASTA Scanner (`scanner/scanner.py`)
- Fixed `SPY` `latest_market_date` detection by passing `yf.download("SPY", ...)` through `_extract_ticker_df()` to drop trailing `NaN` `Close` rows (which had previously caused 90%+ of cached US equities to be silently skipped).
- Fixed `sync_market_cache()` so `last_synced_date` is only stamped when $\ge 95\%$ of cached stocks reach `latest_market_date`, auto-resumes incomplete syncs using 200-ticker chunks, slices overseas ADRs with future bars to `<= latest_market_date`, infers modal cached date when rate-limited offline, and prints explicit `Coverage for YYYYMMDD: TS X/Y | Total A/B`.

---

## 2026-12-15 — Theme Cleanup & Breadth Presentation (`03054309`, `d75dc7eb`)
- Comprehensive cleanup across all 4 relational mapping tables (`data/industry_theme_mapping.csv`, `data/macro_theme_mapping.csv`, `data/stock_theme_mapping.csv`, `data/theme_etf_mapping.csv`) and `themes/stock_mapper.py`.
- Standardized pure-play ETF mappings (`CIBR, HACK`, `SKYY`, `IBIT, ARKF`, `KBWB`, `IAI`, `XME, PICK`, `XLY`, `URA, NUKZ`, `AMLP, MLPX`) and enforced `$500M+` AUM institutional ETF floor in `presentation_engine.py`.
- Improved `THEME BREADTH ANALYSIS` sorting, tier labels (`#N Lead (TD+BU)`, `Leading (BU)`, `Micro Leader`), and labeled TradingView section headers (`###ETF | Theme,...`).

---

## 2026-12-11 to 2026-12-14 — Legacy Cleanup & ASTA Scanner Integration (`f2ac9920`, `56c213da`, `9a34f1a6`, `ca670026`)
- Removed deprecated weekly pipeline and legacy theme dictionary modules (`pipeline/weekly_pipeline.py`, `reporting/weekly_*`, `themes/theme_dictionary.py`, `themes/theme_hierarchy.py`, `themes/theme_normalizer.py`).
- Added standalone `scanner/` ASTA technical screener (`scanner.bat`, `Bullish_TS_Daily`, `Bullish_TS_Hourly`, `BBC` Bollinger Band Compression-Expansion, `Bullish_Catalyst`) with automated TABELA theme alignment review (`screener_theme_review.md`).

---

## 2026-12-02 to 2026-12-06 — Beta Filter, Zacks 3 Revision Guard, Tape Read & Portfolio Review (`ebe26e8d`, `1329334a`, `0761c873`, `f1c9201c`, `58fb3c51`, `5321814e`, `f8073f46`, `0cd3250f`)
- Added **Beta filter** (`MIN_BETA = 0.8` with `BETA_BYPASS_MIN_RS = 85.0` on Longs) to exclude slow movers while preserving uncorrelated momentum leaders.
- Added **1M Zacks Rank Change guard** (`ZACKS_3_MIN_RANK_CHANGE = 0` on Long Z3 Elite; `ZACKS_3_MAX_RANK_CHANGE = 0` on Short Z3 Breakdown).
- Updated **Macro Weather & Tape Read** presentation and added **`scripts/review_holdings.py`** for automated portfolio and scanner theme-alignment auditing.
- Refined micro-theme evaluation for themes missed by Top-Down ETF scoring and added dollar-volume liquidity exception (`500K` shares + `$50M`/day).
