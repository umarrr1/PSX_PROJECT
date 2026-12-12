# System Design

## 1. Architecture

Four layers. Screens call logic, logic never calls screens, so calculations can be tested without opening the app.

![Architecture](diagrams/architecture.png)

## 2. Data flow

![Data flow](diagrams/data_flow.png)

## 3. What happens when the user chooses a stock

![Sequence diagram](diagrams/sequence.png)

## 4. Modules

| Module | Responsibility |
| --- | --- |
| `config` | Every fixed setting, in one place |
| `data` | Download, clean, repair splits, offline fallback |
| `ui` (app folder) | Colours, page style, chart template and shared building blocks, so every page looks the same |
| `features` | 17 indicators that use past prices only |
| `models` | The three-model ensemble |
| `evaluation` | Walk-forward tests, baselines, statistics |
| `explain` | Reasons for each prediction |
| `analytics` | Risk figures and the backtest |
| `patterns` | Chart patterns, for exploration only |
| `monitoring` | Prediction log and drift |

## 5. Prediction log (data dictionary)

File: `logs/prediction_log.csv`. One row for each stock, horizon, data date and model version.

| Field | Meaning |
| --- | --- |
| `logged_utc`, `model_version` | When, and by which model |
| `ticker`, `horizon`, `data_date` | What was predicted |
| `close_at_prediction`, `p_up`, `predicted` | The price and the prediction |
| `resolved_date`, `close_at_resolution`, `actual`, `correct` | The real result, filled in later |

## 6. Main design decisions

| Decision | Alternative | Why |
| --- | --- | --- |
| One model for all stocks | One model for each | Twelve times more data to learn from |
| Walk-forward testing | Random split | A random split lets the model see the future |
| Weighted average of 3 models | LSTM | Explainable, and no less accurate in testing |
| CSV log | Database | Readable by anyone; small data |
| Streamlit | Flask and JavaScript | One language, so one person can maintain it |

The full list is in `docs/DECISION_LOG.md`.
