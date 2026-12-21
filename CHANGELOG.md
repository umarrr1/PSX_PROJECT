# Changelog

## 2.5.3 (2026-12-22): 1-week forecast experiment

* Tested a 1-week (5 trading day) forecast with the same walk-forward test: 50.3% vs 51.0% for the best simple rule (p = 0.62). A weekly strategy earned +8.7% a year after costs vs +23.3% for buy-and-hold. Not better, so the deployed models are unchanged (decision 26).
* Added `scripts/week_experiment.py`, `reports/week_experiment.json`, a paragraph in the final report and a line on the Results slide.
* Added a weekly progress report (`docs/WEEKLY_REPORT.md`) and one plain presentation deck; older decks removed.

## 2.5.2 (2026-12-13): project housekeeping

* Code formatted and checked with ruff (settings in `pyproject.toml`). Fixed the warnings it found: an unused import, unused loop variables, and over-long lines.
* GitHub Actions now runs a lint job as well as the tests.
* Added `pyproject.toml`, `requirements-dev.txt` (ruff, and TensorFlow for the tuning experiment) and `.gitattributes`.
* Stopped tracking `.vscode/`, which was already listed in `.gitignore`.
* README: status badges, screenshots, a development section, and a note on the app and model version numbers.
* No change to models or results.

## 2.5.1 (2026-12-13): plainer writing

* Rewrote the report, slides, speaker notes, viva guide, README, audit write-up and app text in plainer language: fewer stock phrases ("honest", "not X but Y"), concrete details instead of slogans, no bold-label bullet lists in the README.
* README test count corrected (34, not 20) and the Track record page added to its feature table.
* No change to code behaviour, models or results.

## 2.5.0 (2026-12-12): prediction audit and track record

### Added
* **Track record** page: every tested prediction, overall, over time, by stock, by year and by confidence, with a table of every idea tried to improve accuracy.
* Forecast cards say how often the model was right when it was as confident as now, and for this stock.
* **Track record** tab on the stock page: past next-day predictions marked right or wrong, and the last 15 in a table.
* `psx_insight/audit.py` and `scripts/prediction_audit.py`; write-up in `docs/PREDICTION_AUDIT.md`.
* 12 new tests: 3 unit tests for the audit, and 9 tests that run the real dashboard (`tests/test_app.py`). 34 in total.

### Changed
* The prediction log location is looked up when used, so tests write to a temporary file and never touch the real log.

### Result
* More confident predictions are right more often (53.4% vs 50.4%). Answering only when confident gave 53.3% vs 52.4% for the rule on 2020-2026, but p = 0.064 after correction: promising, not proven.

## 2.4.0 (2026-12-12): interface redesign

### Changed
* New look across the whole app: one colour scheme, one chart style and shared building blocks in `ui.py`; theme in `.streamlit/config.toml`.
* New **Home** page with the headline results, how the project works, and quick-start buttons.
* New **Results and method** page: model results, the tuning experiment, professional practice and about, moved out of the stock tabs.
* Stock analysis runs as soon as a stock is chosen (no Analyze button), with a header card showing price, 52-week range, volatility, RSI and volume.
* Forecast cards show the probability as a bar with a 50% mark, and stay grey when the model has not beaten a simple rule.
* Market overview table has 60-day mini charts and is cached for 15 minutes; the treemap shows each stock's monthly change.
* Direct links to each page, such as `?page=backtest`.
* The tuning chart uses dots with intervals, not bars on a cut axis, so small differences are not exaggerated.

## 2.3.0 (2026-12-12): tuning experiment

### Added
* `scripts/tuning_experiment.py`: 42 model settings per horizon, including an LSTM and 7 market-wide features, tuned on 2010-2019 and tested once on 2020-2026. Results in `docs/TUNING_EXPERIMENT.md`.
* Two tests: market-wide features use no future prices; tuning never sees the test period.

### Result
* Next day: tuned model 53.2% vs current 52.5% (p = 0.18) vs simple rule 51.8%. Still loses to buy-and-hold after costs. Seven days: no gain. The app's model is unchanged.

## 2.2.0 (2026-12-11): semester project edition

### Added
* Pages: market overview, compare and risk, backtest with trading costs, guessing game, quiz and glossary.
* PDF and CSV download.
* Requirements specification, design document with diagrams, test report.

### Fixed
* Share-split errors in the source data (15 in four stocks). All results recomputed: 51.8% and 49.8%.
* After one failed download the app waits five minutes before trying again, so pages stay fast offline.

## 2.1.0 (2026-12-11): pre-presentation review

### Corrected
* Replaced McNemar's test with a paired block bootstrap. The 7-day model is **not** significantly worse than its baseline (p = 0.29), and sector differences are not significant.
* Withdrew the claim that the first version's LSTM notebook leaked data. Its split was correct.
* RQ2 and RQ3 conclusions are now backed by tests.

### Added
* Offline fallback, one-click launcher, results on the start page, Professional practice tab.
* Viva guide, user guide, course mapping, course and backup slides, 3 more unit tests.

### Changed
* Forecast cards are neutral in colour unless the model has been shown to beat its baseline.

## 2.0.0 (2026-12-08): rebuild
* 12 stocks, walk-forward validation, tested package, IEEE report. 30- and 90-day forecasts removed.

## 1.x (August 2026): first version
* Single-stock models and the first dashboard. Kept in `legacy/` and `notebooks/`.
