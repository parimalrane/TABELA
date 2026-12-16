from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional
import re

def get_monthly_path(base_dir, date_str):
    date_clean = str(date_str).replace("-", "")
    if len(date_clean) >= 6:
        month_folder = f"{date_clean[:4]}-{date_clean[4:6]}"
    else:
        month_folder = "unknown"
    p = Path(base_dir) / month_folder
    p.mkdir(parents=True, exist_ok=True)
    return p


@dataclass(frozen=True)
class RuntimeContext:
    market_date: str
    etf_file: Optional[Path]
    stocks_file: Path
    market_file: Path


def load_runtime_context() -> RuntimeContext:

    data_dir = Path("market_data") / "input_files"

    stock_files = sorted(data_dir.rglob("*_stocks.csv"))

    if not stock_files:
        raise RuntimeError("No *_stocks.csv file found.")

    stocks_file = stock_files[-1]
    stock_date = re.match(r"(\d{8})_stocks\.csv$", stocks_file.name).group(1)

    # Match ETF.csv for the same date if available; otherwise run in synthetic stocks-only mode
    etf_file: Optional[Path] = None
    for candidate in sorted(data_dir.rglob(f"{stock_date}_ETF.csv")):
        etf_file = candidate
        break

    market_date = datetime.strptime(stock_date, "%Y%m%d").date()

    market_file = get_monthly_path(data_dir, stock_date) / f"{stock_date}_Market.csv"

    return RuntimeContext(
        market_date=market_date,
        etf_file=etf_file,
        stocks_file=stocks_file,
        market_file=market_file,
    )


context = load_runtime_context()