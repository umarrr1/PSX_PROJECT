"""Data collection and documented cleaning.

Professional responsibilities handled here (Lecture 1, steps 1 and 2):
* Collection: public market data only, no personal data, no logins.
  Every raw download is stored unchanged with a provenance record
  (source, time, library version, SHA-256 hash) so it can be audited.
* Cleaning: every rule is written down, every removed row is counted and
  logged with its reason. Nothing is removed to make results look better;
  suspicious values are FLAGGED, not deleted.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

import pandas as pd

from . import config

PRICE_COLS = ["Open", "High", "Low", "Close", "Volume"]

# A daily move larger than this is flagged for manual review (not removed).
EXTREME_MOVE = 0.15
# PSX limits how far a price may move in one day (about 10%), so a move above
# 30% is a share split or bonus issue that the source adjusted inconsistently.
SPLIT_MOVE = 0.30
SPLIT_RATIOS = (2, 2.5, 3, 4, 5, 9, 10)


@dataclass
class CleaningStep:
    """One line of the cleaning log."""

    ticker: str
    step: str
    rows_affected: int
    action: str
    reason: str


# ---------------------------------------------------------------- download
def download(ticker: str, start: str = config.START_DATE, end: str | None = None) -> pd.DataFrame:
    """Download adjusted daily OHLCV for one ticker from Yahoo Finance.

    `auto_adjust=True` corrects prices for splits and dividends, so a
    bonus issue does not look like a crash in the price series.
    """
    import yfinance as yf  # imported here so tests run without network

    df = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=True)
    if df is None or df.empty:
        return pd.DataFrame(columns=PRICE_COLS)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)
    df = df[PRICE_COLS].copy()
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df.index.name = "Date"
    return df


def save_raw(ticker: str, df: pd.DataFrame) -> dict:
    """Store a raw download unchanged and write its provenance record."""
    import yfinance as yf

    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = config.RAW_DIR / f"{ticker}.csv"
    df.to_csv(path)
    record = {
        "ticker": ticker,
        "source": config.DATA_SOURCE,
        "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "library": f"yfinance {yf.__version__}",
        "rows": int(len(df)),
        "first_date": str(df.index.min().date()) if len(df) else None,
        "last_date": str(df.index.max().date()) if len(df) else None,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    (config.RAW_DIR / f"{ticker}.provenance.json").write_text(json.dumps(record, indent=2))
    return record


def load_raw(ticker: str) -> pd.DataFrame:
    path = config.RAW_DIR / f"{ticker}.csv"
    return pd.read_csv(path, index_col="Date", parse_dates=True)


# ---------------------------------------------------------------- cleaning
def repair_splits(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Put all prices on the same share basis as the latest price.

    Around splits and bonus issues the source sometimes mixes old-basis and
    new-basis prices, e.g. Lucky Cement in 2025: 1426, 286, 281, 279, 1384.
    Each jump above SPLIT_MOVE is matched to a standard split ratio and all
    EARLIER prices are rescaled by it, which keeps the day's genuine move.
    A jump that matches no ratio is left alone (rule 7 then flags it).
    Returns (repaired data, number of jumps repaired).
    """
    move = df["Close"] / df["Close"].shift(1)
    factor = pd.Series(1.0, index=df.index)
    for day, m in move[(move - 1).abs() > SPLIT_MOVE].items():
        size = m if m > 1 else 1 / m
        ratio = min(SPLIT_RATIOS, key=lambda k: abs(size / k - 1))
        if abs(size / ratio - 1) <= 0.10:
            factor[day] = ratio if m > 1 else 1 / ratio
    # a price is rescaled by every split that happened AFTER it
    later = factor[::-1].cumprod()[::-1] / factor
    out = df.copy()
    for col in ("Open", "High", "Low", "Close"):
        out[col] = out[col] * later
    return out, int((factor != 1).sum())


def clean(df: pd.DataFrame, ticker: str, start: str = config.START_DATE) -> tuple[pd.DataFrame, list[CleaningStep]]:
    """Apply the documented cleaning rules and return (clean data, log).

    Rules, in order:
    1. Sort by date and drop duplicate dates (keep the first record).
    2. Drop rows before the study start date (2008 floor-price freeze).
    3. Drop rows with any missing price or volume.
    4. Drop zero-volume rows: on PSX holidays the source repeats the previous
       close as a flat bar with volume 0. These are not real trading days.
    5. Drop rows whose prices are impossible (non-positive, or High below
       Open/Close, or Low above Open/Close).
    6. Repair inconsistent split adjustment (see repair_splits).
    7. FLAG (keep) daily moves above 15% for manual review.
    """
    log: list[CleaningStep] = []
    out = df.copy().sort_index()
    log.append(CleaningStep(ticker, "0. raw rows", len(out), "none", "rows as downloaded"))

    dup = out.index.duplicated(keep="first")
    out = out[~dup]
    log.append(
        CleaningStep(ticker, "1. duplicate dates", int(dup.sum()), "removed", "same date appeared more than once")
    )

    before = out.index < pd.Timestamp(start)
    out = out[~before]
    log.append(
        CleaningStep(
            ticker,
            "2. before study start",
            int(before.sum()),
            "removed",
            f"outside study period (starts {start}; excludes 2008 price freeze)",
        )
    )

    missing = out[PRICE_COLS].isna().any(axis=1)
    out = out[~missing]
    log.append(
        CleaningStep(ticker, "3. missing values", int(missing.sum()), "removed", "a price or volume field was empty")
    )

    zero_vol = out["Volume"] <= 0
    out = out[~zero_vol]
    log.append(
        CleaningStep(
            ticker,
            "4. zero-volume days",
            int(zero_vol.sum()),
            "removed",
            "exchange holiday or stale bar repeated by the data source",
        )
    )

    bad = (
        (out[["Open", "High", "Low", "Close"]] <= 0).any(axis=1)
        | (out["High"] + 1e-9 < out[["Open", "Close"]].max(axis=1))
        | (out["Low"] - 1e-9 > out[["Open", "Close"]].min(axis=1))
    )
    out = out[~bad]
    log.append(
        CleaningStep(
            ticker,
            "5. impossible prices",
            int(bad.sum()),
            "removed",
            "non-positive price or High/Low inconsistent with Open/Close",
        )
    )

    out, n_splits = repair_splits(out)
    log.append(
        CleaningStep(
            ticker,
            "6. split errors",
            n_splits,
            "repaired",
            "source mixed prices from before and after a share split",
        )
    )

    extreme = out["Close"].pct_change().abs() > EXTREME_MOVE
    log.append(
        CleaningStep(
            ticker,
            "7. extreme daily moves",
            int(extreme.sum()),
            "flagged, kept",
            f"move above {EXTREME_MOVE:.0%}; real events are kept, listed for review",
        )
    )

    log.append(CleaningStep(ticker, "8. clean rows", len(out), "none", "rows used for analysis"))
    return out, log


def cleaning_log_frame(steps: list[CleaningStep]) -> pd.DataFrame:
    return pd.DataFrame([asdict(s) for s in steps])


def load_recent(ticker: str, days: int = 600, fetch=None) -> tuple[pd.DataFrame, bool]:
    """Recent prices for the dashboard: (data, is_live).

    Tries the live source first. If it is unreachable (no internet, source
    down), falls back to the cleaned copy saved by the last pipeline run, so
    the dashboard still works. `is_live` lets the app SAY which one is shown:
    silently showing old data would mislead the user.
    """
    fetch = fetch or fetch_recent
    try:
        live = fetch(ticker, days)
        if not live.empty:
            return live, True
    except Exception as err:  # network errors vary by library version
        print(f"live data unavailable for {ticker}: {err}")
    path = config.CLEAN_DIR / f"{ticker}.csv"
    if ticker in config.STOCKS and path.exists():
        saved = pd.read_csv(path, index_col="Date", parse_dates=True)
        return saved[saved.index >= saved.index.max() - pd.Timedelta(days=days)], False
    return pd.DataFrame(columns=PRICE_COLS), False


def fetch_recent(ticker: str, days: int = 400) -> pd.DataFrame:
    """Download and clean recent data for the live dashboard."""
    start = (pd.Timestamp.today() - pd.Timedelta(days=days)).strftime("%Y-%m-%d")
    raw = download(ticker, start=start)
    if raw.empty:
        return raw
    cleaned, _ = clean(raw, ticker, start=start)
    return cleaned
