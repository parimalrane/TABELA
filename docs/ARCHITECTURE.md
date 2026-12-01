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
  - `TRADINGVIEW WATCHLIST : BULLISH`: Filtered by Dual-Gate Structural Health (`RS >= 0%` vs SPY AND `52W Range >= 50%`) with Actionable 1:1 Pruning ($\ge 1$ stock required), generating `###leading_ETF,...` header with granular ETF stock buckets (`###XBI,...`, `###XRT,...`). Disqualifies low-range defensive assets (e.g. `VOX`) and empty secondary ETFs.
  - `TRADINGVIEW WATCHLIST : BEARISH`: Filtered by Dual-Gate Structural Health (`RS < 0%` vs SPY AND `52W Range <= 50%`) with Actionable 1:1 Pruning ($\ge 1$ stock required), generating `###lagging_ETF,...` header with granular ETF stock buckets (`###SMH,...`, `###COPX,...`). Disqualifies high-range pullbacks in bull markets (e.g. `CLOU`, `SKYY`, `IGV`) and empty secondary ETFs.
  - Neutral Zone: Assets with conflicting signals are cleanly dropped from both watchlists.
  - Dropped Watchlists: `###Dropped_Leading_ETF,...` and `###Dropped_Lagging_ETF,...`.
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

### 1. Multi-Timeframe Alignment (The Three Gears)
- **1-Month Tide (60% Weight)**: The heavy institutional anchor. Ensures capital has been steadily flowing into the theme over the trailing 20–22 trading days.
- **1-Week Wave (30% Weight)**: Intermediate directional momentum. Confirms that institutions are continuing to accumulate this week.
- **1-Day Ripple / Early Radar (10% Weight)**: Immediate-term confirmation. Does not drive the score, but acts as an early warning radar against bull traps and rotation reversals.

### 2. Dual-Engine Double Confirmation (The Intersection)
Rather than an arbitrary formula blend where a strong macro score can mask hollow stock participation, the system enforces double confirmation:
- **Top-Down Door**: Theme must sit in the Top 20% of Macro ETF strength.
- **Bottom-Up Door**: Constituent stocks must sit in the Top 20% of breadth ($\text{RS} \ge 75$ within $15\%$ of 52-week highs, smoothed via Bayesian shrinkage $C=10$).
- **The Intersection**: Naturally isolates ~5 to 7 pure institutional leadership themes without arbitrary list sizing.

### 3. Strict Fibonacci Golden Ratio Structural Gates
- **Bullish Floor ($\ge 61.8\%$)**: Leading themes must hold the upper Golden Ratio tier of their 52-week range. Disqualifies dead-cat bounces in damaged secular downtrends (e.g. `KRE` at 50.5%, `XHB` at 41.0%).
- **Bearish Ceiling ($\le 38.2\%$)**: Lagging themes must break down into the lower Fibonacci basement. Disqualifies routine pullbacks in secular bull markets (e.g. `CLOU`, `SKYY`).
- **Neutral Pocket ($38.2\% - 61.8\%$)**: Middle chop is strictly suppressed ("ignore the middle mess").

### 4. VIP Safety Valve (Emerging IPOs & Solo Leaders)
New market shifts and high-profile IPOs (e.g., Anthropic `ANT`) often debut before Wall Street launches a dedicated ETF:
- **Manual Whitelist (`data/unclassified_overrides.csv`)**: Allows direct elevation to Leading status.
- **Elite RS Exception**: Stocks with $\text{RS} \ge 95$ within $15\%$ of highs and Zacks 1 or 2 pass through directly into the actionable watchlists, designated with a tilde prefix (`~ANT`).

### 5. Diverging Sub-ETF Sector Override (Long & Short Mirror)
Broad SPDR sector gates (`BLOCKED_SECTOR_STATUSES: ["LAGGING"]` on Long, `["LEADING"]` on Short) remain active by default, **except** when a theme has its own dedicated sub-ETF (distinct from the broad SPDR itself) that independently passes the strict Fibonacci gate:
- **Long Override (`Sub_ETF_Long_Override`)**: A `Leading` theme whose dedicated sub-ETF ($\neq$ lagging SPDR) has $\text{Rel vs SPY} > 0$ and $\text{52W Range} \ge 61.8\%$ overrides a `LAGGING` sector (e.g., Cybersecurity `CIBR`/`BUG` breaks through Semiconductor-dragged `XLK = LAGGING`, while weak Tech `SMH`/`IGV` and broad `Utilities` `XLU` remain blocked).
- **Short Override (`Sub_ETF_Short_Override`)**: Exact mirror — a `Lagging` theme whose dedicated sub-ETF ($\neq$ leading SPDR) has $\text{Rel vs SPY} < 0$ and $\text{52W Range} \le 38.2\%$ overrides a `LEADING` sector (e.g., Solar `TAN` overriding `XLE = LEADING`).

### 6. Zacks 3 Elite Exception (`^`)
Because Zacks EPS revision ranks can lag institutional price accumulation on established leaders (e.g., `PANW`), `LONG_ENTRY["ZACKS_3_EXCEPTION_ENABLED"] = True` permits Zacks Rank 3 stocks **only** when they pass all strict guardrails:
- `Leading` theme + Sector / Diverging Sub-ETF Gate
- Top 5% relative strength (`RS_Rating >= 95.0`)
- Strong Zacks Growth Style Score (`A`, `B`, or `C`)
- Upper-half 52W range (`>= 50.0%`), Price $\ge \$10$, Liquidity $\ge 1\text{M}$ (or dollar-volume exception)
- Visually tagged with a caret prefix (`^PANW`) in the Long Universe table.

### 7. Terminal Presentation Standards
- **Stateless Structural Breadth (`[2] STRUCTURAL BREADTH`)**: Pure-number aligned table (`Category | Breakdown | Metric | Share`) with zero subjective status tags or multi-day clutter.
- **Theme Breadth Tier Clarity**: `Micro Leader` / `Micro Lagging` is reserved strictly for themes promoted by `micro_theme_engine.py` (matching `[ML]` / `[MLg]` 1:1 in the stock tables). Bottom-Up leaders/laggards whose macro parent is Neutral display `Leading (BU)` / `Lagging (BU)`.
- **Dual 52-Week Distance Columns**: Both **1. LONG UNIVERSE** (`RS`) and **2. SHORT UNIVERSE** (`Sh_RS`) display both **`52H %`** (distance from 52W High) and **`52L %`** (distance from 52W Low) side by side.
- **TradingView Watchlists & Daily ETF Deltas**: Header lines (`###leading_ETF,`, `###lagging_ETF,`) enforce strict Fibonacci `61.8%` / `38.2%` thresholds from `config.py`. Screened stocks whose theme ETF didn't clear the header gate still group under their mapped primary ETF (`###FDN,...`, `###IGV,...`) so zero candidates vanish. Daily rotation delta lines (`###New_Leading_ETF,`, `###New_Lagging_ETF,`, `###Dropped_Leading_ETF,`, `###Dropped_Lagging_ETF,`) track day-over-day header additions and drops.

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
