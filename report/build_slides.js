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
const ROB = JSON.parse(fs.readFileSync(path.join(L.REP, "robust.json"), "utf8"));
const BT = JSON.parse(fs.readFileSync(path.join(L.REP, "backtest.json"), "utf8"));
const sgn = x => `${x < 0 ? "−" : "+"}${Math.abs(x * 100).toFixed(1)}`;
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
  { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.2, w: 11.7, h: 1.6, fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
  { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.9, w: 11.7, h: 2.2, fontSize: 20, color: "D9E6DF", valign: "top", margin: 0 }, text: "" } },
]});
pres.defineSlideMaster({ title: "CONTENT", background: { color: HEX.lt1 }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 30, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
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
s.addText([{ text: "Predicting and explaining price direction on the Pakistan Stock Exchange", options: { breakLine: true } },
           { text: "Umar Qasim · Roll No. 100 · Professional Practices (Data Science) · Sir Arbab Waseem Abbas · December 2026", options: { fontSize: 14 } }],
          { placeholder: "body" });
s.addNotes("Assalam-o-Alaikum. My project is PSX Insight. It predicts whether a Pakistan Stock Exchange share will go up after one day and after seven days. When I started, my first version said 56 percent accuracy and I was quite happy with it. Most of this project turned out to be finding out whether that number was real. I will go through the problem, what I did, what I found, and where the course's professional practices came in.");

// 2. Problem ---------------------------------------------------------------
s = slide("CONTENT", "Introduction");
s.addText("Most stock-prediction claims don't survive a proper test", { placeholder: "title" });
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
T(s, "Research question: can PSX price direction be predicted better than a simple rule, when tested properly, and can each prediction be explained?",
  { x: 0.6, y: 6.1, w: 12.1, h: 0.6, italic: true, fontSize: 16, color: C.accent1 });
s.addNotes("These six weaknesses appear again and again in stock-prediction work, including published studies and, as I found, my own first version. Each one makes a model look better than it is. People may trade real money on a forecast, so an inflated accuracy figure can cost someone. My research question was whether PSX direction can be predicted better than a simple rule once the test is done properly, and whether I can explain each prediction.");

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
              ["Clean", "Seven written rules; every change counted; 15 share-split errors found and repaired"],
              ["Model", "Simple, explainable models; threshold fixed in advance"],
              ["Deploy", "Versioned models, prediction audit log, drift monitoring"],
              ["Communicate", "Every prediction shown next to its tested accuracy and baseline"]];
resp.forEach(([a, b], i) => {
  const y = 1.45 + i * 1.05;
  T(s, a, { x: 7.6, y, w: 5.1, h: 0.35, bold: true, fontSize: 16, color: C.accent1 });
  T(s, b, { x: 7.6, y: y + 0.36, w: 5.1, h: 0.6, fontSize: 14 });
});
s.addNotes("This follows the six-step process from Lecture 1. For each step I name the professional responsibility and keep evidence of it in the repository. For example, cleaning removed holiday bars where the source repeated the last price with zero volume. I also found that Yahoo mixed prices from before and after share splits, showing impossible jumps of nearly four hundred percent. I repaired fifteen of these and ran everything again. Real extreme moves are kept, because cleaning data to fit a story is manipulation.");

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
            ["Statistics", "paired block bootstrap, because rows are not independent"]];
vb.forEach(([a, b], i) => {
  card(s, 0.6 + i * 4.1, 5.65, 3.85, 1.15);
  T(s, a, { x: 0.8 + i * 4.1, y: 5.75, w: 3.5, h: 0.4, bold: true, fontSize: 15, color: C.text2 });
  T(s, b, { x: 0.8 + i * 4.1, y: 6.15, w: 3.5, h: 0.6, fontSize: 13 });
});
s.addNotes("This is the most important design choice. The model is retrained every quarter using only earlier days, then tested on the next quarter, like using it in real time. A seven-day label looks seven days ahead, so I drop the last seven training days before each test block. This purge stops test prices from leaking into training labels. Every model is compared with three simple rules on the same days, with a significance test that allows for stocks moving together.");

// 6. RQ1 results ----------------------------------------------------------------
s = slide("CONTENT", "Results");
s.addText("RQ1: no reliable gain over a one-line rule", { placeholder: "title" });
[1, 7].forEach((h, i) => {
  const x = 0.6 + i * 3.25, w = WF(h);
  card(s, x, 1.45, 3.0, 2.6);
  T(s, h === 1 ? "Next trading day" : "7 trading days", { x: x + 0.2, y: 1.6, w: 2.6, h: 0.4, fontSize: 15, bold: true, color: C.text2 });
  T(s, pct(w.accuracy), { x: x + 0.2, y: 2.0, w: 2.6, h: 0.9, fontSize: 44, bold: true, fontFace: "Cambria", color: C.accent1 });
  T(s, `model (95% CI ${pp(w.acc_ci[0])}–${pp(w.acc_ci[1])})`, { x: x + 0.2, y: 2.9, w: 2.6, h: 0.35, fontSize: 12 });
  T(s, `${pct(w.baseline_accuracy)} ${BASE[w.best_baseline]} baseline`, { x: x + 0.2, y: 3.25, w: 2.6, h: 0.35, fontSize: 13, bold: true, color: C.accent2 });
  T(s, `difference ${sgn(w.paired_vs_baseline.diff)} points, ${L.pEq(w.paired_vs_baseline.p_value)}`, { x: x + 0.2, y: 3.6, w: 2.6, h: 0.35, fontSize: 12, color: C.accent4 });
});
img(s, path.join(FIG, "fig_accuracy.png"), 7.2, 1.35, 5.6);
[["Better than a coin flip?", `Next day: yes, ${sgn(WF(1).paired_vs_chance.diff)} points. Seven days: no.`],
 ["Better than a one-line rule?", "No, at either horizon."],
 ["Why?", "Market efficiency: past prices already contain little usable signal (Fama, 1970)."]].forEach(([a, b], i) => {
  const y = 4.35 + i * 0.85;
  circleNum(s, 0.6, y, i + 1);
  T(s, a, { x: 1.35, y, w: 5.5, h: 0.3, bold: true, fontSize: 15, color: C.text2 });
  T(s, b, { x: 1.35, y: y + 0.3, w: 5.5, h: 0.5, fontSize: 14 });
});
T(s, "Blue: my model. Grey: its three parts. Gold: simple rules.", { x: 7.2, y: 5.0, w: 5.6, h: 0.4, fontSize: 13, italic: true, color: C.accent4 });
s.addNotes(`This is the main answer. For the next day my model was right ${pct(WF(1).accuracy)} of the time. Simply repeating the last move scored ${pct(WF(1).baseline_accuracy)}. For seven days, my model scored ${pct(WF(7).accuracy)} against ${pct(WF(7).baseline_accuracy)}. Neither difference is statistically significant. The next-day model does beat a coin flip, so there is a small real signal, but one line of code captures it just as well. So I cannot reject the null hypothesis. I am reporting that plainly, instead of adjusting the model until the number looked good.`);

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
const gap = h => ROB[h].random_split.same_rows_gap;
card(s, 8.4, 1.6, 4.3, 2.5);
T(s, `${sgn(gap(7).diff)} points`, { x: 8.6, y: 1.75, w: 3.9, h: 0.9, fontSize: 40, bold: true, fontFace: "Cambria", color: C.accent3 });
T(s, "of false accuracy at 7 days from a random split (average of five splits, same rows; next day: " + sgn(gap(1).diff) + ")", { x: 8.6, y: 2.75, w: 3.9, h: 1.2, fontSize: 14 });
T(s, "A model no better than a coin flip now looks like it works. Nothing about the model changed, only how it was tested.",
  { x: 8.4, y: 4.4, w: 4.3, h: 1.6, fontSize: 16, italic: true, color: C.text2 });
s.addNotes(`Here I made the common mistakes on purpose, to measure the damage. Same model, same data, only the test changes. With a random split, the seven-day model appears to score ${pct(leak(7)[0].accuracy)}. Tested correctly, it is ${pct(leak(7)[2].accuracy)}, a coin flip. The random split cheats because neighbouring seven-day labels share six of their days, so the model has nearly seen the answer. This is the most important lesson of the project: how you test matters more than which algorithm you choose.`);

// 8. RQ3/RQ4 -----------------------------------------------------------------
s = slide("CONTENT", "Results");
s.addText("RQ3 and RQ4: no stock or sector is reliably easier", { placeholder: "title" });
img(s, path.join(FIG, "fig_per_stock.png"), 0.6, 1.35, 6.3);
const pts = [
  `Only ${sigList(1, 1).join(", ") || "none"} beats its simple rule, for one day. That is 1 win in 24 checks, so it needs confirming on new data`,
  `Sector differences could be luck (permutation ${L.pEq(ROB[1].sector_perm.p)} and ${L.pEq(ROB[7].sector_perm.p)})`,
  `Important features agree only weakly between stocks (rank correlation ${M[1].importance_consistency.mean_spearman.toFixed(2)} and ${M[7].importance_consistency.mean_spearman.toFixed(2)})`,
  "Most useful next-day inputs: price against its 20-day average, trading volume, latest daily return",
];
T(s, pts.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < pts.length - 1 } })),
  { x: 7.3, y: 1.6, w: 5.4, h: 4.6, fontSize: 16, paraSpaceAfter: 10 });
s.addNotes("Here I looked inside the average. Each bar is one stock: right of zero means my model beat the simple rule. Only Meezan Bank for one day passes the test, and that is one success in twenty-four checks, so I would confirm it on new data before believing it. Sector differences could be luck. The important features agree only weakly between stocks. I could have put only the green bar on a slide, but that would be cherry-picking.");

// Backtest -------------------------------------------------------------------
s = slide("CONTENT", "Results");
s.addText("Accuracy is not profit: trading costs erase the gain", { placeholder: "title" });
const rates = ["0.0", "0.0005", "0.001", "0.0015", "0.0025"];
s.addChart(pres.charts.LINE, [["model", "Follow my model"], ["persistence", "Repeat the last move"], ["buy_hold", "Buy and hold"]].map(([k, name]) =>
  ({ name, labels: rates.map(r => (r * 100).toFixed(2) + "%"), values: rates.map(r => BT.by_cost[r][k].annual * 100) })),
  { x: 0.6, y: 1.4, w: 7.5, h: 5.2, chartColors: [C.accent1, C.accent2, C.accent4], lineSize: 3, showLegend: true, legendPos: "b", legendFontSize: 13, legendFontFace: "+mn-lt",
    showTitle: true, title: "Return per year (%) by cost of each trade", titleFontSize: 14, titleFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", catAxisLabelFontFace: "+mn-lt", valGridLine: { color: "E3E9E6", size: 0.75 }, catGridLine: { style: "none" } });
card(s, 8.4, 1.6, 4.3, 2.3);
T(s, `${BT.model_trades_per_year.toFixed(0)} trades`, { x: 8.6, y: 1.75, w: 3.9, h: 0.9, fontSize: 40, bold: true, fontFace: "Cambria", color: C.accent3 });
T(s, "per stock, per year, to follow the model. Each one costs money.", { x: 8.6, y: 2.75, w: 3.9, h: 1.0, fontSize: 16 });
T(s, `At 0.15% per trade the model earns ${(BT.by_cost["0.0015"].model.annual * 100).toFixed(0)}% a year and simply holding earns ${(BT.by_cost["0.0015"].buy_hold.annual * 100).toFixed(0)}%.`, { x: 8.4, y: 4.2, w: 4.3, h: 1.1, fontSize: 16, bold: true, color: C.text2 });
T(s, "Past results for companies that survived, so every line looks better than reality.", { x: 8.4, y: 5.5, w: 4.3, h: 0.9, fontSize: 14, italic: true, color: C.accent4 });
s.addNotes(`Next I asked: would it have made money? With free trading, following my model gave about ${(BT.by_cost["0.0"].model.annual * 100).toFixed(0)} percent a year, against ${(BT.by_cost["0.0"].buy_hold.annual * 100).toFixed(0)} for simply holding. That looks good, but it is not statistically significant, and it needs about ${BT.model_trades_per_year.toFixed(0)} trades a year in each stock. Once each trade costs fifteen hundredths of a percent, the model falls far behind. Showing only the free-trading result would have been misleading.`);

// 9. Audit -------------------------------------------------------------------
s = slide("CONTENT", "Professional practice");
s.addText("I audited my own first version and fixed four faults", { placeholder: "title" });
const faults = [["Test too small", "56.3% came from one stock and 206 test rows: the true value could be 49% to 63%", "12 stocks, 39,000+ tests"],
                ["Tuned on the test", "The threshold was chosen on the same rows used for scoring", "Fixed at 0.5 beforehand"],
                ["Below baseline", "Old 7-day: 47.5% vs 52.9%. Old 90-day: 59.7% vs 64.9%", "90-day removed, 7-day rebuilt"],
                ["Units error", "Baseline stored as %, accuracy as a fraction: multiplied by 100 twice", "One consistent format"]];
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
s.addNotes("Before the final evaluation I audited my own first version. It reported 56 percent, but on one stock and only 206 rows, so the real value could be anywhere from 49 to 63 percent. The threshold had been chosen on the test rows. Two forecasts were worse than their baselines. And there was a units error, the same kind of mistake that destroyed the Mars Climate Orbiter from Lecture 1. Each one is fixed and written in the decision log.");

// 10. Course mapping -----------------------------------------------------------
s = slide("CONTENT", "Professional practice");
s.addText("What the course teaches, and the proof in my project", { placeholder: "title" });
const course = [["Competence", "I use only methods I can explain. The LSTM was dropped"],
                ["Confidentiality", "Public prices only. No personal data at any step"],
                ["Intellectual property", "Sources cited, MIT licence, price data not republished"],
                ["Computer misuse", "No bypassed logins or limits, slow request rate"],
                ["Software process", "Requirements, design, 34 automated tests, monitoring plan"],
                ["Software = more than code", "Program, settings, system docs and a user guide"],
                ["Warranty and liability", "Licensed \"as is\", but limits are shown to every user"],
                ["Ethical dilemma", "BUY/SELL arrows looked good but could cost people money. I removed them"]];
course.forEach(([a, b], i) => {
  const x = 0.6 + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 1.35;
  card(s, x, y, 5.95, 1.2);
  circleNum(s, x + 0.2, y + 0.32, i + 1);
  T(s, a, { x: x + 0.95, y: y + 0.13, w: 4.8, h: 0.35, bold: true, fontSize: 16, color: C.text2 });
  T(s, b, { x: x + 0.95, y: y + 0.5, w: 4.8, h: 0.62, fontSize: 14 });
});
s.addNotes("This slide links the course to my project. The first four are the areas of professional responsibility: competence, confidentiality, intellectual property and computer misuse. Then the software process, the idea that software is more than code, and liability. The one I learned most from is the ethical dilemma. My first version had big BUY and SELL arrows. They looked impressive. But I had no evidence that they worked, and a person could lose money following them. So I asked the question from the lecture, who is affected, and I removed them.");

// 10. Dashboard ----------------------------------------------------------------
s = slide("CONTENT", "Professional practice");
s.addText("The dashboard shows the track record next to every forecast", { placeholder: "title" });
if (fs.existsSync(SHOT)) img(s, SHOT, 0.6, 1.35, 7.4);
else { card(s, 0.6, 1.35, 7.4, 4.6); T(s, "[Screenshot of the dashboard]", { x: 0.6, y: 3.4, w: 7.4, h: 0.5, align: "center" }); }
const dash = ["Home page with the headline results", "Stock analysis with reasons and a PDF report", "Market overview of all 12 stocks", "Comparison of risk and correlation",
              "Backtest with a trading-cost slider", "A game: can you beat the market?", "Track record of every prediction", "Results, tuning experiment and ethics", "Works offline, and says so"];
T(s, dash.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < dash.length - 1 } })),
  { x: 8.4, y: 1.5, w: 4.3, h: 4.8, fontSize: 16, paraSpaceAfter: 10 });
s.addNotes("[SWITCH TO THE APP: about 90 seconds] This is the dashboard. The home page shows my headline results first. I choose a stock and the forecast appears. It shows a probability, never an instruction to buy or sell. Under each prediction is its own track record, and this orange badge: not shown to beat a simple rule, so the card stays grey. The Why tab shows which indicators pushed the prediction up or down. Next, the Backtest page: I drag the cost slider, and the profit disappears. [Optional: ask the class to guess one round of the game.] [RETURN TO SLIDES]");

// 11. Conclusion ----------------------------------------------------------------
s = slide("DARK", "Conclusion");
s.addText("The evaluation decides whether a prediction can be trusted", { placeholder: "title" });
s.addText([
  { text: `Result: ${pct(WF(1).accuracy)} for one day, ${pct(WF(7).accuracy)} for seven days. No reliable gain over a one-line rule`, options: { bullet: true, breakLine: true } },
  { text: "Lesson: changing the test moved accuracy more than changing the model", options: { bullet: true, breakLine: true } },
  { text: "Limits: one free data source, only surviving companies, an assumed trading cost", options: { bullet: true, breakLine: true } },
  { text: "Next: news and economic data, delisted companies, one quarter of live monitoring", options: { bullet: true } },
], { placeholder: "body", fontSize: 18 });
s.addNotes("To conclude. My model reached 52 percent for one day and 50 percent for seven days, with no reliable gain over a one-line rule. What surprised me most is that changing the test moved the accuracy more than changing the model ever did. My limits are one free data source, only companies that still exist, and a trading cost that I assumed. I know 52 percent is not an exciting number, but it is the one that held up when I tested it properly. Thank you, and I am happy to take questions.");

// Backup slides for questions ---------------------------------------------------
s = slide("CONTENT", "Backup");
s.addText("Backup: why did 56% become 52%?", { placeholder: "title" });
s.addTable([["", "First version", "Final version"], ["Stocks", "1 (OGDC)", "12, in 5 sectors"], ["Test predictions", "206", WF(1).test_rows.toLocaleString("en-US")],
  ["Accuracy", "56.3%", pct(WF(1).accuracy)], ["95% interval", "about 49.5% to 63.1%", `${pp(WF(1).acc_ci[0])}% to ${pp(WF(1).acc_ci[1])}%`],
  ["Decision threshold", "Chosen on the test rows", "Fixed at 0.5"], ["Predicts", "5 days ahead", "1 and 7 days ahead"]].map((r, i) => r.map((c, j) => ({ text: c,
    options: { bold: i === 0 || j === 0, color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? C.accent1 : i % 2 ? C.background2 : C.background1 } } }))),
  { x: 0.6, y: 1.5, w: 12.1, colW: [3.3, 4.4, 4.4], rowH: 0.55, fontSize: 16, valign: "middle", border: { type: "none" } });
T(s, "The two figures are not a fair comparison: the target is different too. The old interval is so wide that it includes 52%, and even 50%.",
  { x: 0.6, y: 5.8, w: 12.1, h: 0.8, fontSize: 16, italic: true, color: C.text2 });
s.addNotes("Use only if asked. The old 56 percent was not stronger evidence. It was a small test on one stock, with the threshold picked on the test rows.");

s = slide("CONTENT", "Backup");
s.addText("Backup: why a block bootstrap and not McNemar's test?", { placeholder: "title" });
[["The problem", "McNemar's test assumes every prediction is independent. Mine are not: 12 stocks move together, and neighbouring 7-day labels share 6 days."],
 ["What went wrong", `McNemar called the 7-day model "significantly worse" (${L.pEq(WF(7).mcnemar_vs_baseline.p_value)}). That was false certainty.`],
 ["The fix", `Resample whole 60-day blocks, so related days stay together. The result becomes ${L.pEq(WF(7).paired_vs_baseline.p_value)}: no clear difference.`]].forEach(([a, b], i) => {
  const y = 1.5 + i * 1.7;
  card(s, 0.6, y, 12.1, 1.45);
  circleNum(s, 0.85, y + 0.45, i + 1);
  T(s, a, { x: 1.7, y, w: 2.6, h: 1.45, bold: true, fontSize: 18, color: C.text2, valign: "middle" });
  T(s, b, { x: 4.4, y, w: 8.0, h: 1.45, fontSize: 16, valign: "middle" });
});
s.addNotes("Use only if asked about statistics. I found and corrected this myself: see entry 16 in the decision log.");

s = slide("CONTENT", "Backup");
s.addText("Backup: can better training make it accurate?", { placeholder: "title" });
s.addTable([["Next day, 2020 to 2026", "Accuracy", "Against current model"],
  ["Tuned Random Forest + market features", "53.2%", "+0.7 points, p = 0.18"],
  ["LSTM neural network + market features", "52.0%", "-0.5 points, p = 0.29"],
  ["Current project model", "52.5%", "-"],
  ["Repeat the last move", "51.8%", "-0.7 points"]].map((r, i) => r.map((c, j) => ({ text: c,
    options: { bold: i === 0 || (i === 1 && j === 1), color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? C.accent1 : i % 2 ? C.background2 : C.background1 } } }))),
  { x: 0.6, y: 1.5, w: 12.1, colW: [5.6, 2.2, 4.3], rowH: 0.55, fontSize: 16, valign: "middle", border: { type: "none" } });
s.addText([
  { text: "42 settings per horizon, chosen on 2010 to 2019 only, tested once on 2020 to 2026", options: { bullet: true, breakLine: true } },
  { text: "Small gain, not proven (p = 0.18). After 0.15% costs: 20% a year against 30% for holding", options: { bullet: true, breakLine: true } },
  { text: "7 days: no gain. So the app keeps its model (decision log, entry 24)", options: { bullet: true } },
], { x: 0.6, y: 4.6, w: 12.1, h: 1.9, fontSize: 16, color: C.text1, isTextBox: true, paraSpaceAfter: 6 });
s.addNotes("Use only if asked whether the model could be made more accurate. I tuned 42 settings per horizon, including an LSTM and market-wide features, choosing only on 2010 to 2019 and testing once on 2020 to 2026. The best next-day model reached 53.2 percent, but the gain over my current model could be luck, and after trading costs it still loses to holding the shares. So I kept the current model.");

s = slide("CONTENT", "Backup");
s.addText("Backup: what is the correctness rate?", { placeholder: "title" });
s.addTable([["Next-day predictions, 2013 to 2026", "Model right", "Simple rule"],
  ["All 39,174 tested predictions", "51.8%", "52.3%"],
  ["Least confident fifth", "50.4%", "51.4%"],
  ["Most confident fifth", "53.4%", "52.8%"],
  ["Only confident days, 2020 to 2026 (fair test)", "53.3%", "52.4%"]].map((r, i) => r.map((c, j) => ({ text: c,
    options: { bold: i === 0 || (i === 3 && j === 1), color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? C.accent1 : i % 2 ? C.background2 : C.background1 } } }))),
  { x: 0.6, y: 1.5, w: 12.1, colW: [6.5, 2.8, 2.8], rowH: 0.55, fontSize: 16, valign: "middle", border: { type: "none" } });
s.addText([
  { text: "More confident predictions are right more often, and each forecast card now says so", options: { bullet: true, breakLine: true } },
  { text: "Fair test: cut-off chosen on 2013 to 2019, used on 2020 to 2026. p = 0.016, but 0.064 after correcting for 4 tests", options: { bullet: true, breakLine: true } },
  { text: "Promising, not proven. 7 days: confidence does not help (decision log, entry 25)", options: { bullet: true } },
], { x: 0.6, y: 4.6, w: 12.1, h: 1.9, fontSize: 16, color: C.text1, isTextBox: true, paraSpaceAfter: 6 });
s.addNotes("Use if asked how accurate the predictions really are, or how to improve them. Every one of 39,174 next-day predictions was checked. Overall it was right 51.8 percent of the time. When it was most confident it was right 53.4 percent. To test this fairly I chose the confidence cut-off on 2013 to 2019 and used it unchanged on 2020 to 2026: 53.3 percent against 52.4 percent for the simple rule. After correcting for the four tests I ran, that could still be luck, so I show it to users but I do not claim it.");

// ------------------------------------------------------------------------------
const out = path.join(L.ROOT, "report", "PSX_Insight_Presentation.pptx");
pres.writeFile({ fileName: out }).then(async () => { await applyTheme(out, THEME); console.log("Wrote", out); });
