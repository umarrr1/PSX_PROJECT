# Monitoring and maintenance plan

Deployment is the start of maintenance, not the end (Lecture 1, step 5).

## What is monitored

| Check | How | Frequency | Threshold for action |
| --- | --- | --- | --- |
| Live accuracy | `logs/prediction_log.csv` resolved against real prices ("Monitoring" tab button) | Weekly | Rolling accuracy over 100+ resolved predictions falls below the best baseline's test accuracy |
| Data drift | Population Stability Index per feature, last 60 days vs training data ("Monitoring" tab) | Weekly | Any feature PSI > 0.25, or 3+ features > 0.10 |
| Data freshness | "data up to" date on the dashboard | Each use | Older than 3 trading days |
| Data source health | Pipeline run log ("no data from source") | Each retraining | Any ticker missing |
| Unit tests | `python -m unittest discover -s tests` | Before every change | Any failure |

## Retraining and rollback

1. Re-run `python scripts/run_pipeline.py`. It downloads fresh data, re-evaluates
   walk-forward and writes a new model version (`2.0.0+data<YYYYMMDD>`).
2. Compare the new `reports/summary.json` with the previous one.
3. Deploy the new model only if its walk-forward accuracy and calibration are not
   worse than the current version. Otherwise keep the old `artifacts/` (rollback =
   restore the previous `artifacts/` folder from git).
4. Every prediction in the audit log records the model version, so results from
   different versions are never mixed.

Planned cadence: quarterly, matching the walk-forward test block size.

## Responsibilities

This is an individual project, so the author owns every task. Because nobody else reviews
the work, the automated tests and the decision log act as the second check.

| Task | Owner |
| --- | --- |
| Weekly drift and accuracy check | Umar Qasim |
| Quarterly retraining | Umar Qasim |
| Data source health | Umar Qasim |
