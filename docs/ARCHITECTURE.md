# ARCHITECTURE.md

# TABELA System Architecture

---

# 1. Overview

TABELA is a modular data-processing pipeline.

Each engine performs one responsibility and passes its output to the next stage.

The architecture is intentionally linear to simplify debugging, testing, and future enhancements.

```
                ETF.csv
                   │
                   ▼
            ETF Processing
                   │
                   ▼
         Theme Classification
                   │
                   ▼
          Composite Scoring
                   │
                   ▼
          Breadth Analysis
                   │
                   ▼
          Stock Evaluation
                   │
        ┌──────────┴──────────┐
        ▼                     ▼
      Long               Distribution
        │                     │
        └──────────┬──────────┘
                   ▼
          Watchlist Deltas (Stateless)
                   ▼
          Snapshot Creation
                   ▼
      Historical Intelligence
                   ▼
         Console / CSV Output
```

---

# 2. Architecture Goals

* One responsibility per engine
* Minimal engine coupling
* Deterministic execution
* Historical persistence
* Easy to extend
* Easy to debug

---

# 3. Directory Structure

```text
TABELA/

│
├── runners/
│   ├── main.py
│   └── run_historical.py
│
├── pipeline/
│   └── pipeline.py
│
├── config/
│   └── config.py
│
├── themes/
│   └── company_theme_engine.py
│
├── scoring/
│   └── long_scoring_engine.py
│
├── lifecycle/
│   └── stock_transition_engine.py
│
├── data_layer/
│   └── snapshot_engine.py
│
├── reporting/
│   ├── presentation_engine.py
│   └── watchlist_delta_engine.py
│
├── data/
│
├── market_data/
│
└── main.bat
```

---

# 4. Layered Architecture

```
Presentation
        ▲
Historical Intelligence
        ▲
Business Engines
        ▲
Core Pipeline
        ▲
Input Data
```

---

# 5. Layer Responsibilities

## Input Layer

Responsible for loading external data and reference mappings.

Typical sources:

* ETF.csv (e.g. `market_data/input_files/YYYY-MM/YYYYMMDD_ETF.csv`)
* stocks.csv (e.g. `market_data/input_files/YYYY-MM/YYYYMMDD_stocks.csv`)
* Relational theme mapping tables in `data/`:
  - `data/macro_theme_mapping.csv` (Micro/Narrative $\rightarrow$ Macro Benchmark Theme)
  - `data/theme_etf_mapping.csv` (Theme $\rightarrow$ SPDR Sector & Pure-Play ETFs)
  - `data/industry_theme_mapping.csv` (Raw Zacks Industry $\rightarrow$ Narrative Theme)
  - `data/stock_theme_mapping.csv` (Explicit ticker-level dominant narrative overrides)

No calculations occur here.

---

## Core Layer

Responsibilities:

* configuration
* pipeline orchestration
* shared utilities
* theme mapping
* validation

The Core layer contains no market intelligence.

---

## Engine Layer

Contains all business logic.

Every engine performs one task.

Typical responsibilities:

* ranking
* scoring
* filtering
* classification
* breadth
* historical comparison

Engines should not perform console formatting.

---

## Persistence Layer

Stores historical information.

Current storage:

```
market_data/
  snapshots/           # Daily market state JSONs
  rotation_delta/      # Theme rank change JSONs
  stock_universe/      # Stock history JSONs
  watchlist_history/   # Watchlist snapshot JSONs with days-on-list tracking
  market_context/      # Market regime (Accumulation/Distribution) JSONs
  daily_reports/       # Terminal output capture (.txt)
  stock_transition/    # Stock lifecycle registry JSONs
  unknown_classification/  # Unclassified ticker audit JSONs
  dropped_list/        # dropped_history.csv (accumulating point-in-time drop audit ledger)
  reentry_tracker.json # Active re-entry timestamp and hold-window tracker
  dropped_accumulator.json # Active mild pullback & relief rally accumulator
```

Only structured data is stored.

---

## Presentation Layer

Produces:

* Console reports:
  - Macro Weather Report & Breadth X-Ray (Multi-timeframe index returns, advance/decline streaks, 52W extremes)
  - Sector Intelligence Engine Rankings (Multi-timeframe SPDR performance vs SPY)
  - Theme Breadth Analysis (Top-down macro rank, micro tier, pure-play ETFs, active stock breadth leaders)
  - Long Universe (Screened Stage 2 Institutional Leaders)
  - Short Universe (Screened Stage 4 Breakdown Candidates)
* TradingView Watchlist Exports:
  - `TRADINGVIEW WATCHLIST : BULLISH`: Full index header `###bullish_ETF,...` listing all active bullish section ETFs (plus `Unassigned_Long` when present), followed by granular labeled buckets (`###XBI | Biotech,...`, `###CIBR | Cybersecurity,...`, `###IHI | Medical Devices,...`, `###Unassigned_Long,...`).
  - `TRADINGVIEW WATCHLIST : BEARISH`: Full index header `###bearish_ETF,...` listing all active bearish section ETFs (plus `Unassigned_Short` when present), followed by granular labeled buckets (`###SMH | Semiconductors,...`, `###COPX | Copper Mining,...`, etc.).
  - Divergence Radar (`[DIVERGENCE RADAR]`): Whenever `###Unassigned_Short` is non-empty (Stage 4 breakdowns inside currently Bullish ETFs), prints a grouped breakdown flagging `1–2` as isolated blowups and `3+` in one Bullish ETF as an early distribution/rotation warning.
  - Daily ETF Rotation Deltas: `###New_Bullish_ETF,`, `###New_Bearish_ETF,`, `###Dropped_Bullish_ETF,`, and `###Dropped_Bearish_ETF,`.
* File Captures & Ledgers:
  - Daily report captures in `market_data/daily_reports/YYYY-MM/YYYY-MM-DD.txt`
  - Dropped candidate audit ledger in `market_data/dropped_list/dropped_history.csv`

Presentation should not perform calculations.

---

# 6. Execution Pipeline

The expected execution sequence is:

```
1 Load Configuration

2 Load ETF Data

3 ETF Processing

4 Theme Mapping

5 Composite Score

6 Breadth

7 Institutional Leaders

8 Distribution

9 Rotation

10 Snapshot Save

11 Historical Intelligence

12 Report Generation
```

Execution order is significant.

Changing the order may invalidate downstream calculations.

---

# 7. Engine Dependencies

```
ETF Engine
        │
        ▼
Theme Mapping
        │
        ▼
Composite Engine
        │
        ▼
Breadth Engine
        │
        ▼
Institutional Leader
        │
        ▼
   Distribution 
        │
        ▼
               ▼
      Rotation Engine
               ▼
     Snapshot Engine
               ▼
Historical Intelligence
```

---

# 8. Data Flow

Input data flows in one direction.

```
CSV

↓

Python Objects

↓

Theme Objects

↓

Scored Objects

↓

Historical Objects

↓

Reports
```

No engine should modify upstream data.

---

# 9. Engine Responsibilities

| Engine                  | Responsibility                            |
| ----------------------- | ----------------------------------------- |
| ETF                     | Load and filter ETF universe              |
| ETF Scoring             | Calculate individual ETF RS using unified config weights |
| Theme Mapping           | Convert industries to themes (raw Zacks casing preserved) |
| Composite               | Calculate theme strength (config-driven weights) |
| Breadth                 | Measure bidirectional participation (Long strength for Leading, Short weakness for Lagging) |
| Watchlist Engine        | Identify strongest institutional long leaders meeting LONG_ENTRY |
| Distribution            | Detect structurally weak breakdown shorts meeting SHORT_ENTRY |
| Rotation                | Compare current and previous market state |
| Snapshot                | Persist current market state              |
| Historical Intelligence | Multi-day trend analysis                  |
| Stock History           | Date-aware previous-day lookup for days-on-list tracking |

---

## 9.1 Thematic Leadership Framework: Tide & Wave + Intersection

TABELA employs an institutional multi-timeframe alignment engine to separate real, persistent theme leaders from transient 1-day noise or dying momentum traps.

```text
               ┌────────────────────────────────────────────────────────┐
               │              THE TIDE & WAVE FRAMEWORK                 │
               │   60% 1-Month (Tide) + 30% 1-Week (Wave) + 10% Today   │
               └───────────────────────────┬────────────────────────────┘
                                           │
         ┌─────────────────────────────────┴─────────────────────────────────┐
         │                                                                   │
         ▼                                                                   ▼
┌───────────────────────────┐                                       ┌───────────────────────────┐
│    TOP-DOWN MACRO (ETFs)  │                                       │   BOTTOM-UP BREADTH       │
│    Top 20% Institutional  │                                       │   Top 20% Stock Breadth   │
│    Capital Inflow (~7)    │                                       │   Near 52W Highs (~24)    │
└─────────────┬─────────────┘                                       └─────────────┬─────────────┘
              │                                                                   │
              └───────────────────────────────┬───────────────────────────────────┘
                                              │
                                              ▼
                           ┌─────────────────────────────────────┐
                           │            INTERSECTION             │
                           │     Double-Confirmed Themes (~5-7)  │
                           │  + Strict 52W Range Floor >= 61.8%  │
                           └──────────────────┬──────────────────┘
                                              │
                                              ▼
                           ┌─────────────────────────────────────┐
                           │          VIP SAFETY VALVE           │
                           │   + Micro-Leader (Own Sub-ETF)      │
                           │   + Elite Solo IPOs (~ANT, RS>=95)  │
                           └──────────────────┬──────────────────┘
                                              │
                                              ▼
                                  FINAL TRADINGVIEW WATCHLIST
```

### 1. Multi-Timeframe Alignment (Tide / Wave / Ripple)
- **3-Month Tide (60% Weight)** + **1-Month Wave (30% Weight)** + **1-Week Ripple (10% Weight)** (`0%` 1D noise, `0%` stale 1Y/YTD). Unified across `SECTOR_COMPOSITE_WEIGHTS`, `THEME_STRENGTH_CONFIG["PERIOD_WEIGHTS"]`, and `presentation_engine.py` ETF scoring so healthy 1M Wave pullbacks inside strong 3M Tides stay `Leading` while broken Tides (like `XLE`) rotate immediately to `Lagging`.

### 2. Dual-Engine Double Confirmation (The Intersection)
Rather than an arbitrary formula blend where a strong macro score can mask hollow stock participation, the system enforces double confirmation:
- **Top-Down Door**: Theme must sit in the Top/Bottom 20% of Macro ETF strength (`60% 3M + 30% 1M + 10% 1W` vs `SPY`) with aligned absolute momentum (`> 0` Bullish, `< 0` Bearish).
- **Bottom-Up Door**: Constituent stocks must sit in the Top/Bottom 20% of breadth ($\text{RS} \ge 75$ within $15\%$ of 52-week highs, smoothed via Bayesian shrinkage $C=10$).
- **Offline Synthetic Stocks-Only Fallback**: When `YYYYMMDD_ETF.csv` is not provided, TABELA remains **100% offline** (never calling Yahoo Finance — see `AGENT_RULES.md` Rule 11). It computes institutional-filtered (`Market Cap >= $500M`, `Price >= $5`), capped market-cap-weighted (`25%` max single-stock weight) synthetic theme & sector returns using a top-500 cap-weighted `SPY` proxy, `% Price Change (YTD)`, macro `ETF_Theme` ranking, and granular `Mapped_Theme` sub-ETF/micro gates.

### 3. Strict Fibonacci Golden Ratio Structural Gates
- **Bullish Floor ($\ge 61.8\%$)**: Leading themes must hold the upper Golden Ratio tier of their 52-week range. Disqualifies dead-cat bounces in damaged secular downtrends (e.g. `IHI` at `46.1%`, `KRE` at `50.5%`, `XHB` at `41.0%`).
- **Bearish Ceiling ($\le 42.0\%$)**: Lagging themes must break down into the lower range tier (`FIBONACCI_LAGGING_CEILING = 42.0`, allowing bear-rally short entries while disqualifying routine bull-market pullbacks).
- **Neutral Pocket ($42.0\% - 61.8\%$)**: Middle chop is suppressed from Leading/Lagging classification.

### 4. VIP Safety Valves (Solo Leaders, Apex Outliers & Manual Whitelist)
- **Manual Whitelist (`data/unclassified_overrides.csv`)**: Allows direct elevation of emerging IPOs to `Leading` status (`~` prefix).
- **Solo Leader Exemption (`THEME_EXEMPTION_ENABLED = True`)**: Early-leader valve capturing near-high institutional leaders (`RS >= 90`, `52W Range >= 80%`, `Zacks 1–2`, `Price >= $10`, `Vol >= 1M` or `500K` + `$50M`/day, `Beta >= 0.8`) inside a **`LEADING` or `IMPROVING` SPDR sector** whose theme is **not `Lagging`** (e.g. `~AXGN`, `~GKOS`, `~ANF`, `~FIGS`, `~HNGE`, `~JAN`, `~AHR`). Displayed under `Solo Leader` in `THEME BREADTH ANALYSIS`.
- **Apex Outlier Exemption — Tier A (`APEX_OUTLIER_ENABLED = True`)**: Ultra-strict counter-trend valve (`RS >= 99`, `52W Range >= 95%`, **`Zacks == 1`**, full liquidity & beta gates) that captures top-1% near-ATH breakouts even against a `Lagging` sector/theme (e.g. `~LSCC` vs Bearish `SMH`). Displayed under `Apex Outlier` in `THEME BREADTH ANALYSIS` and `###Unassigned_Long` in TradingView so it never collides with Bearish `###SMH`.

### 5. Diverging Sub-ETF Sector Override (Long & Short Mirror)
Broad SPDR sector gates (`BLOCKED_SECTOR_STATUSES: ["LAGGING"]` on Long, `["LEADING"]` on Short) remain active by default, **except** when a theme has its own dedicated sub-ETF (distinct from the broad SPDR itself) that independently passes the strict Fibonacci gate:
- **Long Override (`Sub_ETF_Long_Override`)**: A `Leading` theme whose dedicated sub-ETF ($\neq$ lagging SPDR) has $\text{Rel vs SPY} > 0$, $\text{Abs} > 0$, and $\text{52W Range} \ge 61.8\%$ overrides a `LAGGING` sector (e.g., Cybersecurity `CIBR`/`HACK` overriding `XLK = LAGGING`).
- **Short Override (`Sub_ETF_Short_Override`)**: Exact mirror — a `Lagging` theme whose dedicated sub-ETF ($\neq$ leading SPDR) has $\text{Rel vs SPY} < 0$, $\text{Abs} < 0$, and $\text{52W Range} \le 42.0\%$ overrides a `LEADING` sector (e.g., Solar `TAN`).
- **REITs Sector Routing**: Because Zacks lumps REITs under `"Finance"`, `pipeline.py` routes `Mapped_Theme == "REITs"` to `XLRE` instead of `XLF`.

### 6. Zacks 3 Exceptions (`^`) & Beta / Liquidity Guardrails
- **Long Zacks 3 Elite (`^`)**: Permits `Zacks 3` in `Leading` themes when `RS_Rating >= 95.0`, **1M Zacks Rank Change `>= 0`** (blocks downgrades), `52W Range >= 50.0%`, `Price >= $10`, `Vol >= 1M` (or `500K` + `$50M`/day dollar volume), and `Beta >= 0.8` (or `RS >= 85` bypass).
- **Short Zacks 3 Breakdown (`^`)**: Permits `Zacks 3` in `Lagging` themes when **1M Zacks Rank Change `<= 0`** (blocks upgrades) and (`Short_RS <= 25` OR `>= 30%` off 52W High), with `Price >= $10`, `Vol >= 1M`, `Beta >= 0.8`.

### 7. Terminal Presentation Standards & Companion Tools
- **Stateless Structural Breadth (`[2] STRUCTURAL BREADTH`)**: Pure-number aligned table (`Category | Breakdown | Metric | Share`) plus Macro Weather & Tape Read.
- **Theme Breadth Tier Clarity & Early Rotation Radar**: `Micro Leader` / `Micro Lagging` is reserved for themes promoted by `micro_theme_engine.py`; Bottom-Up leaders/laggards display `Leading (BU)` / `Lagging (BU)`; `Is_Theme_Exempt` longs display at the bottom of `LEADING / BULLISH THEMES` as `Solo Leader` or `Apex Outlier` with `~` prefixes so 100% of Long Watchlist stocks are visible. A stateless `EARLY ROTATION RADAR (Neutral -> Improving)` line below the table flags Neutral mapped themes accelerating on `Rel_1W` / `Rel_1M` (`52W >= 45%`) directly from today's `ETF.csv`.
- **TradingView Watchlists & Daily Deltas**: Headers (`###bullish_ETF,`, `###bearish_ETF,`) serve as a complete 1:1 index of all active sections below (including `Unassigned_Long` / `Unassigned_Short` when present). When `###Unassigned_Short` triggers, a `[DIVERGENCE RADAR]` legend highlights isolated blowups (`1–2`) vs early rotation warnings (`3+` in one Bullish ETF). Daily rotation delta lines (`###New_Bullish_ETF,`, `###New_Bearish_ETF,`, `###Dropped_Bullish_ETF,`, `###Dropped_Bearish_ETF,`) track day-over-day changes.
- **Portfolio Review (`scripts/review_holdings.py`)**: Cross-checks open holdings and scanner hits against the latest TABELA daily report (`###bullish_ETF` / `###bearish_ETF`, themes, sectors, Zacks, RS).
- **Standalone ASTA Technical Scanner (`scanner/scanner.py` / `scanner.bat`)**: Separate technical screener (`Bullish_TS_Daily`, `Bullish_TS_Hourly`, `BBC`, `Bullish_Catalyst`) with Yahoo Finance OHLCV cache (strictly separate from TABELA's offline Zacks-CSV pipeline), NaN-row protection on `SPY`, completeness-verified cache sync, and automatic TABELA theme alignment review.

---

# 10. Historical Data Architecture

Historical information is built from three independent sources.

```
Daily Snapshot

+

Rotation Delta

+

Stock History

↓

Historical Intelligence
```

Each source has a distinct purpose and should remain independent.

---

# 11. Configuration Flow

```
config.py

↓

Pipeline

↓

Engines

↓

Reports
```

Engines should consume configuration values rather than hard-code thresholds.

---

# 12. Error Handling

Each engine should:

* validate required inputs
* handle missing files gracefully
* return empty collections rather than terminate processing where possible
* log recoverable errors
* fail fast for unrecoverable configuration issues

---

# 13. Extension Points

Preferred locations for new functionality:

* New analysis engine
* New report generator
* New exporter
* New historical metric
* New validation module

Avoid modifying stable engines unless necessary.

---

# 14. Data Ownership

| Data                 | Owner                   |
| -------------------- | ----------------------- |
| ETF universe         | ETF Engine              |
| Theme mapping        | Theme Mapper (`data/macro_theme_mapping.csv`, `data/theme_etf_mapping.csv`) |
| Theme scores         | Composite Engine        |
| Breadth metrics      | Breadth Engine          |
| Leader lists         | Institutional Leader    |
| Rotation data        | Rotation Engine         |
| Snapshots            | Snapshot Engine         |
| Historical summaries | Historical Intelligence |

Only the owning engine should create or update its data.

---

# 15. Design Rules

* Keep engines independent.
* Keep interfaces simple.
* Avoid circular dependencies.
* Prefer composition over shared state.
* Separate calculations from presentation.
* Persist structured facts, not formatted output.
* Preserve backward compatibility for historical JSON files whenever practical.

---

# 16. Future Expansion

The architecture supports additional engines without redesign.

Recommended insertion points:

```
Theme Mapping
        │
        ▼
[New Analysis Engine]
        │
        ▼
Composite Engine
```

or

```
Snapshot Engine
        │
        ▼
[New Historical Engine]
        │
        ▼
Historical Intelligence
```

New engines should consume existing outputs rather than duplicate calculations.

---

# 17. Rebuild Priority

If rebuilding TABELA, implement modules in this order:

1. Configuration
2. ETF Engine
3. Theme Mapping
4. Composite Engine
5. Breadth Engine
6. Institutional Leader
7. Distribution
8. Rotation
9. Snapshot
10. Historical Intelligence
11. Reporting

Each stage should be validated before proceeding to the next.
