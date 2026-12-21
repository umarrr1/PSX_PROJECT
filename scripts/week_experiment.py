"""Extra experiment: is a 1-week (5 trading day) forecast better?

    python scripts/week_experiment.py

Same data, features, models, walk-forward test and simple rules as the main
evaluation; only the horizon changes to 5 trading days. It also replays a
weekly strategy: every 5 trading days, hold each stock for the next week if
the model says UP, otherwise hold cash, with costs of 0.15% per trade.

This horizon was chosen after the main results were known, so it is reported
as an extra experiment and the deployed models are changed only if the
result is clearly better (see docs/DECISION_LOG.md, entry 26).
Writes reports/week_experiment.json.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from psx_insight import config, evaluation  # noqa: E402

H = 5
COST = 0.0015  # per trade, one way, as in the main backtest


def weekly_backtest(preds: pd.DataFrame, rule: str) -> dict:
    """Non-overlapping weeks: decide on every 5th test date, hold for 5 days."""
    dates = np.array(sorted(preds["Date"].unique()))[::H]
    p = preds[preds["Date"].isin(dates)].copy()
    p["hold"] = 1 if rule == "buy_hold" else p[f"pred_{rule}"]
    p = p.sort_values(["ticker", "Date"])
    # a trade happens when the position changes (buy and hold trades once)
    p["trade"] = p.groupby("ticker")["hold"].diff().abs().fillna(p["hold"])
    p["net"] = p["hold"] * p["fwd_ret"] - p["trade"] * COST
    p["gross"] = p["hold"] * p["fwd_ret"]
    wk = p.groupby("Date")[["net", "gross"]].mean()
    years = len(wk) * H / 252
    out = {}
    for k in ("gross", "net"):
        growth = float((1 + wk[k]).prod())
        out[k + "_annual"] = growth ** (1 / years) - 1
    out["trades_per_year"] = float(p.groupby("ticker")["trade"].sum().mean() / years)
    out["weeks"] = int(len(wk))
    return out, wk["net"]


def main() -> None:
    frames = {t: pd.read_csv(config.CLEAN_DIR / f"{t}.csv", index_col=0, parse_dates=True) for t in config.STOCKS}
    panel = evaluation.build_panel(frames, H)
    preds = evaluation.run_walk_forward(panel, H, verbose=False)
    ov = evaluation.overall_table(preds).set_index("method")
    base = evaluation.best_baseline(preds)
    p = evaluation.add_correct_columns(preds)
    p["d_best"] = p["ok_model"] - p[f"ok_{base}"]
    p["chance"] = p["ok_model"] - 0.5
    res = {
        "horizon": H,
        "n": int(len(preds)),
        "period": [str(preds["Date"].min().date()), str(preds["Date"].max().date())],
        "accuracy": {k: float(ov.loc[k, "accuracy"]) for k in ov.index},
        "ci": {k: [float(ov.loc[k, "acc_ci_low"]), float(ov.loc[k, "acc_ci_high"])] for k in ov.index},
        "precision_up": float(ov.loc["model", "precision_up"]),
        "recall_up": float(ov.loc["model", "recall_up"]),
        "f1_macro": float(ov.loc["model", "f1_macro"]),
        "best_baseline": base,
        "vs_best_baseline": evaluation.paired_block_test(p, "d_best"),
        "vs_chance": evaluation.paired_block_test(p, "chance"),
        "backtest": {},
    }
    nets = {}
    for rule in ("model", "persistence", "buy_hold"):
        res["backtest"][rule], nets[rule] = weekly_backtest(preds, rule)
    gap = (nets["model"] - nets["buy_hold"]).rename("gain").reset_index()
    res["backtest"]["model_vs_buy_hold"] = evaluation.paired_block_test(gap, "gain", block=12)
    (config.REPORT_DIR / "week_experiment.json").write_text(json.dumps(res, indent=2))
    print(json.dumps({k: v for k, v in res.items() if k not in ("ci",)}, indent=1))


if __name__ == "__main__":
    main()
