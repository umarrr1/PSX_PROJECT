# Weekly progress report

**Project title:** PSX Insight: Explainable Price Direction Prediction for the Pakistan Stock Exchange

PSX Insight, Professional Practices (Data Science), Umar Qasim, Roll No. 100.

This report shows what I did in each week of the project. It follows the 14-week plan in my proposal and the six steps of the data science process from the course: collect, clean, explore, model, deploy and communicate.

## Summary

| Week | Step | What I did |
|---|---|---|
| 1 | Plan | Chose the topic, wrote the proposal and picked the data source |
| 2 | Collect | Downloaded daily prices of PSX companies |
| 3 | Clean | Cleaned the data and recorded every change |
| 4 | Explore | Made technical indicators and model inputs |
| 5 | Explore | Wrote the research questions and studied sectors and years |
| 6 | Model | Set up simple rules to compare against and a fair test |
| 7 | Model | Trained three models and combined them |
| 8 | Deploy | Built the first version of the dashboard (mid-term demo) |
| 9 | Model | Checked for mistakes in the testing (data leakage) |
| 10 | Communicate | Made each prediction explainable |
| 11 | Deploy | Improved the dashboard and wrote the model card |
| 12 | Deploy | Added monitoring, prediction logging and automated tests |
| 13 | Model | Final evaluation and statistical tests |
| 14 | Communicate | Final report, slides and presentation |

## Week 1: Planning and proposal

* Chose the topic: predicting whether PSX share prices go up or down.
* Wrote the proposal with the research questions.
* Picked Yahoo Finance as the data source and wrote down the rules for collecting data.

**Output:** proposal, `docs/DATA_PROTOCOL.md`

## Week 2: Data collection

* Started with one stock (OGDC), then expanded to 12 large companies in 5 sectors.
* Saved every download unchanged with its date and a hash, so any later change can be detected.
* Two companies (ENGRO and HUBC) could no longer be downloaded, so they were replaced.

**Output:** `psx_insight/data.py`

## Week 3: Data cleaning

* Removed duplicate dates, missing values and impossible prices.
* Removed holidays where the source repeated the last price with zero volume.
* Found share-split errors that created fake jumps of up to 396%, and repaired 15 of them.
* Recorded every rule and how many rows it changed.

**Output:** `reports/cleaning_log.csv`

## Week 4: Indicators and inputs

* Calculated 17 inputs from past prices, such as returns, RSI, MACD, Bollinger bands and volume.
* Used only ratios and percentages, so cheap and expensive stocks can be used together.
* Wrote a test to make sure no input uses future prices.

**Output:** `psx_insight/features.py`

## Week 5: Research questions and exploration

* Wrote four research questions with a null hypothesis for each.
* Looked at how results change between sectors and between years.

**Output:** RQ1 to RQ4 results in `reports/`

## Week 6: Simple rules and fair testing

* Set up three simple rules to compare with: the most common direction, "tomorrow moves like today" and "always up".
* Set up walk-forward testing: train on the past, test on the next three months, then move forward.

**Output:** `psx_insight/evaluation.py`

## Week 7: Models

* Trained logistic regression, random forest and gradient boosting.
* Combined them in a vote (0.2, 0.4 and 0.4).
* The LSTM from the first version was not used, because it did not beat the simple rule and its reasons cannot be explained.

**Output:** `psx_insight/models.py`

## Week 8: First dashboard (mid-term demo)

* Built the first Streamlit dashboard for the mid-term demo.
* That first version claimed 56.3% accuracy, but it was tested on one stock and only 206 days.

**Output:** first version of `app.py`

## Week 9: Checking the testing for mistakes

* Checked the first version and found four problems: a very small test, a threshold chosen on the test data, two forecasts worse than a simple rule, and a units error.
* Tested the model the wrong way on purpose (random split). Accuracy went up to 53.4%, which is a fake gain.

**Output:** `reports/leakage_h1.csv`, `reports/leakage_h7.csv`

## Week 10: Explaining predictions

* Measured which inputs matter most overall.
* For each prediction, the dashboard shows which inputs pushed it up or down.

**Output:** `psx_insight/explain.py`

## Week 11: Better dashboard and model card

* Removed the BUY and SELL arrows, because there was no evidence behind them.
* The tested accuracy is shown next to every forecast.
* Wrote the model card, which says what the model can and cannot do.

**Output:** `app.py`, `docs/MODEL_CARD.md`

## Week 12: Monitoring and testing

* Every prediction is saved and checked later against the real price.
* Added a check for changes in the data over time.
* Wrote 34 automated tests that run on GitHub after every change.

**Output:** `docs/MONITORING_PLAN.md`, `tests/`

## Week 13: Final evaluation

* Ran the full test: the model was right 51.8% of the time for the next day, while the simple rule was right 52.3% of the time.
* Checked if the difference is real with statistical tests. It is not.
* Tested trading costs and tried to improve the model with tuning. The improvement was too small to trust.

**Output:** `reports/summary.json`, `docs/TUNING_EXPERIMENT.md`

## Week 14: Report and presentation

* Wrote the final report in IEEE format.
* Made the slides and prepared for the viva.
* Live prices in the dashboard show the time of the download.

**Output:** `report/submission/PSX_Insight_Final_Report.pdf`, `report/submission/PSX_Insight_Presentation.pptx`
