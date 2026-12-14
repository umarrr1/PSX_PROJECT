// Build the SHORT presentation (9 slides, about 6 minutes) for a solo talk with little time.
// Same order as the full deck, with each pair of slides merged and simpler wording.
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
  { text: "Predicting if a Pakistan Stock Exchange share will go up, and checking if we can trust it", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 10 } },
  { text: "Umar Qasim · Roll No. 100 · Professional Practices (Data Science) · Sir Arbab Waseem Abbas · IMS Peshawar", options: { fontSize: 14 } },
], { placeholder: "body" });
s.addNotes("[20 sec] Assalam-o-Alaikum. I am Umar Qasim. My project is PSX Insight. It predicts if a PSX share will go up after one day and after seven days. My first version said 56 percent. In this project I checked if that number was real.");

// 2. Problem and questions ------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("The problem and my questions", { placeholder: "title" });
card(s, 0.6, 1.45, 5.9, 4.3);
T(s, "Common mistakes in stock prediction", { x: 0.85, y: 1.6, w: 5.5, h: 0.45, bold: true, fontSize: 18, color: C.accent3 });
["Testing on only one stock", "Mixing future days into training", "No simple rule to compare with", "Showing profit, not risk"].forEach((t, i) => {
  circleNum(s, 0.85, 2.25 + i * 0.85, i + 1, C.accent3);
  T(s, t, { x: 1.6, y: 2.25 + i * 0.85, w: 4.7, h: 0.55, fontSize: 17, valign: "middle" });
});
card(s, 6.8, 1.45, 5.9, 4.3);
T(s, "My four questions", { x: 7.05, y: 1.6, w: 5.5, h: 0.45, bold: true, fontSize: 18, color: C.accent1 });
["Can the model beat a simple rule?", "How much do testing mistakes add?", "Which inputs matter?", "Is any stock or sector easier?"].forEach((t, i) => {
  circleNum(s, 7.05, 2.25 + i * 0.85, i + 1);
  T(s, t, { x: 7.8, y: 2.25 + i * 0.85, w: 4.7, h: 0.55, fontSize: 17, valign: "middle" });
});
const facts = ["12 stocks, 5 sectors", "Daily prices 2010–2026", `${WF(1).test_rows.toLocaleString("en-US")} test predictions`, "17 inputs from past prices"];
facts.forEach((t, i) => {
  card(s, 0.6 + i * 3.05, 6.0, 2.85, 0.75, C.accent1);
  T(s, t, { x: 0.6 + i * 3.05, y: 6.0, w: 2.85, h: 0.75, fontSize: 15, bold: true, color: C.background1, align: "center", valign: "middle" });
});
s.addNotes("[40 sec] Many stock prediction projects make these mistakes. They test on one stock, they mix future days into training, they have no simple rule to compare with, and they only show profit. My first version had some of these too. So I asked four questions, and I fixed them before testing. I used 12 stocks from 5 sectors, with daily prices from 2010 to 2026.");

// 3. Method ----------------------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("How I built and tested it", { placeholder: "title" });
const steps = [["Collect", "Public prices only, no personal data"], ["Clean", "7 written rules, every change logged"],
               ["Model", "3 simple models vote together"], ["Test", "Only on days the model never saw"], ["Show", "Every forecast with its real accuracy"]];
steps.forEach(([a, b], i) => {
  const x = 0.6 + i * 2.45;
  card(s, x, 1.45, 2.25, 1.75);
  T(s, a, { x: x + 0.1, y: 1.55, w: 2.05, h: 0.5, bold: true, fontSize: 19, color: C.accent1, align: "center" });
  T(s, b, { x: x + 0.1, y: 2.1, w: 2.05, h: 1.0, fontSize: 14, align: "center" });
  if (i < 4) T(s, "→", { x: x + 2.24, y: 2.0, w: 0.25, h: 0.5, fontSize: 18, color: C.accent4 });
});
T(s, "Walk-forward testing", { x: 0.6, y: 3.55, w: 6, h: 0.45, bold: true, fontSize: 18, color: C.text2 });
for (let k = 0; k < 3; k++) {
  const y = 4.1 + k * 0.7, trainW = 3.0 + k * 1.5;
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y, w: trainW, h: 0.5, fill: { color: C.accent1 }, line: { color: C.accent1 } });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.75 + trainW, y, w: 1.3, h: 0.5, fill: { color: C.accent2 }, line: { color: C.accent2 } });
  T(s, k === 0 ? "Train (past)" : "", { x: 0.7, y, w: 2.5, h: 0.5, color: C.background1, valign: "middle", fontSize: 13, bold: true });
  T(s, "Test", { x: 0.75 + trainW, y, w: 1.3, h: 0.5, align: "center", valign: "middle", fontSize: 13, bold: true });
}
T(s, "time →", { x: 6.4, y: 6.2, w: 1.2, h: 0.35, fontSize: 12, color: C.accent4 });
card(s, 8.3, 3.55, 4.4, 3.0);
T(s, [
  { text: "Train on the past, test on the next 3 months, then move forward", options: { bullet: true, breakLine: true } },
  { text: "Like using it in real life", options: { bullet: true, breakLine: true } },
  { text: "Always compare with a simple rule: \"repeat yesterday's move\"", options: { bullet: true } },
], { x: 8.55, y: 3.75, w: 4.0, h: 2.7, fontSize: 16, paraSpaceAfter: 8 });
s.addNotes("[45 sec] These are my five steps. I used only public prices. I cleaned them with seven written rules and logged every change. Three simple models vote together. The most important part is testing. I train only on the past and test on the next three months, then move forward. This is like using it in real life. I always compare with a simple rule: repeat yesterday's move.");

// 4. Results: accuracy -------------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("Results: no better than a simple rule", { placeholder: "title" });
const gap7 = ROB[7].random_split.same_rows_gap.diff;
bigStat(s, 0.6, 1.45, 3.6, 2.4, pct(WF(1).accuracy), `right for the next day. Simple rule: ${pct(WF(1).baseline_accuracy)}`);
bigStat(s, 0.6, 4.05, 3.6, 2.4, pct(WF(7).accuracy), `right for 7 days, like a coin flip. Simple rule: ${pct(WF(7).baseline_accuracy)}`);
const leak = h => csv(`leakage_h${h}.csv`);
const labels = ["Random split (wrong)", "Tuned on test (wrong)", "Walk-forward (correct)"];
s.addChart(pres.charts.BAR, [
  { name: "Next day", labels, values: leak(1).map(r => +(r.accuracy * 100).toFixed(1)) },
  { name: "7 days", labels, values: leak(7).map(r => +(r.accuracy * 100).toFixed(1)) },
], { x: 4.5, y: 1.4, w: 5.3, h: 5.1, barDir: "bar", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent2],
     showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0\"%\"", dataLabelFontSize: 12, dataLabelFontFace: "+mn-lt",
     catAxisLabelFontSize: 12, catAxisLabelFontFace: "+mn-lt", catAxisLabelColor: HEX.dk1, valAxisHidden: true,
     valAxisMinVal: 45, valGridLine: { style: "none" }, catGridLine: { style: "none" },
     showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt",
     showTitle: true, title: "Same model, only the test changes", titleFontSize: 14, titleFontFace: "+mn-lt", titleColor: HEX.dk1 });
card(s, 10.1, 1.45, 2.6, 5.0, C.accent1);
T(s, `${sgn(gap7)}`, { x: 10.25, y: 1.7, w: 2.3, h: 0.9, fontSize: 40, bold: true, fontFace: "Cambria", color: C.background1, align: "center" });
T(s, "fake points at 7 days from testing the wrong way", { x: 10.3, y: 2.7, w: 2.2, h: 1.3, fontSize: 15, color: C.background1, align: "center" });
T(s, "How you test matters more than the model", { x: 10.3, y: 4.4, w: 2.2, h: 1.8, fontSize: 16, bold: true, color: C.background1, align: "center" });
s.addNotes(`[50 sec] For the next day, my model was right ${pct(WF(1).accuracy)} of the time. The simple rule got ${pct(WF(1).baseline_accuracy)}. For seven days it was ${pct(WF(7).accuracy)}, like a coin flip. So the model is not better than a simple rule. On the right, I made the common mistakes on purpose. Same model, same data. Testing the wrong way gives about ${(gap7 * 100).toFixed(0)} fake points. So how you test matters more than the model.`);

// 5. Results: stocks and money ----------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("Results: stocks, sectors and money", { placeholder: "title" });
const sr = [["1 of 24", "Only one stock (MEBL, next day) beat the simple rule. Could be luck."],
            ["Sectors", "No sector was clearly easier to predict."],
            ["Inputs", "Most useful: price vs its 20-day average, volume, yesterday's return."]];
sr.forEach(([a, b], i) => {
  card(s, 0.6, 1.45 + i * 1.7, 6.0, 1.5);
  T(s, a, { x: 0.85, y: 1.45 + i * 1.7, w: 1.9, h: 1.5, fontSize: 24, bold: true, fontFace: "Cambria", color: C.accent1, valign: "middle" });
  T(s, b, { x: 2.8, y: 1.45 + i * 1.7, w: 3.6, h: 1.5, fontSize: 16, valign: "middle" });
});
card(s, 7.0, 1.45, 5.7, 4.9);
T(s, "Would it make money?", { x: 7.3, y: 1.65, w: 5.2, h: 0.45, bold: true, fontSize: 19, color: C.text2 });
T(s, `${yr("0.0015", "model")}%`, { x: 7.3, y: 2.25, w: 2.5, h: 0.9, fontSize: 44, bold: true, fontFace: "Cambria", color: C.accent3 });
T(s, "a year following the model", { x: 7.3, y: 3.15, w: 2.5, h: 0.7, fontSize: 15 });
T(s, `${yr("0.0015", "buy_hold")}%`, { x: 9.9, y: 2.25, w: 2.6, h: 0.9, fontSize: 44, bold: true, fontFace: "Cambria", color: C.accent1 });
T(s, "a year just holding the shares", { x: 9.9, y: 3.15, w: 2.6, h: 0.7, fontSize: 15 });
T(s, `The model trades about ${BT.model_trades_per_year.toFixed(0)} times a year per stock. At 0.15% per trade, the costs eat the gain.`,
  { x: 7.3, y: 4.3, w: 5.2, h: 1.6, fontSize: 16, italic: true, color: C.text2 });
s.addNotes(`[40 sec] I also looked inside the results. Only one stock, Meezan Bank, beat the simple rule, and that is one out of 24 checks, so it could be luck. No sector was easier. Then I asked: would it make money? The model trades about ${BT.model_trades_per_year.toFixed(0)} times a year in each stock. After trading costs it makes ${yr("0.0015", "model")} percent a year, but just holding the shares makes ${yr("0.0015", "buy_hold")} percent.`);

// 6. Checking my first version --------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("I checked my first version and fixed it", { placeholder: "title" });
const fixes = [["Tested on 1 stock, 206 days", "Now 12 stocks, 39,000+ tests"],
               ["Threshold picked using test data", "Fixed at 0.5 before testing"],
               ["Two forecasts worse than a simple rule", "90-day removed, 7-day rebuilt"],
               ["Units mistake: % multiplied by 100 twice", "One consistent format"]];
T(s, "Problem in version 1", { x: 1.45, y: 1.35, w: 5, h: 0.4, bold: true, fontSize: 15, color: C.accent3 });
T(s, "What I did", { x: 7.65, y: 1.35, w: 5, h: 0.4, bold: true, fontSize: 15, color: C.accent1 });
fixes.forEach(([a, b], i) => {
  const y = 1.85 + i * 1.08;
  card(s, 0.6, y, 12.1, 0.9);
  circleNum(s, 0.8, y + 0.17, i + 1, C.accent3);
  T(s, a, { x: 1.45, y, w: 5.6, h: 0.9, fontSize: 17, valign: "middle" });
  T(s, "→  " + b, { x: 7.4, y, w: 5.2, h: 0.9, fontSize: 17, bold: true, color: C.accent1, valign: "middle" });
});
T(s, "The units mistake is like the Mars Climate Orbiter from Lecture 1, at a small scale.", { x: 0.6, y: 6.25, w: 12.1, h: 0.5, fontSize: 15, italic: true, color: C.accent4 });
s.addNotes("[35 sec] Before the final tests, I checked my own first version. It was tested on one stock and only 206 days. The threshold was picked using the test data. Two forecasts were worse than a simple rule. And there was a units mistake, like the Mars Climate Orbiter from Lecture 1. I fixed all four and wrote them in my decision log.");

// 7. Professional practices -------------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("Professional practices from the course", { placeholder: "title" });
const pp6 = [["Competence", "I only used methods I can explain"],
             ["Privacy and law", "Public prices only, no personal data, provider's terms respected"],
             ["Intellectual property", "Sources cited, MIT licence, data not republished"],
             ["Software process", "Requirements, design, 34 automated tests, user guide"],
             ["Ethical dilemma", "Removed BUY/SELL arrows: no evidence, people could lose money"],
             ["Truth and liability", "Every forecast shows its real accuracy and limits"]];
pp6.forEach(([a, b], i) => {
  const x = 0.6 + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 1.8;
  card(s, x, y, 5.95, 1.6);
  circleNum(s, x + 0.2, y + 0.5, i + 1);
  T(s, a, { x: x + 0.95, y: y + 0.2, w: 4.8, h: 0.45, bold: true, fontSize: 18, color: C.text2 });
  T(s, b, { x: x + 0.95, y: y + 0.7, w: 4.8, h: 0.8, fontSize: 15 });
});
s.addNotes("[45 sec] Here is how the course is used in my project. Competence: I only used methods I can explain. Privacy and law: only public prices, no personal data. Intellectual property: I cited my sources and did not republish the data. Software process: requirements, design, 34 tests and a user guide. The ethical dilemma: my first app had BUY and SELL arrows. They looked good, but I had no evidence, and people could lose money. So I removed them. And every forecast shows its real accuracy.");

// 8. Demo ---------------------------------------------------------------------------------
s = slide("CONTENT", "Talk");
s.addText("Live demo: the dashboard", { placeholder: "title" });
img(s, SHOT, 0.6, 1.4, 7.6);
const demo = [["Stock analysis", "Chance of a rise, never buy or sell. Shows its real accuracy."],
              ["Why tab", "Which inputs pushed it up or down."],
              ["Backtest", "Move the cost slider: the profit goes away."]];
demo.forEach(([a, b], i) => {
  const y = 1.5 + i * 1.65;
  circleNum(s, 8.6, y, i + 1, C.accent2);
  T(s, a, { x: 9.35, y, w: 3.4, h: 0.4, bold: true, fontSize: 18, color: C.text2 });
  T(s, b, { x: 9.35, y: y + 0.45, w: 3.4, h: 1.0, fontSize: 15 });
});
s.addNotes("[60 sec, SWITCH TO THE APP] This is my dashboard. I choose OGDC. It shows the chance of a rise, never buy or sell. Next to it is its real accuracy and the simple rule. The card is grey because it has not beaten the rule. The Why tab shows which inputs pushed it. On the Backtest page I move the cost slider, and the profit goes away. [If the app fails, just talk over this picture.] [BACK TO SLIDES]");

// 9. Conclusion ------------------------------------------------------------------------------
s = slide("DARK", "Talk");
s.addText("Conclusion", { placeholder: "title" });
s.addText([
  { text: `My model is right ${pct(WF(1).accuracy)} for one day: not better than a simple rule`, options: { bullet: true, breakLine: true } },
  { text: "Testing the wrong way makes a model look much better than it is", options: { bullet: true, breakLine: true } },
  { text: "Showing the real number is the professional choice", options: { bullet: true, breakLine: true } },
  { text: "Next: add news and economic data", options: { bullet: true, breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 10 } },
  { text: "Thank you. Questions?", options: { bold: true, fontSize: 26, color: "FFFFFF" } },
], { placeholder: "body", fontSize: 20, paraSpaceAfter: 6 });
s.addNotes("[20 sec] To finish. My model is right about 52 percent, not better than a simple rule. Testing the wrong way makes a model look much better than it is. 52 percent is not exciting, but it is the real number, and showing the real number is the professional choice. Thank you. Any questions?");

// Backups (only if asked) -------------------------------------------------------------------
s = slide("CONTENT", "Backup");
s.addText("Backup: why did 56% become 52%?", { placeholder: "title" });
s.addTable([["", "First version", "Final version"], ["Stocks", "1 (OGDC)", "12, in 5 sectors"], ["Test predictions", "206", WF(1).test_rows.toLocaleString("en-US")],
  ["Accuracy", "56.3%", pct(WF(1).accuracy)], ["95% range", "about 49.5% to 63.1%", `${pp(WF(1).acc_ci[0])}% to ${pp(WF(1).acc_ci[1])}%`],
  ["Threshold", "Chosen on the test data", "Fixed at 0.5"], ["Predicts", "5 days ahead", "1 and 7 days ahead"]].map((r, i) => r.map((c, j) => ({ text: c,
    options: { bold: i === 0 || j === 0, color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? C.accent1 : i % 2 ? C.background2 : C.background1 } } }))),
  { x: 0.6, y: 1.5, w: 12.1, colW: [3.3, 4.4, 4.4], rowH: 0.55, fontSize: 16, valign: "middle", border: { type: "none" } });
T(s, "The old range is so wide it includes 52%, and even 50%. So 56% was never stronger proof.",
  { x: 0.6, y: 5.8, w: 12.1, h: 0.8, fontSize: 16, italic: true, color: C.text2 });
s.addNotes("Only if asked. The old 56 percent came from a small test on one stock, with the threshold picked on the test data. Its range was 49 to 63 percent, so it was never stronger proof.");

s = slide("CONTENT", "Backup");
s.addText("Backup: is it right more often when it is sure?", { placeholder: "title" });
s.addTable([["Next-day predictions", "Model right", "Simple rule"],
  ["All 39,174 tested predictions", "51.8%", "52.3%"],
  ["Least confident fifth", "50.4%", "51.4%"],
  ["Most confident fifth", "53.4%", "52.8%"],
  ["Only confident days, 2020 to 2026 (fair test)", "53.3%", "52.4%"]].map((r, i) => r.map((c, j) => ({ text: c,
    options: { bold: i === 0 || (i === 3 && j === 1), color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? C.accent1 : i % 2 ? C.background2 : C.background1 } } }))),
  { x: 0.6, y: 1.5, w: 12.1, colW: [6.5, 2.8, 2.8], rowH: 0.55, fontSize: 16, valign: "middle", border: { type: "none" } });
T(s, "A little, yes. But after correcting for 4 tests it could still be luck (p = 0.064). The app shows the user this confidence record.",
  { x: 0.6, y: 4.7, w: 12.1, h: 0.9, fontSize: 16, italic: true, color: C.text2 });
s.addNotes("Only if asked how to make it better. When the model is more sure, it is right a bit more often, 53.4 percent. But after correcting for four tests, it could still be luck. So I show it to the user, but I do not claim it.");

const out = path.join(L.ROOT, "report", "PSX_Insight_Presentation_Short.pptx");
pres.writeFile({ fileName: out }).then(async () => { await applyTheme(out, THEME); console.log("Wrote", out); });
