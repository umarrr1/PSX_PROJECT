// Build the 10-minute presentation (.pptx) with speaker notes.
//   node report/build_slides.js
// Numbers come from the pipeline outputs, like the report.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const L = require("./lib");
const { meta, csv, pct, pp, fmtP } = L;
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const M = { 1: meta(1), 7: meta(7) };
const WF = h => M[h].walk_forward;
const ov = h => Object.fromEntries(csv(`overall_h${h}.csv`).map(r => [r.method, r]));
const leak = h => csv(`leakage_h${h}.csv`);
const tick = h => csv(`ticker_h${h}.csv`);
const sigList = (h, d) => tick(h).filter(r => r.p_adj_bh < 0.05 && (d > 0 ? r.model_acc > r.baseline_acc : r.model_acc < r.baseline_acc)).map(r => r.ticker.replace(".KA", ""));
const BASE = { majority: "majority class", persistence: "persistence", always_up: "always UP" };
const FIG = path.join(L.REP, "figures", "report");
const SHOT = path.join(L.REP, "figures", "app_screenshot.png");

const THEME = {
  name: "PSX Insight", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1B2A24", lt1: "FFFFFF", dk2: "0B3D2E", lt2: "EEF3F0",
            accent1: "0B6E4F", accent2: "D4A017", accent3: "C0392B", accent4: "6B7C75",
            accent5: "2E7D32", accent6: "1F4E9C", hlink: "1F4E9C", folHlink: "6B7C75" },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";               // 13.33 x 7.5 in
pres.title = "PSX Insight";
pres.author = "Umar Qasim";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: "DARK", background: { color: HEX.dk2 }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.6, fontSize: 44, bold: true, color: C.background1, valign: "bottom" }, text: "" } },
  { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.9, w: 11.7, h: 1.8, fontSize: 20, color: "D9E6DF", valign: "top" }, text: "" } },
]});
pres.defineSlideMaster({ title: "CONTENT", background: { color: HEX.lt1 }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 32, bold: true, color: C.text2, valign: "middle" }, text: "" } },
  { text: { text: "PSX Insight · Professional Practices (Data Science)", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: HEX.accent4 } } },
], slideNumber: { x: 12.2, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent4 } });

let sec = "";
function slide(master, section) {
  if (section !== sec) { pres.addSection({ title: section }); sec = section; }
  return pres.addSlide({ masterName: master, sectionTitle: section });
}
const T = (s, text, o) => s.addText(text, { isTextBox: true, fontFace: "Calibri", color: C.text1, fontSize: 16, valign: "top", margin: 0, ...o });
function card(s, x, y, w, h, fill = C.background2) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.12 });
}
function circleNum(s, x, y, n, fill = C.accent1) {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.55, h: 0.55, fill: { color: fill }, line: { color: fill } });
  T(s, String(n), { x, y, w: 0.55, h: 0.55, align: "center", valign: "middle", bold: true, color: C.background1, fontSize: 18 });
}
function img(s, file, x, y, w) {
  const b = fs.readFileSync(file); const ar = b.readUInt32BE(20) / b.readUInt32BE(16);
  s.addImage({ path: file, x, y, w, h: w * ar, altText: path.basename(file) });
}

// 1. Title -----------------------------------------------------------------
let s = slide("DARK", "Introduction");
s.addText("PSX Insight", { placeholder: "title" });
s.addText([{ text: "An explainable and honestly evaluated system for predicting price direction on the Pakistan Stock Exchange", options: { breakLine: true } },
           { text: "Umar Qasim · Roll No. 100 · Professional Practices (Data Science) · Sir Arbab Waseem Abbas · December 2026", options: { fontSize: 14 } }],
          { placeholder: "body" });
s.addNotes("Assalam-o-Alaikum. My project is PSX Insight. It predicts whether a Pakistan Stock Exchange share will go up after one day and after seven days. But the real topic is professional practice: how to build and judge a prediction system honestly. In the next ten minutes I will show the problem, my method, the results, and how each step of the course's professional-practice process is built into the project.");

// 2. Problem ---------------------------------------------------------------
s = slide("CONTENT", "Introduction");
s.addText("Most stock-prediction claims don't survive honest testing", { placeholder: "title" });
const probs = [["One stock only", "A lucky result looks general"], ["Random train/test split", "The model sees the future (leakage)"],
               ["No simple baseline", "Nobody knows if the model adds anything"], ["Threshold tuned on test data", "Accuracy is inflated"],
               ["Black-box model", "No one can explain a prediction"], ["Promise of profit", "Real investors can lose money"]];
probs.forEach(([a, b], i) => {
  const x = 0.6 + (i % 3) * 4.1, y = 1.6 + Math.floor(i / 3) * 2.2;
  card(s, x, y, 3.8, 1.9);
  circleNum(s, x + 0.25, y + 0.3, i + 1, C.accent3);
  T(s, a, { x: x + 1.0, y: y + 0.3, w: 2.6, h: 0.6, bold: true, fontSize: 18, color: C.text2, valign: "middle" });
  T(s, b, { x: x + 1.0, y: y + 0.95, w: 2.6, h: 0.8, fontSize: 15 });
});
T(s, "Research problem: how can PSX price direction be predicted in a way that is correctly evaluated, explainable and honestly communicated?",
  { x: 0.6, y: 6.1, w: 12.1, h: 0.6, italic: true, fontSize: 16, color: C.accent1 });
s.addNotes("These six weaknesses appear again and again in stock-prediction work, including published studies and, as I found, my own first version. Each one makes a model look better than it is. Because people may trade real money on a forecast, overstating accuracy is not only a technical error. It is a failure of professional practice. So my research problem is how to predict PSX direction in a way that is correctly evaluated, explainable and honestly communicated.");

// 3. Questions and data ----------------------------------------------------
s = slide("CONTENT", "Method");
s.addText("Four research questions, fixed before testing", { placeholder: "title" });
const rqs = [["RQ1", "Do the models beat simple baselines?"], ["RQ2", "How much does a random split inflate accuracy?"],
             ["RQ3", "Which features matter, and is that consistent across stocks?"], ["RQ4", "Do results hold across sectors and years?"]];
rqs.forEach(([k, q], i) => {
  const y = 1.55 + i * 1.12;
  card(s, 0.6, y, 6.6, 0.95);
  T(s, k, { x: 0.8, y, w: 0.9, h: 0.95, bold: true, fontSize: 20, color: C.accent1, valign: "middle" });
  T(s, q, { x: 1.75, y, w: 5.3, h: 0.95, fontSize: 16, valign: "middle" });
});
const stats = [[String(M[1].stocks.length), "stocks, 5 sectors"], [`${M[1].train_period[0].slice(0, 4)}–${M[1].train_period[1].slice(0, 4)}`, "daily prices, Yahoo Finance"],
               [WF(1).test_rows.toLocaleString("en-US"), "out-of-sample test predictions (h=1)"], ["17", "scale-free technical features"]];
stats.forEach(([n, l], i) => {
  const x = 7.7 + (i % 2) * 2.6, y = 1.55 + Math.floor(i / 2) * 2.25;
  card(s, x, y, 2.4, 2.0, C.background2);
  T(s, n, { x, y: y + 0.25, w: 2.4, h: 0.9, align: "center", bold: true, fontSize: n.length > 6 ? 28 : 40, color: C.accent1, fontFace: "Cambria", valign: "middle" });
  T(s, l, { x: x + 0.15, y: y + 1.15, w: 2.1, h: 0.7, align: "center", fontSize: 13 });
});
T(s, "Each question has a null hypothesis. I set out to test it, not to confirm what I hoped.", { x: 0.6, y: 6.2, w: 12, h: 0.5, italic: true, fontSize: 15, color: C.accent4 });
s.addNotes(`I fixed four research questions in the proposal, each with a null hypothesis, before running the final tests. That protects against confirmation bias, one of the professional challenges in Lecture 1. The data is ${M[1].stocks.length} liquid KSE-100 stocks from five sectors: energy, banking, cement, fertilizer and technology. I use daily prices from ${M[1].train_period[0].slice(0, 4)} to ${M[1].train_period[1].slice(0, 4)}. The model uses seventeen technical features that do not depend on the price level, so one model works for all stocks.`);

// 4. Process with responsibilities -----------------------------------------
s = slide("CONTENT", "Method");
s.addText("A professional responsibility at every step", { placeholder: "title" });
img(s, path.join(FIG, "fig_process.png"), 0.6, 1.35, 6.6);
const resp = [["Collect", "Public data only, no personal data; provider terms respected; every download hashed"],
              ["Clean", "Six written rules; every removed row counted; outliers flagged, not deleted"],
              ["Model", "Simple, explainable models; threshold fixed in advance"],
              ["Deploy", "Versioned models, prediction audit log, drift monitoring"],
              ["Communicate", "Every prediction shown next to its tested accuracy and baseline"]];
resp.forEach(([a, b], i) => {
  const y = 1.45 + i * 1.05;
  T(s, a, { x: 7.6, y, w: 5.1, h: 0.35, bold: true, fontSize: 16, color: C.accent1 });
  T(s, b, { x: 7.6, y: y + 0.36, w: 5.1, h: 0.6, fontSize: 14 });
});
s.addNotes("This follows the six-step process from Lecture 1. For each step I name the professional responsibility and keep evidence of it in the repository. For example, cleaning removed holiday bars where the source repeated the last price with zero volume. Every removed row is counted in a cleaning log, and real extreme moves are kept, not deleted, because cleaning data to fit a story is manipulation.");

// 5. Walk-forward ------------------------------------------------------------
s = slide("CONTENT", "Method");
s.addText("Walk-forward validation: never let the model see the future", { placeholder: "title" });
for (let k = 0; k < 4; k++) {
  const y = 1.7 + k * 0.85, trainW = 4.0 + k * 1.6;
  s.addShape(pres.shapes.RECTANGLE, { x: 0.9, y, w: trainW, h: 0.55, fill: { color: C.accent1 }, line: { color: C.accent1 } });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.9 + trainW, y, w: 0.35, h: 0.55, fill: { color: C.background2 }, line: { color: HEX.accent4, dashType: "dash" } });
  s.addShape(pres.shapes.RECTANGLE, { x: 1.25 + trainW, y, w: 1.5, h: 0.55, fill: { color: C.accent2 }, line: { color: C.accent2 } });
  T(s, k === 0 ? "Train (past only)" : "", { x: 1.0, y, w: 3, h: 0.55, color: C.background1, valign: "middle", fontSize: 14, bold: true });
  T(s, "Test", { x: 1.25 + trainW, y, w: 1.5, h: 0.55, align: "center", valign: "middle", fontSize: 14, bold: true, color: C.text1 });
}
T(s, "Purge gap = h days", { x: 4.3, y: 5.15, w: 2.5, h: 0.4, fontSize: 13, italic: true, color: C.accent4 });
T(s, "time →", { x: 10.5, y: 5.15, w: 1.5, h: 0.4, fontSize: 13, color: C.accent4 });
const vb = [["Retrain every quarter", "on all earlier days, test on the next 63 trading days"],
            ["Three baselines", "majority class · persistence (repeat last move) · always UP"],
            ["Statistics", "block-bootstrap 95% CI · McNemar test · Benjamini-Hochberg"]];
vb.forEach(([a, b], i) => {
  card(s, 0.6 + i * 4.1, 5.65, 3.85, 1.15);
  T(s, a, { x: 0.8 + i * 4.1, y: 5.75, w: 3.5, h: 0.4, bold: true, fontSize: 15, color: C.text2 });
  T(s, b, { x: 0.8 + i * 4.1, y: 6.15, w: 3.5, h: 0.6, fontSize: 13 });
});
s.addNotes("This is the most important design choice. The model is retrained every quarter using only earlier days, then tested on the next quarter, like using it in real time. A seven-day label looks seven days ahead, so I drop the last seven training days before each test block. This purge stops test prices from leaking into training labels. Every model is compared with three simple rules on the same days, with confidence intervals and significance tests.");

// 6. RQ1 results ----------------------------------------------------------------
s = slide("CONTENT", "Results");
s.addText("RQ1: the models do not beat a simple rule", { placeholder: "title" });
[1, 7].forEach((h, i) => {
  const x = 0.6 + i * 3.25, w = WF(h);
  card(s, x, 1.45, 3.0, 2.6);
  T(s, h === 1 ? "Next trading day" : "7 trading days", { x: x + 0.2, y: 1.6, w: 2.6, h: 0.4, fontSize: 15, bold: true, color: C.text2 });
  T(s, pct(w.accuracy), { x: x + 0.2, y: 2.0, w: 2.6, h: 0.9, fontSize: 44, bold: true, fontFace: "Cambria", color: C.accent1 });
  T(s, `model (95% CI ${pp(w.acc_ci[0])}–${pp(w.acc_ci[1])})`, { x: x + 0.2, y: 2.9, w: 2.6, h: 0.35, fontSize: 12 });
  T(s, `${pct(w.baseline_accuracy)} ${BASE[w.best_baseline]} baseline`, { x: x + 0.2, y: 3.25, w: 2.6, h: 0.35, fontSize: 13, bold: true, color: C.accent2 });
  T(s, `McNemar ${L.pEq(w.mcnemar_vs_baseline.p_value)}`, { x: x + 0.2, y: 3.6, w: 2.6, h: 0.35, fontSize: 12, color: C.accent4 });
});
img(s, path.join(FIG, "fig_accuracy.png"), 7.2, 1.35, 5.6);
T(s, "Consistent with the efficient market hypothesis (Fama, 1970): past prices of liquid stocks carry little usable signal. A valid finding, reported plainly.",
  { x: 0.6, y: 4.4, w: 6.2, h: 1.2, fontSize: 15 });
s.addNotes(`Here is the main answer. For the next day the model reached ${pct(WF(1).accuracy)}, while simply repeating the last move reached ${pct(WF(1).baseline_accuracy)}. For seven days the model reached ${pct(WF(7).accuracy)} against ${pct(WF(7).baseline_accuracy)} for the best baseline. For the next day the difference is not significant. For seven days the model is significantly worse than simply predicting the most common outcome. So I cannot reject the null hypothesis at either horizon. This matches market efficiency theory. A professional reports this result instead of hiding it or tuning until the number looks good.`);

// 7. RQ2 leakage --------------------------------------------------------------
s = slide("CONTENT", "Results");
s.addText("RQ2: common mistakes inflate accuracy", { placeholder: "title" });
const labels = ["Random 80/20 split", "Threshold tuned on test", "Walk-forward (correct)"];
s.addChart(pres.charts.BAR, [
  { name: "Next day", labels, values: leak(1).map(r => +(r.accuracy * 100).toFixed(1)) },
  { name: "7 days", labels, values: leak(7).map(r => +(r.accuracy * 100).toFixed(1)) },
], { x: 0.6, y: 1.4, w: 7.4, h: 5.3, barDir: "bar", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent2],
     showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"", dataLabelFontSize: 12, dataLabelFontFace: "+mn-lt",
     catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1, valAxisHidden: true,
     valAxisMinVal: 45, valGridLine: { style: "none" }, catGridLine: { style: "none" },
     showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt",
     showTitle: true, title: "Reported accuracy (%) for the same model and data", titleFontSize: 14, titleFontFace: "+mn-lt", titleColor: HEX.dk1 });
const gap = h => (leak(h)[0].accuracy - leak(h)[2].accuracy) * 100;
card(s, 8.4, 1.6, 4.3, 2.3);
T(s, `+${gap(7).toFixed(1)} pts`, { x: 8.6, y: 1.8, w: 3.9, h: 0.9, fontSize: 40, bold: true, fontFace: "Cambria", color: C.accent3 });
T(s, "false gain from a random split at 7 days, because neighbouring 7-day labels overlap", { x: 8.6, y: 2.75, w: 3.9, h: 1.0, fontSize: 14 });
T(s, "Both mistakes were in my own first version: the LSTM notebook shuffled its data, and the threshold was chosen on the test set.",
  { x: 8.4, y: 4.3, w: 4.3, h: 1.6, fontSize: 15, italic: true, color: C.text2 });
s.addNotes(`I trained the same model three ways on the same data. A random split reported ${pct(leak(1)[0].accuracy)} for one day and ${pct(leak(7)[0].accuracy)} for seven days, against ${pct(leak(1)[2].accuracy)} and ${pct(leak(7)[2].accuracy)} with correct walk-forward testing. The seven-day gap is large because neighbouring seven-day labels share most of their future prices, so a random split gives the model the answer. My own first version made both of these mistakes. That is why I audited it.`);

// 8. RQ3/RQ4 -----------------------------------------------------------------
s = slide("CONTENT", "Results");
s.addText("RQ3 and RQ4: results differ by stock, sector and year", { placeholder: "title" });
img(s, path.join(FIG, "fig_per_stock.png"), 0.6, 1.35, 6.3);
const pts = [
  `Significantly better than baseline: ${sigList(1, 1).join(", ") || "none"} (h=1), ${sigList(7, 1).join(", ") || "none"} (h=7)`,
  `Significantly worse: ${sigList(1, -1).join(", ") || "none"} (h=1), ${sigList(7, -1).join(", ") || "none"} (h=7)`,
  `Sector differences are significant (chi-square ${L.pEq(M[1].sector_chi2.p_value)} at h=1)`,
  `Feature rankings only partly shared across stocks (mean Spearman ${M[1].importance_consistency.mean_spearman.toFixed(2)})`,
  "A single pooled number can hide stocks where the model does harm",
];
T(s, pts.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < pts.length - 1 } })),
  { x: 7.3, y: 1.6, w: 5.4, h: 4.6, fontSize: 16, paraSpaceAfter: 10 });
s.addNotes("Looking inside the average shows variation. Green bars are stocks where the model was significantly better than its baseline after correcting for testing twelve stocks; red bars are significantly worse. Sectors differ, and the important features differ between stocks. That is why I report results per stock and per year, not only one pooled number.");

// 9. Audit -------------------------------------------------------------------
s = slide("CONTENT", "Professional practice");
s.addText("I audited my own first version and fixed four faults", { placeholder: "title" });
const faults = [["Data leakage", "LSTM notebook shuffled samples before splitting", "Walk-forward + purge, unit test"],
                ["Tuning on test", "Threshold 0.45 chosen on test results", "Fixed at 0.5 in advance"],
                ["Below baseline", "Old 7-day 47.5% vs 52.9%; 90-day 59.7% vs 64.9%", "Reported; 30/90-day removed"],
                ["Units error", "Baseline in %, accuracy as fraction: shown x100 twice", "One metadata format"]];
faults.forEach(([a, b, c], i) => {
  const y = 1.5 + i * 1.2;
  card(s, 0.6, y, 12.1, 1.0);
  circleNum(s, 0.8, y + 0.22, i + 1, C.accent3);
  T(s, a, { x: 1.6, y, w: 2.4, h: 1.0, bold: true, fontSize: 17, color: C.text2, valign: "middle" });
  T(s, b, { x: 4.1, y, w: 4.9, h: 1.0, fontSize: 14, valign: "middle" });
  T(s, "→ " + c, { x: 9.1, y, w: 3.5, h: 1.0, fontSize: 14, bold: true, color: C.accent1, valign: "middle" });
});
T(s, "Lecture 1: the Mars Climate Orbiter was lost to a units mismatch. Fault 4 was the same kind of error, at small scale.",
  { x: 0.6, y: 6.35, w: 12.1, h: 0.5, italic: true, fontSize: 15, color: C.accent4 });
s.addNotes("Professional practice includes being honest about my own mistakes. Before the final evaluation I audited the first version and found four faults. The units error is a small version of the Mars Climate Orbiter case from Lecture 1. One part stored the baseline in percent and another treated it as a fraction, so the app showed it multiplied by one hundred twice. Each fault is fixed, logged in the decision log, and where possible covered by an automated test.");

// 10. Dashboard ----------------------------------------------------------------
s = slide("CONTENT", "Professional practice");
s.addText("The dashboard: honest by design", { placeholder: "title" });
if (fs.existsSync(SHOT)) img(s, SHOT, 0.6, 1.35, 7.4);
else { card(s, 0.6, 1.35, 7.4, 4.6); T(s, "[Screenshot of the dashboard]", { x: 0.6, y: 3.4, w: 7.4, h: 0.5, align: "center" }); }
const dash = ["Probability of a rise, not a BUY/SELL signal", "Tested accuracy, 95% CI and baseline beside every prediction",
              "Why: feature contributions and member votes", "Every prediction logged with model version for audit",
              "Data-drift check (PSI) and a monitoring plan", "Not financial advice, stated on every screen"];
T(s, dash.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < dash.length - 1 } })),
  { x: 8.4, y: 1.5, w: 4.3, h: 4.8, fontSize: 16, paraSpaceAfter: 10 });
s.addNotes("This is the Streamlit dashboard, which I will demonstrate. It shows a probability, never a buy or sell instruction. Each prediction sits next to its tested accuracy, confidence interval and the baseline, so users can judge it. The Why tab explains which indicators pushed the prediction. Every prediction is logged for later checking, and a drift table shows when the data has changed enough to retrain. I removed the old model-weight sliders because they changed the model while the screen still showed the original model's accuracy.");

// 11. Conclusion ----------------------------------------------------------------
s = slide("DARK", "Conclusion");
s.addText("The evaluation decides whether a prediction can be trusted", { placeholder: "title" });
s.addText([
  { text: `Honest result: ${pct(WF(1).accuracy)} (1 day) and ${pct(WF(7).accuracy)} (7 days), with no reliable advantage over a simple baseline`, options: { bullet: true, breakLine: true } },
  { text: "Limitations: one free data source, survivorship bias, no transaction costs, approximate p-values", options: { bullet: true, breakLine: true } },
  { text: "Next: news and macro features, delisted stocks, a cost-aware trading test, one quarter of live monitoring", options: { bullet: true } },
], { placeholder: "body", fontSize: 18 });
s.addNotes("To conclude: technical-indicator models on liquid PSX stocks show no reliable advantage over simple rules once they are tested correctly, and the way a model is evaluated matters more than which algorithm is used. I state my limitations openly: one data source, only surviving companies, no trading costs, and approximate p-values. Future work would add news and macro data and monitor the live system for a full quarter. Thank you. I am happy to take questions.");

// ------------------------------------------------------------------------------
const out = path.join(L.ROOT, "report", "PSX_Insight_Presentation.pptx");
pres.writeFile({ fileName: out }).then(async () => { await applyTheme(out, THEME); console.log("Wrote", out); });
