# Decision log

Every significant technical or methodological decision, with its reason. Entries
are added in date order and never deleted; a wrong entry is corrected by a later one (Lecture 1, step 2: transparency and
integrity).

| # | Date | Decision | Reason | Evidence |
| --- | --- | --- | --- | --- |
| 1 | 2026-08-02 | Start with OGDC only, data from Yahoo Finance | Single liquid stock to build the pipeline first | `legacy/`, git commit 87f8b49 |
| 2 | 2026-08-10 | Drop the LSTM from the ensemble (weight 0) | Did not beat the baseline; cannot be explained to users | `legacy/data/ensemble_config.json` |
| 3 | 2026-12-07 | Audit of phases 1-9 found four evaluation problems (**point (a) withdrawn, see 17**) | (a) LSTM notebook shuffled samples before splitting (leakage); (b) ensemble threshold chosen on the test set; (c) 7-day model 47.5% vs 52.9% baseline, 90-day model 59.7% vs 64.9%; (d) baseline stored in percent but accuracy as a fraction, so the app multiplied it by 100 twice (a units error, like the Mars Climate Orbiter case in Lecture 1) | `legacy/README.md` |
| 4 | 2026-12-07 | Remove the 30- and 90-day forecasts | Requested by the project owner; the 90-day model was below baseline, and long horizons have very few independent test periods | `psx_insight/config.py` |
| 5 | 2026-12-07 | Keep two horizons: next trading day (the proposal's target) and 7 trading days (the app's original main signal) | Matches the proposal and the existing app | `config.HORIZONS` |
| 6 | 2026-12-07 | Expand from 1 to 12 stocks in 5 sectors; drop ENGRO and HUBC | Proposal requires 10-15 stocks; the source no longer serves ENGRO.KA or HUBC.KA | `docs/DATA_PROTOCOL.md` |
| 7 | 2026-12-07 | Use only scale-free features (returns, ratios, oscillators) | One pooled model must work for stocks priced from PKR 30 to PKR 3,000; raw price columns would let the model identify the stock instead of learning patterns | `psx_insight/features.py`, test `test_features_scale_free` |
| 8 | 2026-12-07 | Walk-forward validation: 3-year minimum training, quarterly test blocks, purge gap equal to the horizon | No future data in training; 7-day labels overlap, so the last 7 days before each test block are dropped | `evaluation.walk_forward_folds`, test `test_walk_forward_is_purged_and_ordered` |
| 9 | 2026-12-07 | Fix the decision threshold at 0.5 and the ensemble weights at 0.4/0.4/0.2 | Tuning them on test data inflates accuracy; the leakage experiment measures by how much | `config.py`, `reports/leakage_h*.csv` |
| 10 | 2026-12-07 | Remove the model-weight sliders from the app | Users could change the model while the screen still showed the old model's accuracy, which would be misleading | `app.py` |
| 11 | 2026-12-07 | Replace the ATR x sqrt(days) price "target" with a +/- 1 sigma volatility range | The old formula had untested constants (0.9, caps of 8/18/35%); the new range is checked: the report states how often the real price fell inside it | `evaluation.range_coverage` |
| 12 | 2026-12-07 | Use permutation importance and exact Logistic Regression contributions instead of SHAP | SHAP is not installed in the project environment; these methods are standard and need no extra dependency | `psx_insight/explain.py` |
| 13 | 2026-12-07 | Label chart-pattern success rates as "literature, US stocks" and remove BUY/SELL arrows | The rates were never measured on PSX; BUY/SELL wording is investment advice | `psx_insight/patterns.py`, `app.py` |
| 14 | 2026-12-07 | Use block bootstrap over dates for confidence intervals, McNemar exact test, Benjamini-Hochberg correction | Same-day returns across stocks are correlated; testing 12 stocks at once raises false positives | `psx_insight/evaluation.py` |
| 15 | 2026-12-07 | Do not commit raw market data | Provider terms forbid redistribution; the pipeline rebuilds it | `.gitignore`, `LICENSE` |
| 16 | 2026-12-11 | Replace McNemar's test with a paired block bootstrap (60-day blocks of dates) as the main test | McNemar assumes independent rows. Seven-day labels overlap and stocks move together, so it called the 7-day model "significantly worse" (p < 0.001) when the dependence-aware test gives p = 0.29. Sector differences also stopped being significant | `evaluation.paired_block_test`, `reports/robust.json`, `TestDependenceAwareStatistics` |
| 17 | 2026-12-11 | Withdraw audit finding 3(a) | Rereading notebooks 05 and 06 showed the split was by date and only training rows were shuffled afterwards, which is correct practice. The first version's 56.3% is instead explained by a 206-row test on one stock and a threshold chosen on that test set | `notebooks/05_feature_engineering.ipynb`, `06_lstm_model.ipynb` |
| 18 | 2026-12-11 | Replace the reason in decision 12 | The stronger reason: for a linear model with features treated as independent, coefficient x standardised value equals the SHAP value, so no extra package is needed | `explain.lr_contributions` |
| 19 | 2026-12-11 | Dashboard falls back to saved prices when offline, with a visible warning | A live demonstration must not fail, and old data must never be shown as if it were live | `data.load_recent`, `TestOfflineFallback` |
| 20 | 2026-12-11 | Add a cleaning rule that repairs share-split errors; rerun every result | The backtest showed one-day moves of +396% and -89%, impossible under the exchange's price limits. Yahoo had mixed prices from before and after splits (LUCK, SYS, UBL, MARI). Next-day accuracy changed from 52.0% to 51.8% and 7-day from 50.0% to 49.8%; no conclusion changed | `data.repair_splits`, `reports/cleaning_log.csv` |
| 21 | 2026-12-11 | Add a backtest with trading costs | Accuracy does not show whether a forecast is useful. The result is unfavourable and reported as such | `scripts/run_backtest.py`, `reports/backtest.json` |
| 22 | 2026-12-11 | Do not rank stocks in the market overview | A ranking would be a recommendation that the evidence does not support | `dashboard_pages.page_overview` |
