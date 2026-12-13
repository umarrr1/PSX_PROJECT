# Professional practice and ethics checklist

How the project meets each professional responsibility taught in Lectures 1-5.
Each line points to evidence that can be inspected.

## The six-step data science process

| Step | Responsibility | How it is met | Evidence |
| --- | --- | --- | --- |
| 1. Collection | Legal, ethical, consent, privacy | Public market data only; no personal data, so no consent is needed; provider terms respected (no redistribution) | `docs/DATA_PROTOCOL.md`, `.gitignore` |
| 2. Cleaning | Transparency, no manipulation | Seven written rules; every removed row counted; extreme moves flagged, not deleted | `reports/cleaning_log.csv` |
| 3. Exploration | Avoid confirmation bias | Null hypotheses tested (RQ1-RQ4); all results reported, including failures | Final report, `reports/` |
| 4. Modelling | Appropriate, explainable, properly evaluated, not overfitted | Simple models; walk-forward with purge; fixed threshold; leakage experiment | `psx_insight/evaluation.py`, `reports/leakage_h*.csv` |
| 5. Deployment | Monitoring, accountability | Versioned models; audit log of every prediction; outcome checking; PSI drift table | `logs/prediction_log.csv`, `docs/MONITORING_PLAN.md` |
| 6. Storytelling | Truthful communication | Every prediction shown next to its tested accuracy, confidence interval and baseline; limitations stated; "not financial advice" on every screen | `app.py`, `docs/MODEL_CARD.md` |

## Professional responsibility (Sommerville; Lecture 1)

| Area | Commitment |
| --- | --- |
| Confidentiality | No private or client data is used. |
| Competence | Methods are ones the author can explain and defend in the viva; the LSTM was dropped because it did not beat its baseline and could not be explained. |
| Intellectual property | All libraries are open source and listed with versions; every source is cited in IEEE style; code is original and released under MIT. |
| Computer misuse | No scraping behind logins, no high-rate requests, no attempt to bypass access limits. |

## Ethical risks specific to stock prediction

| Risk | Who could be harmed | Mitigation |
| --- | --- | --- |
| A user trades real money on the forecast | Retail investors | Disclaimer on every screen; no BUY/SELL wording; horizons that do not beat the baseline are labelled as such |
| Overstated accuracy | Users, examiners | Walk-forward only; baseline and confidence interval beside every number; leakage experiment shows the size of common mistakes |
| False confidence from chart patterns | Users | Success rates labelled as literature figures for US stocks, not PSX results |
| Out-of-scope use | Users entering other tickers | Warning that accuracy figures do not apply to unevaluated tickers |
| Market manipulation or pump-and-dump use | Other investors | Tool is educational, gives no recommendations and is not marketed |

## Academic integrity

* The report is written in the author's own words; every idea taken from a source is cited.
* All figures and numbers in the report are produced by `scripts/run_pipeline.py` and can be regenerated.
* AI assistance used during development is acknowledged in the report.
