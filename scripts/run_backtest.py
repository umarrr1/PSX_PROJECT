"""Backtest with trading costs: is following the model worth it?

    python scripts/run_backtest.py

Uses the walk-forward predictions, so every trade is decided by a model that
had never seen that day. Writes reports/backtest_h1.csv (daily averages) and
reports/backtest.json (summary), which the dashboard and report read.
"""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from psx_insight import analytics, config, evaluation  # noqa: E402

COSTS = [0.0, 0.0005, 0.001, 0.0015, 0.0025]  # per trade, one way


def main() -> None:
    preds = pd.read_csv(config.REPORT_DIR / "wf_predictions_h1.csv", parse_dates=["Date"])
    daily = analytics.backtest_daily(preds)
    daily.to_csv(analytics.BACKTEST_PATH, float_format="%.8f")
    out = {"period": [str(daily.index[0].date()), str(daily.index[-1].date())], "by_cost": {}}
    for c in COSTS:
        nets = {n: analytics.net_returns(daily, n, c) for n in ("model", "persistence", "buy_hold")}
        row = {n: analytics.performance(r) for n, r in nets.items()}
        for n in ("model", "persistence"):
            gap = (nets[n] - nets["buy_hold"]).rename("gain").reset_index()
            row[f"{n}_vs_buy_hold"] = evaluation.paired_block_test(gap, "gain")
        out["by_cost"][str(c)] = row
        print(
            f"cost {c:.2%}:",
            {n: f"{row[n]['annual']:+.1%}/yr, worst fall {row[n]['max_drawdown']:.0%}" for n in nets},
        )
    for n in ("model", "persistence"):
        out[f"{n}_break_even"] = analytics.break_even_cost(daily, n)
        out[f"{n}_trades_per_year"] = float(daily[f"{n}_turnover"].mean() * analytics.DAYS_PER_YEAR)
        out[f"{n}_invested"] = float(daily[f"{n}_invested"].mean())
    print({k: v for k, v in out.items() if k != "by_cost"})
    print({c: r["model_vs_buy_hold"] for c, r in out["by_cost"].items()})
    (config.REPORT_DIR / "backtest.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
