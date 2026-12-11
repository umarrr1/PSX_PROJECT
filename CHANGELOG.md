# Changelog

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
