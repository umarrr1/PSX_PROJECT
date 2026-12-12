# How this project applies the Professional Practices course

Every row points to something that can be opened and checked.

| Course topic | In this project | Evidence |
| --- | --- | --- |
| **Six steps:** collection | Public prices, no personal data, each download hashed | `docs/DATA_PROTOCOL.md` |
| cleaning | Seven written rules, removed rows counted, outliers kept | `reports/cleaning_log.csv` |
| exploration | Null hypotheses tested, negative results reported | `reports/robust.json` |
| modelling | Explainable models, tested on later unseen days | `psx_insight/evaluation.py` |
| deployment | Prediction log, drift check, rollback plan | `docs/MONITORING_PLAN.md` |
| storytelling | Accuracy and baseline beside every prediction | `app.py` |
| **Five components:** technical skills | Package, tests, version control | `psx_insight/`, `tests/` |
| professional behaviour | Decisions and mistakes recorded | `docs/DECISION_LOG.md` |
| ethical judgment | BUY/SELL arrows removed | Decision 13 |
| legal compliance | Licence, provider terms, PECA 2016 | `LICENSE`, `docs/DATA_PROTOCOL.md` |
| continuous learning | Wrong statistical test found and replaced | Decisions 16, 17 |
| **Responsibility:** confidentiality | No private data | `docs/ETHICS_CHECKLIST.md` |
| competence | Unexplained LSTM dropped | Decision 2 |
| intellectual property | 27 cited sources, open-source licences | Final report |
| computer misuse | No bypassing of logins or limits | `docs/DATA_PROTOCOL.md` |
| **Software process:** specification | Requirements specification, four research questions | `docs/SRS.md` |
| design | Architecture, data flow and sequence diagrams | `docs/DESIGN.md` |
| development | Package and pipeline | `scripts/run_pipeline.py` |
| validation | 34 automated tests (25 unit, 9 that run the dashboard), walk-forward testing, prediction audit | `docs/TEST_REPORT.md` |
| evolution | Monitoring and retraining plan | `docs/MONITORING_PLAN.md` |
| **Software is** programs + configuration + system docs + user docs | All four supplied | `app.py`, `config.py`, `docs/`, `docs/USER_GUIDE.md` |
| **Good software:** maintainability | One settings file, commented modules | `psx_insight/config.py` |
| dependability | Tests, offline fallback | `TestOfflineFallback` |
| efficiency | Models trained once, results cached | `app.py` |
| usability | One-click start, plain-language messages | `Start_PSX_Insight.bat` |
| **Generic or bespoke** | Generic | |
| **Legacy systems** | First version kept and labelled, not deleted | `legacy/README.md` |
| **Warranties and liability** | "As is" licence, plus limits shown to users | `LICENSE`, `app.py` |
| **CASE tools** | VS Code, Git, GitHub, automated tests | Git history |
| **Mars Climate Orbiter** (units) | Percent/fraction error found and fixed | Decision 3(d) |
