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

### Phase 1: Long Universe Entry Varieties
To enter the `LONG UNIVERSE (Screened Institutional Leaders)`:
* **1. Standard Leading Leader** *(no prefix)*:
  * **Momentum:** `RS_Rating >= 50` (60% 4W + 20% 12W + 20% 1W; higher = stronger). Tagged `Breakout` if `RS >= 90` & `52W >= 85%`, else `Pullback`.
  * **Theme & Sector:** Must belong to a `Leading` theme (Macro Leading, `Leading (BU)`, or `Micro Leader`) **AND** a Non-Lagging SPDR Sector — **except** when the theme's own dedicated sub-ETF ($\neq$ lagging SPDR) independently clears `Rel vs SPY > 0`, `Abs > 0`, and `52W Range >= 61.8%` (e.g., Cybersecurity `CIBR`/`HACK` overriding `XLK = LAGGING`).
  * **Fundamentals:** Zacks Rank `1` or `2`.
  * **Liquidity, Price & Beta:** Price $\ge \$10.00$, 20-Day Avg Volume $\ge 1,000,000$ (or `>= 500k` vol with `>= $50M` daily dollar volume), and `Beta >= 0.8` (missing Beta passes for IPOs; `RS >= 85` bypasses Beta for uncorrelated leaders).
* **2. Zacks 3 Elite Exception (`^`)**:
  * `Leading` theme + Non-Lagging Sector (or Sub-ETF override) + `Zacks 3` with **1M Zacks Rank Change `>= 0`** (blocks downgrades) + `RS_Rating >= 95.0` + `52W Range >= 50.0%` + liquidity & beta gates.
* **3. Solo Leader Exemption (`~` / `Solo Leader`)**:
  * `Sector_Status in ["LEADING", "IMPROVING"]` + `Theme_Class != "Lagging"` (`Neutral`) + `RS_Rating >= 90.0` + `52W Range >= 80.0%` + `Zacks 1–2` + liquidity & beta gates (e.g. `~AXGN`, `~GKOS`, `~ANF`, `~FIGS`, `~HNGE`, `~JAN`, `~AHR`).
* **4. Apex Outlier Exemption — Tier A (`~` / `Apex Outlier`)**:
  * Any Sector/Theme (including `Lagging`) + **`RS_Rating >= 99.0`** + **`52W Range >= 95.0%`** + **`Zacks == 1`** + liquidity & beta gates (e.g. `~LSCC`).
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
* **Theme & Sector:** `Lagging` theme (Macro Lagging, `Lagging (BU)`, or `Micro Lagging`) **AND** Non-Leading SPDR Sector — **except** when the theme's own dedicated sub-ETF ($\neq$ leading SPDR) independently fails `Rel vs SPY < 0`, `Abs < 0`, and `52W Range <= 42.0%` (e.g., Solar `TAN`).
* **Fundamentals & Liquidity:** Zacks Rank `4–5` (or **Zacks 3 Breakdown Exception (`^`)** when 1M Zacks Rank Change `<= 0` and (`Sh_RS <= 25` OR `>= 30%` off 52W High)), Price $\ge \$10$, Volume $\ge 1\text{M}$, `Beta >= 0.8`. Both `52H %` and `52L %` are displayed side by side.

---

## 3. TradingView Watchlist Segregation

The output pipeline renders two symmetrical watchlists with full 1:1 section indexing:
1. **TRADINGVIEW WATCHLIST : BULLISH**
   - Header: `###bullish_ETF,XBI,CIBR,XPH,IHI,Unassigned_Long,` — complete index of all active bullish section ETFs underneath (true Leading ETFs first, followed by Solo Leader buckets like `IHI`, then `Unassigned_Long` when present).
   - Stock Buckets: Each qualified stock appears once under its most granular labeled pure-play ETF (e.g., `###XBI | Biotech,...`, `###CIBR | Cybersecurity,...`, `###IHI | Medical Devices,...`). Counter-trend Apex Outliers whose ETF is on the Bearish side route cleanly to `###Unassigned_Long,...`.
2. **TRADINGVIEW WATCHLIST : BEARISH**
   - Header: `###bearish_ETF,SMH,OIH,XOP,COPX,ARKF,XME,TAN,ROBO,KBWB,XLI,EDUCATION,` — complete index of all active bearish section ETFs underneath (Lagging ETFs first, followed by remaining active bearish buckets, then `Unassigned_Short` when present).
   - Stock Buckets: Structurally broken stocks grouped under labeled thematic short vehicles (e.g., `###SMH | Semiconductors,...`, `###TAN | Solar Infrastructure,...`).
   - **Divergence Radar (`[DIVERGENCE RADAR]`)**: Whenever `###Unassigned_Short` is non-empty (Stage 4 breakdowns inside currently Bullish ETFs), prints a grouped breakdown below the Bearish block flagging `1–2` as isolated blowups and `3+` in one Bullish ETF as an early distribution/rotation warning.
3. **DAILY ROTATION DELTAS**
   - Prints `###New_Bullish_ETF,`, `###New_Bearish_ETF,`, `###Dropped_Bullish_ETF,`, and `###Dropped_Bearish_ETF,` comparing today's active `###bullish_ETF` / `###bearish_ETF` headers against the prior day's scan report (backward-compatible with legacy `###leading_ETF` / `###lagging_ETF` reports).

---

## 4. The Delta Watchlist & Historical Ledger

Because the engine is perfectly stateless day-over-day, memory is handled purely at the presentation tier out of flat JSON snapshots.
* **Days on List:** The Delta Engine compares today's surviving draft picks against yesterday's file. It visually appends the continuous `Days` a stock has successfully survived the cross-sectional cut.
* **Dropped Ledger:** Ejected candidates are recorded in `market_data/dropped_list/dropped_history.csv` along with their exit metrics for historical performance audit and re-entry monitoring.
