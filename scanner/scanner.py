import concurrent.futures
import glob
import importlib
import json
import logging
import os
import pickle
import pkgutil
import re
import sys
import time
import pandas as pd
import yfinance as yf

logging.getLogger("yfinance").setLevel(logging.CRITICAL)

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import strategies
from registry import SCREENER_REGISTRY
from config import screener_config as config

DATA_DIR = os.path.join(ROOT_DIR, "market_data", "screener_cache")
INPUT_FILES_DIR = os.path.join(ROOT_DIR, "market_data", "input_files")
OUTPUT_DIR = os.path.join(ROOT_DIR, "market_data", "screener_output")
IGNORE_FILE = os.path.join(DATA_DIR, "ignored_tickers.txt")
CACHE_FILE = os.path.join(DATA_DIR, "market_cache.pkl")
META_FILE = os.path.join(DATA_DIR, "cache_meta.json")
os.makedirs(DATA_DIR, exist_ok=True)

CATALYST_HISTORY_BARS = 35  # Catalyst only needs 22 daily bars

# Dynamically import all strategy modules
for _, module_name, _ in pkgutil.iter_modules(strategies.__path__):
    importlib.import_module(f"strategies.{module_name}")


def _to_float(val):
    if pd.isna(val):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(",", "").replace("$", "").replace("%", "")
    if not s or s.lower() in ("nan", "na", "n/a", "-"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def get_ignored_tickers() -> set:
    if os.path.exists(IGNORE_FILE):
        with open(IGNORE_FILE, "r") as f:
            return set(line.strip() for line in f if line.strip())
    return set()


def save_ignored_tickers(new_ignored: set):
    if not new_ignored:
        return
    current = get_ignored_tickers()
    to_add = sorted(new_ignored - current)
    if to_add:
        with open(IGNORE_FILE, "a") as f:
            for t in to_add:
                f.write(f"{t}\n")


def _load_meta() -> dict:
    if os.path.exists(META_FILE):
        try:
            with open(META_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _save_meta(meta: dict):
    with open(META_FILE, "w") as f:
        json.dump(meta, f, indent=2)


def _load_cache() -> dict:
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "rb") as f:
                data = pickle.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {}


def _save_cache(cache: dict):
    clean = {}
    for k, df in cache.items():
        if df is not None and not df.empty:
            df_clean = df.copy(deep=False)
            df_clean.attrs = {}
            clean[k] = df_clean
    tmp_file = CACHE_FILE + ".tmp"
    with open(tmp_file, "wb") as f:
        pickle.dump(clean, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp_file, CACHE_FILE)


def _extract_ticker_df(bulk_df: pd.DataFrame, ticker: str, single_ticker: bool = False) -> pd.DataFrame:
    if bulk_df is None or bulk_df.empty:
        return pd.DataFrame()
    try:
        if isinstance(bulk_df.columns, pd.MultiIndex):
            lvl0 = bulk_df.columns.get_level_values(0)
            lvl1 = bulk_df.columns.get_level_values(1)
            if ticker in lvl1:
                df = bulk_df.xs(ticker, axis=1, level=1)
            elif ticker in lvl0:
                df = bulk_df.xs(ticker, axis=1, level=0)
            else:
                return pd.DataFrame()
        elif single_ticker:
            df = bulk_df
        else:
            return pd.DataFrame()

        cols = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
        if "Close" not in cols:
            return pd.DataFrame()
        df = df[cols].dropna(subset=["Close"]).copy()
        if df.empty:
            return pd.DataFrame()
        if df.index.tzinfo is not None:
            df.index = df.index.tz_localize(None)
        df.index.name = "Date"
        return df
    except Exception:
        return pd.DataFrame()


# ---------------------------------------------------------
# 1. UNIVERSE SELECTION
#    - TS Daily/Hourly: pre-filtered by Zacks, Price, Volume
#    - Catalyst: full CSV universe (applies its own rules only)
# ---------------------------------------------------------
def get_all_tickers() -> tuple[dict, set]:
    try:
        all_files = glob.glob(os.path.join(INPUT_FILES_DIR, "**", "*_stocks.csv"), recursive=True)
        valid_files = []
        for f in all_files:
            match = re.search(r"(\d{8})_stocks\.csv", f)
            if match:
                valid_files.append((int(match.group(1)), f))

        if valid_files:
            valid_files.sort(key=lambda x: x[0])
            target_file = valid_files[-1][1]
        else:
            target_file = os.path.join(DATA_DIR, "stocks_universe.csv")

        df = pd.read_csv(target_file)
        total_raw = len(df)

        ticker_col = "Ticker" if "Ticker" in df.columns else df.columns[0]
        zacks_col = "Zacks Rank" if "Zacks Rank" in df.columns else None
        rev_col = "Zacks Rank Change Indicator" if "Zacks Rank Change Indicator" in df.columns else None
        price_col = next((c for c in ["Last Close", "Price", "Close"] if c in df.columns), None)
        vol_col = next((c for c in ["Avg Volume", "Volume"] if c in df.columns), None)

        allowed_zacks = set(getattr(config, "ALLOWED_ZACKS_RANKS", [1, 2, 3]))
        blocked_zacks = set(getattr(config, "BLOCK_ZACKS_RANKS", [4, 5]))
        block_neg_rev = bool(getattr(config, "BLOCK_NEGATIVE_REVISION", True))
        block_lagging_themes = bool(getattr(config, "BLOCK_LAGGING_THEMES", True))
        min_price = float(getattr(config, "MIN_PRICE", 10.0))
        min_vol = float(getattr(config, "MIN_AVG_VOLUME_20D", 1_000_000))
        catalyst_enabled = getattr(config, "STRATEGIES", {}).get("Bullish_Catalyst", True)

        # Load latest TABELA lagging ETFs & theme mappers once (if theme blocking is enabled)
        lagging_etfs = set()
        if block_lagging_themes:
            try:
                from scripts.review_holdings import parse_latest_daily_report, _extract_etf_tokens
                from themes.company_theme_engine import COMPANY_THEME
                from themes.industry_theme_engine import INDUSTRY_THEME
                from themes.stock_mapper import map_stock_theme
                from themes.theme_translation_engine import THEME_ETF_MAPPING, THEME_TRANSLATION

                report = parse_latest_daily_report()
                lagging_etfs = report.get("lagging_etfs", set())
            except Exception:
                lagging_etfs = set()

        ignored = get_ignored_tickers()
        all_tickers = {}
        ts_eligible = set()
        blocked_z45 = 0
        blocked_rev = 0
        blocked_lag = 0

        for _, row in df.iterrows():
            t = str(row[ticker_col]).strip().replace(".", "-")
            if t in ignored or t.lower() == "nan" or not t:
                continue

            rank = None
            if zacks_col:
                z_val = _to_float(row[zacks_col])
                if z_val is not None:
                    rank = int(z_val)

            # Hard Block 1: Zacks 4 & 5 blocked across ALL scanners (including Catalyst)
            if rank in blocked_zacks:
                blocked_z45 += 1
                continue

            # Hard Block 2: Negative Zacks revision blocked across ALL scanners
            if block_neg_rev and rev_col:
                rev_val = _to_float(row[rev_col])
                if rev_val is not None and rev_val < 0:
                    blocked_rev += 1
                    continue

            # Hard Block 3: Lagging Theme ETF blocked across ALL scanners
            if block_lagging_themes and lagging_etfs:
                t_up = t.upper()
                ind_key = str(row.get("Industry", "")).strip().lower()
                if t_up in COMPANY_THEME:
                    m_theme = COMPANY_THEME[t_up]
                elif ind_key in INDUSTRY_THEME:
                    m_theme = INDUSTRY_THEME[ind_key]
                else:
                    m_theme = map_stock_theme(row.get("Industry", ""), row.get("Sector", ""))
                etf_theme = THEME_TRANSLATION.get(m_theme, m_theme)
                theme_etfs = _extract_etf_tokens(
                    THEME_ETF_MAPPING.get(m_theme) or THEME_ETF_MAPPING.get(etf_theme)
                )
                if any(e in lagging_etfs for e in theme_etfs):
                    blocked_lag += 1
                    continue

            zacks_ok = (not zacks_col) or (rank in allowed_zacks)

            price_ok = True
            if price_col:
                p_val = _to_float(row[price_col])
                price_ok = p_val is not None and p_val > min_price

            vol_ok = True
            if vol_col:
                v_val = _to_float(row[vol_col])
                vol_ok = v_val is not None and v_val > min_vol

            if zacks_ok and price_ok and vol_ok:
                ts_eligible.add(t)
                all_tickers[t] = rank
            elif catalyst_enabled:
                # Catalyst has no global Price/AvgVol/Zacks-3 filter (but still obeys Zacks 4-5, Neg Rev, Lagging Theme blocks)
                all_tickers[t] = rank

        print(
            f"Universe: {os.path.basename(target_file)} | "
            f"TS Eligible: {len(ts_eligible)} / {total_raw} "
            f"(Zacks {sorted(allowed_zacks)}, Price > ${min_price:g}, Vol > {int(min_vol):,}) | "
            f"Catalyst Pool: {len(all_tickers)} | "
            f"Blocked: {blocked_z45} Zacks 4-5, {blocked_rev} Neg Rev, {blocked_lag} Lagging Theme"
        )
        return all_tickers, ts_eligible

    except Exception as e:
        print(f"Error reading universe: {e}")
        return {}, set()


# ---------------------------------------------------------
# 2. BULK-ONLY LOCAL CACHE SYNC (Zero Per-Ticker API Calls)
#    - TS tickers keep 5y history (~1,350 bars)
#    - Catalyst-only tickers keep 35 bars (~2mo initial pull)
# ---------------------------------------------------------
def sync_market_cache(tickers: list[str], ts_eligible: set, latest_market_date: str | None) -> dict:
    cache = _load_cache()
    meta = _load_meta()
    max_bars = int(getattr(config, "MAX_HISTORY_BARS", 1350))
    cache_dirty = False

    # One-time migration from legacy per-ticker CSVs
    migrated = 0
    for t in tickers:
        if t not in cache:
            legacy_csv = os.path.join(DATA_DIR, f"cache_{t}.csv")
            if os.path.exists(legacy_csv):
                try:
                    df_csv = pd.read_csv(legacy_csv, index_col="Date", parse_dates=True)
                    if not df_csv.empty and "Close" in df_csv.columns:
                        if df_csv.index.tzinfo is not None:
                            df_csv.index = df_csv.index.tz_localize(None)
                        cols = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df_csv.columns]
                        keep = max_bars if t in ts_eligible else CATALYST_HISTORY_BARS
                        cache[t] = df_csv[cols].dropna(subset=["Close"]).tail(keep)
                        migrated += 1
                        cache_dirty = True
                except Exception:
                    pass
    if migrated:
        print(f"Migrated {migrated} cached stocks into consolidated binary cache.")

    # Track tickers that already had a 5y history pull so young IPOs (<250 bars) aren't re-fetched every run
    full_history_checked = set(meta.get("full_history_checked", []))

    # Partition missing tickers: TS needs 5y, Catalyst-only needs 2mo
    missing_ts = [
        t for t in tickers
        if t in ts_eligible and (
            t not in cache
            or cache[t].empty
            or (len(cache[t]) < 250 and t not in full_history_checked)
        )
    ]
    missing_cat = [
        t for t in tickers
        if t not in ts_eligible and (t not in cache or cache[t].empty)
    ]

    stale_tickers = []
    if latest_market_date:
        skip_set = set(missing_ts) | set(missing_cat)
        cached_eligible = 0
        actual_stale = []
        for t in tickers:
            if t not in skip_set and t in cache and not cache[t].empty:
                cached_eligible += 1
                last_dt = cache[t].index[-1].strftime("%Y%m%d")
                if last_dt < latest_market_date:
                    actual_stale.append(t)

        stale_ratio = (len(actual_stale) / cached_eligible) if cached_eligible else 0.0
        if meta.get("last_synced_date") != latest_market_date:
            stale_tickers = actual_stale
        elif stale_ratio > 0.05:
            print(
                f"Cache incomplete for {latest_market_date} "
                f"({len(actual_stale)}/{cached_eligible} cached stocks stale) — resuming sync..."
            )
            stale_tickers = actual_stale

    new_ignored = set()

    # 1. Bulk 5y download for missing/short TS tickers
    if missing_ts:
        print(f"Fetching 5y history in bulk for {len(missing_ts)} TS-eligible stocks...")
        chunk_size = 200
        for i in range(0, len(missing_ts), chunk_size):
            chunk = missing_ts[i : i + chunk_size]
            try:
                bulk_df = yf.download(
                    chunk, period="5y", interval="1d", progress=False, auto_adjust=True, threads=True
                )
                for t in chunk:
                    df_t = _extract_ticker_df(bulk_df, t, single_ticker=(len(chunk) == 1))
                    if not df_t.empty:
                        cache[t] = df_t.tail(max_bars)
                        full_history_checked.add(t)
                        cache_dirty = True
                    elif t not in cache:
                        new_ignored.add(t)
            except Exception:
                pass

    # 2. Bulk 2mo download for missing Catalyst-only tickers (tiny payload)
    if missing_cat:
        print(f"Fetching 2mo history in bulk for {len(missing_cat)} Catalyst-only stocks...")
        chunk_size = 500
        for i in range(0, len(missing_cat), chunk_size):
            chunk = missing_cat[i : i + chunk_size]
            try:
                bulk_df = yf.download(
                    chunk, period="2mo", interval="1d", progress=False, auto_adjust=True, threads=True
                )
                for t in chunk:
                    df_t = _extract_ticker_df(bulk_df, t, single_ticker=(len(chunk) == 1))
                    if not df_t.empty:
                        cache[t] = df_t.tail(CATALYST_HISTORY_BARS)
                        cache_dirty = True
                    else:
                        new_ignored.add(t)
            except Exception:
                pass

    save_ignored_tickers(new_ignored)

    # 3. Bulk 5d delta ONLY for stale cached tickers (once per trading day)
    if stale_tickers:
        print(f"Fetching 5d delta in bulk for {len(stale_tickers)} cached stocks...")
        chunk_size = 200
        for i in range(0, len(stale_tickers), chunk_size):
            chunk = stale_tickers[i : i + chunk_size]
            try:
                bulk_df = yf.download(
                    chunk, period="5d", interval="1d", progress=False, auto_adjust=True, threads=True
                )
                for t in chunk:
                    delta = _extract_ticker_df(bulk_df, t, single_ticker=(len(chunk) == 1))
                    if not delta.empty:
                        merged = pd.concat([cache[t], delta])
                        merged = merged[~merged.index.duplicated(keep="last")].sort_index()
                        keep = max_bars if t in ts_eligible else CATALYST_HISTORY_BARS
                        cache[t] = merged.dropna(subset=["Close"]).tail(keep)
                        cache_dirty = True
            except Exception as e:
                print(f"  [Chunk {i // chunk_size + 1} delta error: {e}]")

    if not missing_ts and not missing_cat and not stale_tickers:
        print("Local cache is up-to-date. Zero stock API calls needed.")

    meta_dirty = False
    if latest_market_date:
        post_cached = 0
        post_stale = 0
        for t in tickers:
            df_t = cache.get(t)
            if df_t is not None and not df_t.empty:
                post_cached += 1
                if df_t.index[-1].strftime("%Y%m%d") < latest_market_date:
                    post_stale += 1

        sync_complete = post_cached > 0 and (post_stale / post_cached) <= 0.05
        if sync_complete:
            if meta.get("last_synced_date") != latest_market_date:
                meta["last_synced_date"] = latest_market_date
                meta_dirty = True
        else:
            if meta.get("last_synced_date") == latest_market_date:
                meta["last_synced_date"] = None
                meta_dirty = True
            print(
                f"Warning: {post_stale}/{post_cached} cached stocks still behind {latest_market_date}. "
                "Cache not marked up-to-date; next run will retry."
            )
    if len(full_history_checked) != len(meta.get("full_history_checked", [])):
        meta["full_history_checked"] = sorted(full_history_checked)
        meta_dirty = True
    if meta_dirty:
        _save_meta(meta)

    if cache_dirty:
        _save_cache(cache)

    return cache


# ---------------------------------------------------------
# 3. STOCK EVALUATION (Filter First, Resample Second)
# ---------------------------------------------------------
def evaluate_stock(
    ticker: str,
    zacks_rank: int | None,
    is_ts_eligible: bool,
    df_daily: pd.DataFrame | None,
    latest_market_date: str | None = None,
) -> list[dict]:
    results = []
    try:
        if df_daily is None or df_daily.empty:
            return results

        if latest_market_date:
            last_dt = df_daily.index[-1].strftime("%Y%m%d")
            if last_dt > latest_market_date:
                df_daily = df_daily[df_daily.index <= pd.Timestamp(latest_market_date)]
                if df_daily.empty:
                    return results

        if len(df_daily) < 22:
            return results

        market_date = df_daily.index[-1].strftime("%Y%m%d")
        if latest_market_date and market_date != latest_market_date:
            return results

        df_daily = df_daily.copy(deep=False)
        df_daily.attrs = {}

        enabled_strategies = getattr(config, "STRATEGIES", {})

        # 1. Bullish_Catalyst: runs on ALL stocks using ONLY its own internal rules
        if enabled_strategies.get("Bullish_Catalyst", True) and "Bullish_Catalyst" in SCREENER_REGISTRY:
            try:
                res = SCREENER_REGISTRY["Bullish_Catalyst"](df_daily, None, None)
                is_hit = res[0] if isinstance(res, tuple) else res
                if is_hit:
                    results.append({
                        "marketdate": market_date,
                        "screener_name": "Bullish_Catalyst",
                        "stock": ticker,
                    })
            except Exception:
                pass

        # 2. TS Daily & TS Hourly: apply global Zacks, Price, Volume, ADR filters BEFORE resampling
        if not is_ts_eligible or len(df_daily) < 35:
            return results

        allowed_zacks = set(getattr(config, "ALLOWED_ZACKS_RANKS", [1, 2, 3]))
        if zacks_rank is not None and zacks_rank not in allowed_zacks:
            return results

        close_price = float(df_daily["Close"].iloc[-1])
        if close_price <= getattr(config, "MIN_PRICE", 10.0):
            return results

        avg_vol_20 = df_daily["Volume"].tail(20).mean()
        if pd.isna(avg_vol_20) or avg_vol_20 <= getattr(config, "MIN_AVG_VOLUME_20D", 1_000_000):
            return results

        recent_adr = ((df_daily["High"] - df_daily["Low"]) / df_daily["Close"] * 100).tail(20).mean()
        if pd.isna(recent_adr) or recent_adr < getattr(config, "MIN_ADR_PERCENT", 3.0):
            return results

        # 3. Resample Weekly & Monthly ONLY for stocks passing all TS filters
        #    (Each strategy enforces its own minimum weekly/monthly history so IPOs aren't blocked)
        resample_rules = {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}
        df_weekly = df_daily.resample("W-FRI").agg(resample_rules).dropna()
        df_monthly = df_daily.resample("ME").agg(resample_rules).dropna()
        df_weekly.attrs = {}
        df_monthly.attrs = {}

        for screen_name, screen_func in SCREENER_REGISTRY.items():
            if screen_name == "Bullish_Catalyst":
                continue
            if not enabled_strategies.get(screen_name, True):
                continue

            try:
                res = screen_func(df_daily, df_weekly, df_monthly)
                is_hit = res[0] if isinstance(res, tuple) else res
                if is_hit:
                    results.append({
                        "marketdate": market_date,
                        "screener_name": screen_name,
                        "stock": ticker,
                    })
            except Exception:
                continue

    except Exception:
        return results

    return results


def _severity_label(sev: int) -> str:
    if sev >= 3:
        return "ALIGNED"
    if sev == 2:
        return "WATCH"
    if sev == 1:
        return "RISK"
    return "FLIPPED"


def run_theme_alignment_review(df_new: pd.DataFrame, csv_file: str):
    """Cross-check all matched scanner stocks against TABELA themes, sectors, Zacks & RS."""
    try:
        from scripts.review_holdings import build_review_context
        from config.runtime_context import context

        report, inspect_position = build_review_context()

        unique_tickers = df_new["stock"].unique().tolist()
        eval_map = {}
        for t in unique_tickers:
            t_up = str(t).strip().upper()
            res = inspect_position(t_up, "long")
            if res["Kind"] == "Unknown" and "-" in t_up:
                alt = inspect_position(t_up.replace("-", "."), "long")
                if alt["Kind"] != "Unknown":
                    res = alt
                    res["Ticker"] = t_up
            eval_map[t] = res

        # Enrich screener_results.csv with theme & alignment columns
        df_enriched = df_new.copy()
        df_enriched["theme"] = df_enriched["stock"].map(lambda t: eval_map[t]["Theme"])
        df_enriched["sector"] = df_enriched["stock"].map(lambda t: eval_map[t]["Sector"])
        df_enriched["alignment"] = df_enriched["stock"].map(lambda t: _severity_label(eval_map[t]["Severity"]))
        df_enriched["assessment"] = df_enriched["stock"].map(lambda t: eval_map[t]["Assessment"])
        df_enriched.to_csv(csv_file, index=False)

        total_unique = len(unique_tickers)
        aligned_unique = sum(1 for r in eval_map.values() if r["Severity"] >= 3)

        lines_out = []
        lines_out.append("\n" + "=" * 104)
        lines_out.append(
            f"TABELA SCANNER THEME & ALIGNMENT CHECK  |  Report: {report['report_date']}  |  "
            f"ALIGNED: {aligned_unique}/{total_unique} unique stocks"
        )
        lines_out.append(f"Tape Read: {report['tape_read']}")
        if str(report["report_date"]) != str(context.market_date):
            lines_out.append(
                f"! STALE REPORT: Latest daily report is {report['report_date']} vs Zacks feed {context.market_date} — run main.bat first!"
            )
        lines_out.append("=" * 104)

        md_sections = []
        for strategy in df_new["screener_name"].unique():
            strat_tickers = df_new[df_new["screener_name"] == strategy]["stock"].unique().tolist()
            # Sort ALIGNED to top (Severity 4 -> 3 -> 2 -> 1 -> 0), then ticker A-Z
            rows = sorted(
                [eval_map[t] for t in strat_tickers],
                key=lambda r: (-r["Severity"], r["Ticker"]),
            )
            strat_aligned = sum(1 for r in rows if r["Severity"] >= 3)

            lines_out.append(f"\n[{strategy}] ({strat_aligned}/{len(rows)} aligned)")
            lines_out.append(f"  {'Ticker':<8} Assessment")
            lines_out.append("  " + "-" * 100)
            for r in rows:
                lines_out.append(f"  {r['Ticker']:<8} {r['Assessment']}")

            md_rows = ["| Ticker | Alignment | Theme | Assessment |", "| --- | --- | --- | --- |"]
            for r in rows:
                md_rows.append(
                    f"| {r['Ticker']} | {_severity_label(r['Severity'])} | {r['Theme']} | "
                    f"{r['Assessment'].replace('|', '/')} |"
                )
            md_sections.append(f"## {strategy} ({strat_aligned}/{len(rows)} aligned)\n" + "\n".join(md_rows))

        md_path = os.path.join(OUTPUT_DIR, "screener_theme_review.md")
        md_text = (
            f"# TABELA Scanner Theme & Alignment Check (`{report['report_date']}`)\n"
            f"**Aligned:** `{aligned_unique}/{total_unique}` unique stocks\n"
            f"**Tape Read:** {report['tape_read']}\n\n"
            + "\n\n".join(md_sections)
            + "\n"
        )
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_text)

        lines_out.append("\n" + "=" * 104)
        lines_out.append(f"Saved Markdown copy -> {md_path}")
        lines_out.append("=" * 104)

        terminal_text = "\n".join(lines_out)
        try:
            print(terminal_text)
        except UnicodeEncodeError:
            print(terminal_text.encode("ascii", "replace").decode("ascii"))

    except Exception as e:
        print(f"\n[Theme Alignment Check skipped: {e}]")


# ---------------------------------------------------------
# 4. RUNNER & PERSISTENCE
# ---------------------------------------------------------
def run_scan():
    t0 = time.perf_counter()

    tickers_dict, ts_eligible = get_all_tickers()
    tickers = list(tickers_dict.keys())
    if not tickers:
        print("\nNo eligible tickers found.")
        return

    # Determine latest market trading session date via SPY (1 lightweight call)
    latest_market_date = None
    try:
        spy_raw = yf.download("SPY", period="5d", progress=False)
        spy = _extract_ticker_df(spy_raw, "SPY", single_ticker=True)
        if not spy.empty:
            latest_market_date = spy.index[-1].strftime("%Y%m%d")
        else:
            print("Yahoo Finance rate limit detected on SPY check. Running offline from local cache...")
    except Exception as e:
        print(f"Market date check failed ({e}). Running offline from local cache...")

    cache = sync_market_cache(tickers, ts_eligible, latest_market_date)

    # If SPY check failed (offline / rate-limited), infer the modal latest date from TS-eligible cache
    if not latest_market_date:
        from collections import Counter
        date_counts = Counter(
            cache[t].index[-1].strftime("%Y%m%d")
            for t in ts_eligible
            if t in cache and not cache[t].empty
        )
        if date_counts:
            latest_market_date = date_counts.most_common(1)[0][0]
            print(f"Offline fallback: evaluating cached session {latest_market_date}.")

    if latest_market_date:
        fresh_total = sum(
            1 for t in tickers
            if t in cache and not cache[t].empty and cache[t].index[-1].strftime("%Y%m%d") >= latest_market_date
        )
        fresh_ts = sum(
            1 for t in ts_eligible
            if t in cache and not cache[t].empty and cache[t].index[-1].strftime("%Y%m%d") >= latest_market_date
        )
        print(f"Coverage for {latest_market_date}: TS {fresh_ts}/{len(ts_eligible)} | Total {fresh_total}/{len(tickers)}")

    all_matches = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = [
            executor.submit(
                evaluate_stock, t, tickers_dict[t], t in ts_eligible, cache.get(t), latest_market_date
            )
            for t in tickers
        ]
        for future in concurrent.futures.as_completed(futures):
            res = future.result()
            if res:
                all_matches.extend(res)

    csv_file = os.path.join(OUTPUT_DIR, "screener_results.csv")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    names_map = {
        "Bullish_TS_Daily": "Bullish_daily",
        "Bullish_TS_Hourly": "Bullish_hourly",
        "BBC": "bbc",
        "Bullish_Catalyst": "Bullish_catalyst",
    }

    df_new = pd.DataFrame(all_matches) if all_matches else pd.DataFrame()
    if not df_new.empty and latest_market_date:
        df_new = df_new[df_new["marketdate"] == latest_market_date]

    if not df_new.empty:
        df_new["screener_name"] = df_new["screener_name"].replace(names_map)

        def get_strategy_rank(val):
            if pd.isna(val):
                return 99
            s = str(val).upper()
            if "DAILY" in s:
                return 1
            if "HOURLY" in s:
                return 2
            if s == "BBC":
                return 3
            if "CATALYST" in s:
                return 4
            return 99

        df_new["strategy_rank"] = df_new["screener_name"].apply(get_strategy_rank)
        df_new = df_new.sort_values(by=["strategy_rank", "screener_name", "stock"], ascending=[True, True, True])
        df_new = df_new.drop(columns=["strategy_rank"])

        df_new.to_csv(csv_file, index=False)

        # -----------------------------------------------------
        # TRADINGVIEW WATCHLIST EXPORT BUILDER
        # -----------------------------------------------------
        print("\n" + "=" * 80)
        print("                      TRADINGVIEW WATCHLIST EXPORT                       ")
        print("=" * 80)

        for strategy in df_new["screener_name"].unique():
            matched_tickers = df_new[df_new["screener_name"] == strategy]["stock"].unique().tolist()
            if matched_tickers:
                ticker_string = ",".join(matched_tickers)
                print(f"###{strategy},{ticker_string},")

        print("=" * 80)

        # Cross-check matched scanner stocks against TABELA themes, sectors, Zacks & RS
        run_theme_alignment_review(df_new, csv_file)
    else:
        print("\nNo matches found today across any registered screeners.")
        pd.DataFrame(columns=["marketdate", "screener_name", "stock"]).to_csv(csv_file, index=False)

    elapsed = time.perf_counter() - t0
    print(f"Scan completed in {elapsed:.2f}s.\n")


if __name__ == "__main__":
    run_scan()
