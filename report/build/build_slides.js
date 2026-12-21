// Build the SIMPLE presentation: plain white slides, black text, no template.
// Order: Title, Contents, Introduction, Abstract, Problem, Objectives, Why this model,
// How it works, Why it is better, Results, Professional practice, Conclusion, Questions.
//   node report/build/build_slides.js
const path = require("path");
const pptxgen = require("pptxgenjs");
const L = require("./lib");
const { meta, pct } = L;

const M = { 1: meta(1), 7: meta(7) };
const WF = h => M[h].walk_forward;
const leak = (h, m) => Number(L.csv(`leakage_h${h}.csv`).find(r => r.setup.startsWith(m)).accuracy);

const FONT = "Calibri";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "PSX Insight";
pres.author = "Umar Qasim";

let n = 0;
function slide(title, points, notes, opt = {}) {
  const s = pres.addSlide();
  n += 1;
  s.addText(title, { x: 0.7, y: 0.45, w: 11.9, h: 0.9, fontFace: FONT, fontSize: 36, bold: true, color: "000000", margin: 0, isTextBox: true });
  if (points) {
    s.addText(points.map((p, i) => {
      const sub = p.startsWith("- ");
      return { text: sub ? p.slice(2) : p, options: { bullet: sub ? { indent: 22 } : true, indentLevel: sub ? 1 : 0,
        fontSize: sub ? 20 : (opt.size || 24), breakLine: i < points.length - 1, paraSpaceAfter: opt.gap ?? 10 } };
    }), { x: 0.7, y: 1.6, w: 11.9, h: 5.2, fontFace: FONT, color: "000000", valign: "top", margin: 0, isTextBox: true });
  }
  if (n > 1) s.addText(String(n), { x: 12.2, y: 6.9, w: 0.6, h: 0.35, fontFace: FONT, fontSize: 12, color: "555555", align: "right", margin: 0, isTextBox: true });
  if (notes) s.addNotes(notes);
  return s;
}

// 1. Title
{
  const s = pres.addSlide(); n += 1;
  s.addText("PSX Insight", { x: 0.7, y: 1.6, w: 11.9, h: 1.1, fontFace: FONT, fontSize: 48, bold: true, color: "000000", align: "center", margin: 0, isTextBox: true });
  s.addText("Predicting the direction of share prices on the Pakistan Stock Exchange", { x: 0.7, y: 2.7, w: 11.9, h: 0.7, fontFace: FONT, fontSize: 24, color: "000000", align: "center", margin: 0, isTextBox: true });
  s.addText([
    { text: "Umar Qasim (Roll No. 100)", options: { breakLine: true } },
    { text: "Professional Practices", options: { breakLine: true } },
    { text: "Instructor: Dr. Arbab Waseem Abbas", options: { breakLine: true } },
    { text: "IMS Peshawar, December 2026" },
  ], { x: 0.7, y: 4.1, w: 11.9, h: 2, fontFace: FONT, fontSize: 20, color: "000000", align: "center", margin: 0, paraSpaceAfter: 6, isTextBox: true });
  s.addNotes("Assalam o Alaikum. My name is Umar Qasim, roll number 100. My project is PSX Insight. It tries to predict if a share price on the Pakistan Stock Exchange will go up or down.");
}

// 2. Contents
slide("Contents", [
  "Introduction", "Abstract", "Problem Statement", "Objectives", "Why I Made This Model",
  "How It Works", "Weekly Progress", "Why It Is Better", "Results", "Link With Professional Practices", "Conclusion",
], "These are the parts of my presentation. I will go through them step by step.", { size: 22, gap: 4 });

// 3. Introduction
slide("Introduction", [
  "PSX is Pakistan's stock market",
  "Share prices go up and down every day",
  "Many people want to know: will the price go up tomorrow?",
  "My project uses past prices to guess the direction",
  "- Up or down, after 1 day and after 7 days",
  `- ${M[1].tickers ? M[1].tickers.length : 12} big companies, data from 2010 to 2026`,
], "PSX means Pakistan Stock Exchange. Prices change every day. My project looks at past prices of 12 big companies and guesses if the price will be higher or lower after 1 day and after 7 days.");

// 4. Abstract
slide("Abstract", [
  "I built a system that predicts if a share price will go up or down",
  "Three machine learning models vote together",
  "I tested it fairly: train on the past, test on later days",
  `Result: right about ${pct(WF(1).accuracy, 0)} of the time for the next day`,
  "This is close to a simple rule, so I report it honestly",
  "A wrong test can make a model look better than it is",
], `In short: three models vote. I tested them in a fair way. The model is right about ${pct(WF(1).accuracy)} of the time for the next day. A very simple rule gets ${pct(WF(1).baseline_accuracy)}. So the model is not better than the simple rule, and I say that honestly. I also show that a wrong test gives a higher, fake number.`);

// 5. Problem
slide("Problem Statement", [
  "Some projects and studies report 80% to 90% accuracy on stocks",
  "Often the test is not fair",
  "- Future days get mixed into training",
  "- Only one stock is tested",
  "- The model is never compared with a simple rule",
  "A person may lose money by trusting a wrong number",
], "The problem is that many projects show very high accuracy, but the test is wrong. For example they mix future days into training. If someone believes that number and invests, they can lose money.");

// 6. Objectives
slide("Objectives", [
  "Build a working prediction system for PSX stocks",
  "Test it in a fair way",
  "Compare it with simple rules",
  "Show why each prediction was made",
  "Tell the user honestly how often it is right",
], "My objectives were these five. Build it, test it fairly, compare it with simple rules, explain each prediction, and be honest about how good it is.");

// 7. Why
slide("Why I Made This Model", [
  "My first version said 56% accuracy, and I wanted to check it",
  "- It was tested on only one stock and 206 days",
  "- So that number was not reliable",
  "Stock prediction is a good topic for this course",
  "- Real money and real people can be affected",
  "- So honesty and fair testing really matter",
], "I made this model because my first version showed 56 percent, but it was tested on very little data. I wanted to find the real answer. This topic fits Professional Practices because a wrong result can hurt real people.");

// 8. How it works
slide("How It Works", [
  "Step 1: Download daily prices (Yahoo Finance)",
  "Step 2: Clean the data (remove holidays, fix errors)",
  "Step 3: Make 17 simple inputs (past returns, RSI, volume...)",
  "Step 4: Three models vote",
  "- Logistic Regression, Random Forest, Gradient Boosting",
  "Step 5: Test on days the model has never seen",
  "Step 6: Show the result in a dashboard",
], "These are my steps. I download prices, clean them, make 17 inputs from the past, and three models vote. Then I test only on future days that the model has not seen. The result is shown in a Streamlit dashboard.");

// Weekly progress (follows the 14-week proposal plan; details in docs/WEEKLY_REPORT.md)
{
  const s = slide("Weekly Progress", null, "This is what I did each week. Weeks 1 to 3 were about getting and cleaning the data. Weeks 4 to 7 were about inputs, fair testing and the models. Week 8 was the first dashboard for the mid-term. In week 9 I checked my own testing for mistakes. Weeks 10 to 12 were about explaining predictions, the dashboard and tests. Week 13 was the final evaluation, and week 14 the report and this presentation. The full weekly report is on GitHub.");
  const cell = (t, o = {}) => ({ text: t, options: { fontFace: FONT, fontSize: 15, color: "000000", valign: "middle", ...o } });
  const head = t => cell(t, { bold: true, fill: { color: "E7E7E7" } });
  const weeks = [
    "Chose topic, wrote proposal", "Collected PSX price data", "Cleaned the data", "Made indicators and inputs",
    "Research questions, explored data", "Simple rules and fair testing", "Trained and combined 3 models",
    "First dashboard (mid-term demo)", "Checked my testing for mistakes", "Explained each prediction",
    "Improved dashboard, model card", "Monitoring and 34 tests", "Final evaluation and statistics", "Report and presentation",
  ];
  const opts = { y: 1.55, w: 5.8, colW: [1.1, 4.7], border: { type: "solid", pt: 0.75, color: "808080" }, rowH: 0.6, margin: [3, 8, 3, 8] };
  for (const [k, x] of [[0, 0.7], [7, 6.8]]) {
    const rows = [[head("Week"), head("What I did")], ...weeks.slice(k, k + 7).map((w, i) => [cell(`Week ${k + i + 1}`), cell(w)])];
    s.addTable(rows, { ...opts, x });
  }
}

// 9. Why better
slide("Why It Is Better", [
  "It is tested fairly, always on future days",
  "It is compared with simple rules",
  "- Example rule: tomorrow will move like today",
  "It explains each prediction in simple words",
  "It shows its real accuracy next to every forecast",
  "It does not give BUY or SELL advice",
], "My model is not better because of a higher number. It is better because it is honest. It is tested fairly, it is compared with a simple rule, it explains its reasons, and it does not tell people to buy or sell.");

// 10. Results
slide("Results", [
  `Next day: model ${pct(WF(1).accuracy)}, simple rule ${pct(WF(1).baseline_accuracy)}`,
  `7 days: model ${pct(WF(7).accuracy)}, simple rule ${pct(WF(7).baseline_accuracy)}`,
  "The model did not beat the simple rule",
  `With a wrong (random) test it looked better: ${pct(leak(1, "Random"))}`,
  "After trading costs, it would lose against just holding the shares",
  "I also tried a 1-week forecast: 50.3%, not better, so I kept the model",
], "These are the real results. The model is about equal to the simple rule. When I tested it the wrong way, the number went up to over 53 percent, which is fake. This shows why fair testing is important. I also tried a one-week forecast, but it was only 50.3 percent, not better than the simple rule, so I kept my model.");

// 11. Professional practice
slide("Link With Professional Practices", [
  "Honesty: I report weak results, not only good ones",
  "Privacy and law: public company data only, no personal data",
  "Avoid harm: I removed BUY and SELL arrows",
  "Accountability: every prediction is saved and checked later",
  "Documentation: decision log, model card, user guide",
], "This is how my project connects to the course. I was honest, I used only public data, I removed buy and sell arrows so nobody is misled, and I kept records of every decision.");

// 12. Conclusion
slide("Conclusion", [
  "Past prices alone cannot predict PSX shares well",
  "Fair testing matters more than the choice of model",
  "Future work: add news, dollar rate and oil prices",
], "To conclude: past prices alone are not enough. The way you test matters a lot. In future I want to add news and economic data.");

// 13. Thanks
{
  const s = pres.addSlide(); n += 1;
  s.addText("Thank You", { x: 0.7, y: 2.4, w: 11.9, h: 1.2, fontFace: FONT, fontSize: 48, bold: true, color: "000000", align: "center", margin: 0, isTextBox: true });
  s.addText("Questions?", { x: 0.7, y: 3.7, w: 11.9, h: 0.8, fontFace: FONT, fontSize: 28, color: "000000", align: "center", margin: 0, isTextBox: true });
  s.addNotes("Thank you. I am happy to answer questions.");
}

const out = path.join(L.ROOT, "report", "submission", "PSX_Insight_Presentation.pptx");
pres.writeFile({ fileName: out }).then(() => console.log("Wrote", out));
