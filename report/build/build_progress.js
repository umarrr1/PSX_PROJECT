// Build the progress report (.docx, single column, about 2 pages).
//   node report/build/build_progress.js
const fs = require("fs");
const path = require("path");
const { Document, Packer, Paragraph, TextRun, AlignmentType, HeadingLevel } = require("docx");
const L = require("./lib");
const { meta, pct, pp, fmtP, csv, FONT, runs } = L;

const M1 = meta(1), M7 = meta(7);
const leak = h => csv(`leakage_h${h}.csv`);
const ROB = JSON.parse(fs.readFileSync(path.join(L.REP, "robust.json"), "utf8"));
const gap = h => ROB[h].random_split.same_rows_gap.diff;
const W = 9360; // text width in DXA (US Letter, 1-inch margins)

const H = t => new Paragraph({ heading: HeadingLevel.HEADING_1, spacing: { before: 200, after: 80 }, keepNext: true,
  children: [new TextRun({ text: t, font: FONT, size: 26, bold: true, color: "1F3864" })] });
const P = t => new Paragraph({ spacing: { after: 100, line: 264 }, alignment: AlignmentType.JUSTIFIED, children: runs(t, { size: 22 }) });
const Bul = t => new Paragraph({ numbering: { reference: "b", level: 0 }, spacing: { after: 40, line: 252 }, children: runs(t, { size: 22 }) });
const tbl = (rows, widths) => L.table(rows, widths, { size: 18 });

function verdict(m) {
  const w = m.walk_forward, d = w.paired_vs_baseline;
  const tag = d.p_value >= 0.05 ? "not significantly different from" : d.diff > 0 ? "significantly better than" : "significantly worse than";
  return `${pct(w.accuracy)} (95% CI ${pp(w.acc_ci[0])}–${pp(w.acc_ci[1])}%), ${tag} the ${w.best_baseline} baseline at ${pct(w.baseline_accuracy)} (${L.pEq(d.p_value)})`;
}

const children = [
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 60 },
    children: [new TextRun({ text: "PSX Insight: Progress Report", font: FONT, size: 36, bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
    children: [new TextRun({ text: "Professional Practices (Data Science) · Sir Arbab Waseem Abbas · Institute of Management Sciences, Peshawar · 11 December 2026", font: FONT, size: 20, italics: true })] }),
  tbl([["Item", "Status"],
       ["Student", "Umar Qasim, Roll No. 100 (individual project)"],
       ["Topic", "Explainable and honestly evaluated price-direction prediction for the Pakistan Stock Exchange (Financial Analytics, Explainable AI, MLOps)"],
       ["Overall status", "On track. Technical work complete; final report and presentation in progress"],
       ["Final deadline", "27 December 2026, 11:59 PM"]], [1800, 7560]),

  H("1. Summary"),
  P(`Since the proposal, the project grew from one stock (OGDC) to ${M1.stocks.length} KSE-100 stocks in five sectors, and the code was rebuilt as a tested, documented Python package with a one-command pipeline. Walk-forward evaluation over ${M1.walk_forward.test_period[0]} to ${M1.walk_forward.test_period[1]} gives these honest results: next trading day ${verdict(M1)}; seven trading days ${verdict(M7)}. A random train/test split would have inflated accuracy by ${pp(gap(1))} and ${pp(gap(7))} points. The 30- and 90-day forecasts were removed: the 90-day model was below its baseline and long horizons give few independent tests.`),

  H("2. Progress Against the Timeline"),
  tbl([["Weeks", "Planned (proposal)", "Status", "Evidence"],
       ["1–2", "Proposal, data source, collection protocol", "Done", "Proposal; docs/DATA_PROTOCOL.md"],
       ["3", "Cleaning pipeline and log", "Done", "psx_insight/data.py; reports/cleaning_log.csv"],
       ["4–5", "Indicators, hypotheses, sector/period analysis", "Done", "features.py; RQ1–RQ4 results"],
       ["6–7", "Baselines, walk-forward, LR and tree models", "Done", "evaluation.py; models.py"],
       ["8", "Mid-term demo", "App v1 built", "Streamlit app, first version (git history)"],
       ["9", "Leakage experiment, overfitting check", "Done", "reports/leakage_h*.csv"],
       ["10", "Explanations, consistency across sectors", "Done (permutation + LR contributions instead of SHAP)", "explain.py; importance_per_stock_h*.csv"],
       ["11–12", "Dashboard, model card, monitoring, logging", "Done", "app.py; docs/MODEL_CARD.md; MONITORING_PLAN.md"],
       ["13", "Final evaluation and statistical tests", "Done", "reports/summary.json; figures"],
       ["14", "Final report, presentation, video", "In progress", "Report draft; slides draft"]], [900, 3000, 2160, 3300]),

  H("3. Issues Found and Corrective Actions"),
  P("A self-audit of the first version (phases 1–9) found the problems below. Each was fixed and recorded in the decision log:"),
  Bul("**Test too small:** the first version was judged on one stock and 206 rows. Now 12 stocks and over 39,000 out-of-sample predictions."),
  Bul("**Tuning on the test set:** the ensemble threshold (0.45) was chosen on test results. Fixed at 0.5 in advance; the leakage experiment measures the effect."),
  Bul("**Models below baseline:** the old 7-day model scored 47.5% against a 52.9% baseline and the 90-day model 59.7% against 64.9%. The forecasts were removed or rebuilt, and the result reported."),
  Bul("**Units error:** the baseline was stored in percent and accuracy as a fraction, so the app multiplied the baseline by 100 twice. Fixed by one metadata format."),
  Bul("**Data source changes:** ENGRO.KA and HUBC.KA no longer return data; replaced and logged. Holiday bars with zero volume were found and removed by a logged rule."),
  Bul("**Misleading display:** BUY/SELL arrows, unvalidated pattern success rates and weight sliders were removed or relabelled."),

  H("4. Remaining Work (to 27 December)"),
  Bul("Optional: check a sample of closing prices by hand against the PSX website (currently stated as a limitation)."),
  Bul("Review the final report wording; run a plagiarism check; verify every reference."),
  Bul("Record the 10-minute presentation video and rehearse the viva questions."),

  H("5. Risks"),
  P("The main open risk is time before the deadline. Model risk is low because every number in the report is generated by the pipeline and can be rebuilt with one command. The full risk register is in docs/RISK_REGISTER.md."),
];

const doc = new Document({
  numbering: { config: [{ reference: "b", levels: [{ level: 0, format: "bullet", text: "•", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 360, hanging: 260 } } } }] }] },
  styles: { default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [{ id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
      run: { font: FONT, size: 26, bold: true }, paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, outlineLevel: 0 } }] },
  sections: [{ properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } }, children }],
});
const out = path.join(L.ROOT, "report", "records", "PSX_Insight_Progress_Report.docx");
Packer.toBuffer(doc).then(b => { fs.writeFileSync(out, b); console.log("Wrote", out); });
