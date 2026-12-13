"""Deployment monitoring and accountability (Lecture 1, step 5).

* Every prediction the dashboard shows is written to an append-only audit
  log (logs/prediction_log.csv) with the model version and the inputs date.
* Once the horizon has passed, the log is checked against real prices, so
  live accuracy can be compared with the walk-forward estimate.
* Data drift is measured with the Population Stability Index (PSI): it
  compares the recent distribution of each feature with the training data.
  Rule of thumb: PSI < 0.10 stable, 0.10-0.25 moderate shift, > 0.25 major
  shift (retraining should be considered; see docs/MONITORING_PLAN.md).
"""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd

from . import config

LOG_PATH = config.LOG_DIR / "prediction_log.csv"
LOG_COLUMNS = [
    "logged_utc",
    "model_version",
    "ticker",
    "horizon",
    "data_date",
    "close_at_prediction",
    "p_up",
    "predicted",
    "resolved_date",
    "close_at_resolution",
    "actual",
    "correct",
]


# ---------------------------------------------------------------- audit log
def read_log(path=None) -> pd.DataFrame:
    path = path or LOG_PATH  # looked up at call time, so tests can redirect it
    if not path.exists():
        return pd.DataFrame(columns=LOG_COLUMNS)
    return pd.read_csv(path, dtype={"ticker": str})


def log_prediction(
    ticker: str, horizon: int, data_date, close: float, p_up: float, model_version: str, path=None
) -> bool:
    """Append one prediction. The same (ticker, horizon, data date, model
    version) is logged only once. Returns True if a new row was written."""
    path = path or LOG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    log = read_log(path)
    data_date = str(pd.Timestamp(data_date).date())
    dup = (
        (log["ticker"] == ticker)
        & (log["horizon"].astype(str) == str(horizon))
        & (log["data_date"] == data_date)
        & (log["model_version"] == model_version)
    )
    if dup.any():
        return False
    row = {c: np.nan for c in LOG_COLUMNS}
    row.update(
        {
            "logged_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "model_version": model_version,
            "ticker": ticker,
            "horizon": horizon,
            "data_date": data_date,
            "close_at_prediction": round(float(close), 4),
            "p_up": round(float(p_up), 4),
            "predicted": "UP" if p_up >= config.DECISION_THRESHOLD else "DOWN",
        }
    )
    pd.DataFrame([row], columns=LOG_COLUMNS).to_csv(path, mode="a", header=not path.exists(), index=False)
    return True


def resolve_log(prices: dict[str, pd.DataFrame], path=None) -> pd.DataFrame:
    """Fill in the real outcome for logged predictions whose horizon has passed.

    `prices` maps ticker -> cleaned daily data. The outcome uses the close
    exactly `horizon` trading days after the data date, matching training.
    """
    path = path or LOG_PATH
    log = read_log(path)
    if log.empty:
        return log
    for col in ("resolved_date", "actual"):
        log[col] = log[col].astype(object)
    for i, r in log[log["actual"].isna()].iterrows():
        df = prices.get(r["ticker"])
        if df is None or df.empty:
            continue
        dates = df.index
        d0 = pd.Timestamp(r["data_date"])
        if d0 not in dates:
            continue
        pos = dates.get_loc(d0) + int(r["horizon"])
        if pos >= len(dates):
            continue  # horizon not reached yet
        close_then = float(df["Close"].iloc[pos])
        actual = "UP" if close_then > float(df["Close"].iloc[pos - int(r["horizon"])]) else "DOWN"
        log.loc[i, ["resolved_date", "close_at_resolution", "actual", "correct"]] = [
            str(dates[pos].date()),
            round(close_then, 4),
            actual,
            int(actual == r["predicted"]),
        ]
    log.to_csv(path, index=False)
    return log


# ---------------------------------------------------------------- drift
def quantile_edges(values: np.ndarray, bins: int = 10) -> list[float]:
    """Bin edges taken from the training data (stored with the model)."""
    q = np.nanquantile(values, np.linspace(0, 1, bins + 1))
    return np.unique(q).tolist()


def psi(edges: list[float], recent: np.ndarray) -> float:
    """Population Stability Index of `recent` against training bins."""
    edges = np.asarray(edges, float)
    inner = edges[1:-1]
    expected = np.full(len(edges) - 1, 1.0 / (len(edges) - 1))
    counts = np.bincount(np.searchsorted(inner, recent[~np.isnan(recent)], side="right"), minlength=len(expected))
    actual = counts / max(counts.sum(), 1)
    expected, actual = np.clip(expected, 1e-4, None), np.clip(actual, 1e-4, None)
    return float(np.sum((actual - expected) * np.log(actual / expected)))


def drift_table(feature_edges: dict, recent: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for feat, edges in feature_edges.items():
        value = psi(edges, recent[feat].to_numpy(float))
        status = "stable" if value < 0.10 else "moderate shift" if value < 0.25 else "major shift"
        rows.append({"feature": config.FEATURE_LABELS.get(feat, feat), "psi": value, "status": status})
    return pd.DataFrame(rows).sort_values("psi", ascending=False)
