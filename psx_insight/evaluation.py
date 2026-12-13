"""Evaluation: walk-forward validation, baselines and statistics.

Rules followed (pre-registered in the proposal, see docs/DECISION_LOG.md):
* Time order is never broken. Each fold trains only on the past and tests
  on the next block of days. Data is never shuffled.
* Purging: a training row's label looks h days ahead, so the last h days
  before each test block are dropped from training. Otherwise the label
  of a training row would contain prices from the test block.
* The decision threshold is fixed at 0.5. It is not tuned on test data.
* Every model is compared with three simple baselines.
* Model-vs-baseline differences are tested with a PAIRED BLOCK BOOTSTRAP over
  dates, corrected for testing many stocks (Benjamini-Hochberg). McNemar's
  test is also computed, but only for comparison: it assumes independent rows
  and so overstates significance here (see docs/DECISION_LOG.md, no. 16).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
)

from . import config
from .features import add_indicators, add_target
from .models import Ensemble

BASELINES = ["majority", "persistence", "always_up"]


# ---------------------------------------------------------------- dataset
def build_panel(frames: dict[str, pd.DataFrame], horizon: int) -> pd.DataFrame:
    """Stack all stocks into one long table: one row per (date, ticker)."""
    parts = []
    for ticker, df in frames.items():
        d = add_target(add_indicators(df), horizon)
        d["past_ret_h"] = d["Close"].pct_change(horizon)
        d["ticker"] = ticker
        d["sector"] = config.STOCKS.get(ticker, ("", "Other"))[1]
        cols = [
            "ticker",
            "sector",
            "Close",
            "past_ret_h",
            f"fwd_ret_{horizon}",
            f"target_{horizon}",
        ] + config.FEATURES
        parts.append(d[cols])
    panel = pd.concat(parts).reset_index().rename(columns={"index": "Date"})
    panel = panel.replace([np.inf, -np.inf], np.nan)
    panel = panel.dropna(subset=config.FEATURES + [f"target_{horizon}", "past_ret_h"])
    panel = panel.rename(columns={f"target_{horizon}": "y", f"fwd_ret_{horizon}": "fwd_ret"})
    panel["y"] = panel["y"].astype(int)
    return panel.sort_values(["Date", "ticker"]).reset_index(drop=True)


def walk_forward_folds(
    dates: pd.Series,
    horizon: int,
    min_train: int = config.MIN_TRAIN_DAYS,
    block: int = config.TEST_BLOCK_DAYS,
):
    """Yield (train_dates, test_dates) with a purge gap of `horizon` days."""
    udates = np.array(sorted(pd.unique(dates)))
    start = min_train
    while start < len(udates):
        test = udates[start : start + block]
        train = udates[: max(start - horizon, 0)]
        yield train, test
        start += block


# ---------------------------------------------------------------- walk-forward
def run_walk_forward(panel: pd.DataFrame, horizon: int, verbose: bool = True) -> pd.DataFrame:
    """Out-of-sample predictions for every test row, model and baselines."""
    out = []
    folds = list(walk_forward_folds(panel["Date"], horizon))
    for k, (train_d, test_d) in enumerate(folds):
        tr = panel[panel["Date"].isin(train_d)]
        te = panel[panel["Date"].isin(test_d)]
        if te.empty or tr["y"].nunique() < 2:
            continue
        model = Ensemble().fit(tr[config.FEATURES], tr["y"])
        members = model.member_proba(te[config.FEATURES])
        p = model.predict_proba(te[config.FEATURES])[:, 1]
        res = te[["Date", "ticker", "sector", "y", "fwd_ret", "Close"]].copy()
        res["fold"] = k
        res["p_up"] = p
        for name, val in members.items():
            res[f"p_{name}"] = val
        res["pred_model"] = (p >= config.DECISION_THRESHOLD).astype(int)
        res["pred_majority"] = int(tr["y"].mean() >= 0.5)
        res["pred_persistence"] = (te["past_ret_h"] > 0).astype(int).values
        res["pred_always_up"] = 1
        res["vol_20"] = te["vol_20"].values
        out.append(res)
        if verbose:
            print(
                f"  h={horizon} fold {k + 1}/{len(folds)} "
                f"test {pd.Timestamp(test_d[0]).date()}..{pd.Timestamp(test_d[-1]).date()} "
                f"acc={accuracy_score(res['y'], res['pred_model']):.3f}"
            )
    return pd.concat(out, ignore_index=True)


# ---------------------------------------------------------------- metrics
def metrics(y, pred, proba=None) -> dict:
    m = {
        "n": int(len(y)),
        "accuracy": accuracy_score(y, pred),
        "balanced_accuracy": balanced_accuracy_score(y, pred),
        "precision_up": precision_score(y, pred, zero_division=0),
        "recall_up": recall_score(y, pred, zero_division=0),
        "f1_macro": f1_score(y, pred, average="macro", zero_division=0),
    }
    if proba is not None:
        m["brier"] = brier_score_loss(y, proba)
    return m


def block_bootstrap_ci(
    preds: pd.DataFrame,
    correct_col: str,
    n_boot: int = config.N_BOOTSTRAP,
    block: int = config.BOOTSTRAP_BLOCK,
    seed: int = config.RANDOM_SEED,
    alpha: float = config.ALPHA,
) -> tuple[float, float]:
    """Confidence interval for a mean (e.g. accuracy) using a moving-block
    bootstrap over DATES. Whole dates are resampled in blocks, because
    returns of different stocks on the same day, and of nearby days, are
    correlated. Treating rows as independent would make the interval too narrow.
    """
    by_date = preds.groupby("Date")[correct_col].agg(["sum", "count"])
    s, c = by_date["sum"].to_numpy(float), by_date["count"].to_numpy(float)
    n = len(s)
    if n == 0:
        return (np.nan, np.nan)
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(n / block))
    starts_max = max(n - block, 0)
    est = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, starts_max + 1, n_blocks)
        idx = (starts[:, None] + np.arange(block)[None, :]).ravel()[:n]
        idx = np.minimum(idx, n - 1)
        est[b] = s[idx].sum() / c[idx].sum()
    return (float(np.quantile(est, alpha / 2)), float(np.quantile(est, 1 - alpha / 2)))


def paired_block_test(
    preds: pd.DataFrame, value_col: str, block: int = 60, n_boot: int = 2000, seed: int = config.RANDOM_SEED
) -> dict:
    """Is the mean of `value_col` (e.g. model right minus baseline right) zero?

    Resamples circular blocks of consecutive DATES, keeping all stocks of a
    date together. This respects both kinds of dependence in the data: stocks
    that move together on one day, and 7-day labels that overlap.
    `block` = 60 trading days is far longer than any label overlap.
    The p-value is two-sided and cannot be smaller than 1 / n_boot.
    """
    g = preds.groupby("Date")[value_col].agg(["sum", "count"])
    s, c = g["sum"].to_numpy(float), g["count"].to_numpy(float)
    n = len(s)
    rng = np.random.default_rng(seed)
    k = int(np.ceil(n / block))
    est = np.empty(n_boot)
    for b in range(n_boot):
        idx = ((rng.integers(0, n, k)[:, None] + np.arange(block)) % n).ravel()[:n]
        est[b] = s[idx].sum() / c[idx].sum()
    p = 2 * min((est <= 0).mean(), (est >= 0).mean())
    return {
        "diff": float(s.sum() / c.sum()),
        "ci": [float(np.quantile(est, 0.025)), float(np.quantile(est, 0.975))],
        "p_value": float(min(max(p, 1 / n_boot), 1.0)),
        "block_days": block,
    }


def mcnemar_exact(correct_a: np.ndarray, correct_b: np.ndarray) -> dict:
    """McNemar's exact test: do models A and B have the same error rate?

    Uses only disagreements: b = A right & B wrong, c = A wrong & B right.
    Note: rows are not fully independent (same-day and overlapping 7-day
    labels), so p-values are approximate and reported with that caveat.
    """
    a, b_ = np.asarray(correct_a, bool), np.asarray(correct_b, bool)
    b = int((a & ~b_).sum())
    c = int((~a & b_).sum())
    p = stats.binomtest(b, b + c, 0.5).pvalue if (b + c) > 0 else 1.0
    return {"a_only_right": b, "b_only_right": c, "p_value": float(p)}


def benjamini_hochberg(pvals) -> np.ndarray:
    """Adjust p-values for multiple comparisons (false discovery rate)."""
    p = np.asarray(pvals, float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order] * n / np.arange(1, n + 1)
    adj = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(adj, 1.0)
    return out


# ---------------------------------------------------------------- summaries
def add_correct_columns(preds: pd.DataFrame) -> pd.DataFrame:
    p = preds.copy()
    for name in ["model"] + BASELINES:
        p[f"ok_{name}"] = (p[f"pred_{name}"] == p["y"]).astype(int)
    return p


def overall_table(preds: pd.DataFrame) -> pd.DataFrame:
    """One row per method: metrics + 95% CI for accuracy."""
    p = add_correct_columns(preds)
    rows = []
    for name in ["model"] + BASELINES:
        m = metrics(p["y"], p[f"pred_{name}"], p["p_up"] if name == "model" else None)
        lo, hi = block_bootstrap_ci(p, f"ok_{name}")
        rows.append({"method": name, **m, "acc_ci_low": lo, "acc_ci_high": hi})
    for member in ["lr", "rf", "gb"]:
        pred = (p[f"p_{member}"] >= 0.5).astype(int)
        p[f"ok_{member}"] = (pred == p["y"]).astype(int)
        m = metrics(p["y"], pred, p[f"p_{member}"])
        lo, hi = block_bootstrap_ci(p, f"ok_{member}")
        rows.append({"method": f"member_{member}", **m, "acc_ci_low": lo, "acc_ci_high": hi})
    return pd.DataFrame(rows)


def best_baseline(preds: pd.DataFrame) -> str:
    p = add_correct_columns(preds)
    return max(BASELINES, key=lambda b: p[f"ok_{b}"].mean())


def group_table(preds: pd.DataFrame, by: str) -> pd.DataFrame:
    """Model vs best baseline inside each group (ticker, sector or year),
    with paired-block-bootstrap p-values corrected by Benjamini-Hochberg."""
    p = add_correct_columns(preds)
    base = best_baseline(preds)
    rows = []
    for key, g in p.groupby(by):
        lo, hi = block_bootstrap_ci(g, "ok_model", n_boot=400)
        g = g.assign(gain=g["ok_model"] - g[f"ok_{base}"])
        test = paired_block_test(g, "gain")
        rows.append(
            {
                by: key,
                "n": len(g),
                "model_acc": g["ok_model"].mean(),
                "ci_low": lo,
                "ci_high": hi,
                "baseline": base,
                "baseline_acc": g[f"ok_{base}"].mean(),
                "balanced_acc": balanced_accuracy_score(g["y"], g["pred_model"]),
                "up_rate": g["y"].mean(),
                "p_value": test["p_value"],
            }
        )
    t = pd.DataFrame(rows)
    if by == "year":
        # One year is only about four independent 60-day blocks: too few for a
        # valid p-value, so years are described but not tested.
        t["p_value"] = np.nan
        t["p_adj_bh"] = np.nan
        t["beats_baseline"] = False
        return t
    t["p_adj_bh"] = benjamini_hochberg(t["p_value"])
    t["beats_baseline"] = (t["model_acc"] > t["baseline_acc"]) & (t["p_adj_bh"] < config.ALPHA)
    return t


def sector_independence_test(preds: pd.DataFrame) -> dict:
    """Chi-square test: is the model's hit rate the same in every sector?"""
    p = add_correct_columns(preds)
    table = pd.crosstab(p["sector"], p["ok_model"])
    chi2, pval, dof, _ = stats.chi2_contingency(table)
    return {"chi2": float(chi2), "dof": int(dof), "p_value": float(pval)}


def calibration_table(preds: pd.DataFrame, bins: int = 10) -> pd.DataFrame:
    """Predicted probability vs how often UP actually happened."""
    p = preds.copy()
    p["bin"] = pd.cut(p["p_up"], np.linspace(0, 1, bins + 1), include_lowest=True)
    t = (
        p.groupby("bin", observed=True)
        .agg(n=("y", "size"), mean_pred=("p_up", "mean"), observed_up=("y", "mean"))
        .reset_index()
    )
    t["bin"] = t["bin"].astype(str)
    return t


def range_coverage(preds: pd.DataFrame, horizon: int, z: float = 1.0) -> dict:
    """How often did the realised return fall inside the +/- z * sigma * sqrt(h)
    band shown in the dashboard? For z = 1 a well-calibrated band covers ~68%."""
    width = z * preds["vol_20"] * np.sqrt(horizon)
    inside = preds["fwd_ret"].abs() <= width
    return {
        "z": z,
        "nominal": float(stats.norm.cdf(z) - stats.norm.cdf(-z)),
        "observed": float(inside.mean()),
        "n": int(len(inside)),
    }


# ---------------------------------------------------------------- leakage (RQ2)
def leakage_experiment(
    panel: pd.DataFrame, wf_preds: pd.DataFrame, horizon: int, seed: int = config.RANDOM_SEED
) -> pd.DataFrame:
    """Show how common mistakes inflate accuracy on the SAME data and model.

    1. Random split: rows shuffled 80/20, so the model trains on days that
       come after (and overlap with) the test days.
    2. Threshold tuned on the test set (the mistake found in the old
       notebooks): pick the cut-off that maximises test accuracy.
    3. Correct walk-forward result, for comparison.
    """
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(panel))
    cut = int(0.8 * len(panel))
    tr, te = panel.iloc[idx[:cut]], panel.iloc[idx[cut:]]
    model = Ensemble().fit(tr[config.FEATURES], tr["y"])
    p = model.predict_proba(te[config.FEATURES])[:, 1]
    random_acc = accuracy_score(te["y"], (p >= 0.5).astype(int))

    grid = np.arange(0.30, 0.71, 0.01)
    tuned = max(accuracy_score(wf_preds["y"], (wf_preds["p_up"] >= t).astype(int)) for t in grid)
    wf_acc = accuracy_score(wf_preds["y"], wf_preds["pred_model"])
    return pd.DataFrame(
        [
            {"setup": "Random 80/20 split (leaky)", "accuracy": random_acc},
            {"setup": "Walk-forward + threshold tuned on test (leaky)", "accuracy": tuned},
            {"setup": "Walk-forward, fixed threshold (correct)", "accuracy": wf_acc},
        ]
    )
