"""Generate docs/MODEL_CARD.md from the saved model metadata, so the numbers
in the card always match the deployed model (Mitchell et al., 2019).

    python scripts/write_model_card.py
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psx_insight import config  # noqa: E402

metas = {h: json.loads((config.ARTIFACT_DIR / f"model_h{h}.json").read_text()) for h in config.HORIZONS}
m0 = next(iter(metas.values()))
pct = lambda x: f"{x * 100:.1f}%"  # noqa: E731


def p_eq(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def verdict(wf):
    p = wf["mcnemar_vs_baseline"]["p_value"]
    if wf["accuracy"] > wf["baseline_accuracy"] and p < config.ALPHA:
        return f"better than the baseline ({p_eq(p)})"
    if wf["accuracy"] < wf["baseline_accuracy"] and p < config.ALPHA:
        return f"significantly WORSE than the baseline ({p_eq(p)})"
    return f"no significant difference from the baseline ({p_eq(p)})"


rows = []
for h, m in metas.items():
    wf = m["walk_forward"]
    rows.append(f"| {m['label']} | {pct(wf['accuracy'])} ({pct(wf['acc_ci'][0])}–{pct(wf['acc_ci'][1])}) "
                f"| {pct(wf['balanced_accuracy'])} | {wf['brier']:.4f} | {wf['best_baseline']}: "
                f"{pct(wf['baseline_accuracy'])} | {verdict(wf)} | {pct(m['range_coverage']['observed'])} |")

stock_lines = []
for h in metas:
    t = pd.read_csv(config.REPORT_DIR / f"ticker_h{h}.csv")
    better = t[(t["p_adj_bh"] < config.ALPHA) & (t["model_acc"] > t["baseline_acc"])]["ticker"].tolist()
    worse = t[(t["p_adj_bh"] < config.ALPHA) & (t["model_acc"] < t["baseline_acc"])]["ticker"].tolist()
    stock_lines.append(f"* {metas[h]['label']}: significantly better than baseline for "
                       f"{', '.join(better) or 'no stock'}; significantly worse for "
                       f"{', '.join(worse) or 'no stock'} (Benjamini-Hochberg adjusted, alpha 0.05).")

card = f"""# Model card: PSX Insight direction ensemble

Generated from `artifacts/model_h*.json` by `scripts/write_model_card.py`.
Format follows Mitchell et al., "Model Cards for Model Reporting" (FAT* 2019).

## Model details

* **Version:** `{m0['model_version']}` (trained {m0['trained_utc']})
* **Type:** weighted soft-voting ensemble: Logistic Regression ({config.ENSEMBLE_WEIGHTS['lr']:.0%}),
  Random Forest ({config.ENSEMBLE_WEIGHTS['rf']:.0%}), Histogram Gradient Boosting
  ({config.ENSEMBLE_WEIGHTS['gb']:.0%}); scikit-learn; class-balanced; decision threshold {config.DECISION_THRESHOLD}.
* **Inputs:** {len(config.FEATURES)} scale-free technical features computed from past daily prices only.
* **Output:** probability that the close after h trading days is above today's close, for h in {list(config.HORIZONS)}.
* **Owners:** Umar Qasim. Licence: MIT (code).

## Intended use

* **Intended:** teaching and research on how to evaluate market predictions honestly;
  exploring indicators of 12 PSX stocks.
* **Not intended:** trading or investment decisions, advice to others, use on stocks
  outside the 12 evaluated, intraday use, automated order execution.

## Training data

{len(m0['stocks'])} KSE-100 stocks ({', '.join(s.replace('.KA', '') for s in m0['stocks'])}),
daily adjusted prices from Yahoo Finance, {m0['train_period'][0]} to {m0['train_period'][1]},
{m0['train_rows']:,} stock-days (h=1). Cleaning rules: `docs/DATA_PROTOCOL.md`. No personal data.

## Evaluation (walk-forward, out-of-sample)

Retrained quarterly on past data only (purge gap = h days), tested on the next quarter,
{m0['walk_forward']['test_period'][0]} to {m0['walk_forward']['test_period'][1]}.
95% confidence intervals from a block bootstrap over dates. McNemar's exact test vs the
best of three baselines (majority class, persistence, always UP).

| Horizon | Accuracy (95% CI) | Balanced acc. | Brier | Best baseline | Verdict | ±1σ range coverage (nominal 68.3%) |
| --- | --- | --- | --- | --- | --- | --- |
{chr(10).join(rows)}

{chr(10).join(stock_lines)}

## Ethical considerations and risks

* Retail investors could lose money if they treat the output as advice. Mitigations:
  disclaimer on every screen, no BUY/SELL wording, baseline and CI shown beside each prediction.
* Results describe one past period and may not hold in future market regimes (concept drift).
  Mitigations: prediction audit log, PSI drift monitoring, quarterly retraining (`docs/MONITORING_PLAN.md`).
* The test rows are not independent (same-day correlation, overlapping 7-day labels), so
  p-values are approximate; block bootstrap intervals partly account for this.

## Caveats

* Survivorship bias: all 12 stocks still trade today.
* Transaction costs, taxes and liquidity are not modelled; accuracy is not profit.
* Chart-pattern success rates in the app are literature figures (US stocks), not tested on PSX.
"""
(config.ROOT / "docs" / "MODEL_CARD.md").write_text(card, encoding="utf-8")
print("Wrote docs/MODEL_CARD.md")
