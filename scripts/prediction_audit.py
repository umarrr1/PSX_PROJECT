"""Audit every walk-forward prediction: how often it was right, where, and
whether answering only when confident would make it more accurate.

    python scripts/prediction_audit.py

Reads reports/wf_predictions_h*.csv (made by run_pipeline.py) and writes
small summary tables to reports/audit/, which the dashboard reads.
"""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from psx_insight import audit, config, evaluation  # noqa: E402

OUT = config.REPORT_DIR / "audit"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    for h in config.HORIZONS:
        p = audit.prepare(pd.read_csv(config.REPORT_DIR / f"wf_predictions_h{h}.csv"), h)
        audit.by_group(p, "ticker").to_csv(OUT / f"by_stock_h{h}.csv", index=False)
        audit.by_group(p, "year").to_csv(OUT / f"by_year_h{h}.csv", index=False)
        audit.by_group(p, "sector").to_csv(OUT / f"by_sector_h{h}.csv", index=False)
        audit.confidence_table(p).to_csv(OUT / f"confidence_h{h}.csv", index=False)
        audit.coverage_curve(p).to_csv(OUT / f"coverage_h{h}.csv", index=False)
        audit.rolling_accuracy(p).to_csv(OUT / f"rolling_h{h}.csv", float_format="%.5f")
        result[f"h{h}"] = {
            "summary": audit.summary(p),
            "fair_selective": [audit.fair_selective_test(p, coverage=c) for c in (0.5, 0.2)],
        }
        s = result[f"h{h}"]["summary"]
        print(
            f"h={h}: {s['n']:,} predictions, right {s['accuracy']:.1%} (rule {s['rule_accuracy']:.1%}); "
            f"UP calls right {s['up_right']:.1%}, DOWN calls right {s['down_right']:.1%}"
        )
        for f in result[f"h{h}"]["fair_selective"]:
            print(
                f"   keep top {f['target_coverage']:.0%} (cut-off from 2013-2019): 2020+ accuracy "
                f"{f['kept_accuracy']:.1%} on {f['kept_share']:.0%} of days vs {f['all_days_accuracy']:.1%} on all; "
                f"rule on same days {f['rule_same_days']:.1%}, "
                f"p = {f.get('vs_rule', {}).get('p_value', float('nan')):.3f}"
            )
    # Four selective tests were run (2 horizons x 2 coverages): correct for that.
    tests = [f for k in result for f in result[k]["fair_selective"] if "vs_rule" in f]
    adj = evaluation.benjamini_hochberg([f["vs_rule"]["p_value"] for f in tests])
    for f, a in zip(tests, adj):
        f["vs_rule"]["p_adj_bh"] = float(a)
    print("BH-adjusted p-values:", [round(float(a), 3) for a in adj])
    (OUT / "audit.json").write_text(json.dumps(result, indent=2, default=float))


if __name__ == "__main__":
    main()
