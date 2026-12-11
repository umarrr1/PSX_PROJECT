# Exploratory notebooks (phases 1-9, August 2026)

These notebooks are the project's working history and are kept unchanged as a
record. **The reported results do not come from them.** All reported numbers come
from `scripts/run_pipeline.py`, which fixes the problems found in the audit below.

| Notebook | Phase | Known issue found in the December 2026 audit |
| --- | --- | --- |
| `01_data_collection` | Download OGDC data | Single stock only |
| `04_indicators` | Technical indicators | Some features depended on price level |
| `05_feature_engineering` | Train/val/test arrays | Target was 5 days ahead, while the app described it differently |
| `06_lstm_model` | LSTM | Threshold chosen on test results (the train/test split itself was correct) |
| `07_random_forest` | Random Forest | Uses the threshold from notebook 06 |
| `08_ensemble` | Ensemble | Threshold chosen on test results (0.45) |
| `09_continuous_learning` | Prediction log | Log never resolved outcomes; replaced by `psx_insight/monitoring.py` |

Notebooks 10 and 11 were empty files and are kept in `legacy/notebooks/`.
