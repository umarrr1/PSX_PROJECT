// Build the SHORT presentation (7 slides, about 5 minutes) for a solo talk with little time.
//   node report/build_slides_short.js
// Same numbers and style as build_slides.js (the full 10-minute deck).
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const L = require("./lib");
const { meta, csv, pct, pp } = L;
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const M = { 1: meta(1), 7: meta(7) };
const WF = h => M[h].walk_forward;
const ROB = JSON.parse(fs.readFileSync(path.join(L.REP, "robust.json"), "utf8"));
const BT = JSON.parse(fs.readFileSync(path.join(L.REP, "backtest.json"), "utf8"));
const sgn = x => `${x < 0 ? "−" : "+"}${Math.abs(x * 100).toFixed(1)}`;
const FIG = path.join(L.REP, "figures", "report");
const SHOT = path.join(L.ROOT, "docs", "screenshots", "stock_analysis.png");
const yr = (c, k) => (BT.by_cost[c][k].annual * 100).toFixed(0);

const THEME = {
  name: "PSX Insight", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1B2A24", lt1: "FFFFFF", dk2: "0B3D2E", lt2: "EEF3F0",
            accent1: "0B6E4F", accent2: "D4A017", accent3: "C0392B", accent4: "6B7C75",
            accent5: "2E7D32", accent6: "1F4E9C", hlink: "1F4E9C", folHlink: "6B7C75" },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "PSX Insight (short)";
pres.author = "Umar Qasim";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: "DARK", background: { color: HEX.dk2 }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.9, w: 11.7, h: 1.6, fontSize: 48, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
  { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.7, w: 11.7, h: 2.6, fontSize: 20, color: "D9E6DF", valign: "top", margin: 0 }, text: "" } },
]});
pres.defineSlideMaster({ title: "CONTENT", background: { color: HEX.lt1 }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 30, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
  { text: { text: "PSX Insight · Umar Qasim · Professional Practices (Data Science)", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: HEX.accent4 } } },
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
function bigStat(s, x, y, w, h, value, label, color = C.accent1) {
  card(s, x, y, w, h);
  T(s, value, { x: x + 0.25, y: y + 0.2, w: w - 0.5, h: 0.9, fontSize: 40, bold: true, fontFace: "Cambria", color });
  T(s, label, { x: x + 0.25, y: y + 1.1, w: w - 0.5, h: h - 1.2, fontSize: 15 });
}

// 1. Title -------------------------------------------------------------------
let s = slide("DARK", "Talk");
s.addText("PSX Insight", { placeholder: "title" });
s.addText([
  { text: "Can past prices predict whether a PSX share goes up tomorrow, and can we trust the answer?", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 10 } },
  { text: "Umar Qasim · Roll No. 100 · Professional Practices (Data Science) · Sir Arbab Waseem Abbas · IMS Peshawar", options: { fontSize: 14 } },
], { placeholder: "body" });
s.addNotes("[About 20 seconds] Assalam-o-Alaikum. I'm Umar Qasim, and my project is PSX Insight. It predicts whether a Pakistan Stock Exchange share will close higher after one day and after seven days. My first version said 56 percent accuracy, and the real question of this project became: can we trust that number?");

// 2. Problem and data ------------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("The question: is the accuracy real?", { placeholder: "title" });
card(s, 0.6, 1.45, 6.3, 4.9);
T(s, "My first version", { x: 0.9, y: 1.65, w: 5.8, h: 0.4, bold: true, fontSize: 18, color: C.accent3 });
T(s, "56.3%", { x: 0.9, y: 2.05, w: 5.8, h: 0.9, bold: true, fontSize: 44, fontFace: "Cambria", color: C.accent3 });
T(s, [
  { text: "Tested on 1 stock and only 206 days", options: { bullet: true, breakLine: true } },
  { text: "Decision threshold picked using the test data", options: { bullet: true, breakLine: true } },
  { text: "No simple rule to compare against", options: { bullet: true, breakLine: true } },
  { text: "A units mistake (% multiplied by 100 twice)", options: { bullet: true } },
], { x: 0.9, y: 3.1, w: 5.8, h: 2.2, fontSize: 16, paraSpaceAfter: 8 });
T(s, "These are the same mistakes many stock-prediction studies make.", { x: 0.9, y: 5.45, w: 5.8, h: 0.7, fontSize: 14, italic: true, color: C.accent4 });
const stats = [["12", "KSE-100 stocks in 5 sectors"], ["2010–2026", "daily prices, Yahoo Finance"],
               [WF(1).test_rows.toLocaleString("en-US"), "predictions tested on unseen days"], ["17", "inputs from past prices (RSI, MACD, returns...)"]];
stats.forEach(([n, l], i) => {
  const x = 7.3 + (i % 2) * 2.75, y = 1.45 + Math.floor(i / 2) * 2.5;
  card(s, x, y, 2.55, 2.35);
  T(s, n, { x, y: y + 0.3, w: 2.55, h: 0.9, align: "center", bold: true, fontSize: n.length > 6 ? 28 : 40, color: C.accent1, fontFace: "Cambria", valign: "middle" });
  T(s, l, { x: x + 0.15, y: y + 1.3, w: 2.25, h: 0.9, align: "center", fontSize: 14 });
});
s.addNotes("[About 40 seconds] When I checked my first version, the 56 percent had four problems. It was tested on one stock and only 206 days, so the real value could be anywhere from 49 to 63 percent. The threshold was picked using the test data. There was no simple rule to compare against. And there was a units mistake, like the Mars Climate Orbiter from Lecture 1. So I rebuilt it: 12 stocks in 5 sectors, 2010 to 2026, and over 39,000 predictions, all made on days the model had never seen.");

// 3. Method --------------------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("How I tested it: never let the model see the future", { placeholder: "title" });
for (let k = 0; k < 4; k++) {
  const y = 1.6 + k * 0.8, trainW = 4.0 + k * 1.6;
  s.addShape(pres.shapes.RECTANGLE, { x: 0.9, y, w: trainW, h: 0.55, fill: { color: C.accent1 }, line: { color: C.accent1 } });
  s.addShape(pres.shapes.RECTANGLE, { x: 1.25 + trainW, y, w: 1.5, h: 0.55, fill: { color: C.accent2 }, line: { color: C.accent2 } });
  T(s, k === 0 ? "Train on the past" : "", { x: 1.0, y, w: 3, h: 0.55, color: C.background1, valign: "middle", fontSize: 14, bold: true });
  T(s, "Test", { x: 1.25 + trainW, y, w: 1.5, h: 0.55, align: "center", valign: "middle", fontSize: 14, bold: true });
}
T(s, "time →", { x: 10.8, y: 4.85, w: 1.5, h: 0.4, fontSize: 13, color: C.accent4 });
const how = [["Walk forward", "Train on earlier days, test on the next 3 months, repeat. Like using it in real life."],
             ["Compare with a simple rule", "e.g. \"repeat yesterday's move\". If the model can't beat it, it adds nothing."],
             ["Explain every prediction", "3 simple models vote together; the app shows which inputs pushed it up or down."]];
how.forEach(([a, b], i) => {
  card(s, 0.6 + i * 4.1, 5.35, 3.85, 1.45);
  T(s, a, { x: 0.8 + i * 4.1, y: 5.45, w: 3.5, h: 0.4, bold: true, fontSize: 16, color: C.text2 });
  T(s, b, { x: 0.8 + i * 4.1, y: 5.85, w: 3.5, h: 0.9, fontSize: 13 });
});
s.addNotes("[About 40 seconds] The most important choice is how to test. I use walk-forward testing: the model trains only on earlier days, is tested on the next three months, then moves forward and repeats, just like using it in real life. Every result is compared with a simple rule, like repeating yesterday's move, because if a model can't beat that, it adds nothing. The model is three simple models voting together, so every prediction can be explained.");

// 4. Results ------------------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("Results: about as good as a one-line rule", { placeholder: "title" });
const gap7 = ROB[7].random_split.same_rows_gap.diff;
bigStat(s, 0.6, 1.45, 3.9, 2.45, pct(WF(1).accuracy), `right for the next day. The simple rule: ${pct(WF(1).baseline_accuracy)} (p = ${WF(1).paired_vs_baseline.p_value.toFixed(2)}, no real difference)`);
bigStat(s, 4.7, 1.45, 3.9, 2.45, pct(WF(7).accuracy), `right for 7 days, a coin flip. The simple rule: ${pct(WF(7).baseline_accuracy)}`);
bigStat(s, 8.8, 1.45, 3.9, 2.45, `${sgn(gap7)} pts`, `fake accuracy at 7 days if I had split the data randomly instead of by date (next day: ${sgn(ROB[1].random_split.same_rows_gap.diff)})`, C.accent3);
bigStat(s, 0.6, 4.1, 3.9, 2.45, `${yr("0.0015", "model")}% / yr`, `following the model after 0.15% trading costs. Just holding the shares: ${yr("0.0015", "buy_hold")}% / yr`, C.accent3);
bigStat(s, 4.7, 4.1, 3.9, 2.45, "53.4%", "right when the model was most confident (top fifth). Least confident: 50.4%");
card(s, 8.8, 4.1, 3.9, 2.45, C.accent1);
T(s, "Past prices hold only a tiny signal, as market-efficiency theory predicts (Fama, 1970). How you test matters more than which model you use.",
  { x: 9.05, y: 4.3, w: 3.4, h: 2.1, fontSize: 15, bold: true, color: C.background1, valign: "middle" });
s.addNotes(`[About 60 seconds] Here are the results. For the next day the model was right ${pct(WF(1).accuracy)} of the time; simply repeating yesterday's move got ${pct(WF(1).baseline_accuracy)}, and the difference is not significant. For seven days it's ${pct(WF(7).accuracy)}, a coin flip. If I had split the data randomly, like many studies do, I would have reported about ${(gap7 * 100).toFixed(0)} points more, which is fake accuracy. After trading costs, following the model earns ${yr("0.0015", "model")} percent a year against ${yr("0.0015", "buy_hold")} for just holding. One useful finding: when the model is more confident, it is right more often, 53.4 percent, and the app now shows that. So my main lesson: how you test matters more than which model you choose.`);

// 5. Professional practice --------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("Professional practice at every step", { placeholder: "title" });
const pp6 = [
  ["Legal and privacy", "Public prices only, no personal data. Yahoo's terms respected: raw data not republished. No bypassed limits (PECA 2016)."],
  ["Data integrity", "7 written cleaning rules, every change counted. Found and fixed 15 share-split errors (fake +396% jumps)."],
  ["No confirmation bias", "Research questions fixed before testing. Bad results reported, not hidden."],
  ["Ethical dilemma", "My first app showed BUY/SELL arrows. No evidence they worked, and people could lose money, so I removed them."],
  ["Truthful communication", "Every forecast shows its tested accuracy and the simple rule. Grey card when it hasn't beaten the rule."],
  ["Accountability", "Versioned models, every prediction logged and checked later, 34 automated tests, decision log, user guide."],
];
pp6.forEach(([a, b], i) => {
  const x = 0.6 + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 1.8;
  card(s, x, y, 5.95, 1.6);
  circleNum(s, x + 0.2, y + 0.5, i + 1);
  T(s, a, { x: x + 0.95, y: y + 0.15, w: 4.8, h: 0.4, bold: true, fontSize: 17, color: C.text2 });
  T(s, b, { x: x + 0.95, y: y + 0.55, w: 4.8, h: 0.95, fontSize: 14 });
});
s.addNotes("[About 50 seconds] Professional practice is built into each step. Only public data, no personal data, and I respected the data provider's terms. Seven written cleaning rules, and I found and fixed fifteen share-split errors. My research questions were fixed before testing, so I couldn't bend them to fit the results. The ethical dilemma: my first app had BUY and SELL arrows. They looked impressive, but I had no evidence they worked and someone could lose money, so I removed them. Every forecast shows its real track record, and everything is versioned, logged and tested.");

// 6. Demo -------------------------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("Live demo: the PSX Insight dashboard", { placeholder: "title" });
img(s, SHOT, 0.6, 1.4, 7.6);
const demo = [["Stock analysis", "Chance of a rise, never buy/sell. Its tested accuracy and the simple rule, side by side."],
              ["Why tab", "Which inputs pushed the forecast up or down."],
              ["Backtest", "Drag the trading-cost slider: the profit disappears."]];
demo.forEach(([a, b], i) => {
  const y = 1.5 + i * 1.65;
  circleNum(s, 8.6, y, i + 1, C.accent2);
  T(s, a, { x: 9.35, y, w: 3.4, h: 0.4, bold: true, fontSize: 17, color: C.text2 });
  T(s, b, { x: 9.35, y: y + 0.45, w: 3.4, h: 1.0, fontSize: 14 });
});
T(s, "9 pages in total, including a market overview, risk comparison, the track record of every prediction, and a game.",
  { x: 8.6, y: 6.05, w: 4.1, h: 0.8, fontSize: 13, italic: true, color: C.accent4 });
s.addNotes("[About 60 seconds, SWITCH TO THE APP] This is the dashboard. I choose a stock, OGDC. It gives a chance of a rise, never an instruction to buy or sell. Next to it is how accurate it was in testing, and the simple rule. The card is grey with an orange badge, because it hasn't beaten the rule, and it tells the user that. The Why tab shows which inputs pushed it. On the Backtest page I drag the cost slider, and the profit disappears. [If the app fails, just talk over this screenshot.] [RETURN TO SLIDES]");

// 7. Conclusion ----------------------------------------------------------------------
s = slide("DARK", "Talk");
s.addText("What I learned", { placeholder: "title" });
s.addText([
  { text: `The model is right ${pct(WF(1).accuracy)} for one day: no better than a one-line rule`, options: { bullet: true, breakLine: true } },
  { text: "Testing the wrong way would have made it look much better than it is", options: { bullet: true, breakLine: true } },
  { text: "Showing the real number is the professional choice, because people could trade on it", options: { bullet: true, breakLine: true } },
  { text: "Next: news and economic data, and a few months of live predictions", options: { bullet: true, breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 10 } },
  { text: "Thank you. Questions?", options: { bold: true, fontSize: 26, color: "FFFFFF" } },
], { placeholder: "body", fontSize: 20, paraSpaceAfter: 6 });
s.addNotes("[About 20 seconds] To finish: my model is right about 52 percent for one day, no better than a one-line rule. Testing the wrong way would have made it look much better. I know 52 percent isn't exciting, but it's the number that held up, and since people could trade on it, showing the real number is the professional choice. Thank you, I'm happy to take questions.");

// Backups (only if asked) ---------------------------------------------------------------
s = slide("CONTENT", "Backup");
s.addText("Backup: why did 56% become 52%?", { placeholder: "title" });
s.addTable([["", "First version", "Final version"], ["Stocks", "1 (OGDC)", "12, in 5 sectors"], ["Test predictions", "206", WF(1).test_rows.toLocaleString("en-US")],
  ["Accuracy", "56.3%", pct(WF(1).accuracy)], ["95% interval", "about 49.5% to 63.1%", `${pp(WF(1).acc_ci[0])}% to ${pp(WF(1).acc_ci[1])}%`],
  ["Decision threshold", "Chosen on the test rows", "Fixed at 0.5"], ["Predicts", "5 days ahead", "1 and 7 days ahead"]].map((r, i) => r.map((c, j) => ({ text: c,
    options: { bold: i === 0 || j === 0, color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? C.accent1 : i % 2 ? C.background2 : C.background1 } } }))),
  { x: 0.6, y: 1.5, w: 12.1, colW: [3.3, 4.4, 4.4], rowH: 0.55, fontSize: 16, valign: "middle", border: { type: "none" } });
T(s, "The old interval is so wide that it includes 52%, and even 50%. The old figure was never stronger evidence.",
  { x: 0.6, y: 5.8, w: 12.1, h: 0.8, fontSize: 16, italic: true, color: C.text2 });
s.addNotes("Use only if asked. The old 56 percent was a small test on one stock, with the threshold picked on the test rows, so it was never stronger evidence.");

s = slide("CONTENT", "Backup");
s.addText("Backup: the leakage experiment", { placeholder: "title" });
const leak = h => csv(`leakage_h${h}.csv`);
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
T(s, "Same model, same data. Only the test changed. A random split lets the model see days right next to the test day, so it nearly knows the answer.",
  { x: 8.4, y: 1.8, w: 4.3, h: 2.5, fontSize: 17, color: C.text2 });
s.addNotes("Use only if asked about leakage. I made the common mistakes on purpose to measure the damage. Nothing about the model changed, only how it was tested.");

const out = path.join(L.ROOT, "report", "PSX_Insight_Presentation_Short.pptx");
pres.writeFile({ fileName: out }).then(async () => { await applyTheme(out, THEME); console.log("Wrote", out); });
