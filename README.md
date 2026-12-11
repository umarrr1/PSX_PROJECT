# PSX Insight

**An explainable and honestly evaluated analysis and prediction system for the
Pakistan Stock Exchange (PSX).** Semester project, Professional Practices (Data Science).

**Author:** Umar Qasim (Roll No. 100) · **Instructor:** Sir Arbab Waseem Abbas ·
Institute of Management Sciences (IMS), Peshawar · December 2026

PSX Insight predicts whether a stock's closing price will be higher after **1** and
**7 trading days**. Every prediction is shown next to its tested accuracy, a 95%
confidence interval and a simple baseline. The project's main contribution is the
evaluation: 12 stocks, walk-forward validation, baselines, statistical tests, and a
measurement of how common mistakes inflate results.

> Educational project. **Not financial advice.** Do not use it to trade.

## Quick start

```bash
conda activate psx                        # Python 3.11 environment
pip install -r requirements.txt           # pinned versions
python scripts/run_pipeline.py            # download, clean, evaluate, train (~10-20 min)
python -m unittest discover -s tests -v   # 20 automated checks
streamlit run app.py                      # open http://localhost:8501
```

`run_pipeline.py --offline` re-runs everything from the stored raw downloads.

On Windows, double-click `Start_PSX_Insight.bat` instead of the last command.

## Results

| Forecast | Model | Best simple rule | Difference (95% CI) | p |
| --- | --- | --- | --- | --- |
| Next trading day | 51.8% | 52.3% (repeat last move) | -0.5 points (-1.3 to +0.3) | 0.22 |
| 7 trading days | 49.8% | 51.6% (most common direction) | -1.8 points (-4.6 to +1.0) | 0.20 |

Neither model reliably beats a one-line rule. The next-day model does beat a coin flip
(+1.8 points, p < 0.001), but so does the rule. A random train/test split would have
inflated accuracy by 1.7 and 3.3 points. In a backtest, trading costs erase the model's gain.

## Features

* **Stock analysis:** probability, tested accuracy, reasons, charts, PDF and CSV download
* **Market overview:** all 12 stocks on one screen
* **Compare and risk:** growth, volatility, largest fall, value at risk, correlation
* **Backtest:** would it have made money, at any trading cost?
* **Can you beat it?** Guess real price moves against the model
* **Learn:** quiz and glossary

## What is where

| Path | Contents |
| --- | --- |
| `psx_insight/` | The package: `data` (collection, cleaning), `features`, `models`, `evaluation`, `explain`, `patterns`, `monitoring`, `config` |
| `scripts/run_pipeline.py` | One command that reproduces every number and figure in the report |
| `app.py` | Streamlit dashboard (display only; it does not train) |
| `tests/` | Unit tests for look-ahead, leakage, cleaning, statistics and the audit log |
| `artifacts/` | Trained models (`model_h1`, `model_h7`) and their metadata |
| `reports/` | Evaluation tables (CSV), `summary.json`, `cleaning_log.csv`, `figures/` |
| `docs/` | Model card, data protocol, decision log, ethics checklist, risk register, monitoring plan, requirements, design, test report, user guide, viva guide, course mapping |
| `report/` | Final report, progress report, slides, and the scripts that build them |
| `logs/prediction_log.csv` | Audit log of every prediction shown in the app |
| `notebooks/` | Exploratory notebooks from the first project phases (historical record) |
| `legacy/` | Files from the first version, kept for transparency (see `legacy/README.md`) |

## Method in one paragraph

Daily adjusted prices for 12 KSE-100 stocks (5 sectors, 2010 to today) are
downloaded from Yahoo Finance and cleaned with seven logged rules. Seventeen
scale-free technical features are computed using past data only. A weighted
ensemble of Logistic Regression, Random Forest and Gradient Boosting is evaluated by
**walk-forward validation**: retrained every quarter on past data only, with a purge
gap equal to the horizon, and tested on the next quarter. It is compared with three
baselines (majority class, persistence, always UP) using block-bootstrap confidence
intervals, a paired block-bootstrap test and Benjamini-Hochberg correction. Explanations come from
permutation importance and exact Logistic Regression contributions.

## Professional practice

See `docs/ETHICS_CHECKLIST.md` for how each of the six data science steps meets its
professional responsibility. Key points: public data only and no personal data;
raw data not redistributed (provider terms); every cleaning and modelling decision
logged; results reported whether or not they are good; predictions logged with the
model version; limitations stated in the app and the report.

## Licence and data

Code: MIT (`LICENSE`). Market data is not included; it is downloaded from Yahoo
Finance by each user and is subject to the provider's terms.
