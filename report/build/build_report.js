// Build the final report (IEEE conference format, two columns) as a .docx.
//   node report/build/build_report.js
// Every number is read from the pipeline outputs (reports/, artifacts/).
const fs = require("fs");
const path = require("path");
const { Document, Packer, Paragraph, TextRun, SectionType, AlignmentType, PageNumber, Footer,
  Tab, TabStopType, Math: OMath, MathRun, MathSubScript, MathSuperScript, MathFraction, MathSum,
  XmlComponent, XmlAttributeComponent } = require("docx");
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
const AUD = JSON.parse(fs.readFileSync(path.join(L.REP, "audit", "audit.json"), "utf8"));
const WEEK = JSON.parse(fs.readFileSync(path.join(L.REP, "week_experiment.json"), "utf8"));
const TUN = csv("tuning/final_test.csv").filter(r => r.horizon === 1);
const tun = k => { const r = TUN.find(x => x.model === k);
  return { r, acc: pct(r.accuracy), gain: k === "current" ? "" : sgn(r.vs_current_points / 100) }; };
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
const and = a => `${a.slice(0, -1).join(", ")} and ${a[a.length - 1]}`;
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
    children: [new TextRun({ text: "PSX Insight: Predicting and Explaining Price Direction on the Pakistan Stock Exchange, with Walk-Forward Testing", font: FONT, size: 48 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 },
    children: [new TextRun({ text: "Umar Qasim", font: FONT, size: 22 })] }),
  new Paragraph({ alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "Roll No. 100, Professional Practices (Data Science)", font: FONT, size: 20, italics: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "Department of Data Science, Institute of Management Sciences (IMS), Peshawar, Pakistan", font: FONT, size: 20, italics: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun({ text: "Course instructor: Dr. Arbab Waseem Abbas. December 2026", font: FONT, size: 20 })] }),
];

// ------------------------------------------------------------------ body
const B = [];
const P = (t, o) => B.push(para(t, o));

// IEEE numbers references in the order they are first cited. The text below uses fixed
// keys (positions in REFS); this filter turns them into citation-order numbers.
const order = [];
const num = k => { if (!order.includes(k)) order.push(k); return order.indexOf(k) + 1; };
const smart = t => t.replace(/(^|[\s(\[—])"/g, "$1\u201c").replace(/"/g, "\u201d").replace(/'/g, "\u2019");
const cite = t => t.replace(/\[\d+\](?:, \[\d+\])*/g, m => {
  const n = m.match(/\d+/g).map(k => num(Number(k))).sort((a, b) => a - b);
  return n.length > 2 && n[n.length - 1] - n[0] === n.length - 1 ? `[${n[0]}]–[${n[n.length - 1]}]` : n.map(x => `[${x}]`).join(", ");
});
const vars = t => t.replace(/\bh = (\d)/g, "*h*\u00a0=\u00a0$1").replace(/\bp ([=<]) /g, "*p*\u00a0$1\u00a0")
  .replace(/\b(Fig\.|Table|Section) (?=[\dIVX])/g, "$1\u00a0");
L.style.filter = t => vars(smart(cite(t)));
L.style.shade = false;

// Small note under a table (abbreviations).
const note = t => new Paragraph({ spacing: { before: 40, after: 60 }, children: L.runs(t, { size: 15 }) });

// Numbered display equation: centred, with the number at the right margin.
let eqN = 0;
const mr = t => new MathRun(t);
// Words such as "if" and "ln" must be upright inside an equation.
class MathVal extends XmlAttributeComponent { constructor(v) { super({ val: v }); this.xmlKeys = { val: "m:val" }; } }
class Upright extends XmlComponent { constructor() { super("m:rPr"); const sty = new XmlComponent("m:sty"); sty.root.push(new MathVal("p")); this.root.push(sty); } }
const up = t => { const r = new MathRun(t); r.root.unshift(new Upright()); return r; };
const msub = (a, b) => new MathSubScript({ children: [mr(a)], subScript: [mr(b)] });
const eq = (...c) => B.push(new Paragraph({ spacing: { before: 80, after: 80 },
  tabStops: [{ type: TabStopType.CENTER, position: 2520 }, { type: TabStopType.RIGHT, position: 5040 }],
  children: [new TextRun({ children: [new Tab()] }), new OMath({ children: c }),
    new TextRun({ children: [new Tab(), `(${++eqN})`], font: FONT, size: 20 })] }));

B.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 220 }, children: [
  new TextRun({ text: "Abstract", font: FONT, size: 18, bold: true, italics: true }),
  new TextRun({ text: `—Many projects report a high accuracy for stock prediction, but the number often depends on how the model was tested. This report presents PSX Insight, a system that predicts whether the share prices of ${nStocks} companies on the Pakistan Stock Exchange (PSX) will be higher after one and after seven trading days. The study is quantitative. Daily prices from 2010 to 2026 were cleaned and turned into 17 features, and logistic regression, random forest and gradient boosting were combined in a weighted vote. The models were always trained on the past and tested on later days, which gave ${testRows(1)} next-day predictions. Next-day accuracy was ${pct(WF(1).accuracy)}, while simply repeating the last move gave ${pct(WF(1).baseline_accuracy)}. Seven-day accuracy was ${pct(WF(7).accuracy)}, against ${pct(WF(7).baseline_accuracy)} for the most common direction. Neither difference was statistically significant, and the small next-day signal did not cover trading costs. When the same model was tested with a random split, its accuracy rose by ${pp(leakGap(1))} and ${pp(leakGap(7))} points without any real improvement. Past prices alone therefore say little about the next move of these stocks, and the test method should be checked before any accuracy is believed. The report also explains how duties such as data protection, truthful reporting and accountability were applied, and why BUY and SELL signals were removed from the dashboard.`, font: FONT, size: 18, bold: true }),
]}));
B.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120 }, children: [
  new TextRun({ text: "Index Terms", font: FONT, size: 18, bold: true, italics: true }),
  new TextRun({ text: "—Data leakage, explainable machine learning, Pakistan Stock Exchange, professional practice, stock prediction, walk-forward validation.", font: FONT, size: 18, bold: true }),
]}));

// I. INTRODUCTION ---------------------------------------------------------
B.push(h1("Introduction"));
B.push(h2("Background"));
P("The Pakistan Stock Exchange (PSX) is the main equity market of the country, and the KSE-100 index follows its largest companies. Share prices move every day because of company results, interest rates, politics and the mood of investors. Daily prices can be downloaded for free, and with a library such as scikit-learn [5] a student can train a model on them in one afternoon. It is much harder to know whether the accuracy that comes out of that model is real. Most of the time in this project went into that second part.");
B.push(h2("Importance in Data Science and Professional Practice"));
P("Somebody may put money behind a stock forecast, so a wrong accuracy figure can hurt a person. The first lecture of this course describes data science as six steps, from collecting data to communicating results, and gives a professional duty for each step. The same lecture uses the Mars Climate Orbiter as a warning. That spacecraft was lost because two teams worked in different units and nobody caught it [26]. A stock model can fail just as quietly, because the program runs without an error and still reports a number that is too good.");
B.push(h2("Objectives"));
P(`The aim was to build a documented prediction system for ${nStocks} PSX stocks and to test it fairly. Four research questions, each with a null hypothesis, were written in the proposal before testing:`);
for (const [k, q] of [["RQ1", "Do the models beat simple rules?"], ["RQ2", "How much does a random split raise the reported accuracy?"],
  ["RQ3", "Which features matter, and are they the same for every stock?"], ["RQ4", "Do the results hold across sectors and years?"]])
  B.push(new Paragraph({ indent: { left: 660, hanging: 560 }, tabStops: [{ type: TabStopType.LEFT, position: 660 }], spacing: { line: 230 },
    children: [new TextRun({ text: `${k}:`, font: FONT, size: 20 }), new TextRun({ children: [new Tab(), q], font: FONT, size: 20 })] }));
P("Two practical goals were added to these. Each prediction should come with a reason the user can read, and the finished dashboard should state how often the model has been right.");
B.push(h2("Problem Statement"));
P("Many stock prediction projects test on one stock, shuffle past and future days together, or never compare the model with a simple rule. Any of these can make a weak model look strong [8], [9]. This report therefore asks whether the direction of PSX prices can be predicted better than a simple rule when the test is done correctly, and whether the prediction can be explained to an ordinary user.");
B.push(h2("Structure of the Report"));
P("Section II reviews earlier work. Section III explains the data, the models and the test method. Section IV gives the results and compares them with other studies. Section V describes the professional practice side of the project, and Section VI concludes.");

// II. LITERATURE REVIEW ---------------------------------------------------
B.push(h1("Literature Review"));
B.push(h2("Predictability of Stock Prices"));
P("Fama [1] argued that prices already contain the available information, which leaves little for a model that only sees old prices. Lo [2] took a softer position. In his adaptive markets view, patterns can exist for a while and then disappear once enough traders use them. I took one practical lesson from both papers. If a model built on past prices shows a very high accuracy, the test should be checked before the model is praised.");
B.push(h2("Machine Learning Studies"));
P("Patel *et al.* [6] compared four methods on Indian stocks and indices, namely an artificial neural network (ANN), a support vector machine (SVM), random forest and naive Bayes. Random forest did best when the indicators were given as continuous values. Fischer and Krauss [7] trained long short-term memory (LSTM) networks on the S&P 500 stocks. Their strategy earned good returns in earlier years, but from 2010 onwards the profit after trading costs was close to zero. For tables of indicators, random forest [3] and gradient boosting [4] are still common choices, and both are used here.");
P("Two recent studies cover Pakistan. Akhter and Raza [21] trained a random forest on the KSE-100 index with a sliding window and reached 58% accuracy. Raza and Akhtar [22] predicted the next-day direction of the same index from 27 indicators. They reported 85% for ANN and SVM, 84% for random forest and 78% for LSTM with an 80/20 split. The paper does not say if that split was random or by date, and it gives no result for a simple rule. A gap of up to 27 points between two studies of the same index is difficult to explain without this information.");
B.push(h2("Common Testing Mistakes"));
P("Kaufman *et al.* [10] call it leakage when a model learns from information it would not have on the day of the prediction. Bailey *et al.* [8] show that if enough strategies are tried on one price history, some will look profitable by luck. For labels that look several days ahead, López de Prado [9] advises removing the training days that overlap with the test period. The choice of statistical test also matters. McNemar's test [11] is common for comparing two classifiers, but it assumes that the observations are independent, and stock days are not. A block bootstrap [13] keeps neighbouring days together. When many stocks are tested at once, the false discovery rate should be controlled as well [12].");
B.push(h2("Documentation and Ethics"));
P("Model cards [14] and datasheets [15] are short documents that state what a model or a dataset is for and where it should not be used. Sculley *et al.* [16] explain why a machine learning system becomes costly to maintain after release, and Gama *et al.* [17] review how models go out of date when the data changes. The codes of the Association for Computing Machinery (ACM) and of the software engineering profession [18], [19] both expect engineers to be open about the limits of their work.");
B.push(h2("Comparison and Gap in the Literature"));
P(`Table ${tabNext()} places this project beside the closest studies. I did not find a PSX study that tests several stocks by date, compares the model with simple rules, measures the effect of leakage and explains single predictions to the user. This project tries to do all four.`);

// III. METHODOLOGY --------------------------------------------------------
B.push(h1("Methodology"));
B.push(h2("Research Approach"));
P(`This is a quantitative study based on experiments. The stocks, features, model settings and test design were fixed before the final evaluation and written in a decision log. Fig. ${figNext()} shows the six steps from the lecture, the duty attached to each one and the place where the evidence is kept.`);
B.push(...tableCaption("Comparison With Related Studies"));
B.push(table([
  ["Study", "Market", "Models", "Validation and baselines", "Explanations"],
  ["Patel *et al.* [6]", "India", "ANN, SVM, RF, NB", "Hold-out", "Not a focus"],
  ["Fischer and Krauss [7]", "US S&P 500", "LSTM, RF, LR", "Rolling windows", "Partly"],
  ["Akhter and Raza [21]", "KSE-100 index", "RF", "Sliding window", "Not stated in abstract"],
  ["Raza and Akhtar [22]", "KSE-100 index", "ANN, SVM, LSTM, RF", "80/20 split, no simple rule stated", "Feature importance"],
  ["This work", `${nStocks} PSX stocks`, "LR, RF, GB ensemble", "Walk-forward with purging, three baselines", "Overall and per prediction"],
], [1080, 820, 1000, 1200, 940]));
B.push(note("LR: logistic regression. RF: random forest. GB: gradient boosting. NB: naive Bayes."));
B.push(...figure(path.join(FIG, "fig_process.png"), "Six steps of the data science process with the professional duty and the evidence for each step."));
B.push(h2("Data Collection"));
P(`I used daily open, high, low, close and volume data for ${nStocks} large KSE-100 companies from five sectors, which are energy, banking, cement, fertilizer and technology. The data came from Yahoo Finance through the open-source yfinance library. It contains company prices only and nothing about any person. Each download is saved unchanged together with its date, the library version and a SHA-256 hash, so a later change to the file can be detected. The terms of the provider do not allow the data to be shared again. For this reason the raw files are not on GitHub, and one command downloads them again. ENGRO and HUBC were in an earlier version but could no longer be downloaded, so they were replaced.`);
B.push(h2("Data Cleaning"));
P(`Seven rules were applied in a fixed order, and Table ${tabNext()} shows how many rows each one touched. Data before 2010 was left out because the exchange froze prices during the 2008 crisis. Rows with zero volume turned out to be holidays on which the source had repeated the last price, so they were removed.`);
P(`The worst problem was found late. An early backtest showed a profit that could not be true, and the reason was in the data. Around share splits in 2024 and 2025 the source had mixed old and new prices, which created false one-day jumps of up to 396%. The exchange only allows a move of about 10% in a day. Any jump above 30% was therefore matched to a common split ratio and the earlier prices were rescaled. This repaired ${stepSum("6.")} errors in four stocks. Moves above 15% that remained were marked but kept, because real events can cause them.`);
B.push(...tableCaption("Rows Affected by Each Cleaning Rule"));
B.push(table([
  ["Rule", "Action", "Rows"],
  ["Rows downloaded", "–", totalRaw.toLocaleString("en-US")],
  ["Duplicate dates", "Removed", stepSum("1.")],
  ["Before 2010", "Removed", stepSum("2.").toLocaleString("en-US")],
  ["Missing values", "Removed", stepSum("3.")],
  ["Zero volume (holidays)", "Removed", stepSum("4.").toLocaleString("en-US")],
  ["Impossible prices", "Removed", stepSum("5.")],
  ["Share-split errors", "Repaired", stepSum("6.")],
  ["Daily move above 15%", "Marked, kept", stepSum("7.")],
  ["Rows used", "–", totalClean.toLocaleString("en-US")],
], [2300, 1300, 1000]));
B.push(h2("Features and Target"));
P("The model sees 17 numbers for each stock and day, all calculated from past data. They are the returns over 1, 5, 10 and 20 days, the 20-day volatility, the relative strength index (RSI), the moving average convergence divergence (MACD) and its histogram, the position and width of the Bollinger bands, two stochastic values, the average true range (ATR), the volume compared with its 20-day average, the price compared with its 20-day and 50-day simple moving averages (SMA), and a moving-average cross. All of them are ratios, percentages or fixed scales. This lets one model learn from cheap and expensive stocks together. For stock *i* on day *t*, with closing price *C*, the target is");
eq(new MathSuperScript({ children: [msub("y", "i,t")], superScript: [mr("(h)")] }), up(" = 1 if "), msub("C", "i,t+h"), mr(" > "), msub("C", "i,t"), up(", else 0,"));
P("where *h* is the horizon in trading days. I used h = 1 and h = 7. The first version also had 30-day and 90-day forecasts. They were removed because the 90-day model was worse than a simple rule and because long horizons leave very few separate periods to test on.", { indent: false });
B.push(h2("Models"));
P("Three models vote on each prediction. Logistic regression (LR) is simple, and its reasoning can be read directly from its coefficients. Random forest (RF) and gradient boosting (GB) can also pick up patterns that are not straight lines. If each model gives a probability *p* that the price will rise, the final probability is");
eq(mr("p̂"), mr(" = 0.2 "), msub("p", "LR"), mr(" + 0.4 "), msub("p", "RF"), mr(" + 0.4 "), msub("p", "GB"), up("."));
P("The forecast is UP when (2) gives 0.5 or more. The weights come from the first version of the project and were not changed after seeing test results. That version also contained an LSTM network. I dropped it because it did not beat the simple rule and I could not explain its predictions to a user.", { indent: false });
B.push(h2("Testing Method"));
P(`The models were tested with walk-forward validation (Fig. ${figNext()}). They are trained on everything before a certain date and tested on the next 63 trading days, which is about one quarter. Then the window moves forward and the process repeats. The first test starts after three years of training data. Since a label looks *h* days ahead, the last *h* days before each test period are removed from training [9]. This produced ${testRows(1)} test predictions for the next day and ${testRows(7)} for seven days.`);
P("The same days were also predicted with three simple rules, or baselines. The first always gives the more common direction in the training data, the second repeats the last move (persistence), and the third always says UP. Confidence intervals (CI) come from a block bootstrap with 1,000 resamples of 20-day blocks [13]. To compare the ensemble with the best baseline, a paired block bootstrap with 2,000 resamples of 60-day blocks was used. The results for single stocks were corrected with the Benjamini-Hochberg method [12].");
B.push(...figure(path.join(FIG, "fig_walkforward.png"), "Walk-forward validation. The training period grows in each fold, and the last *h* days before every test period are removed (purged)."));
B.push(h2("Explaining the Predictions"));
P("To see which features matter overall, each one was shuffled in the last two years of data and the increase in the log-loss was recorded. For a single prediction, the dashboard shows how far each feature *j* moved the logistic regression member,");
eq(msub("φ", "j"), mr(" = "), msub("β", "j"), new MathFraction({ numerator: [msub("x", "j"), mr(" − "), msub("μ", "j")], denominator: [msub("σ", "j")] }), up(","));
P("where β is the coefficient and μ and σ are the mean and standard deviation in the training data. For a linear model with features treated as independent, (3) equals the Shapley additive explanations (SHAP) value of Lundberg and Lee [20].", { indent: false });
B.push(h2("Dashboard and Monitoring"));
P(`The models run inside a Streamlit dashboard (Fig. ${figNext()}). It downloads the latest prices and shows the chance of a rise, a likely price range, the reasons and the tested accuracy next to that of the simple rule. The time of the download and the last trading day are printed on the screen, since the free source can be a few days behind the exchange. Without internet the dashboard uses saved prices and says so.`);
P("Every prediction is stored with the model version and checked later against the real price. The dashboard also watches for a change in the data with the population stability index,");
eq(up("PSI = "), new MathSum({ children: [mr("("), msub("a", "b"), mr(" − "), msub("e", "b"), up(") ln("), msub("a", "b"), mr(" / "), msub("e", "b"), mr(")")], subScript: [mr("b")] }), up(","));
P("where *a* is the share of recent values in bin *b* and *e* is the share in the training data. A value above 0.25 is treated as a large change. The monitoring plan asks for a weekly check and for new training every quarter.", { indent: false });
const figDash = figure(path.join(L.ROOT, "docs", "screenshots", "forecast_live.png"), "Forecast for OGDC in the dashboard on 15 December 2026. The bars are grey because the model was not shown to beat the simple rule.");
B.push(h2("Tools and Technologies"));
P("The project is written in Python 3.11 with pandas, NumPy, scikit-learn and SciPy. Matplotlib and Plotly draw the charts, Streamlit runs the dashboard, and Git and GitHub keep the versions. There are 34 automated tests. One of them changes future prices and confirms that the features of earlier days stay the same.");
B.push(...figDash);

// IV. RESULTS --------------------------------------------------------------
B.push(h1("Results and Discussion"));
B.push(h2("RQ1: Comparison With Simple Rules"));
P(`Table ${tabNext()} and Fig. ${figNext()} show the accuracy on days the models had never seen. For the next day the ensemble was right ${pct(WF(1).accuracy)} of the time, while repeating the last move was right ${pct(WF(1).baseline_accuracy)} of the time. The difference of ${sgn(pair(1).diff)} points is not significant (${L.pEq(pair(1).p_value)}). For seven days the ensemble reached ${pct(WF(7).accuracy)} and the most common direction ${pct(WF(7).baseline_accuracy)}, which is again not a significant difference (${L.pEq(pair(7).p_value)}). The null hypothesis of RQ1 cannot be rejected for either horizon.`);
B.push(...tableCaption("Accuracy in Walk-Forward Testing"));
const resRows = [["Method", "Next day (95% CI)", "Seven days (95% CI)"]];
for (const [k, lab] of [["model", "**Ensemble**"], ["member_lr", "Logistic regression"], ["member_rf", "Random forest"],
  ["member_gb", "Gradient boosting"], ["majority", "Baseline: most common"], ["persistence", "Baseline: persistence"], ["always_up", "Baseline: always UP"]]) {
  resRows.push([lab, ...H.map(h => `${pct(ov[h][k].accuracy)} (${pp(ov[h][k].acc_ci_low)}–${pp(ov[h][k].acc_ci_high)})`)]);
}
resRows.push(["Ensemble minus best baseline", ...H.map(h => `${sgn(pair(h).diff)} (${sgn(pair(h).ci[0])} to ${sgn(pair(h).ci[1])})`)]);
resRows.push(["*p*-value of the difference", ...H.map(h => pair(h).p_value.toFixed(2))]);
B.push(table(resRows, [1920, 1500, 1580]));
P(`The next-day model is still better than a coin. It was ${sgn(chance(1).diff).slice(1)} points above 50% (95% CI ${sgn(chance(1).ci[0]).slice(1)} to ${sgn(chance(1).ci[1]).slice(1)}, ${L.pEq(chance(1).p_value)}). The seven-day model was not. Persistence did well for the next day, which means that a stock that rose today was slightly more likely to rise tomorrow. The ensemble seems to have learned mostly this same effect, because it adds nothing measurable to the rule.`, { before: 120 });
P(`Table ${tabNext()} adds precision, recall and the F1-score. Most values are close to 50%, so there is no useful skill hidden behind the accuracy. Of the days on which the ensemble said UP, ${pct(ov[1].model.precision_up)} really went up. It did slightly better with its DOWN forecasts, and ${pct(AUD.h1.summary.down_right)} of those were right.`);
B.push(...figure(path.join(FIG, "fig_accuracy.png"), "Accuracy with 95% confidence intervals. Blue is the ensemble, grey its three members and gold the baselines. The dotted line is 50%."));
B.push(...tableCaption("Precision, Recall and F1-Score (%)"));
B.push(table([["Model", "Horizon", "Precision (UP)", "Recall (UP)", "Macro F1"],
  ...H.flatMap(h => [["model", "**Ensemble**"], ["member_lr", "Logistic regression"], ["member_rf", "Random forest"], ["member_gb", "Gradient boosting"]]
    .map(([k, n]) => [n, h === 1 ? "1 day" : "7 days", pp(ov[h][k].precision_up), pp(ov[h][k].recall_up), pp(ov[h][k].f1_macro)]))],
  [1450, 700, 1150, 950, 790]));

B.push(h2("RQ2: Effect of Wrong Testing"));
P(`For this question the same ensemble was tested in wrong ways on purpose (Fig. ${figNext()}). With a random 80/20 split it scored ${pct(leakRow(1, "Random"))} for the next day and ${pct(leakRow(7, "Random"))} for seven days. One lucky split could mislead, so the random split was repeated five times and compared with walk-forward testing on the same rows. The random split added ${pp(rq2(1).diff)} points for the next day (95% CI ${pp(rq2(1).ci[0])} to ${pp(rq2(1).ci[1])}) and ${pp(rq2(7).diff)} points for seven days (95% CI ${pp(rq2(7).ci[0])} to ${pp(rq2(7).ci[1])}), and the null hypothesis of RQ2 is rejected. The effect is larger for seven days because two neighbouring days share most of their seven-day window. After a random split, the model has almost seen the answer. Choosing the decision threshold on the test data also raised the accuracy, by ${pp(leakRow(1, "Walk-forward + threshold") - leakRow(1, "Walk-forward, fixed"))} and ${pp(leakRow(7, "Walk-forward + threshold") - leakRow(7, "Walk-forward, fixed"))} points.`);
const figLeak = figure(path.join(FIG, "fig_leakage.png"), "One model tested in three ways. Red bars are wrong methods and green bars the correct one.");

B.push(h2("RQ3: Important Features"));
P(`For the next day, the most important features were ${and(top(1))} (Fig. ${figNext()}). For seven days they were ${and(top(7))}. The effect of every feature is very small, as expected from the weak accuracy. I also ranked the features for each stock separately and compared the rankings. The average Spearman correlation between two stocks was ${cons(1).mean_spearman.toFixed(2)} for the next day and only ${cons(7).mean_spearman.toFixed(2)} for seven days. This is more than chance alone would give (${L.pEq(ROB[1].importance_perm.p)} and ${L.pEq(ROB[7].importance_perm.p)}), but a feature that helps with one stock often does not help with another.`);
const figImp = figure(path.join(FIG, "fig_importance.png"), "Eight most important features for each horizon, measured by the increase in log-loss when the feature is shuffled.");

B.push(h2("RQ4: Sectors, Stocks and Years"));
P(`The sectors had slightly different accuracies, but differences of this size also appear when the sector names are shuffled at random (${L.pEq(ROB[1].sector_perm.p)} and ${L.pEq(ROB[7].sector_perm.p)}). Among the single stocks, only ${listOr(sigStocks(1, 1), "no stock")} beat its baseline after the correction, and only for the next day (Fig. ${figNext()}). That is one success in 24 comparisons, and I would not trust it before it is repeated on new data. The ensemble was ahead of its baseline in ${yrsBeat(1)} of ${year[1].length} years for the next day and in ${yrsBeat(7)} of ${year[7].length} for seven days (Fig. ${figNext() + 1}), with no period of steady success.`);
const figStock = figure(path.join(FIG, "fig_per_stock.png"), "Accuracy of the ensemble minus that of the best baseline for each stock, in percentage points. Green is significant after correction and grey is not.");
const figYear = figure(path.join(FIG, "fig_by_year.png"), "Accuracy in each test year with a 95% confidence band, next to the best baseline.");

B.push(...figLeak, ...figImp);
B.push(h2("Probabilities and Price Range"));
P(`Around ${pct(calRange(1), 0)} of the next-day probabilities were between 0.4 and 0.6 (Fig. ${figNext()}), so the model hardly ever claims to be sure. With this accuracy, it should not. The price range in the dashboard is one standard deviation wide on each side, which should contain the real price about 68% of the time. In testing it did so in ${pct(cover(1))} of cases for the next day and ${pct(cover(7))} for seven days.`);
const figCal = figure(path.join(FIG, "fig_calibration.png"), "Predicted probability of a rise and the share of rises that followed, for groups with at least 100 predictions.");

B.push(h2("Trading Results and Costs"));
P(`The next-day forecasts were replayed as a simple strategy that holds a stock after an UP forecast and holds cash otherwise (Fig. ${figNext()}). Without trading costs it returned ${yr("0.0", "model").slice(1)} a year, against ${yr("0.0", "buy_hold").slice(1)} for buying all the stocks and keeping them, which is not a significant difference in daily returns (${L.pEq(bt("0.0", "model_vs_buy_hold").p_value)}). The strategy trades each stock about ${BT.model_trades_per_year.toFixed(0)} times a year, however. With an assumed cost of 0.15% per trade the return fell to ${yr("0.0015", "model").slice(1)}, far below buying and keeping (${L.pEq(bt("0.0015", "model_vs_buy_hold").p_value)}). Even this is generous, because the strategy buys at the same closing price that was used to make the forecast.`);
B.push(...figStock, ...figYear, ...figCal);
B.push(...figure(path.join(FIG, "fig_backtest.png"), "Growth of Rs. 100 when the next-day forecasts are followed, without costs and with a cost of 0.15% per trade (2013–2026)."));

B.push(h2("Attempts to Improve the Model"));
P(`After the main results I tried to raise the accuracy. For each horizon, 42 model settings were compared on data up to 2019, including an LSTM and features for the whole market. The chosen ones were then tested once on 2020–2026 (Table ${tabNext()}). The best reached ${tun("tuned_best").acc} for the next day. That is ${tun("tuned_best").gain.slice(1)} points more than the current ensemble, but the gain may be luck (${L.pEq(tun("tuned_best").r.vs_current_p)}), so the current model was kept. In these later years the current ensemble was ahead of persistence (${L.pEq(tun("current").r.vs_persistence_p)}, without correction for several tests). Over the full period from 2013 it was not.`);
B.push(...tableCaption("Next-Day Accuracy After Tuning, 2020–2026"));
B.push(table([["Model", "Accuracy (95% CI)", "Gain (points)"], ...[["tuned_best", "Best tuned (random forest)"], ["tuned_ensemble", "Tuned ensemble"], ["current", "**Current ensemble**"],
  ["lstm", "LSTM"], ["persistence", "Baseline: persistence"]].map(([k, n]) => [n, `${tun(k).acc} (${pp(tun(k).r.ci_low)}–${pp(tun(k).r.ci_high)})`, k === "current" ? "–" : tun(k).gain])], [1900, 1600, 1500]));
P("The model was also right more often when its probability was further from 0.5. Accuracy was 53.4% in the most confident fifth of next-day predictions and 50.4% in the least confident fifth. I then tested a rule that answers only on confident days, with the limit chosen on data up to 2019. From 2020 it was right 53.3% of the time against 52.4% for the simple rule. After correction for four tests this is not significant (p = 0.064).", { before: 120 });
P(`As an extra check, chosen after the main results, a one-week forecast of five trading days was tested the same way. It was right ${pct(WEEK.accuracy.model)} of the time against ${pct(WEEK.accuracy[WEEK.best_baseline])} for the most common direction (${L.pEq(WEEK.vs_best_baseline.p_value)}), and trading weekly earned ${(WEEK.backtest.model.net_annual * 100).toFixed(1)}% a year after costs, against ${(WEEK.backtest.buy_hold.net_annual * 100).toFixed(1)}% for buying and keeping, so the models were not changed.`);
B.push(h2("Comparison With Existing Studies"));
P("The accuracy here is lower than the 58% of Akhter and Raza [21] and far lower than the 78% to 85% of Raza and Akhtar [22]. Both studies predict the index, while this one predicts single stocks, so the numbers cannot be compared directly. The result is closer to Fischer and Krauss [7], whose profit after costs disappeared after 2010, and it fits the theory of Fama [1]. From the leakage experiment I would treat any daily accuracy far above 55% with caution until the test method is known.");
B.push(h2("Errors in the First Version"));
P("The first version of this project reported 56.3%. Before the final evaluation I checked how that number was made and found four faults. It came from one stock and 206 days, so the true value could be anywhere between about 49.5% and 63.1%. The decision threshold had been chosen on the same 206 days. The 7-day and 90-day models were worse than their baselines (47.5% against 52.9%, and 59.7% against 64.9%). Finally, one baseline was stored as a percentage and then multiplied by 100 again on the screen, which is a small unit error of the Mars Climate Orbiter type. All four were corrected.");

// V. PROFESSIONAL PRACTICE --------------------------------------------------
B.push(h1("Professional Practice"));
B.push(h2("Duties Applied in the Project"));
P(`Table ${tabNext()} lists the duties from the course and where each one can be checked in the repository. The legal side was simple here. The data is public and contains nothing personal, and no login or access limit was bypassed to collect it. Unauthorized access to data is an offence under the Prevention of Electronic Crimes Act (PECA) [25].`);
const tabPractice = [...tableCaption("Professional Duties and Evidence"), table([
  ["Duty", "What was done", "Evidence"],
  ["Legal compliance", "Public data only, provider terms respected", "Data protocol"],
  ["Privacy", "No personal data collected", "Data inventory"],
  ["Integrity", "Cleaning rules logged, outliers marked and not deleted", "Cleaning log"],
  ["Avoiding bias", "Hypotheses written first, weak results reported", "Decision log"],
  ["Competence", "Only methods the author can explain", "Model card"],
  ["Accountability", "Versioned models, stored predictions, rollback plan", "Monitoring plan"],
  ["Truthful communication", "Tested accuracy beside every forecast", "Dashboard"],
  ["Intellectual property", "Sources cited, MIT licence", "Licence file"],
  ["Liability", "\"As is\" licence and a clear notice that this is not advice", "Licence, dashboard"],
], [1250, 2400, 1150])];
B.push(...tabPractice);
B.push(h2("An Ethical Decision"));
P("The first dashboard drew BUY and SELL arrows on the price chart. It also printed success rates for chart patterns as if they had been measured on the PSX, although they came from books about other markets [23], [24]. Both features looked impressive, but there was no evidence behind them and a user could have lost money. The ACM Code asks its members to avoid harm and to be honest about limits [18], so the arrows were removed and the rates were labelled with their source. I also removed sliders that let the user change the model weights, because the screen kept showing the accuracy of the original model.");
B.push(h2("Correction of Errors"));
P("Some mistakes were made during the audit itself. An early note said that the first version had leaked future data by shuffling. When the notebook was read again, the split had been made by date and only the training rows were shuffled, so the claim was withdrawn. McNemar's test was used at first and called the seven-day model significantly worse than its baseline. The test ignores that the labels overlap, and with the block bootstrap the difference was no longer significant. After the share-split errors were repaired, every result was calculated again and the next-day accuracy went from 52.0% to 51.8%. These changes are all in the decision log.");
B.push(h2("Software Process and Documents"));
P("The work followed the four activities described by Sommerville [27]. The proposal and a requirements document are the specification, the Python package is the development, the automated tests and walk-forward testing are the validation, and the monitoring plan covers evolution. Dependability was given priority, because a wrong forecast can cost a user money. The repository also contains a model card [14], a data protocol based on the idea of datasheets [15], an ethics checklist, a risk register and a user guide.");

// VI. CONCLUSION ------------------------------------------------------------
B.push(h1("Conclusion"));
B.push(h2("Summary of Findings"));
P(`With past prices and volume alone, the ensemble predicted the next-day direction of ${nStocks} PSX stocks correctly ${pct(WF(1).accuracy)} of the time and the seven-day direction ${pct(WF(7).accuracy)} of the time. It did not beat a simple rule, and its small next-day signal was lost to trading costs. A random split added between ${pp(leakGap(1))} and ${pp(leakGap(7))} points that were not real. No sector was clearly easier to predict. For this data, the way of testing changed the reported accuracy more than the choice of model did.`);
B.push(h2("Limitations"));
P("The prices come from one free source and were not checked against the records of the exchange. All the stocks are still listed today, so companies that failed are missing from the data. The trading cost is an assumed rate and not a real broker fee. The repair of the split errors was added after the first results had been seen, although it depends on the price limit of the exchange and not on the accuracy. The models know nothing about news or the economy.");
B.push(h2("Recommendations for Future Research"));
P("News, the dollar rate and oil prices should be added first, because past prices alone appear to say very little. Delisted companies should be included if their data can be found. The stored live predictions should also be checked after a full quarter to see whether the accuracy in real use matches the tested accuracy.");

B.push(h1plain("Acknowledgment"));
P("I thank my course instructor, Dr. Arbab Waseem Abbas, for guidance during this project. An artificial intelligence (AI) assistant, Claude by Anthropic, was also used. It helped to write and restructure the code, to run the evaluation, to prepare figures, and to draft and edit the text in all sections of this report. I reviewed the content and take full responsibility for it.");

// REFERENCES ----------------------------------------------------------------
const REFS = [
  'E. F. Fama, "Efficient capital markets: A review of theory and empirical work," *J. Finance*, vol. 25, no. 2, pp. 383–417, 1970.',
  'A. W. Lo, "The adaptive markets hypothesis," *J. Portfolio Manage.*, vol. 30, no. 5, pp. 15–29, 2004.',
  'L. Breiman, "Random forests," *Mach. Learn.*, vol. 45, no. 1, pp. 5–32, 2001.',
  'J. H. Friedman, "Greedy function approximation: A gradient boosting machine," *Ann. Statist.*, vol. 29, no. 5, pp. 1189–1232, 2001.',
  'F. Pedregosa *et al.*, "Scikit-learn: Machine learning in Python," *J. Mach. Learn. Res.*, vol. 12, pp. 2825–2830, 2011.',
  'J. Patel, S. Shah, P. Thakkar, and K. Kotecha, "Predicting stock and stock price index movement using trend deterministic data preparation and machine learning techniques," *Expert Syst. Appl.*, vol. 42, no. 1, pp. 259–268, 2015.',
  'T. Fischer and C. Krauss, "Deep learning with long short-term memory networks for financial market predictions," *Eur. J. Oper. Res.*, vol. 270, no. 2, pp. 654–669, 2018.',
  'D. H. Bailey, J. M. Borwein, M. López de Prado, and Q. J. Zhu, "Pseudo-mathematics and financial charlatanism: The effects of backtest overfitting on out-of-sample performance," *Notices Amer. Math. Soc.*, vol. 61, no. 5, pp. 458–471, 2014.',
  'M. López de Prado, *Advances in Financial Machine Learning*. Hoboken, NJ, USA: Wiley, 2018.',
  'S. Kaufman, S. Rosset, C. Perlich, and O. Stitelman, "Leakage in data mining: Formulation, detection, and avoidance," *ACM Trans. Knowl. Discov. Data*, vol. 6, no. 4, Art. 15, 2012.',
  'Q. McNemar, "Note on the sampling error of the difference between correlated proportions or percentages," *Psychometrika*, vol. 12, no. 2, pp. 153–157, 1947.',
  'Y. Benjamini and Y. Hochberg, "Controlling the false discovery rate: A practical and powerful approach to multiple testing," *J. Roy. Statist. Soc. B*, vol. 57, no. 1, pp. 289–300, 1995.',
  'H. R. Künsch, "The jackknife and the bootstrap for general stationary observations," *Ann. Statist.*, vol. 17, no. 3, pp. 1217–1241, 1989.',
  'M. Mitchell *et al.*, "Model cards for model reporting," in *Proc. Conf. Fairness, Accountability, and Transparency*, 2019, pp. 220–229.',
  'T. Gebru *et al.*, "Datasheets for datasets," *Commun. ACM*, vol. 64, no. 12, pp. 86–92, 2021.',
  'D. Sculley *et al.*, "Hidden technical debt in machine learning systems," in *Advances in Neural Information Processing Systems 28*, 2015, pp. 2503–2511.',
  'J. Gama, I. Žliobaitė, A. Bifet, M. Pechenizkiy, and A. Bouchachia, "A survey on concept drift adaptation," *ACM Comput. Surv.*, vol. 46, no. 4, Art. 44, 2014.',
  'Association for Computing Machinery, "ACM Code of Ethics and Professional Conduct," 2018. [Online]. Available: https://www.acm.org/code-of-ethics',
  'D. Gotterbarn, K. Miller, and S. Rogerson, "Software engineering code of ethics is approved," *Commun. ACM*, vol. 42, no. 10, pp. 102–107, 1999.',
  'S. M. Lundberg and S.-I. Lee, "A unified approach to interpreting model predictions," in *Advances in Neural Information Processing Systems 30*, 2017, pp. 4765–4774.',
  'Z. Akhter and H. Raza, "Stock price prediction using machine learning: Evidence from Pakistan Stock Exchange," *NUML Int. J. Bus. Manage.*, vol. 19, no. 1, 2024, doi: 10.52015/nijbm.v19i1.197.',
  'H. Raza and Z. Akhtar, "Predicting stock prices in the Pakistan market using machine learning and technical indicators," *Modern Finance*, vol. 2, no. 2, pp. 46–63, 2024, doi: 10.61351/mf.v2i2.167.',
  'T. N. Bulkowski, *Encyclopedia of Chart Patterns*, 2nd ed. Hoboken, NJ, USA: Wiley, 2005.',
  'S. Nison, *Japanese Candlestick Charting Techniques*. New York, NY, USA: New York Institute of Finance, 1991.',
  'Government of Pakistan, *Prevention of Electronic Crimes Act*, Act No. XL of 2016.',
  'Mars Climate Orbiter Mishap Investigation Board, "Phase I report," NASA, Washington, DC, USA, Nov. 1999.',
  'I. Sommerville, *Software Engineering*, 10th ed. Boston, MA, USA: Pearson, 2016.',
];
B.push(h1plain("References"));
const uncited = REFS.map((_, i) => i + 1).filter(k => !order.includes(k));
if (uncited.length) throw new Error(`References never cited: ${uncited}`);
L.style.filter = smart;
order.map(k => REFS[k - 1]).forEach((r, i) => B.push(new Paragraph({
  alignment: r.includes("https") ? AlignmentType.LEFT : AlignmentType.JUSTIFIED, spacing: { after: 30, line: 220 },
  indent: { left: 360, hanging: 360 },
  children: [new TextRun({ text: `[${i + 1}]\t`, font: FONT, size: 16 }), ...L.runs(r, { size: 16 })],
  tabStops: [{ type: "left", position: 360 }],
})));

// ------------------------------------------------------------------ document
const page = { size: { width: 11906, height: 16838 }, // A4, IEEE A4 conference margins
               margin: { top: 1077, bottom: 2438, left: 812, right: 812 } };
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
    { properties: { page, type: SectionType.CONTINUOUS, column: { count: 2, space: 239 } },
      footers: { default: footer }, children: B },
    // an empty continuous section makes Word balance the columns on the last page
    { properties: { page, type: SectionType.CONTINUOUS, column: { count: 2, space: 239 } }, footers: { default: footer }, children: [] },
  ],
});
const out = path.join(L.ROOT, "report", "submission", "PSX_Insight_Final_Report.docx");
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(out, buf); console.log("Wrote", out); });
