"""Where the prices come from, and the only way to load them.

The development sample ends on DEV_END. Later rows are the sealed holdout: the
loader skips them on their date alone, before their price is even converted to
a number. Nothing in this project can switch that off.
"""
import csv
import gzip
import hashlib
from datetime import date, datetime
from pathlib import Path

import pandas as pd

DEV_END = date(2018, 12, 31)
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

SOURCES = {
    "skfolio": dict(
        package="skfolio", version="1.18.8",
        member="skfolio/datasets/data/sp500_index.csv.gz",
        sha256="894c34431c284f86aa64a467e176e2a3c9b697c857eb9ab35006c2dd55d3fdf2",
        column="SP500", date_format="%Y-%m-%d",
    ),
    "arch": dict(
        package="arch", version="9.0.0",
        member="arch/data/sp500/sp500.csv.gz",
        sha256="1e028cbb9c400cc018c816ccc439b33c919387e726c3ed5ca2c05c82746059de",
        column="Close", date_format="%m/%d/%Y",
    ),
}


def raw_path(name):
    return RAW_DIR / f"{name}_{Path(SOURCES[name]['member']).name}"


def check_sha256(content, name):
    """Raise unless the bytes are exactly the pinned file."""
    found = hashlib.sha256(content).hexdigest()
    if found != SOURCES[name]["sha256"]:
        raise ValueError(f"{name}: SHA-256 is {found}, not the pinned value")


def load_raw(name):
    """Load a downloaded source after checking its SHA-256."""
    path = raw_path(name)
    check_sha256(path.read_bytes(), name)
    return load_close(path, SOURCES[name]["column"], SOURCES[name]["date_format"])


def load_close(path, column="SP500", date_format="%Y-%m-%d"):
    """Closes up to DEV_END as a date-indexed Series. Later rows are dropped."""
    opener = gzip.open if str(path).endswith(".gz") else open
    dates, closes = [], []
    with opener(path, "rt", newline="") as handle:
        for row in csv.DictReader(handle):
            day = datetime.strptime(row["Date"], date_format).date()
            if day > DEV_END:
                continue  # sealed: the price is not read
            dates.append(day)
            closes.append(float(row[column]))
    close = pd.Series(closes, index=pd.DatetimeIndex(dates), name="close", dtype=float)
    if not (close.index.is_monotonic_increasing and close.index.is_unique):
        raise ValueError("dates must be strictly increasing")
    if not ((close > 0) & (close < float("inf"))).all():
        raise ValueError("closes must be positive and finite")
    return close


def reconcile(a, b):
    """Compare two sources over the span both cover."""
    start, end = max(a.index[0], b.index[0]), min(a.index[-1], b.index[-1])
    a, b = a[start:end], b[start:end]
    common = a.index.intersection(b.index)
    gap = (a[common] - b[common]).abs()
    return_gap = (a[common].pct_change() - b[common].pct_change()).abs()
    return {
        "start": str(start.date()),
        "end": str(end.date()),
        "common_days": len(common),
        "days_in_one_source_only": len(a.index.symmetric_difference(b.index)),
        "max_gap_points": round(float(gap.max()), 6),
        "max_gap_date": str(gap.round(6).idxmax().date()),  # the first such day
        "max_gap_bps": round(float((gap / b[common]).max() * 1e4), 4),
        "max_daily_return_gap_bps": round(float(return_gap.max() * 1e4), 4),
    }
