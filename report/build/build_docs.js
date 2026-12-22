// Turn Markdown files in docs/ into printable Word documents.   node report/build/build_docs.js
const fs = require("fs"), path = require("path");
const { Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, ShadingType, LevelFormat, AlignmentType, ImageRun } = require("docx");
const L = require("./lib");
const F = "Calibri";
const R = (t, o = {}) => t.replace(/`/g, "").split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).filter(Boolean).map(p =>
  p.startsWith("**") ? new TextRun({ text: p.slice(2, -2), bold: true, font: F, ...o })
  : p.startsWith("*") ? new TextRun({ text: p.slice(1, -1), italics: true, font: F, ...o }) : new TextRun({ text: p, font: F, ...o }));
function parse(file) {
const lines = fs.readFileSync(path.join(L.ROOT, "docs", file), "utf8").replace(/\r/g, "").split("\n");
const out = [];
for (let i = 0; i < lines.length; i++) {
  const t = lines[i].trim();
  if (!t) continue;
  if (t.startsWith("|")) {
    const rows = [];
    while (i < lines.length && lines[i].trim().startsWith("|")) { if (!/^\|\s*---/.test(lines[i].trim())) rows.push(lines[i].trim().slice(1, -1).split("|").map(c => c.trim())); i++; }
    i--;
    const n = rows[0].length;
    const w = n === 2 ? [3000, 6360] : n === 3 ? [1500 + (rows[0][0] === "ID" ? 0 : 1200), 2500, 9360 - 2500 - 1500 - (rows[0][0] === "ID" ? 0 : 1200)] : Array(n).fill(Math.floor(9360 / n));
    if (n === 2 && rows[0][0] === "ID") { w[0] = 1100; w[1] = 8260; }
    if (n === 3 && rows[0][0] === "Requirement") { w[0] = 1900; w[1] = 5160; w[2] = 2300; }
    if (n === 4 && rows[0][0] === "Slide") { w[0] = 700; w[1] = 2300; w[2] = 5560; w[3] = 800; }
    if (n === 3 && rows[0][0] === "Slide") { w[0] = 1500; w[1] = 6960; w[2] = 900; }
    const sum = w.reduce((a, b) => a + b);
    out.push(new Table({ width: { size: sum, type: WidthType.DXA }, columnWidths: w, rows: rows.map((r, k) => new TableRow({ tableHeader: k === 0, cantSplit: true,
      children: r.map((c, j) => new TableCell({ width: { size: w[j], type: WidthType.DXA }, margins: { top: 60, bottom: 60, left: 100, right: 100 },
        shading: k === 0 ? { fill: "DCE9E2", type: ShadingType.CLEAR, color: "auto" } : undefined, children: [new Paragraph({ children: R(c, k === 0 ? { bold: true } : {}) })] })) })) }));
    out.push(new Paragraph({ children: [] }));
  } else if (t.startsWith("![")) {
    const p = path.join(L.ROOT, "docs", t.match(/\((.*?)\)/)[1]); const b = fs.readFileSync(p);
    const ratio = b.readUInt32BE(20) / b.readUInt32BE(16); const W = Math.min(600, 430 / ratio);
    out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 160 }, children: [new ImageRun({ type: "png", data: b, transformation: { width: W, height: W * ratio }, altText: { title: t, name: t, description: t.match(/\[(.*?)\]/)[1] } })] }));
  } else if (t.startsWith("# ")) out.push(new Paragraph({ spacing: { after: 160 }, children: [new TextRun({ text: t.slice(2), bold: true, size: 40, font: F, color: "0B3D2E" })] }));
  else if (t.startsWith("## ")) out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t.slice(3), bold: true, size: 28, font: F, color: "0B6E4F" })], spacing: { before: 280, after: 120 }, keepNext: true }));
  else if (t.startsWith("> ")) out.push(new Paragraph({ indent: { left: 360, right: 360 }, spacing: { after: 160, line: 290 }, shading: { type: ShadingType.CLEAR, fill: "EEF3F0", color: "auto" }, children: R(t.slice(2)) }));
  else if (t.startsWith("* ")) out.push(new Paragraph({ bullet: { level: 0 }, spacing: { after: 60 }, children: R(t.slice(2)) }));
  else if (/^\d+\. /.test(t)) out.push(new Paragraph({ numbering: { reference: "n", level: 0 }, spacing: { after: 60 }, children: R(t.replace(/^\d+\. /, "")) }));
  else { const q = /^\*\*.*\*\*$/.test(t); out.push(new Paragraph({ spacing: { before: q ? 140 : 0, after: q ? 30 : 110 }, keepNext: q, keepLines: true, children: R(t) })); }
}
return out;
}
function write(files, title, name) {
const cover = files.length > 1 ? [["Project Documentation", 56, "0B3D2E", 3600], [L.TITLE, 36, "0B6E4F", 120], ["Requirements, design, test report and user guide", 24, "333333", 120],
  ["Umar Qasim, Roll No. 100", 24, "333333", 900], ["Professional Practices (Data Science), Dr. Arbab Waseem Abbas", 22, "333333", 80], ["Department of Data Science, Institute of Management Sciences (IMS), Peshawar. December 2026", 22, "333333", 80]]
  .map(([t, size, color, before]) => new Paragraph({ spacing: { before }, children: [new TextRun({ text: t, size, color, bold: size > 30, font: F })] })) : [];
const out = cover.concat(files.flatMap((f, i) => [...(i || cover.length ? [new Paragraph({ pageBreakBefore: true, children: [] })] : []), ...parse(f)]));
const doc = new Document({ creator: "Umar Qasim", title, styles: { default: { document: { run: { font: F, size: 22 } } } },
  numbering: { config: [{ reference: "n", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 400 } } } }] }] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1200, bottom: 1200, left: 1273, right: 1273 } } }, children: out }] });
const f = path.join(L.ROOT, "report", name);
Packer.toBuffer(doc).then(b => { fs.writeFileSync(f, b); console.log("Wrote", f); });
}
write(["PRESENTATION_SCRIPT.md"], "PSX Insight: presentation script", "study/PSX_Insight_Presentation_Script.docx");
write(["VIVA_GUIDE.md"], "PSX Insight: viva guide", "study/PSX_Insight_Viva_Guide.docx");
write(["SRS.md", "DESIGN.md", "TEST_REPORT.md", "USER_GUIDE.md"], "PSX Insight: project documentation", "records/PSX_Insight_Project_Documentation.docx");
write(["PROJECT_EXPLAINED.md"], "PSX Insight: the whole project, explained simply", "study/PSX_Insight_Project_Explained.docx");
