// Build the BASIC presentation: very simple words, for learning the project and presenting it.
// Answers: what is it about, the question, why I chose it, how I did it, how I kept it fair,
// what a "simple rule" is, what I found, and how it links to professional practices.
//   node report/build_slides_basic.js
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
pres.title = "PSX Insight (basic)";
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

function arrow(s, x, y) { T(s, "→", { x, y, w: 0.5, h: 0.6, fontSize: 30, bold: true, color: C.accent4, align: "center", valign: "middle" }); }
function box(s, x, y, w, h, head, body, headColor = C.accent1, fill = C.background2) {
  card(s, x, y, w, h, fill);
  T(s, head, { x: x + 0.25, y: y + 0.2, w: w - 0.5, h: 0.5, fontSize: 20, bold: true, color: headColor });
  T(s, body, { x: x + 0.25, y: y + 0.75, w: w - 0.5, h: h - 0.9, fontSize: 16 });
}
function rows(s, items, y0, step, color = C.accent1, x = 0.6, w = 12.1) {
  items.forEach(([a, b], i) => {
    const y = y0 + i * step;
    card(s, x, y, w, step - 0.15);
    circleNum(s, x + 0.2, y + (step - 0.15 - 0.55) / 2, i + 1, color);
    T(s, [{ text: a, options: { bold: true, color: C.text2 } }, { text: b ? "   " + b : "" }],
      { x: x + 1.0, y, w: w - 1.2, h: step - 0.15, fontSize: 17, valign: "middle" });
  });
}

// 1. Title -------------------------------------------------------------------
let s = slide("DARK", "Start");
s.addText("PSX Insight: can a computer guess if a share price will go up?", { placeholder: "title" });
s.addText([{ text: "Umar Qasim · Roll No. 100", options: { breakLine: true } },
  { text: "Professional Practices · Sir Arbab Waseem Abbas · IMS Peshawar" }], { placeholder: "body" });
s.addNotes("(15 seconds) Assalam o Alaikum. I am Umar Qasim, roll number 100. My project is PSX Insight. It tries to guess if a share price on the Pakistan Stock Exchange will go up. And then it checks: can we trust that guess?");

// 2. What is it about ---------------------------------------------------------
s = slide("CONTENT", "The idea");
s.addText("What is my project about?", { placeholder: "title" });
box(s, 0.6, 1.6, 3.6, 2.0, "1. Input", "Past daily prices of 12 big PSX companies, 2010 to 2026");
arrow(s, 4.25, 2.3);
box(s, 4.8, 1.6, 3.6, 2.0, "2. Computer model", "Learns patterns from the past prices");
arrow(s, 8.45, 2.3);
box(s, 9.0, 1.6, 3.7, 2.0, "3. Output", "\"48% chance the price goes up tomorrow\" (and in 7 days)");
card(s, 0.6, 4.0, 12.1, 1.7, C.accent1);
T(s, [{ text: "The real work: ", options: { bold: true } },
  { text: "checking if this guess can be trusted, by testing it fairly. Then a website shows every guess together with how often it was right." }],
  { x: 0.9, y: 4.0, w: 11.5, h: 1.7, fontSize: 20, color: C.background1, valign: "middle" });
s.addNotes("(30 seconds) My project is simple. The input is the past prices of 12 big companies. The computer learns from them. The output is a chance, for example 48 percent chance the price goes up tomorrow. But the main work was checking: can we trust this number? And I made a website that shows every guess with its real accuracy.");

// 3. Topic and question --------------------------------------------------------
s = slide("CONTENT", "The idea");
s.addText("My topic and my question", { placeholder: "title" });
card(s, 0.6, 1.5, 12.1, 1.9, C.accent1);
T(s, [{ text: "Main question", options: { bold: true, fontSize: 16, breakLine: true } },
  { text: "Can past prices tell us if a PSX share will go up, and can we trust the answer?", options: { fontSize: 26, bold: true } }],
  { x: 0.9, y: 1.5, w: 11.5, h: 1.9, color: C.background1, valign: "middle" });
T(s, "Smaller questions", { x: 0.6, y: 3.7, w: 6, h: 0.4, fontSize: 18, bold: true, color: C.text2 });
rows(s, [["Is it better than a simple rule?", ""], ["How much do testing mistakes make it look better?", ""],
  ["Is any company or sector easier to guess?", ""]], 4.2, 0.85);
s.addNotes("(30 seconds) My topic is stock price prediction on the PSX. My main question: can past prices tell us if a share will go up, and can we trust the answer? Three smaller questions: is it better than a simple rule, how much do testing mistakes inflate the result, and is any company or sector easier to guess.");

// 4. Why I chose it --------------------------------------------------------------
s = slide("CONTENT", "The idea");
s.addText("Why I chose this topic", { placeholder: "title" });
[["Many people use it", "Many Pakistanis invest in PSX shares and look for tips."],
 ["Big claims, no proof", "Many apps and videos say \"90% accurate\" but never show how they tested."],
 ["People can lose money", "A wrong prediction that looks sure can make someone lose real money."],
 ["Fits my course", "Data science + ethics: tell the truth about what a model can do."]].forEach(([h, b], i) => {
  box(s, 0.6 + (i % 2) * 6.15, 1.6 + Math.floor(i / 2) * 2.3, 5.95, 2.0, h, b, i === 2 ? C.accent3 : C.accent1);
});
s.addNotes("(30 seconds) Why this topic? Many people in Pakistan invest in shares. Many apps and videos claim 90 percent accuracy but never show their test. If someone trusts a wrong prediction, they can lose real money. So it is a good topic for professional practices: be honest about what a model can really do.");

// 5. What is a simple rule --------------------------------------------------------
s = slide("CONTENT", "How");
s.addText("What is a \"simple rule\"?", { placeholder: "title" });
card(s, 0.6, 1.5, 6.3, 3.9);
T(s, "Simple rule = \"repeat yesterday\"", { x: 0.9, y: 1.7, w: 5.8, h: 0.5, fontSize: 21, bold: true, color: C.accent1 });
T(s, [{ text: "If the price went UP yesterday, guess UP today.", options: { breakLine: true } },
  { text: "If it went DOWN, guess DOWN.", options: { breakLine: true } }, { text: " ", options: { breakLine: true } },
  { text: "No computer, no learning. Anyone can do it in one second.", options: { breakLine: true } }, { text: " ", options: { breakLine: true } },
  { text: "Other simple rules I used: \"always guess UP\", and \"guess whatever happened most often\"." }],
  { x: 0.9, y: 2.35, w: 5.8, h: 3.9, fontSize: 17 });
card(s, 7.2, 1.5, 5.5, 3.9, C.accent1);
T(s, [{ text: "Why compare with it?", options: { bold: true, fontSize: 21, breakLine: true } }, { text: " ", options: { breakLine: true, fontSize: 10 } },
  { text: "Like a student who scores less than someone guessing every answer: the studying did not help.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true } },
  { text: "If my model cannot beat the simple rule, the model is not useful.", options: { bold: true } }],
  { x: 7.5, y: 1.7, w: 4.9, h: 4.5, fontSize: 17, color: C.background1 });
s.addNotes("(35 seconds) A simple rule means a very easy guess with no computer. For example, repeat yesterday: if the price went up yesterday, guess up today. Any model must beat this, otherwise it is not useful. It is the minimum bar. Scientists call it a baseline.");

// 6. How I did it ------------------------------------------------------------------
s = slide("CONTENT", "How");
s.addText("How I did it: 5 steps", { placeholder: "title" });
rows(s, [["Collect", "Downloaded daily prices of 12 companies from Yahoo Finance (public, free)"],
  ["Clean", "Fixed or removed wrong data with 7 written rules, e.g. fake price jumps"],
  ["Learn", "3 computer models look at 17 numbers from past prices, then vote together"],
  ["Test", "Checked the guesses only on days the models had never seen"],
  ["Show", "A website shows each guess with its real accuracy, and never says BUY or SELL"]], 1.45, 1.08);
s.addNotes("(40 seconds) Five steps. Collect: I downloaded public prices. Clean: I fixed wrong data with seven written rules. Learn: three models look at 17 numbers made from past prices, like the return of last week, and they vote. Test: only on days they never saw. Show: a website with every guess and its real accuracy.");

// 7. Fair testing -------------------------------------------------------------------
s = slide("CONTENT", "How");
s.addText("How I kept it fair (no cheating, no bias)", { placeholder: "title" });
card(s, 0.6, 1.45, 12.1, 1.25, C.accent2);
T(s, [{ text: "Like an exam: ", options: { bold: true } }, { text: "you can't test a student on the questions they already practised. I tested only on future days the model never saw." }],
  { x: 0.9, y: 1.45, w: 11.5, h: 1.25, fontSize: 18, valign: "middle" });
rows(s, [["Train on the past, test on the next 3 months, then move forward", "(walk-forward testing)"],
  ["Rules fixed before testing", "e.g. 50% cut-off never changed after seeing results"],
  ["12 companies, not just 1", "so one lucky company can't fool me"],
  ["Always compare with the simple rule", "and show ALL results, even the bad ones"]], 2.95, 0.95);
s.addNotes("(45 seconds) How did I keep it fair? Like an exam: you cannot test a student on questions they already saw. So I trained on the past and tested on the next three months, then moved forward. This is called walk-forward testing. I fixed my rules before testing, used 12 companies not one, always compared with the simple rule, and reported every result, even the bad ones.");

// 8. Results -----------------------------------------------------------------------
s = slide("CONTENT", "Results");
s.addText("What I found", { placeholder: "title" });
bigStat(s, 0.6, 1.5, 3.9, 2.4, pct(WF(1).accuracy), "My model was right for the next day");
bigStat(s, 4.7, 1.5, 3.9, 2.4, pct(WF(1).baseline_accuracy), "The simple rule was right", C.accent4);
bigStat(s, 8.8, 1.5, 3.9, 2.4, "50%", "Tossing a coin", C.accent4);
rows(s, [["Answer: almost no better than the simple rule.", "Past prices alone give only a tiny signal."],
  ["Testing the wrong way adds up to 3 fake points.", "That is how others get \"high\" accuracy."],
  [`Money: about ${yr("0.0015", "model")}% a year with the model, ${yr("0.0015", "buy_hold")}% just holding.`, "Trading costs eat the gain."]], 4.15, 0.9);
s.addNotes("(40 seconds) What did I find? My model was right about 52 percent of the time. The simple rule was also about 52. A coin is 50. So it is almost no better than the simple rule. Testing the wrong way adds about 3 fake points, that is how others get high numbers. And following it would earn less than just holding the shares.");

// 9. Professional practices ----------------------------------------------------------
s = slide("CONTENT", "Professional practice");
s.addText("How it links to Professional Practices", { placeholder: "title" });
[["Honesty", "I show the real 52%, not a fake high number"],
 ["Ethics", "I removed BUY/SELL arrows: no proof, people could lose money"],
 ["Privacy and law", "Only public prices, no personal data (PECA 2016)"],
 ["Copyright", "Sources cited; Yahoo data not shared again"],
 ["Competence", "Only methods I can explain to you"],
 ["Responsibility", "34 automated tests, every guess saved and checked later"]].forEach(([h, b], i) => {
  const x = 0.6 + (i % 2) * 6.15, y = 1.45 + Math.floor(i / 2) * 1.75;
  card(s, x, y, 5.95, 1.55);
  circleNum(s, x + 0.25, y + 0.5, i + 1);
  T(s, h, { x: x + 1.05, y: y + 0.2, w: 4.7, h: 0.45, fontSize: 19, bold: true, color: C.text2 });
  T(s, b, { x: x + 1.05, y: y + 0.7, w: 4.7, h: 0.75, fontSize: 15 });
});
s.addNotes("(40 seconds) How is this professional practice? Honesty: I show the real number. Ethics: I removed BUY and SELL arrows, because there was no proof and people could lose money. Privacy and law: only public data. Copyright: I cite sources and do not share Yahoo's data. Competence: only methods I can explain. Responsibility: 34 tests and every guess is saved and checked later.");

// 10. Demo ----------------------------------------------------------------------------
s = slide("CONTENT", "Demo");
s.addText("Live demo: the website", { placeholder: "title" });
img(s, SHOT, 0.6, 1.45, 7.6);
rows(s, [["Pick a company", "e.g. OGDC"], ["See the chance of a rise", "and how often it was right"], ["Click \"Why\"", "which numbers pushed the guess"]], 1.45, 1.35, C.accent1, 8.5, 4.2);
s.addNotes("(60 seconds) Now the website. Pick OGDC. Here is the chance of a rise for tomorrow and 7 days, and below it how often it was right in testing. Grey card means it did not beat the simple rule. The Why tab shows which numbers pushed the guess up or down. Then back to the slides.");

// 11. Conclusion ------------------------------------------------------------------------
s = slide("DARK", "End");
s.addText("Conclusion", { placeholder: "title" });
s.addText([{ text: "Past prices alone can't predict PSX shares much better than a simple rule", options: { bullet: true, breakLine: true } },
  { text: "Testing fairly matters more than a fancy model", options: { bullet: true, breakLine: true } },
  { text: "Telling the truth about it is the professional thing to do", options: { bullet: true, breakLine: true } },
  { text: "Thank you. Questions?", options: { bold: true, fontSize: 26, color: "FFFFFF", paraSpaceBefore: 18 } }], { placeholder: "body" });
s.addNotes("(20 seconds) To finish: past prices alone cannot predict much better than a simple rule. Fair testing matters more than a fancy model. And being honest about it is the professional thing to do. Thank you. Any questions?");

// Backup: the 3 models ------------------------------------------------------------------
s = slide("CONTENT", "Backup");
s.addText("Backup: my 3 models in simple words", { placeholder: "title" });
rows(s, [["Logistic Regression (20%)", "Gives each number a weight and adds them up. Easy to explain."],
  ["Random Forest (40%)", "300 small decision trees, each votes up or down."],
  ["Gradient Boosting (40%)", "Small trees one after another; each fixes the last one's mistakes."],
  ["Final answer", "Weighted average of the three. 50% or more = leans UP."]], 1.5, 1.15);
s.addNotes("Only if asked. Logistic regression adds up weighted numbers. Random forest is many trees voting. Gradient boosting builds trees that fix each other's mistakes. The final answer is the weighted average, and 50 percent or more means it leans up.");

const out = path.join(L.ROOT, "report", "PSX_Insight_Presentation_Basic.pptx");
pres.writeFile({ fileName: out }).then(async () => { await applyTheme(out, THEME); console.log("Wrote", out); });
