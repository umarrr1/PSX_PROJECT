# Weekly progress report

PSX Insight, Professional Practices (Data Science), Umar Qasim, Roll No. 100.

This report lists the work done each week. The dates come from the commit history of this repository and from the [decision log](DECISION_LOG.md), so every line can be checked with `git log`.

## Summary

| Week | Dates | Main work | Version |
|---|---|---|---|
| 1 | 2 to 8 August 2026 | Data collection for OGDC, technical indicators, features | Phases 1 to 5 |
| 2 | 9 to 15 August 2026 | LSTM, random forest and ensemble models, first Streamlit app | First version (56.3% claimed) |
| – | 16 August to 6 December | No commits on GitHub in this period | – |
| 3 | 7 to 13 December 2026 | Audit of the first version, full rebuild, fair testing, 34 tests | v2.0 to v2.5.2 |
| 4 | 14 to 20 December 2026 | Live data in the app, IEEE final report, learning notes | Report and app updates |
| 5 | 21 to 27 December 2026 | Simple slides, clean-up, this weekly report, final submission | Final |

## Week 1: 2 to 8 August 2026

**Done**
* Downloaded daily OGDC prices from Yahoo Finance and saved them (Phase 1).
* Calculated technical indicators such as RSI, MACD and Bollinger bands (Phase 4).
* Turned the indicators into model inputs and scaled them (Phase 5).

**Decision:** start with one stock (OGDC) to keep the first version small.

## Week 2: 9 to 15 August 2026

**Done**
* Trained an LSTM network (54.37% on its test set) and a random forest.
* Combined the models into an ensemble and added a "learning from mistakes" step (Phase 9).
* Built the first Streamlit dashboard and reported 56.3% accuracy.

**Decision:** the LSTM was given zero weight in the ensemble because it did not help.

**Problem found later:** the 56.3% came from one stock and only 206 days, so it was not reliable. This was checked in Week 3.

## Gap: 16 August to 6 December 2026

There are no commits on GitHub in this period.

## Week 3: 7 to 13 December 2026

**Done**
* Audited the first version and found four problems: a very small test, a threshold chosen on the test data, two forecasts worse than a simple rule, and a units error in the app.
* Rebuilt the project as a Python package (v2.0). Expanded from 1 stock to 12 stocks in 5 sectors.
* Changed the testing to walk-forward validation, so the model is always tested on later days.
* Compared the model with three simple rules and measured how much a random split inflates accuracy.
* Found share-split errors in the data (fake jumps of up to 396%) and repaired 15 of them. Every result was run again.
* Added a backtest with trading costs, a tuning experiment (42 settings per horizon) and a check of every past prediction.
* Redesigned the dashboard, removed the BUY/SELL arrows, and added a Track record page.
* Wrote 34 automated tests and set up GitHub Actions to run them.
* Wrote the model card, data protocol, ethics checklist, risk register, user guide and decision log.

**Result:** the next-day model is right 51.8% of the time, while the simple rule gets 52.3%. The model does not beat the simple rule, and this is reported openly.

## Week 4: 14 to 20 December 2026

**Done**
* The app now shows when the live prices were downloaded and the latest trading day, and it has a refresh button.
* Wrote the final report in IEEE format: course section order, numbered equations, precision, recall and F1-score, and 27 references.
* Wrote a one-file explainer of the whole project for revision.
* Prepared presentation material.

## Week 5: 21 to 27 December 2026

**Done**
* Made one plain, step-by-step slide deck (13 slides), with what to say in the notes.
* Removed the older slide decks and guides that are no longer needed.
* Wrote this weekly report.

**Still to do**
* Final presentation and viva.
* Submit by 27 December 2026, 11:59 PM.
