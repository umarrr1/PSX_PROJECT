"""Prediction audit: how often was each walk-forward prediction right, and
where is the model more or less reliable?

Every function takes the walk-forward predictions table (one row per stock
and test day, produced by scripts/run_pipeline.py) and returns a small table.
They answer:

* How often was the model right overall, per stock, per year, per sector?
* When it says UP, how often does the price rise? When it says DOWN?
* Is it right more often when it is more confident?
* Can it be made more accurate by answering only when it is confident?
  (`fair_selective_test` chooses the confidence cut-off on early years only
  and checks it on later years, so the answer is not tuned on its own test.)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import evaluation

BASELINE_FOR = {1: "persistence", 7: "majority"}  # best simple rule per horizon


def prepare(preds: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Add right/wrong columns and the model's confidence (distance from 50%)."""
    p = preds.copy()
    p["Date"] = pd.to_datetime(p["Date"])
    p["ok_model"] = (p["pred_model"] == p["y"]).astype(int)
    p["ok_rule"] = (p[f"pred_{BASELINE_FOR[horizon]}"] == p["y"]).astype(int)
    p["confidence"] = (p["p_up"] - 0.5).abs()
    p["year"] = p["Date"].dt.year
    return p


def summary(p: pd.DataFrame) -> dict:
    up, down = p[p["pred_model"] == 1], p[p["pred_model"] == 0]
    return {
        "n": int(len(p)),
        "accuracy": float(p["ok_model"].mean()),
        "rule_accuracy": float(p["ok_rule"].mean()),
        "up_calls": int(len(up)),
        "up_right": float(up["ok_model"].mean()) if len(up) else np.nan,
        "down_calls": int(len(down)),
        "down_right": float(down["ok_model"].mean()) if len(down) else np.nan,
        "actual_up_rate": float(p["y"].mean()),
    }


def by_group(p: pd.DataFrame, col: str) -> pd.DataFrame:
    """Accuracy of the model and the simple rule inside each group."""
    g = (
        p.groupby(col)
        .agg(
            n=("ok_model", "size"),
            model=("ok_model", "mean"),
            rule=("ok_rule", "mean"),
            up_rate=("y", "mean"),
        )
        .reset_index()
    )
    g["gap_points"] = (g["model"] - g["rule"]) * 100
    return g


def confidence_table(p: pd.DataFrame, bins: int = 5) -> pd.DataFrame:
    """Accuracy in equal-sized groups, from least to most confident."""
    q = pd.qcut(p["confidence"].rank(method="first"), bins, labels=False)
    t = (
        p.groupby(q)
        .agg(
            n=("ok_model", "size"),
            conf_min=("confidence", "min"),
            conf_max=("confidence", "max"),
            model=("ok_model", "mean"),
            rule=("ok_rule", "mean"),
        )
        .reset_index(names="group")
    )
    t["group"] = t["group"] + 1
    t["label"] = [f"{50 + a * 100:.1f}–{50 + b * 100:.1f}%" for a, b in zip(t["conf_min"], t["conf_max"])]
    return t


def coverage_curve(p: pd.DataFrame, coverages=(1.0, 0.8, 0.6, 0.4, 0.2, 0.1)) -> pd.DataFrame:
    """Accuracy if the model answered only on its most confident share of days.
    Descriptive only: the cut-off is taken from the same data."""
    rows = []
    for c in coverages:
        s = p[p["confidence"] >= p["confidence"].quantile(1 - c)] if c < 1 else p
        rows.append({"coverage": c, "n": len(s), "model": s["ok_model"].mean(), "rule": s["ok_rule"].mean()})
    return pd.DataFrame(rows)


def fair_selective_test(p: pd.DataFrame, split: str = "2020-01-01", coverage: float = 0.5) -> dict:
    """Choose the cut-off that keeps the top `coverage` share of predictions on
    days BEFORE `split`, then apply it unchanged to days after. Compare with
    the model on every later day, and with the simple rule on the same days."""
    early, late = p[p["Date"] < split], p[p["Date"] >= split]
    cut = float(early["confidence"].quantile(1 - coverage))
    kept = late[late["confidence"] >= cut]
    out = {
        "split": split,
        "target_coverage": coverage,
        "cutoff": cut,
        "late_n": int(len(late)),
        "kept_n": int(len(kept)),
        "kept_share": float(len(kept) / len(late)) if len(late) else np.nan,
        "all_days_accuracy": float(late["ok_model"].mean()),
        "kept_accuracy": float(kept["ok_model"].mean()) if len(kept) else np.nan,
        "rule_same_days": float(kept["ok_rule"].mean()) if len(kept) else np.nan,
    }
    if len(kept) > 100:
        g = kept.assign(gain=kept["ok_model"] - kept["ok_rule"])
        out["vs_rule"] = evaluation.paired_block_test(g, "gain")
    return out


def rolling_accuracy(p: pd.DataFrame, window: int = 60) -> pd.DataFrame:
    """Daily accuracy averaged over the last `window` trading days."""
    d = p.groupby("Date")[["ok_model", "ok_rule"]].mean()
    return d.rolling(window, min_periods=window // 2).mean().dropna()
