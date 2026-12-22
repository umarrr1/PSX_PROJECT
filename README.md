# PSX Insight: Explainable Price Direction Prediction for the Pakistan Stock Exchange

[![tests](https://github.com/umarrr1/PSX_PROJECT/actions/workflows/tests.yml/badge.svg)](https://github.com/umarrr1/PSX_PROJECT/actions/workflows/tests.yml)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue)
![Licence: MIT](https://img.shields.io/badge/licence-MIT-green)

Semester project for Professional Practices (Data Science), IMS Peshawar, December 2026.
Umar Qasim (Roll No. 100). Instructor: Dr. Arbab Waseem Abbas.

PSX Insight predicts whether a Pakistan Stock Exchange share will close higher after
1 trading day and after 7 trading days, for 12 KSE-100 stocks. Each prediction in the
app is shown with how accurate the model was in testing and how a simple rule did on
the same days.

Most of the work went into the testing. My first version reported 56% on one stock,
and I wanted to know if that was real. It wasn't, really: on 12 stocks, tested only on
days the model had never seen, it gets about 52%, which is what "repeat yesterday's
move" also gets.

> This is a student project, not financial advice. Please don't trade with it.

![Stock analysis page: forecast cards with tested accuracy, confidence record and the simple rule](docs/screenshots/stock_analysis.png)

## Where to find everything

| Looking for | Location |
| --- | --- |
| Final report (IEEE format) | [`report/submission/PSX_Insight_Final_Report.pdf`](report/submission/PSX_Insight_Final_Report.pdf) |
| Presentation | [`report/submission/PSX_Insight_Presentation.pptx`](report/submission/PSX_Insight_Presentation.pptx) |
| Code: dashboard | [`app.py`](app.py), [`dashboard_pages.py`](dashboard_pages.py), [`ui.py`](ui.py) |
| Code: data, models, testing | [`psx_insight/`](psx_insight/) |
| Code: experiments, and automated tests | [`scripts/`](scripts/), [`tests/`](tests/) |
| Results behind the report | [`reports/`](reports/) |
| Weekly progress | [`docs/WEEKLY_REPORT.md`](docs/WEEKLY_REPORT.md) |
| All project documents | [`docs/`](docs/README.md) |

## Quick start

```bash
conda activate psx                        # Python 3.11 environment
pip install -r requirements.txt           # pinned versions
python scripts/run_pipeline.py            # download, clean, evaluate, train (~10-20 min)
python -m unittest discover -s tests -v   # 34 tests (9 of them need the local data)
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
(+1.8 points, p < 0.001), but so does the rule. If I had split the data randomly
instead of by date, accuracy would have looked 1.7 and 3.3 points higher. In the
backtest, the gain is gone once you pay trading costs.

The full check of every past prediction is in `docs/PREDICTION_AUDIT.md`.

## Features

| Page | What you can do there |
| --- | --- |
| Stock analysis | See the forecast for one stock, why the model leans that way, and how its past predictions for that stock turned out. Download a PDF or CSV. |
| Market overview | All 12 stocks on one screen |
| Compare and risk | Growth, volatility, largest fall, value at risk and correlation for 2 to 6 stocks |
| Track record | How often every tested prediction was right, by stock, year and confidence |
| Backtest | Would following the model have made money? Move the trading-cost slider and see. |
| Can you beat it? | Guess real past price moves and compare your score with the model's |
| Learn | A short quiz and a glossary |

<details>
<summary>Track record page (every tested prediction, by time, stock, year and confidence)</summary>

![Track record page](docs/screenshots/track_record.jpg)
</details>

## What is where

| Path | Contents |
| --- | --- |
| `psx_insight/` | The package: `data` (collection, cleaning), `features`, `models`, `evaluation`, `explain`, `patterns`, `monitoring`, `config` |
| `scripts/run_pipeline.py` | One command that reproduces every number and figure in the report |
| `scripts/` (others) | Backtest, prediction audit, robustness checks, tuning and 1-week experiments, figures |
| `app.py` | Streamlit dashboard (display only; it does not train) |
| `tests/` | Unit tests (look-ahead, leakage, cleaning, statistics, audit log) and tests that run the dashboard |
| `artifacts/` | Trained models (`model_h1`, `model_h7`) and their metadata |
| `reports/` | Evaluation tables (CSV), `summary.json`, `cleaning_log.csv`, `figures/` |
| `docs/` | All project documents, grouped in [`docs/README.md`](docs/README.md): model card, decision log, ethics checklist, weekly report, viva guide and more |
| `pyproject.toml` | Project details and the lint settings |
| `report/submission/` | **The files to hand in:** final IEEE report (PDF and Word) and the presentation |
| `report/study/`, `report/records/` | Study guides (project explained, viva guide) and other documents (progress report, documentation) |
| `report/build/` | Scripts that build every document from the results (see [`report/README.md`](report/README.md)) |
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

## Development

```bash
pip install -r requirements-dev.txt       # ruff, and TensorFlow for the tuning experiment
ruff check . && ruff format --check .     # style and lint (settings in pyproject.toml)
python scripts/prediction_audit.py        # rebuild the track-record tables in reports/audit/
```

GitHub Actions runs the lint check and the tests on every push. The dashboard
tests need the local price files, which are not in git, so they are skipped there
and run locally.

There are two version numbers. The app version (`psx_insight.__version__`, 2.5.3) changes
with any code or document change. The model version (`2.2.0+data20261204`, shown in the
app's sidebar) changes only when the models are retrained.

## Professional practice

See `docs/ETHICS_CHECKLIST.md` for how each of the six data science steps meets its
professional responsibility. Key points: public data only and no personal data;
raw data not redistributed (provider terms); every cleaning and modelling decision
logged; results reported whether or not they are good; predictions logged with the
model version; limitations stated in the app and the report.

## Licence and data

Code: MIT (`LICENSE`). Market data is not included; it is downloaded from Yahoo
Finance by each user and is subject to the provider's terms.
