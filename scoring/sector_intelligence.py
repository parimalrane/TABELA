import pandas as pd
import math
from typing import Dict, Any, Tuple, List
from datetime import datetime
import os
import re

from config.config import SECTOR_COMPOSITE_WEIGHTS, SECTOR_CLASSIFICATION_CONFIG

SPDR_MAP = SECTOR_CLASSIFICATION_CONFIG["SPDR_MAP"]

def get_historical_etf_path(current_path: str, days_back: int = 7) -> str:
    from datetime import datetime, timedelta
    import glob
    
    if not current_path or not os.path.exists(current_path):
        return None
        
    match = re.search(r'(\d{8})_ETF\.csv', str(current_path))
    if not match:
        return None
        
    current_date_str = match.group(1)
    current_date = datetime.strptime(current_date_str, "%Y%m%d")
    target_date = current_date - timedelta(days=days_back)
    
    base_dir = os.path.dirname(os.path.dirname(current_path))
    month_folder = target_date.strftime("%Y-%m")
    target_dir = os.path.join(base_dir, month_folder)
    
    if not os.path.exists(target_dir):
        # Walk back another month if needed
        target_date = target_date.replace(day=1) - timedelta(days=1)
        month_folder = target_date.strftime("%Y-%m")
        target_dir = os.path.join(base_dir, month_folder)
        if not os.path.exists(target_dir):
            return None
            
    # Find closest file on or before target date
    files = sorted(glob.glob(os.path.join(target_dir, "*_ETF.csv")), reverse=True)
    target_date_str = target_date.strftime("%Y%m%d")
    
    for f in files:
        f_match = re.search(r'(\d{8})_ETF\.csv', f)
        if f_match and f_match.group(1) <= target_date_str:
            return f
            
    return files[0] if files else None


def get_historical_stocks_path(current_path: str, days_back: int = 7) -> str:
    from datetime import datetime, timedelta
    import glob

    if not current_path or not os.path.exists(current_path):
        return None

    match = re.search(r'(\d{8})_stocks\.csv', str(current_path))
    if not match:
        return None

    current_date_str = match.group(1)
    current_date = datetime.strptime(current_date_str, "%Y%m%d")
    target_date = current_date - timedelta(days=days_back)

    base_dir = os.path.dirname(os.path.dirname(current_path))
    month_folder = target_date.strftime("%Y-%m")
    target_dir = os.path.join(base_dir, month_folder)

    if not os.path.exists(target_dir):
        target_date = target_date.replace(day=1) - timedelta(days=1)
        month_folder = target_date.strftime("%Y-%m")
        target_dir = os.path.join(base_dir, month_folder)
        if not os.path.exists(target_dir):
            return None

    files = sorted(glob.glob(os.path.join(target_dir, "*_stocks.csv")), reverse=True)
    target_date_str = target_date.strftime("%Y%m%d")

    for f in files:
        f_match = re.search(r'(\d{8})_stocks\.csv', f)
        if f_match and f_match.group(1) <= target_date_str:
            return f

    return files[0] if files else None

class SectorIntelligence:
    def __init__(self, current_etf_path: str, historical_etf_path: str = None):
        """
        Initializes the SectorIntelligence engine using point-in-time ETF files.
        :param current_etf_path: Path to the current day's _ETF.csv
        :param historical_etf_path: Optional path to a past _ETF.csv to measure momentum rotation.
        """
        self.current_etf_path = current_etf_path
        self.historical_etf_path = historical_etf_path
        self.current_df = self._load_csv(self.current_etf_path)
        self.historical_df = self._load_csv(self.historical_etf_path) if historical_etf_path else None

    def _load_csv(self, path: str) -> pd.DataFrame:
        if not path or not os.path.exists(path):
            return pd.DataFrame()
        try:
            return pd.read_csv(path, encoding='utf-16')
        except UnicodeError:
            try:
                return pd.read_csv(path, encoding='utf-8')
            except Exception:
                return pd.DataFrame()

    def generate_intelligence_report(self) -> Dict[str, Any]:
        """
        Generates sector strength scores, excess returns vs SPY, and rotation changes.
        """
        if self.current_df.empty:
            return {}

        df = self.current_df.copy()
        hist_df = self.historical_df.copy() if self.historical_df is not None else pd.DataFrame()

        # Isolate SPY returns for baseline Relative Strength calculation
        spy_1m = 0.0
        spy_row = df[df['Ticker'] == 'SPY']
        if not spy_row.empty:
            spy_val = pd.to_numeric(spy_row.iloc[0].get("Performance 1M (%)", 0), errors='coerce')
            if pd.notna(spy_val):
                spy_1m = spy_val

        sector_data = []

        for ticker, name in SPDR_MAP.items():
            row_eval = df[df['Ticker'] == ticker]
            if row_eval.empty:
                continue
                
            row = row_eval.iloc[0]
            
            p1w = pd.to_numeric(row.get("Performance 1W (%)", 0), errors='coerce')
            p1m = pd.to_numeric(row.get("Performance 1M (%)", 0), errors='coerce')
            p3m = pd.to_numeric(row.get("Performance 3M (%)", 0), errors='coerce')
            pytd = pd.to_numeric(row.get("Performance YTD (%)", row.get("Performance 1Y (%)", 0)), errors='coerce')
            
            p1w = p1w if pd.notna(p1w) else 0.0
            p1m = p1m if pd.notna(p1m) else 0.0
            p3m = p3m if pd.notna(p3m) else 0.0
            pytd = pytd if pd.notna(pytd) else 0.0

            # Sector Strength Score Logic
            # Using configurable weights to build composite score (e.g., heavily weighting 1M and 1Q)
            w_1w = SECTOR_COMPOSITE_WEIGHTS.get("Performance 1W (%)", 0.0)
            w_1m = SECTOR_COMPOSITE_WEIGHTS.get("Performance 1M (%)", 0.0)
            w_3m = SECTOR_COMPOSITE_WEIGHTS.get("Performance 3M (%)", 0.0)
            w_ytd = SECTOR_COMPOSITE_WEIGHTS.get("Performance YTD (%)", 0.0)
            composite_score = (p1w * w_1w) + (p1m * w_1m) + (p3m * w_3m) + (pytd * w_ytd)

            excess_vs_spy_1m = p1m - spy_1m

            # Default historical rank/score to current if history is missing 
            # We will calculate ranks properly afterwards across the whole dataset
            sector_data.append({
                'Ticker': ticker,
                'Name': name,
                '1W': p1w,
                '1M': p1m,
                '3M': p3m,
                'YTD': pytd,
                'Score': composite_score,
                'Excess_1M': excess_vs_spy_1m,
                'Historical_Score': 0.0 # Placeholder
            })

        result_df = pd.DataFrame(sector_data)
        if result_df.empty:
            return {}

        if not hist_df.empty:
             for idx, s_row in result_df.iterrows():
                 t = s_row['Ticker']
                 h_row_eval = hist_df[hist_df['Ticker'] == t]
                 if not h_row_eval.empty:
                     h_row = h_row_eval.iloc[0]
                     h1w = pd.to_numeric(h_row.get("Performance 1W (%)", 0), errors='coerce')
                     h1w = h1w if pd.notna(h1w) else 0.0
                     h1m = pd.to_numeric(h_row.get("Performance 1M (%)", 0), errors='coerce')
                     h1m = h1m if pd.notna(h1m) else 0.0
                     h3m = pd.to_numeric(h_row.get("Performance 3M (%)", 0), errors='coerce')
                     h3m = h3m if pd.notna(h3m) else 0.0
                     hytd = pd.to_numeric(h_row.get("Performance YTD (%)", h_row.get("Performance 1Y (%)", 0)), errors='coerce')
                     hytd = hytd if pd.notna(hytd) else 0.0
                     
                     w_1w = SECTOR_COMPOSITE_WEIGHTS.get("Performance 1W (%)", 0.0)
                     w_1m = SECTOR_COMPOSITE_WEIGHTS.get("Performance 1M (%)", 0.0)
                     w_3m = SECTOR_COMPOSITE_WEIGHTS.get("Performance 3M (%)", 0.0)
                     w_ytd = SECTOR_COMPOSITE_WEIGHTS.get("Performance YTD (%)", 0.0)
                     hist_score = (h1w * w_1w) + (h1m * w_1m) + (h3m * w_3m) + (hytd * w_ytd)
                     result_df.at[idx, 'Historical_Score'] = hist_score
                 else:
                     result_df.at[idx, 'Historical_Score'] = s_row['Score']

        # Rank based on current score
        result_df['Rank'] = result_df['Score'].rank(ascending=False, method='min')
        
        # Rank based on historical score
        if 'Historical_Score' in result_df.columns:
            result_df['Historical_Rank'] = result_df['Historical_Score'].rank(ascending=False, method='min')
            result_df['Rank_Delta'] = result_df['Historical_Rank'] - result_df['Rank'] # Positive means improved
        else:
            result_df['Rank_Delta'] = 0

        result_df = result_df.sort_values('Rank')

        top_n_leaders = SECTOR_CLASSIFICATION_CONFIG["TOP_N_LEADERS"]
        bottom_n_laggards = SECTOR_CLASSIFICATION_CONFIG["BOTTOM_N_LAGGARDS"]

        # Determine state
        def derive_status(row):
            rank = row['Rank']
            r_delta = row['Rank_Delta']
            if rank <= top_n_leaders:
                return "LEADING"
            elif rank >= len(result_df) - bottom_n_laggards + 1:
                return "LAGGING"
            elif r_delta >= SECTOR_CLASSIFICATION_CONFIG["IMPROVING_RANK_DELTA"]:
                return "IMPROVING"
            elif r_delta <= SECTOR_CLASSIFICATION_CONFIG["DETERIORATING_RANK_DELTA"]:
                return "DETERIORATING"
            return "NEUTRAL"
        
        result_df['Status'] = result_df.apply(derive_status, axis=1)

        long_watchlist = result_df[result_df['Rank'] <= top_n_leaders]['Name'].tolist()
        short_watchlist = result_df[result_df['Rank'] >= len(result_df) - bottom_n_laggards + 1]['Name'].tolist()
        rotation_watchlist = result_df[(result_df['Rank_Delta'] >= SECTOR_CLASSIFICATION_CONFIG["IMPROVING_RANK_DELTA"]) & (result_df['Rank'] > top_n_leaders)]['Name'].tolist()


        output_data = {
            "sectors": result_df.to_dict('records'),
            "long_watchlist": long_watchlist,
            "short_watchlist": short_watchlist,
            "rotation_watchlist": rotation_watchlist
        }
        
        return output_data

    @staticmethod
    def _clean_numeric_series(series: pd.Series) -> pd.Series:
        s = series.astype(str).str.replace(r'[%$,]', '', regex=True).str.strip()
        s = s.str.replace(r'^\((.*)\)$', r'-\1', regex=True)
        return pd.to_numeric(s, errors='coerce')

    @classmethod
    def generate_synthetic_report(cls, stocks_df: pd.DataFrame, historical_stocks_path: str = None) -> Dict[str, Any]:
        """
        Synthetically replicates Sector Intelligence directly from stocks.csv when ETF.csv is absent.
        Groups stocks by ZACKS_TO_SPDR and computes per-sector median 1W, 4W, 12W, YTD returns.
        """
        if stocks_df is None or stocks_df.empty or "Sector" not in stocks_df.columns:
            return {}

        from config.config import ZACKS_TO_SPDR

        def _cap_weighted_avg(values: pd.Series, caps: pd.Series, max_weight: float = 0.25) -> float:
            tmp = pd.DataFrame({"v": values, "c": caps}).dropna(subset=["v"])
            if tmp.empty:
                return 0.0
            valid_c = tmp["c"].where(tmp["c"] > 0)
            if valid_c.notna().any() and valid_c.fillna(0).sum() > 0:
                w = valid_c.fillna(0.0).copy()
                w = w / w.sum()
                if len(w) > int(1.0 / max_weight):
                    for _ in range(5):
                        over = w > max_weight
                        if not over.any():
                            break
                        excess = (w[over] - max_weight).sum()
                        w[over] = max_weight
                        under = ~over
                        under_sum = w[under].sum()
                        if under_sum > 0:
                            w[under] += excess * (w[under] / under_sum)
                        else:
                            break
                    w = w / w.sum()
                return float((tmp["v"] * w).sum())
            return float(tmp["v"].median())

        def _compute_sector_table(df_in: pd.DataFrame):
            work = df_in.copy()
            work["_SPDR"] = work["Sector"].map(ZACKS_TO_SPDR)
            work = work[work["_SPDR"].notna()].copy()
            if work.empty:
                return pd.DataFrame(), 0.0

            col_1w = "% Price Change (1 Week)"
            col_1m = "% Price Change (4 Weeks)"
            col_3m = "% Price Change (12 Weeks)"
            col_ytd = "% Price Change (YTD)" if "% Price Change (YTD)" in work.columns else "Relative Price Change (YTD)"

            work["_1w"] = cls._clean_numeric_series(work[col_1w]) if col_1w in work.columns else 0.0
            work["_1m"] = cls._clean_numeric_series(work[col_1m]) if col_1m in work.columns else 0.0
            work["_3m"] = cls._clean_numeric_series(work[col_3m]) if col_3m in work.columns else 0.0
            work["_ytd"] = cls._clean_numeric_series(work[col_ytd]) if col_ytd in work.columns else 0.0
            work["_mcap"] = cls._clean_numeric_series(work["Market Cap (mil)"]) if "Market Cap (mil)" in work.columns else pd.Series(pd.NA, index=work.index)
            work["_px"] = cls._clean_numeric_series(work["Last Close"]) if "Last Close" in work.columns else pd.Series(pd.NA, index=work.index)

            # SPY proxy: top 500 institutional stocks by Market Cap
            inst_all = work[(work["_mcap"].fillna(0) >= 500.0) & (work["_px"].fillna(0) >= 5.0)]
            spy_proxy = inst_all.nlargest(500, "_mcap") if len(inst_all) >= 50 else work
            univ_1m = _cap_weighted_avg(spy_proxy["_1m"], spy_proxy["_mcap"], max_weight=0.10)

            w_1w = SECTOR_COMPOSITE_WEIGHTS.get("Performance 1W (%)", 0.25)
            w_1m = SECTOR_COMPOSITE_WEIGHTS.get("Performance 1M (%)", 0.25)
            w_3m = SECTOR_COMPOSITE_WEIGHTS.get("Performance 3M (%)", 0.25)
            w_ytd = SECTOR_COMPOSITE_WEIGHTS.get("Performance YTD (%)", 0.25)

            rows = []
            for spdr, grp in work.groupby("_SPDR"):
                if spdr not in SPDR_MAP:
                    continue
                grp_inst = grp[(grp["_mcap"].fillna(0) >= 500.0) & (grp["_px"].fillna(0) >= 5.0)]
                use_grp = grp_inst if len(grp_inst) >= 3 else grp
                p1w = _cap_weighted_avg(use_grp["_1w"], use_grp["_mcap"], max_weight=0.25)
                p1m = _cap_weighted_avg(use_grp["_1m"], use_grp["_mcap"], max_weight=0.25)
                p3m = _cap_weighted_avg(use_grp["_3m"], use_grp["_mcap"], max_weight=0.25)
                pytd = _cap_weighted_avg(use_grp["_ytd"], use_grp["_mcap"], max_weight=0.25)
                score = (p1w * w_1w) + (p1m * w_1m) + (p3m * w_3m) + (pytd * w_ytd)
                rows.append({
                    "Ticker": spdr,
                    "Name": SPDR_MAP[spdr],
                    "1W": p1w,
                    "1M": p1m,
                    "3M": p3m,
                    "YTD": pytd,
                    "Score": score,
                    "Excess_1M": p1m - univ_1m,
                    "Historical_Score": score,
                })
            return pd.DataFrame(rows), univ_1m

        result_df, _ = _compute_sector_table(stocks_df)
        if result_df.empty:
            return {}

        # Optional 7-day historical comparison from past *_stocks.csv
        if historical_stocks_path and os.path.exists(historical_stocks_path):
            try:
                hist_stocks = pd.read_csv(historical_stocks_path)
                hist_df, _ = _compute_sector_table(hist_stocks)
                if not hist_df.empty:
                    hist_score_map = dict(zip(hist_df["Ticker"], hist_df["Score"]))
                    for idx, s_row in result_df.iterrows():
                        t = s_row["Ticker"]
                        if t in hist_score_map:
                            result_df.at[idx, "Historical_Score"] = hist_score_map[t]
            except Exception:
                pass

        result_df["Rank"] = result_df["Score"].rank(ascending=False, method="min")
        result_df["Historical_Rank"] = result_df["Historical_Score"].rank(ascending=False, method="min")
        result_df["Rank_Delta"] = result_df["Historical_Rank"] - result_df["Rank"]
        result_df = result_df.sort_values("Rank")

        top_n_leaders = SECTOR_CLASSIFICATION_CONFIG["TOP_N_LEADERS"]
        bottom_n_laggards = SECTOR_CLASSIFICATION_CONFIG["BOTTOM_N_LAGGARDS"]

        def derive_status(row):
            rank = row["Rank"]
            r_delta = row["Rank_Delta"]
            if rank <= top_n_leaders:
                return "LEADING"
            elif rank >= len(result_df) - bottom_n_laggards + 1:
                return "LAGGING"
            elif r_delta >= SECTOR_CLASSIFICATION_CONFIG["IMPROVING_RANK_DELTA"]:
                return "IMPROVING"
            elif r_delta <= SECTOR_CLASSIFICATION_CONFIG["DETERIORATING_RANK_DELTA"]:
                return "DETERIORATING"
            return "NEUTRAL"

        result_df["Status"] = result_df.apply(derive_status, axis=1)

        breadth = {
            "w": (int((result_df["1W"] >= 0).sum()), int((result_df["1W"] < 0).sum())),
            "m": (int((result_df["1M"] >= 0).sum()), int((result_df["1M"] < 0).sum())),
            "q": (int((result_df["3M"] >= 0).sum()), int((result_df["3M"] < 0).sum())),
        }

        return {
            "sectors": result_df.to_dict("records"),
            "long_watchlist": result_df[result_df["Rank"] <= top_n_leaders]["Name"].tolist(),
            "short_watchlist": result_df[result_df["Rank"] >= len(result_df) - bottom_n_laggards + 1]["Name"].tolist(),
            "rotation_watchlist": result_df[
                (result_df["Rank_Delta"] >= SECTOR_CLASSIFICATION_CONFIG["IMPROVING_RANK_DELTA"])
                & (result_df["Rank"] > top_n_leaders)
            ]["Name"].tolist(),
            "breadth": breadth,
            "synthetic": True,
        }

    @staticmethod
    def format_terminal_output(intel_data: Dict[str, Any], legacy_macro_data: List[Dict[str, Any]] = None, breadth: Dict[str, Tuple[int, int]] = None) -> str:
        if not intel_data or "sectors" not in intel_data:
            return ""
            
        legacy_map = {}
        if legacy_macro_data:
            for item in legacy_macro_data:
                legacy_map[item['Ticker']] = item

        if not breadth and "breadth" in intel_data:
            breadth = intel_data["breadth"]

        lines = []
        lines.append("========================================================================")
        lines.append("              SECTOR INTELLIGENCE ENGINE & WATCHLISTS")
        lines.append("========================================================================")
        if intel_data.get("synthetic"):
            lines.append("[1] UNIFIED MACRO & SECTOR INTELLIGENCE RANKINGS [Synthetic from stocks.csv]")
        else:
            lines.append("[1] UNIFIED MACRO & SECTOR INTELLIGENCE RANKINGS")
        
        if breadth and "w" in breadth:
            w_pos, w_neg = breadth["w"]
            m_pos, m_neg = breadth["m"]
            q_pos, q_neg = breadth["q"]
            lines.append(f"    > Sector Breadth  : W (+{w_pos}/-{w_neg}) ; M (+{m_pos}/-{m_neg}) ; Q (+{q_pos}/-{q_neg})\n")
            
        lines.append(f"    {'Rank':<4} {'Sector':<17} {'SPDR'}  {'1-Wk':>9}  {'1-Mo':>9}  {'1-Qtr':>9}  {'YTD':>9}  {'Strength':>9}  {'Rank Δ(1W)':>11}  {'SPY Ex(1M)':>11}  {'Impact':>7}   {'Status'}")
        lines.append("    " + "-" * 133)
        
        for s in intel_data['sectors']:
            rank = int(s['Rank'])
            name = s['Name']
            ticker = s['Ticker']
            p1w = s.get('1W', 0.0)
            p1m = s.get('1M', 0.0)
            p3m = s['3M']
            pytd = s['YTD']
            score = s['Score']
            rank_delta = s['Rank_Delta']
            spy_ex = s['Excess_1M']
            status = s['Status']
            
            p1w_str = f"{p1w:>+8.2f}%" if pd.notna(p1w) else "     ---"
            p1m_str = f"{p1m:>+8.2f}%" if pd.notna(p1m) else "     ---"
            p3m_str = f"{p3m:>+8.2f}%" if pd.notna(p3m) else "     ---"
            pytd_str = f"{pytd:>+8.2f}%" if pd.notna(pytd) else "     ---"
            rank_delta_str = f"{int(rank_delta):+d}" if rank_delta != 0 else "-"
            spy_ex_str = f"{spy_ex:>+9.2f}%"
            
            impact = "---"
            if ticker in legacy_map:
                impact = f"{legacy_map[ticker].get('Impact_Mom', 0):>7.1f}"

            lines.append(f"    {rank:<4} {name:<17} {ticker:<4}  {p1w_str:>9}  {p1m_str:>9}  {p3m_str:>9}  {pytd_str:>9}  {score:>9.2f}  {rank_delta_str:>11}  {spy_ex_str:>11}  {impact:>7}   {status}")
            
        lines.append("========================================================================\n")
        
        return "\n".join(lines)
