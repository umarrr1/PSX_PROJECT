# Changelog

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
