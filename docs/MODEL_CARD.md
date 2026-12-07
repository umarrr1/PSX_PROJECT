# Model card: PSX Insight direction ensemble

Generated from `artifacts/model_h*.json` by `scripts/write_model_card.py`.
Format follows Mitchell et al., "Model Cards for Model Reporting" (FAT* 2019).

## Model details

* **Version:** `2.0.0+data20261204` (trained 2026-12-07T18:55:48+00:00)
* **Type:** weighted soft-voting ensemble: Logistic Regression (20%),
  Random Forest (40%), Histogram Gradient Boosting
  (40%); scikit-learn; class-balanced; decision threshold 0.5.
* **Inputs:** 17 scale-free technical features computed from past daily prices only.
* **Output:** probability that the close after h trading days is above today's close, for h in [1, 7].
* **Owners:** Umar Qasim. Licence: MIT (code).

## Intended use

* **Intended:** teaching and research on how to evaluate market predictions honestly;
  exploring indicators of 12 PSX stocks.
* **Not intended:** trading or investment decisions, advice to others, use on stocks
  outside the 12 evaluated, intraday use, automated order execution.

## Training data

12 KSE-100 stocks (OGDC, PPL, MARI, PSO, HBL, UBL, MCB, MEBL, LUCK, DGKC, FFC, SYS),
daily adjusted prices from Yahoo Finance, 2010-05-18 to 2026-12-03,
47,416 stock-days (h=1). Cleaning rules: `docs/DATA_PROTOCOL.md`. No personal data.

## Evaluation (walk-forward, out-of-sample)

Retrained quarterly on past data only (purge gap = h days), tested on the next quarter,
2013-06-05 to 2026-12-03.
95% confidence intervals from a block bootstrap over dates. McNemar's exact test vs the
best of three baselines (majority class, persistence, always UP).

| Horizon | Accuracy (95% CI) | Balanced acc. | Brier | Best baseline | Verdict | ±1σ range coverage (nominal 68.3%) |
| --- | --- | --- | --- | --- | --- | --- |
| Next trading day | 52.0% (51.3%–52.6%) | 52.0% | 0.2496 | persistence: 52.3% | no significant difference from the baseline (p = 0.206) | 71.7% |
| 7 trading days | 50.0% (48.8%–51.0%) | 50.1% | 0.2515 | majority: 51.5% | significantly WORSE than the baseline (p < 0.001) | 67.1% |

* Next trading day: significantly better than baseline for MEBL.KA; significantly worse for no stock (Benjamini-Hochberg adjusted, alpha 0.05).
* 7 trading days: significantly better than baseline for no stock; significantly worse for FFC.KA, MEBL.KA, SYS.KA (Benjamini-Hochberg adjusted, alpha 0.05).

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
