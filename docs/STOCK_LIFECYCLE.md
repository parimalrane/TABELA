# TABELA Data Flow & Stock Lifecycle Architecture

> **Purpose:** This document maps the authoritative flow of a stock candidate throughout the TABELA Market Intelligence Platform. TABELA V2 uses a **Two-Tier Retention** engine with strict entry gates and tolerant pullback retention:
> 1. **Get-In Gate:** Candidates must prove market leadership near 52-week extremes (`RS >= 90`, `Zacks 1-2`, `Leading Theme`, `52W Range >= 85%`, `Price >= $10`, `Volume >= 1M`).
> 2. **Stay-In Retention:** Stocks that have qualified remain on the watchlist while pulling back to find support (`RS >= 75`, `Zacks 1-3`, `Leading/Neutral Theme`). They are only dropped if their structural thesis breaks down.

## 1. System Data Flow Diagram

```mermaid
graph TD
    %% Base Data
    Universe[External ETF / Stock CSVs] --> macro_score(Macro & Micro ETF Relative Strength Scoring)
    macro_score --> stock_score(RS Rating & 52W Range Analysis)
    
    %% Engine Evaluation
    stock_score --> get_in{"Is New Candidate?<br/>RS >= 90 & Range >= 85% & Zacks 1-2 & Leading & Non-Lagging Sector"}
    stock_score --> stay_in{"Is Existing on Watchlist?<br/>RS >= 75 & Zacks 1-3 & Leading/Neutral"}
    
    %% Output
    get_in -- Pass --> State_Long[LONG UNIVERSE / Screened Stage 2 Leaders]
    stay_in -- Pass --> State_Long
    
    %% Exit
    stay_in -- Fail --> State_Dropped[DROPPED WATCHLIST EXPORT]
```

## 2. Definitive Lifecycle Breakdown: The TABELA Retention Engine

TABELA manages whipsawing by decoupling the **initial conviction bar** from the **pullback retention bar**:

### Phase 1: The Initial Entry Cut (Get-In)
To enter the `LONG UNIVERSE (Screened Institutional Leaders)`:
* **Momentum:** `RS_Rating` (60% 4W + 20% 12W + 20% 1W; higher = stronger).
* **Theme & Sector:** Must belong to a `Leading` theme (Macro Leading, `Leading (BU)`, or `Micro Leader`) **AND** a Non-Lagging SPDR Sector — **except** when the theme's own dedicated sub-ETF ($\neq$ lagging SPDR) independently clears `Rel vs SPY > 0` and `52W Range >= 61.8%` (e.g., Cybersecurity `CIBR`/`BUG` overriding `XLK = LAGGING`).
* **Fundamentals:** Zacks Rank 1 (Strong Buy) or 2 (Buy) — **or Zacks Rank 3 Elite Exception (`^`)** when `RS_Rating >= 95`, Zacks Growth Score in `["A", "B", "C"]`, and `52W Range >= 50.0%`.
* **Liquidity & Price:** Price $\ge \$10.00$ and 20-Day Avg Volume $\ge 1,000,000$ (or `>= 500k` vol with `>= $30M` dollar volume).
* **Distance Columns:** Both `52H %` (distance from 52W High) and `52L %` (distance from 52W Low) are displayed side by side.

### Phase 2: Pullback Monitoring (Stay-In)
Once drafted, the stock is kept on the active watchlist for chart review while you wait for a favorable risk/reward pullback:
* **Retention Floor:** `RS_Rating >= 75.0`.
* **Theme Tolerance:** Can drift from `Leading` to `Neutral` without ejection.
* **Fundamental Tolerance:** Zacks Rank 1, 2, or 3.
* **Exit:** Ejected into `###Dropped_Leading_ETF` and recorded in `dropped_history.csv` if RS drops $< 75$, theme degrades to Lagging, sector degrades to Lagging, or Zacks falls to 4 or 5.

### Phase 3: Short Engine Mirror (Stage 4 Candidates)
To enter the `SHORT UNIVERSE (Screened Stage 4 Candidates)`:
* **Momentum:** `Short_RS_Rating` (`Sh_RS`: 40% YTD + 30% 4W + 20% 12W + 10% 1W; **lower = more bearish**, sorted ascending).
* **Theme & Sector:** `Lagging` theme (Macro Lagging, `Lagging (BU)`, or `Micro Lagging`) **AND** Non-Leading SPDR Sector — **except** when the theme's own dedicated sub-ETF ($\neq$ leading SPDR) independently fails `Rel vs SPY < 0` and `52W Range <= 38.2%` (e.g., Solar `TAN` overriding `XLE = LEADING`).
* **Fundamentals & Liquidity:** Zacks Rank 3–5, Price $\ge \$10$, Volume $\ge 1\text{M}$. Both `52H %` and `52L %` are displayed side by side.

---

## 3. TradingView Watchlist Segregation

The output pipeline renders two distinct watchlists governed by a **Dual-Gate Structural Health Filter** reading strict Fibonacci Golden Ratio thresholds from `config/config.py`:
1. **TRADINGVIEW WATCHLIST : BULLISH**
   - Header: `###leading_ETF,PEJ,XBI,KIE,XRT,XPH,CIBR,`
   - Gate: Relative Score $\ge 0.0\%$ vs `SPY` **AND** `52W Range >= 61.8%` (Strict Fibonacci Golden Ratio) **AND** $\ge 1$ qualified active stock in the watchlist below.
   - Stock Buckets: Each qualified stock appears once under its most granular pure-play ETF (e.g., `###CIBR,ATEN,RPD,PANW,OKTA,QLYS,CRWD,`). Screened stocks whose theme ETF didn't clear the header gate still group cleanly under their mapped primary ETF (e.g., `###FDN,...`) so zero candidates vanish.
2. **TRADINGVIEW WATCHLIST : BEARISH**
   - Header: `###lagging_ETF,BOTZ,NLR,BITQ,TAN,ARKF,COPX,SMH,DRAM,GRID,`
   - Gate: Relative Score $< 0.0\%$ vs `SPY` **AND** `52W Range <= 38.2%` (Strict Fibonacci Ceiling) **AND** $\ge 1$ qualified active stock in the watchlist below.
   - Stock Buckets: Structurally broken stocks mapped to their thematic short vehicle (e.g., `###SMH,...`, `###TAN,...`), with mapped primary ETF fallback (e.g., `###IGV,...`).
3. **ACTIONABLE 1:1 PRUNING, NEUTRAL ZONE & DAILY DELTAS**
   - **Zero Empty Charts**: Any ETF without at least 1 qualified stock candidate below it is pruned from the header list.
   - **The 38.2% - 61.8% Golden Pocket**: Assets trapped in middle chop (e.g., `KRE`, `XHB`, `VOX`, `CLOU`) are excluded from both headers to guarantee pure Stage 2 vs Stage 4 setups.
   - **Daily Rotation Deltas**: Prints `###New_Leading_ETF,`, `###New_Lagging_ETF,`, `###Dropped_Leading_ETF,`, and `###Dropped_Lagging_ETF,` comparing today's active headers against the prior day's scan report.

---

## 4. The Delta Watchlist & Historical Ledger

Because the engine is perfectly stateless day-over-day, memory is handled purely at the presentation tier out of flat JSON snapshots.
* **Days on List:** The Delta Engine compares today's surviving draft picks against yesterday's file. It visually appends the continuous `Days` a stock has successfully survived the cross-sectional cut.
* **Dropped Ledger:** Ejected candidates are recorded in `market_data/dropped_list/dropped_history.csv` along with their exit metrics for historical performance audit and re-entry monitoring.
