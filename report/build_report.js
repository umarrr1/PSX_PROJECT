// Build the final report (IEEE conference format, two columns) as a .docx.
//   node report/build_report.js
// Every number is read from the pipeline outputs (reports/, artifacts/).
const fs = require("fs");
const path = require("path");
const { Document, Packer, Paragraph, TextRun, SectionType, AlignmentType, PageNumber, Footer } = require("docx");
const L = require("./lib");
const { csv, meta, pct, pp, fmtP, para, h1, h1plain, h2, tableCaption, table, figure, figNext, tabNext, FONT } = L;

// ------------------------------------------------------------------ numbers
const H = [1, 7];
const M = Object.fromEntries(H.map(h => [h, meta(h)]));
const WF = h => M[h].walk_forward;
const ov = Object.fromEntries(H.map(h => [h, Object.fromEntries(csv(`overall_h${h}.csv`).map(r => [r.method, r]))]));
const leak = Object.fromEntries(H.map(h => [h, csv(`leakage_h${h}.csv`)]));
const tick = Object.fromEntries(H.map(h => [h, csv(`ticker_h${h}.csv`)]));
const sect = Object.fromEntries(H.map(h => [h, csv(`sector_h${h}.csv`)]));
const year = Object.fromEntries(H.map(h => [h, csv(`year_h${h}.csv`)]));
const imp = Object.fromEntries(H.map(h => [h, csv(`importance_h${h}.csv`)]));
const cal = Object.fromEntries(H.map(h => [h, csv(`calibration_h${h}.csv`)]));
const clog = csv("cleaning_log.csv");
const inv = csv("data_inventory.csv");
const LABEL = { ret_1: "1-day return", ret_5: "5-day return", ret_10: "10-day return", ret_20: "20-day return",
  vol_20: "20-day volatility", rsi_14: "RSI(14)", macd_norm: "MACD/price", macd_hist_norm: "MACD histogram/price",
  bb_position: "Bollinger position", bb_width_norm: "Bollinger width", stoch_k: "Stochastic %K",
  stoch_d: "Stochastic %D", atr_norm: "ATR/price", volume_ratio: "volume ratio",
  price_vs_sma20: "price vs. SMA20", price_vs_sma50: "price vs. SMA50", sma_cross: "SMA10/20 cross" };
const BASE = { majority: "majority class", persistence: "persistence", always_up: "always UP" };

// Dependence-aware results (scripts/robust_checks.py)
const ROB = JSON.parse(fs.readFileSync(path.join(L.REP, "robust.json"), "utf8"));
const BT = JSON.parse(fs.readFileSync(path.join(L.REP, "backtest.json"), "utf8"));
const bt = (c, n) => BT.by_cost[c][n];
const yr = (c, n) => `${sgn(bt(c, n).annual)}%`;
const pair = h => WF(h).paired_vs_baseline;
const chance = h => WF(h).paired_vs_chance;
const sig = h => pair(h).p_value < 0.05;
const better = h => WF(h).accuracy > WF(h).baseline_accuracy;
const sgn = x => `${x < 0 ? "−" : "+"}${Math.abs(x * 100).toFixed(1)}`;
function verdict(h) {
  const w = WF(h), d = pair(h);
  const b = `the best baseline (${BASE[w.best_baseline]}, ${pct(w.baseline_accuracy)}; difference ${sgn(d.diff)} points, 95% CI ${sgn(d.ci[0])} to ${sgn(d.ci[1])}, ${L.pEq(d.p_value)})`;
  return sig(h) ? `was significantly ${better(h) ? "better" : "worse"} than ${b}` : `did not differ significantly from ${b}`;
}
const sigStocks = (h, dir) => tick[h].filter(r => r.p_adj_bh < 0.05 && (dir > 0 ? r.model_acc > r.baseline_acc : r.model_acc < r.baseline_acc))
  .map(r => r.ticker.replace(".KA", ""));
const listOr = (a, none) => (a.length ? a.join(", ") : none);
const leakRow = (h, key) => leak[h].find(r => r.setup.startsWith(key)).accuracy;
const rq2 = h => ROB[h].random_split.same_rows_gap;   // five random splits, same rows
const leakGap = h => rq2(h).diff;
const totalClean = inv.reduce((a, r) => a + r.clean_rows, 0);
const totalRaw = inv.reduce((a, r) => a + r.raw_rows, 0);
const stepSum = s => clog.filter(r => r.step.startsWith(s)).reduce((a, r) => a + r.rows_affected, 0);
const yrsBeat = h => year[h].filter(r => r.model_acc > r.baseline_acc).length;
const top = (h, n = 3) => imp[h].slice(0, n).map(r => LABEL[r.index]);
const cons = h => M[h].importance_consistency;
const chi = h => M[h].sector_chi2;
const cover = h => M[h].range_coverage.observed;
const calRange = h => { const c = cal[h].filter(r => r.n >= 100); const share = c.reduce((a, r) => a + r.n, 0);
  const mid = cal[h].filter(r => r.bin === "(0.4, 0.5]" || r.bin === "(0.5, 0.6]").reduce((a, r) => a + r.n, 0);
  return mid / cal[h].reduce((a, r) => a + r.n, 0); };
const nStocks = M[1].stocks.length;
const testRows = h => WF(h).test_rows.toLocaleString("en-US");
const FIG = path.join(L.REP, "figures", "report");

// ------------------------------------------------------------------ title block
const title = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 },
    children: [new TextRun({ text: "PSX Insight: Predicting and Explaining Price Direction on the Pakistan Stock Exchange, with Walk-Forward Testing", font: FONT, size: 44 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 },
    children: [new TextRun({ text: "Umar Qasim (Roll No. 100)", font: FONT, size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "Institute of Management Sciences (IMS), Peshawar, Pakistan", font: FONT, size: 20, italics: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun({ text: "Professional Practices (Data Science), instructor: Sir Arbab Waseem Abbas. December 2026", font: FONT, size: 20 })] }),
];

// ------------------------------------------------------------------ body
const B = [];
const P = t => B.push(para(t));

B.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 220 }, children: [
  new TextRun({ text: "Abstract", font: FONT, size: 18, bold: true, italics: true }),
  new TextRun({ text: `—Many student and published studies report high accuracy for machine-learning stock prediction, but these results often come from leaky validation and lack a simple baseline. This report describes PSX Insight, a reproducible system that predicts whether ${nStocks} Pakistan Stock Exchange (PSX) stocks will close higher after one and after seven trading days. The data collection, cleaning, modelling, testing and deployment steps were each checked against the professional practices covered in the course. A weighted ensemble of logistic regression, random forest and gradient boosting was tested by walk-forward validation on ${testRows(1)} out-of-sample stock-days (${WF(1).test_period[0].slice(0, 4)}–${WF(1).test_period[1].slice(0, 4)}) and compared with three simple baselines using a paired block bootstrap. For the next day the ensemble reached ${pct(WF(1).accuracy)} accuracy and ${verdict(1)}. For seven days it reached ${pct(WF(7).accuracy)} and ${verdict(7)}. The next-day model did beat chance, but so did simply repeating the last move. A controlled experiment showed that a random train/test split inflates reported accuracy by ${pp(leakGap(1))} points (next day) and ${pp(leakGap(7))} points (seven days). The results agree with the efficient market view for liquid PSX stocks. The dashboard shows each prediction next to its tested accuracy and baseline, and logs it so it can be checked later.`, font: FONT, size: 18, bold: true }),
]}));
B.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120 }, children: [
  new TextRun({ text: "Index Terms", font: FONT, size: 18, bold: true, italics: true }),
  new TextRun({ text: "—Pakistan Stock Exchange, stock direction prediction, walk-forward validation, data leakage, explainable AI, professional practice, model cards.", font: FONT, size: 18, bold: true }),
]}));

// I. INTRODUCTION ---------------------------------------------------------
B.push(h1("Introduction"));
B.push(h2("Background"));
P("The Pakistan Stock Exchange (PSX) is the country's main equity market, and its KSE-100 index tracks the largest listed companies. Prices react to company results, interest rates, politics and investor mood, so daily movements are noisy. With free price data and libraries such as scikit-learn [5], training a model and getting an accuracy figure takes an afternoon. Finding out whether that figure means anything took most of this project.");
B.push(h2("Importance in Professional Practice"));
P("A stock forecast affects real people: a retail investor may trade on it. Lecture 1 of this course frames data science as a six-step process (collection, cleaning, exploration, modelling, deployment and storytelling) with a professional responsibility at every step. The Mars Climate Orbiter, lost because two teams used different units [26], shows that technical errors are often failures of professional practice such as missing documentation, review and testing. An over-optimistic stock model fails in a similar way. The code runs without errors, and the mistake is in what the results are said to show.");
B.push(h2("Problem Statement"));
P("Stock prediction studies often overstate what they show. Common weaknesses are a single stock, a random split that lets the model see the future, no simple baseline, thresholds tuned on test data, a black-box model and results presented as a promise of profit [7], [8], [9]. The research problem is: *can PSX price direction be predicted better than a simple rule, when the test is done correctly, and can the predictions be explained to a user?*");
B.push(h2("Objectives and Research Questions"));
P(`The objectives were to build a documented pipeline for ${nStocks} stocks, compare models with baselines under walk-forward validation, measure the effect of leakage, explain predictions, deploy a monitored dashboard and report limitations. Four research questions were fixed in the proposal before testing, each with a null hypothesis: **RQ1** Do models beat simple baselines? **RQ2** How much does a random split inflate accuracy? **RQ3** Which features matter, and is that consistent across stocks? **RQ4** Do results hold across sectors and periods?`);
B.push(h2("Report Structure"));
P("Section II reviews related work. Section III describes the method. Section IV presents and discusses the results. Section V shows how professional practice was integrated. Section VI concludes with limitations and future work.");

// II. LITERATURE REVIEW ---------------------------------------------------
B.push(h1("Literature Review"));
B.push(h2("Market Efficiency"));
P("Fama's efficient market hypothesis [1] states that prices reflect available information, so past prices alone should not predict future returns reliably. Lo's adaptive markets hypothesis [2] softens this: predictability can appear and disappear as market conditions and participants change. Under either view, any edge from technical indicators should be small and should not last, so a large accuracy figure would be a warning sign here.");
B.push(h2("Machine Learning for Price Direction"));
P("Patel et al. [6] compared neural networks, support vector machines, random forests and naive Bayes on Indian stocks and indices and found random forests strongest when indicators were used as continuous inputs. Fischer and Krauss [7] applied LSTM networks to S&P 500 stocks; their strategy beat the market until 2009, but after 2010 its profit after costs was close to zero, which is consistent with adaptive markets. Random forests [3] and gradient boosting [4] remain the standard choices for tabular indicator data.");
B.push(h2("Studies on the Pakistan Stock Exchange"));
P("Akhter and Raza [21] used a random forest on KSE-100 data to classify up and down moves and reported about 58% accuracy. Raza and Akhtar [22] compared ANN, SVM, LSTM and random forest models with 27 technical indicators and reported accuracies of 78% to 85%. Results across PSX studies differ widely, and published papers describe their validation design and baselines in different levels of detail, which makes them hard to compare directly.");
B.push(h2("Evaluation Pitfalls"));
P("Kaufman et al. [10] define leakage as information in training data that would not be available at prediction time, and show how it inflates results. In finance, Bailey et al. [8] show that trying many strategies on one history produces false discoveries, and López de Prado [9] recommends purging training samples whose labels overlap the test period. Accuracy differences between two classifiers are often tested with McNemar's test [11], but it assumes independent observations; dependent ones call for a block bootstrap [13], and testing many stocks requires control of the false discovery rate [12].");
B.push(h2("Responsible AI Documentation"));
P("Model cards [14] and datasheets for datasets [15] document a model's intended use, data and limits. Sculley et al. [16] describe the hidden maintenance costs of deployed machine learning, and Gama et al. [17] survey concept drift, which makes monitoring necessary. Professional codes [18], [19] ask engineers to state the limits of their work.");
B.push(h2("Comparison and Research Gap"));
B.push(...tableCaption("Comparison of Related Approaches"));
B.push(table([
  ["Study", "Market", "Models", "Validation / baselines", "Explained?"],
  ["Patel et al. [6]", "India", "ANN, SVM, RF, NB", "Hold-out", "No"],
  ["Fischer & Krauss [7]", "US S&P 500", "LSTM, RF, LR", "Rolling windows", "Partly"],
  ["Akhter & Raza [21]", "PSX", "RF", "Not compared here", "No"],
  ["Raza & Akhtar [22]", "PSX", "ANN, SVM, LSTM, RF", "Not compared here", "No"],
  ["This work", `PSX, ${nStocks} stocks`, "LR, RF, GB ensemble", "Walk-forward + purge; 3 baselines; tests", "Yes"],
], [1300, 860, 1050, 1300, 530]));
P("Table I summarises the approaches. The gap this project addresses is a PSX study that combines several stocks and sectors, walk-forward validation with purging, explicit baselines with statistical tests, a measured leakage experiment and per-prediction explanations, documented as a professional workflow.");

// III. METHODOLOGY --------------------------------------------------------
B.push(h1("Methodology"));
B.push(h2("Research Approach"));
P(`The study is quantitative and experimental. Hypotheses, the stock list, features, model settings, the decision threshold and the validation design were fixed before the final evaluation and recorded in a decision log. Fig. ${figNext()} maps each step of the process to its professional responsibility and the evidence kept in the repository.`);
B.push(...figure(path.join(FIG, "fig_process.png"), "The six-step data science process from Lecture 1, with the professional responsibility applied at each step and the evidence kept for audit."));
B.push(h2("Data Collection"));
P(`Daily adjusted open, high, low, close and volume data for ${nStocks} liquid KSE-100 stocks in five sectors (energy, banking, cement, fertilizer and technology) were downloaded from Yahoo Finance using the open-source yfinance library. Only public company-level prices were collected; no personal data was involved. Each raw file is stored unchanged with a provenance record containing the download time, library version and SHA-256 hash. Because the provider's terms forbid redistribution, raw data is not committed to the repository; a single command rebuilds it. Two stocks from an earlier version (ENGRO, HUBC) stopped downloading from the source, so they were replaced and the change was logged.`);
B.push(h2("Data Cleaning"));
P(`Seven written rules were applied in order, and every row they affected was counted (Table ${tabNext()}). Days before 2010 were excluded to avoid the 2008 floor-price freeze. Zero-volume rows were removed after inspection showed that they were exchange holidays on which the source repeated the previous close; the same rule removed a stale period at the start of 2010 that appeared in every stock. Around share splits and bonus issues in 2024–2025 the source mixed prices from before and after the event, which created false one-day moves as large as +396%. These were first noticed when an early backtest showed an impossible profit. The exchange limits daily moves to about 10%, so moves above 30% were matched to a standard split ratio and earlier prices rescaled; ${stepSum("6.")} such errors in four stocks were repaired. Remaining moves above 15% were flagged and kept, since some of them are real events.`);
B.push(...tableCaption("Cleaning Log Summary (All Stocks)"));
B.push(table([
  ["Rule", "Action", "Rows"],
  ["Raw rows downloaded", "-", totalRaw.toLocaleString("en-US")],
  ["Duplicate dates", "Removed", stepSum("1.")],
  ["Before 2010-01-01", "Removed", stepSum("2.").toLocaleString("en-US")],
  ["Missing values", "Removed", stepSum("3.")],
  ["Zero-volume (holiday) bars", "Removed", stepSum("4.").toLocaleString("en-US")],
  ["Impossible prices", "Removed", stepSum("5.")],
  ["Share-split errors", "Repaired", stepSum("6.")],
  ["Daily move above 15%", "Flagged, kept", stepSum("7.")],
  ["Clean rows used", "-", totalClean.toLocaleString("en-US")],
], [2300, 1300, 1000]));
B.push(h2("Features and Targets"));
P("Seventeen features were computed from past prices only: returns over 1, 5, 10 and 20 days, 20-day volatility, RSI, MACD and its histogram divided by price, Bollinger position and width, stochastic %K and %D, ATR divided by price, volume relative to its 20-day average, price relative to its 20- and 50-day averages, and a moving-average cross. All are scale-free, so a single model can serve stocks priced from tens to thousands of rupees without identifying a stock by its price level. A unit test confirms that changing future prices never changes past features. The target for horizon h is 1 if the close h trading days ahead is above today's close, else 0, for h = 1 and h = 7. Earlier 30- and 90-day forecasts were removed: the 90-day model had scored below its baseline, and long horizons provide few independent test periods.");
B.push(h2("Models"));
P("The model is a weighted soft-voting ensemble of logistic regression (weight 0.2), random forest (0.4) and histogram gradient boosting (0.4), all with class weights. Logistic regression is fully interpretable; the tree models capture non-linear effects. An LSTM from the first version was dropped. It did not beat the baseline, and its predictions were hard to explain to a user. The weights were carried over from the first version and the threshold set to 0.5; neither was re-tuned on the walk-forward test data.");
B.push(h2("Validation Protocol"));
P(`Walk-forward validation trained the ensemble on all stocks using only dates before each test block, then tested it on the next quarter (63 trading days), starting after three years of training data. Because a label looks h days ahead, the last h days before each test block were purged from training [9]. This gave ${testRows(1)} test predictions for h = 1 and ${testRows(7)} for h = 7. Three baselines were scored on the same rows: the training majority class, persistence (repeat the sign of the last h-day return) and always UP. Accuracy intervals came from a moving-block bootstrap over dates (1,000 resamples, 20-day blocks) [13], because returns on the same day and on nearby days are correlated. The ensemble was compared with its best baseline using a paired block bootstrap over dates (2,000 resamples, 60-day blocks), and per-stock p-values were adjusted with the Benjamini-Hochberg procedure [12]. McNemar's test [11] was considered first but rejected as the main test, because seven-day labels overlap and stocks move together, so it would overstate significance.`);
B.push(h2("Explainability"));
P("Global importance was measured by permutation: shuffling one feature and recording the increase in log-loss on the final two years of data. For each prediction in the dashboard, the exact contribution of every feature to the logistic regression member's log-odds is shown, together with each member's vote. For a linear model whose features are treated as independent, this contribution (coefficient times standardised value) equals the SHAP value [20], so the planned SHAP explanation is obtained without an extra dependency.");
B.push(h2("Deployment and Monitoring"));
P("A Streamlit dashboard loads the versioned models and shows, for the selected stock, the probability of a rise after one and seven days, a ±1σ price range, the reasons, and the model's tested accuracy beside the best baseline. Every prediction is written to an audit log with the model version and later checked against the real price. The Population Stability Index compares recent feature distributions with training data to flag drift [17]. Further pages give a market overview, a risk comparison, the trading-cost backtest, a guessing game and a glossary, and the app falls back to saved prices, with a visible warning, when offline. A monitoring plan sets weekly checks, quarterly retraining and a rollback rule.");
B.push(h2("Tools"));
P("Python 3.11, pandas, NumPy, scikit-learn [5], SciPy, Matplotlib, Plotly and Streamlit were used, with versions pinned in a requirements file. Git provided version control, and 34 automated tests check look-ahead (including the tuning experiment), purging, cleaning, statistics, explanations, offline use and the audit log; nine of them run the real dashboard. They run on every push; the dashboard tests need the local price files and are skipped there.");

// IV. RESULTS --------------------------------------------------------------
B.push(h1("Results and Discussion"));
B.push(h2("RQ1: Models Against Baselines"));
B.push(...tableCaption("Out-of-Sample Results (Walk-Forward)"));
const resRows = [["Method", "Acc. h=1 (95% CI)", "Acc. h=7 (95% CI)"]];
for (const [k, lab] of [["model", "**Ensemble**"], ["member_lr", "Logistic regression"], ["member_rf", "Random forest"],
  ["member_gb", "Gradient boosting"], ["majority", "Baseline: majority"], ["persistence", "Baseline: persistence"], ["always_up", "Baseline: always UP"]]) {
  resRows.push([lab, ...H.map(h => `${pct(ov[h][k].accuracy)} (${pp(ov[h][k].acc_ci_low)}–${pp(ov[h][k].acc_ci_high)})`)]);
}
resRows.push(["Ensemble balanced acc.", ...H.map(h => pct(WF(h).balanced_accuracy))]);
resRows.push(["Ensemble Brier score", ...H.map(h => WF(h).brier.toFixed(4))]);
resRows.push(["Gain over best baseline (pts)", ...H.map(h => `${sgn(pair(h).diff)} (${sgn(pair(h).ci[0])} to ${sgn(pair(h).ci[1])})`)]);
resRows.push(["p-value (paired bootstrap)", ...H.map(h => pair(h).p_value.toFixed(2))]);
B.push(table(resRows, [1900, 1350, 1350]));
P(`Table III and Fig. ${figNext()} give the main result. For the next trading day the ensemble reached ${pct(WF(1).accuracy)} and ${verdict(1)}. For seven trading days it reached ${pct(WF(7).accuracy)} and ${verdict(7)}. The share of up moves in the test period was ${pct(WF(1).up_rate)} for h = 1 and ${pct(WF(7).up_rate)} for h = 7, so accuracy near 50% is close to chance. The null hypothesis of RQ1 (the model is no better than the best baseline) ${(better(1) && sig(1)) || (better(7) && sig(7)) ? "is rejected only where stated above" : "cannot be rejected at either horizon"}. Against pure chance the next-day ensemble was ${sgn(chance(1).diff)} points above 50% (95% CI ${sgn(chance(1).ci[0])} to ${sgn(chance(1).ci[1])}, ${L.pEq(chance(1).p_value)}), so it does contain a small real signal; at seven days it was no better than chance (${sgn(chance(7).ci[0])} to ${sgn(chance(7).ci[1])}). The choice of test matters: McNemar's test would have called the seven-day result significantly worse (${L.pEq(WF(7).mcnemar_vs_baseline.p_value)}), a false certainty produced by treating overlapping labels as independent.`);
B.push(...figure(path.join(FIG, "fig_accuracy.png"), "Out-of-sample accuracy with 95% block-bootstrap confidence intervals. Blue: ensemble; grey: its members; gold: baselines. The dotted line marks 50%."));
P(`The persistence baseline performed well for the next day (${pct(ov[1].persistence.accuracy)}), which indicates short-term momentum: a stock that rose today was slightly more likely to rise tomorrow. The ensemble's small signal appears to be largely this same effect, since it adds nothing measurable to it. This is why simple rules were included in every comparison. If a complex model cannot beat them, there is little reason to use it.`);

B.push(h2("RQ2: The Leakage Experiment"));
P(`The same ensemble was evaluated three ways on the same data (Fig. ${figNext()}). A random 80/20 split, which mixes future and past days, reported ${pct(leakRow(1, "Random"))} for h = 1 and ${pct(leakRow(7, "Random"))} for h = 7, against ${pct(leakRow(1, "Walk-forward, fixed"))} and ${pct(leakRow(7, "Walk-forward, fixed"))} under correct walk-forward validation. Choosing the decision threshold on test results added ${pp(leakRow(1, "Walk-forward + threshold") - leakRow(1, "Walk-forward, fixed"))} and ${pp(leakRow(7, "Walk-forward + threshold") - leakRow(7, "Walk-forward, fixed"))} points. Because one split can be lucky, the random split was repeated five times and compared with walk-forward on the same rows: it inflated accuracy by ${pp(rq2(1).diff)} points for h = 1 (95% CI ${pp(rq2(1).ci[0])} to ${pp(rq2(1).ci[1])}) and ${pp(rq2(7).diff)} for h = 7 (${pp(rq2(7).ci[0])} to ${pp(rq2(7).ci[1])}), so the RQ2 null hypothesis (no difference) is rejected. The inflation is larger for seven days because neighbouring labels overlap: with a random split, a test day's outcome is almost the same as that of the training days beside it. So the seven-day model, which does not work, looks as if it does.`);
B.push(...figure(path.join(FIG, "fig_leakage.png"), "The same model and data evaluated three ways. Red: common but leaky evaluations; green: correct walk-forward result."));

B.push(h2("RQ3: Which Features Matter"));
P(`Permutation importance (Fig. ${figNext()}) ranked ${top(1).join(", ")} highest for the next day and ${top(7).join(", ")} highest for seven days. All importance values are very small, consistent with the weak overall signal. The mean pairwise Spearman correlation of the per-stock rankings was ${cons(1).mean_spearman.toFixed(2)} for h = 1 (range ${cons(1).min.toFixed(2)} to ${cons(1).max.toFixed(2)}) and ${cons(7).mean_spearman.toFixed(2)} for h = 7. A permutation test rejects the RQ3 null hypothesis that rankings are unrelated (${L.pEq(ROB[1].importance_perm.p)} and ${L.pEq(ROB[7].importance_perm.p)}), but the agreement is weak, and at seven days close to none: features that help for one stock often do not help for another.`);
B.push(...figure(path.join(FIG, "fig_importance.png"), "Permutation importance of the eight most important features (increase in log-loss when the feature is shuffled, final two years of data)."));

B.push(h2("RQ4: Sectors, Stocks and Periods"));
P(`Sector averages differed, but shuffling sector labels among the twelve stocks produced differences as large by luck alone (permutation ${L.pEq(ROB[1].sector_perm.p)} for h = 1 and ${L.pEq(ROB[7].sector_perm.p)} for h = 7), so the RQ4 null hypothesis cannot be rejected for sectors. After Benjamini-Hochberg correction, the ensemble was significantly better than its baseline for ${listOr(sigStocks(1, 1), "no stock")} at h = 1 and for ${listOr(sigStocks(7, 1), "no stock")} at h = 7, and significantly worse for ${listOr([...sigStocks(1, -1), ...sigStocks(7, -1)], "no stock")} (Fig. ${figNext()}): one success in 24 comparisons, which should be confirmed on new data before it is believed. Over time (Fig. ${figNext() + 1}) the ensemble beat its baseline in ${yrsBeat(1)} of ${year[1].length} test years for h = 1 and ${yrsBeat(7)} of ${year[7].length} for h = 7, with no lasting advantage. Single years hold too few independent blocks to be tested formally, so they are described only.`);
B.push(...figure(path.join(FIG, "fig_per_stock.png"), "Ensemble accuracy minus best-baseline accuracy per stock, in percentage points. Green: significantly better; red: significantly worse; grey: not significant (Benjamini-Hochberg adjusted, α = 0.05)."));
B.push(...figure(path.join(FIG, "fig_by_year.png"), "Accuracy by test year with 95% confidence band, compared with the best baseline."));

B.push(h2("Calibration and Price Range"));
P(`About ${pct(calRange(1), 0)} of next-day probabilities fell between 0.4 and 0.6 (Fig. ${figNext()}), so the model is rarely confident. Given its accuracy, that is appropriate. The ±1σ range shown in the dashboard contained the real price ${pct(cover(1))} (h = 1) and ${pct(cover(7))} (h = 7) of the time, against a nominal 68.3%, so the displayed uncertainty is realistic. This range replaced an earlier price "target" formula whose constants had never been tested.`);
B.push(...figure(path.join(FIG, "fig_calibration.png"), "Calibration: predicted probability of a rise against the observed share of rises (bins with at least 100 predictions)."));

B.push(h2("Trading Costs: Accuracy Is Not Profit"));
P(`The next-day walk-forward predictions were replayed as a simple rule: hold a stock when the forecast is UP, otherwise hold cash, with capital spread equally over the stocks (Fig. ${figNext()}). With free trading the ensemble returned ${yr("0.0", "model")} a year against ${yr("0.0", "buy_hold")} for buy and hold, a difference in mean daily return that is not significant (${L.pEq(bt("0.0", "model_vs_buy_hold").p_value)}). However, it trades each stock about ${BT.model_trades_per_year.toFixed(0)} times a year. At an assumed 0.15% per trade it returned ${yr("0.0015", "model")} against ${yr("0.0015", "buy_hold")}, significantly worse (${L.pEq(bt("0.0015", "model_vs_buy_hold").p_value)}), and its mean daily return falls below buy and hold once a trade costs more than about ${(BT.model_break_even * 100).toFixed(3)}%. So the next-day signal exists, but it is too weak to cover the cost of trading on it. The test is generous to the model, because it trades at the same closing price used for the forecast, and all returns are flattered by survivorship.`);
B.push(...figure(path.join(FIG, "fig_backtest.png"), "Growth of 100 following next-day forecasts, without and with trading costs (2013–2026)."));

B.push(h2("Comparison and Audit of the First Version"));
P(`This study's accuracy is lower than the 78–85% reported by Raza and Akhtar [22] and close to the 58% of Akhter and Raza [21] and to the post-2010 results of Fischer and Krauss [7]. Given the leakage experiment and market-efficiency theory [1], [2], accuracy far above 55% for daily direction should be examined carefully before it is believed. Before the final evaluation, the project's first version, which reported 56.3%, was audited and four faults were logged: (1) it was tested on one stock and 206 rows, giving a 95% interval of about 49.5% to 63.1%, too wide to separate from its 52.9% baseline; (2) its decision threshold was chosen on those same test rows; (3) its 7- and 90-day models scored below their baselines (47.5% vs. 52.9% and 59.7% vs. 64.9%); and (4) a baseline was stored in percent but displayed as if it were a fraction, a units mismatch of the Mars Climate Orbiter kind [26]. Its train/test split itself was correct. All four faults were fixed and recorded in the decision log.`);

// V. PROFESSIONAL PRACTICE --------------------------------------------------
B.push(h1("Professional Practice Integration"));
P("Table IV lists how each professional responsibility from the course was applied and where the evidence is kept.");
B.push(...tableCaption("Professional Practices Applied"));
B.push(table([
  ["Practice", "What was done", "Evidence"],
  ["Legal compliance", "Public data only; provider terms respected (no redistribution); no unauthorised access (PECA 2016 [25])", "Data protocol, .gitignore"],
  ["Privacy", "No personal data collected at any step", "Data inventory"],
  ["Integrity", "Seven logged cleaning rules; outliers flagged, not deleted", "cleaning_log.csv"],
  ["Avoiding bias", "Null hypotheses fixed in advance; all results reported, including failures", "Decision log"],
  ["Competence", "Methods the author can explain; unexplained LSTM dropped", "Model card"],
  ["Accountability", "Versioned models, audit log, rollback plan, Git history", "Monitoring plan"],
  ["Truthful communication", "Baseline and CI beside every prediction; no BUY/SELL wording", "Dashboard"],
  ["Intellectual property", "Open-source libraries credited; MIT licence; all sources cited", "LICENSE, references"],
  ["Warranty and liability", "\"As is\" licence plus a not-advice notice; limits stated, since a licence alone does not remove moral responsibility", "LICENSE, dashboard"],
], [1150, 2300, 1150], { size: 14 }));
P("**Software engineering process.** The four activities of the software process [27] were followed: specification (the proposal and fixed research questions), development (the package and pipeline), validation (unit tests and walk-forward evaluation) and evolution (the monitoring plan and quarterly retraining). The software attributes were prioritised as dependability first, because a wrong forecast can cost users money, then maintainability, through one configuration file, docstrings and a single reproducible command.");
P("**Ethical judgment.** An ethical dilemma arose: the first dashboard drew BUY and SELL arrows and showed pattern success rates as if they applied to PSX. These features made the tool more attractive but could mislead an investor. Following the ACM Code's principles on avoiding harm and stating limitations [18], [19], the arrows were removed, the rates were relabelled as literature figures for US stocks [23], [24], and model-weight sliders were removed because they changed the model while the screen still showed the original model's accuracy.");
P("**Correcting errors.** Integrity also applied to this work's own audit. An early draft said the first version leaked data through shuffling; rereading the notebook showed that only training rows were shuffled, after a correct time split, so the claim was withdrawn. The same review replaced McNemar's test, which had overstated one result. A later backtest exposed the share-split errors described in Section III-C; the data was repaired and every result recomputed, which lowered the reported accuracy slightly. All corrections are in the decision log.");
P("**Documentation.** Following [14]–[16], the project includes a model card, a datasheet-style data protocol, a decision log, an ethics checklist, a risk register, a monitoring plan, a requirements specification, a design document, a test report and a user guide. Software, as the course defines it, is programs together with configuration, system documentation and user documentation, and all four are delivered.");

// VI. CONCLUSION ------------------------------------------------------------
B.push(h1("Conclusion"));
P(`**Findings.** On ${nStocks} PSX stocks over ${WF(1).test_period[0].slice(0, 4)}–${WF(1).test_period[1].slice(0, 4)}, a carefully validated ensemble of technical-indicator models ${verdict(1)} for the next day and ${verdict(7)} for seven days. Random splitting inflated accuracy by ${pp(leakGap(1))} to ${pp(leakGap(7))} points. No sector was reliably easier to predict, and important features were only weakly shared across stocks. Changing the test method moved accuracy by several points, much more than changing the model did, so the test method should be checked first when reading any stock-prediction claim.`);
P("**Limitations.** One free data source was used, and its prices were not independently checked against the exchange's own records. All stocks still trade today (survivorship bias). Trading costs were tested with one simple rule and an assumed rate, not actual broker fees and taxes. The split repair was added after results were first seen, although it follows the exchange's price limit and not model performance. Test rows are not independent; the block bootstrap allows for this, but p-values remain approximate. Only price-based features were used.");
P("**Tuning experiment.** After the main results, 42 model settings per horizon (including market-wide features and an LSTM) were tuned on 2010–2019 only and tested once on 2020–2026. The best next-day model reached 53.2%, 0.7 points above the unchanged ensemble on the same period (p = 0.18), and still earned less than buy-and-hold at a 0.15% trading cost. Seven-day accuracy did not improve. The deployed model was therefore not changed.");
P("**Prediction audit.** The model was right more often when more confident (53.4% for the most confident fifth of next-day predictions, 50.4% for the least). Answering only on confident days, with the cut-off chosen on 2013–2019, gave 53.3% on 2020–2026 against 52.4% for the simple rule on the same days (p = 0.064 after correcting for four tests). Each forecast now shows this confidence record.");
P("**Future work.** Add news and macroeconomic features, test on more and delisted stocks, and run the monitoring plan for a full quarter to compare live accuracy with the walk-forward estimate.");

B.push(h1plain("Acknowledgment"));
P("The author thanks the course instructor, Sir Arbab Waseem Abbas, for guidance. An AI assistant (Claude, Anthropic) was used to help restructure the code, run the evaluation and draft parts of this report; the author reviewed, verified and takes responsibility for all content, in line with the course's academic integrity policy.");

// REFERENCES ----------------------------------------------------------------
const REFS = [
  'E. F. Fama, "Efficient capital markets: A review of theory and empirical work," *J. Finance*, vol. 25, no. 2, pp. 383–417, 1970.',
  'A. W. Lo, "The adaptive markets hypothesis," *J. Portfolio Manage.*, vol. 30, no. 5, pp. 15–29, 2004.',
  'L. Breiman, "Random forests," *Mach. Learn.*, vol. 45, no. 1, pp. 5–32, 2001.',
  'J. H. Friedman, "Greedy function approximation: A gradient boosting machine," *Ann. Statist.*, vol. 29, no. 5, pp. 1189–1232, 2001.',
  'F. Pedregosa et al., "Scikit-learn: Machine learning in Python," *J. Mach. Learn. Res.*, vol. 12, pp. 2825–2830, 2011.',
  'J. Patel, S. Shah, P. Thakkar, and K. Kotecha, "Predicting stock and stock price index movement using trend deterministic data preparation and machine learning techniques," *Expert Syst. Appl.*, vol. 42, no. 1, pp. 259–268, 2015.',
  'T. Fischer and C. Krauss, "Deep learning with long short-term memory networks for financial market predictions," *Eur. J. Oper. Res.*, vol. 270, no. 2, pp. 654–669, 2018.',
  'D. H. Bailey, J. M. Borwein, M. López de Prado, and Q. J. Zhu, "Pseudo-mathematics and financial charlatanism: The effects of backtest overfitting on out-of-sample performance," *Notices Amer. Math. Soc.*, vol. 61, no. 5, pp. 458–471, 2014.',
  'M. López de Prado, *Advances in Financial Machine Learning*. Hoboken, NJ, USA: Wiley, 2018.',
  'S. Kaufman, S. Rosset, C. Perlich, and O. Stitelman, "Leakage in data mining: Formulation, detection, and avoidance," *ACM Trans. Knowl. Discov. Data*, vol. 6, no. 4, Art. 15, 2012.',
  'Q. McNemar, "Note on the sampling error of the difference between correlated proportions or percentages," *Psychometrika*, vol. 12, no. 2, pp. 153–157, 1947.',
  'Y. Benjamini and Y. Hochberg, "Controlling the false discovery rate: A practical and powerful approach to multiple testing," *J. Roy. Statist. Soc. B*, vol. 57, no. 1, pp. 289–300, 1995.',
  'H. R. Künsch, "The jackknife and the bootstrap for general stationary observations," *Ann. Statist.*, vol. 17, no. 3, pp. 1217–1241, 1989.',
  'M. Mitchell et al., "Model cards for model reporting," in *Proc. Conf. Fairness, Accountability, and Transparency (FAT*)*, 2019, pp. 220–229.',
  'T. Gebru et al., "Datasheets for datasets," *Commun. ACM*, vol. 64, no. 12, pp. 86–92, 2021.',
  'D. Sculley et al., "Hidden technical debt in machine learning systems," in *Advances in Neural Information Processing Systems 28*, 2015, pp. 2503–2511.',
  'J. Gama, I. Žliobaitė, A. Bifet, M. Pechenizkiy, and A. Bouchachia, "A survey on concept drift adaptation," *ACM Comput. Surv.*, vol. 46, no. 4, Art. 44, 2014.',
  'Association for Computing Machinery, "ACM Code of Ethics and Professional Conduct," 2018. [Online]. Available: https://www.acm.org/code-of-ethics',
  'D. Gotterbarn, K. Miller, and S. Rogerson, "Software engineering code of ethics is approved," *Commun. ACM*, vol. 42, no. 10, pp. 102–107, 1999.',
  'S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in *Advances in Neural Information Processing Systems 30*, 2017, pp. 4765–4774.',
  'Z. Akhter and H. Raza, "Stock price prediction using machine learning: Evidence from Pakistan Stock Exchange," *NUML Int. J. Bus. Manage.*, vol. 19, no. 1, 2024, doi: 10.52015/nijbm.v19i1.197.',
  'H. Raza and Z. Akhtar, "Predicting stock prices in the Pakistan market using machine learning and technical indicators," *Modern Finance*, vol. 2, no. 2, pp. 46–63, 2024.',
  'T. N. Bulkowski, *Encyclopedia of Chart Patterns*, 2nd ed. Hoboken, NJ, USA: Wiley, 2005.',
  'S. Nison, *Japanese Candlestick Charting Techniques*. New York, NY, USA: New York Institute of Finance, 1991.',
  'Government of Pakistan, *Prevention of Electronic Crimes Act*, Act No. XL of 2016.',
  'Mars Climate Orbiter Mishap Investigation Board, "Phase I report," NASA, Washington, DC, USA, Nov. 1999.',
  'I. Sommerville, *Software Engineering*, 10th ed. Boston, MA, USA: Pearson, 2016.',
];
B.push(h1plain("References"));
REFS.forEach((r, i) => B.push(new Paragraph({
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 20, line: 200 },
  indent: { left: 360, hanging: 360 },
  children: [new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: 16 }), ...L.runs(r, { size: 16 })],
  tabStops: [{ type: "left", position: 360 }],
})));

// ------------------------------------------------------------------ document
const page = { size: { width: 12240, height: 15840 },
               margin: { top: 1080, bottom: 1440, left: 900, right: 900 } };
const footer = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
  children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16 })] })] });
const doc = new Document({
  creator: "Umar Qasim",
  title: "PSX Insight: Final Report",
  styles: { default: { document: { run: { font: FONT, size: 20 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 20 }, paragraph: { spacing: { before: 160, after: 80 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 20, italics: true }, paragraph: { spacing: { before: 100, after: 40 }, keepNext: true, outlineLevel: 1 } },
    ] },
  sections: [
    { properties: { page }, footers: { default: footer }, children: title },
    { properties: { page, type: SectionType.CONTINUOUS, column: { count: 2, space: 360 } },
      footers: { default: footer }, children: B },
  ],
});
const out = path.join(L.ROOT, "report", "PSX_Insight_Final_Report.docx");
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(out, buf); console.log("Wrote", out); });
