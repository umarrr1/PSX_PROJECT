// Shared helpers for building the IEEE-style report and the progress report.
// All numbers are read from ../reports and ../artifacts so the documents always
// match the latest pipeline run.
const fs = require("fs");
const path = require("path");
const {
  Paragraph, TextRun, AlignmentType, Table, TableRow, TableCell, WidthType,
  BorderStyle, ShadingType, ImageRun, HeadingLevel,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
// The one project title, used on every document
const TITLE = "PSX Insight: Explainable Price Direction Prediction for the Pakistan Stock Exchange";
const REP = path.join(ROOT, "reports");
const ART = path.join(ROOT, "artifacts");

// ------------------------------------------------------------------ data
function parseCSV(file) {
  const text = fs.readFileSync(file, "utf8").replace(/\r/g, "").trim();
  const rows = [];
  for (const line of text.split("\n")) {
    const out = []; let cur = ""; let q = false;
    for (const ch of line) {
      if (ch === '"') q = !q;
      else if (ch === "," && !q) { out.push(cur); cur = ""; }
      else cur += ch;
    }
    out.push(cur); rows.push(out);
  }
  const head = rows.shift();
  return rows.map(r => Object.fromEntries(head.map((h, i) => {
    const v = r[i]; const n = Number(v);
    return [h || "index", v !== "" && !isNaN(n) ? n : v];
  })));
}
const csv = name => parseCSV(path.join(REP, name));
const meta = h => JSON.parse(fs.readFileSync(path.join(ART, `model_h${h}.json`), "utf8"));
const pct = (x, d = 1) => `${(x * 100).toFixed(d)}%`;
const pp = (x, d = 1) => `${(x * 100).toFixed(d)}`;
const fmtP = p => (p < 0.001 ? "< 0.001" : p.toFixed(3));
const pEq = p => (p < 0.001 ? "p < 0.001" : `p = ${p.toFixed(3)}`);   // "p = 0.206" or "p < 0.001"

// ------------------------------------------------------------------ text
const FONT = "Times New Roman";
// Optional settings used by the IEEE report only: a text filter (citations, quotes)
// and unshaded tables. Other documents keep the defaults.
const style = { filter: t => t, shade: true };
// Inline markup: **bold**, *italic*, [n] citations stay as text.
function runs(text, base = {}) {
  const parts = style.filter(text).split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).filter(Boolean);
  return parts.map(p => {
    if (p.startsWith("**")) return new TextRun({ text: p.slice(2, -2), bold: true, font: FONT, ...base });
    if (p.startsWith("*")) return new TextRun({ text: p.slice(1, -1), italics: true, font: FONT, ...base });
    return new TextRun({ text: p, font: FONT, ...base });
  });
}

function para(text, opts = {}) {
  const { size = 20, indent = true, align = AlignmentType.JUSTIFIED, after = 0, before = 0, keepNext = false } = opts;
  return new Paragraph({
    alignment: align, keepNext,
    indent: indent ? { firstLine: 202 } : undefined,
    spacing: { after, before, line: 230 },
    children: runs(text, { size }),
  });
}

// IEEE section heading: roman numeral + small caps, centred
const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"];
let secN = 0, subN = 0;
function h1(text) {
  subN = 0;
  return new Paragraph({
    heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER, keepNext: true,
    spacing: { before: 160, after: 80 },
    children: [new TextRun({ text: `${ROMAN[secN++]}. `, font: FONT, size: 20 }),
               new TextRun({ text, font: FONT, size: 20, smallCaps: true })],
  });
}
function h1plain(text) {   // unnumbered (Acknowledgment, References)
  return new Paragraph({
    heading: HeadingLevel.HEADING_1, alignment: AlignmentType.CENTER, keepNext: true,
    spacing: { before: 160, after: 80 },
    children: [new TextRun({ text, font: FONT, size: 20, smallCaps: true })],
  });
}
function h2(text) {
  const letter = String.fromCharCode(65 + subN++);
  return new Paragraph({
    heading: HeadingLevel.HEADING_2, keepNext: true, spacing: { before: 100, after: 40 },
    children: [new TextRun({ text: `${letter}. ${text}`, font: FONT, size: 20, italics: true })],
  });
}

// ------------------------------------------------------------------ tables
const thin = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
let tableN = 0, figN = 0;

function tableCaption(text) {
  tableN++;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 0 },
      children: [new TextRun({ text: `TABLE ${ROMAN[tableN - 1]}`, font: FONT, size: 16 })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 60 },
      children: [new TextRun({ text, font: FONT, size: 16, smallCaps: true })] }),
  ];
}

// rows: array of arrays of strings; first row is the header. widths in DXA.
function table(rows, widths, opts = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const size = opts.size || 15;
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    alignment: AlignmentType.CENTER,
    rows: rows.map((r, i) => new TableRow({
      tableHeader: i === 0, cantSplit: true,
      children: r.map((c, j) => new TableCell({
        width: { size: widths[j], type: WidthType.DXA },
        margins: { top: 20, bottom: 20, left: 50, right: 50 },
        shading: i === 0 && style.shade ? { fill: "E7EAF0", type: ShadingType.CLEAR, color: "auto" } : undefined,
        borders: { top: i <= 1 ? thin : none, bottom: i === 0 || i === rows.length - 1 ? thin : none,
                   left: none, right: none },
        children: [new Paragraph({
          alignment: j === 0 ? AlignmentType.LEFT : AlignmentType.CENTER, keepNext: i < rows.length - 1,
          children: runs(String(c), { size, bold: i === 0 }),
        })],
      })),
    })),
  });
}

// ------------------------------------------------------------------ figures
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}
function figure(file, caption, widthIn = 3.4) {
  figN++;
  const { w, h, data } = pngSize(file);
  const wpx = Math.round(widthIn * 96), hpx = Math.round(wpx * h / w);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 100 },
      children: [new ImageRun({ type: "png", data, transformation: { width: wpx, height: hpx },
                                altText: { title: `Fig. ${figN}`, description: caption, name: `fig${figN}` } })] }),
    new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120 },
      children: [new TextRun({ text: `Fig. ${figN}. `, font: FONT, size: 16 }), ...runs(caption, { size: 16 })] }),
  ];
}
const figNext = () => figN + 1;
const tabNext = () => ROMAN[tableN];

module.exports = { style, TITLE, ROOT, REP, ART, csv, meta, pct, pp, fmtP, pEq, FONT, runs, para, h1, h1plain, h2,
                   tableCaption, table, figure, figNext, tabNext, AlignmentType };
