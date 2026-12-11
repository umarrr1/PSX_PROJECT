# Legacy files (project phases 1-9, August 2026)

These are the files from the first version of the project. They are kept for
transparency and are **no longer used** by the app or the pipeline.

| Item | What it was | Why it was replaced |
| --- | --- | --- |
| `models/`, `data/*.npy`, `data/OGDC_*` | Single-stock (OGDC) models and arrays | Only one stock; features depended on price level, so they could not generalise to other stocks |
| `models/horizons/30d_*`, `90d_*` | 30- and 90-day models | Removed on request; 90-day model scored below its baseline (59.7% vs 64.9%) |
| `data/horizon_config.json` | Saved metrics | 7-day model scored 47.5% against a 52.9% baseline; the "baseline" was stored as a percent while accuracy was a fraction, so the app showed it multiplied by 100 again (a units bug) |
| `data/ensemble_config.json` | Ensemble threshold 0.45 | Threshold was chosen to maximise accuracy on the test set itself (optimistic bias) |
| `../notebooks/06_lstm_model.ipynb` | LSTM | Threshold was tried on the test set; did not beat its baseline; hard to explain (its train/test split was by date and correct) |
| `pattern_detector.py`, `price_forecast.py` | Copies of code also inside the old app | Merged into `psx_insight/patterns.py`; the ad-hoc price formula was replaced by a volatility range that is checked in testing |
| `notebooks/10_*.ipynb`, `11_*.ipynb` | Empty files (0 bytes) | Work was done elsewhere and never saved |

The corrected, reproducible version is `scripts/run_pipeline.py` + the
`psx_insight/` package. See `docs/DECISION_LOG.md`.
