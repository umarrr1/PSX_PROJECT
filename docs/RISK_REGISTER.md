# Risk register

Updated 2026-12-11. Likelihood and impact: Low / Medium / High.

| # | Risk | Likelihood | Impact | Mitigation | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Data source stops serving a ticker or changes format | High | High | Raw copies with provenance; backup source named; universe can be changed in one place (`config.STOCKS`) | **Happened**: ENGRO and HUBC unavailable; replaced (Decision 6) |
| 2 | Data quality problems (holiday bars, gaps, splits) | High | Medium | Documented cleaning rules; adjusted prices; cleaning log | Mitigated: zero-volume holiday bars removed and counted |
| 3 | Data leakage in validation | Medium | High | Walk-forward with purge; scaler inside the training pipeline; unit test | Did not occur in the first version (its split was by date); guarded by walk-forward, purge and a unit test |
| 4 | Overfitting by tuning on test data | Medium | High | Threshold and weights fixed in advance | **Happened in phase 8**; fixed and measured |
| 5 | Models do not beat baselines | High | Low | Treated as a valid finding and reported plainly | See final report |
| 6 | Overclaiming in the app or report | Medium | High | Baseline + CI beside every number; wording review; disclaimer | Mitigated |
| 7 | Units or format mismatch between components | Medium | Medium | One metadata format; percentages stored as fractions everywhere | **Happened** (baseline x100 bug); fixed |
| 8 | Library version changes break the code | Medium | Medium | Pinned `requirements.txt`; unit tests | Mitigated |
| 9 | Concept drift after deployment | High | Medium | PSI drift table; audit log; quarterly retraining (`docs/MONITORING_PLAN.md`) | Monitoring in place |
| 11 | No internet during the live demonstration | Medium | High | Dashboard falls back to saved data and says so; PDF copies of the slides | Mitigated, tested |
| 12 | Wrong statistical test overstates a result | Medium | High | Dependence-aware block bootstrap; tested for false positives | **Happened** (McNemar, 7 days); fixed (Decision 16) |
| 13 | Data source records share splits wrongly | High | High | Split repair rule; unit tests | **Happened**; repaired (Decision 20) |
| 10 | Deadline pressure (27 Dec 2026) | Medium | High | Reproducible pipeline; report figures generated automatically | Open |
