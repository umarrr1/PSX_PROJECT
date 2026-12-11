// Turn docs/VIVA_GUIDE.md into a printable Word document.   node report/build_viva.js
const fs = require("fs"), path = require("path");
const { Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, ShadingType, LevelFormat, AlignmentType } = require("docx");
const L = require("./lib");
const F = "Calibri";
const R = (t, o = {}) => t.replace(/`/g, "").split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).filter(Boolean).map(p =>
  p.startsWith("**") ? new TextRun({ text: p.slice(2, -2), bold: true, font: F, ...o })
  : p.startsWith("*") ? new TextRun({ text: p.slice(1, -1), italics: true, font: F, ...o }) : new TextRun({ text: p, font: F, ...o }));
const lines = fs.readFileSync(path.join(L.ROOT, "docs", "VIVA_GUIDE.md"), "utf8").replace(/\r/g, "").split("\n");
const out = [];
for (let i = 0; i < lines.length; i++) {
  const t = lines[i].trim();
  if (!t) continue;
  if (t.startsWith("|")) {
    const rows = [];
    while (i < lines.length && lines[i].trim().startsWith("|")) { if (!/^\|\s*---/.test(lines[i].trim())) rows.push(lines[i].trim().slice(1, -1).split("|").map(c => c.trim())); i++; }
    i--;
    const w = [3400, 5960];
    out.push(new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: w, rows: rows.map((r, k) => new TableRow({ tableHeader: k === 0, cantSplit: true,
      children: r.map((c, j) => new TableCell({ width: { size: w[j], type: WidthType.DXA }, margins: { top: 60, bottom: 60, left: 100, right: 100 },
        shading: k === 0 ? { fill: "DCE9E2", type: ShadingType.CLEAR, color: "auto" } : undefined, children: [new Paragraph({ children: R(c, k === 0 ? { bold: true } : {}) })] })) })) }));
    out.push(new Paragraph({ children: [] }));
  } else if (t.startsWith("# ")) out.push(new Paragraph({ spacing: { after: 160 }, children: [new TextRun({ text: t.slice(2), bold: true, size: 40, font: F, color: "0B3D2E" })] }));
  else if (t.startsWith("## ")) out.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text: t.slice(3), bold: true, size: 28, font: F, color: "0B6E4F" })], spacing: { before: 280, after: 120 }, keepNext: true }));
  else if (t.startsWith("> ")) out.push(new Paragraph({ indent: { left: 360, right: 360 }, spacing: { after: 160, line: 290 }, shading: { type: ShadingType.CLEAR, fill: "EEF3F0", color: "auto" }, children: R(t.slice(2)) }));
  else if (/^\d+\. /.test(t)) out.push(new Paragraph({ numbering: { reference: "n", level: 0 }, spacing: { after: 60 }, children: R(t.replace(/^\d+\. /, "")) }));
  else { const q = /^\*\*.*\*\*$/.test(t); out.push(new Paragraph({ spacing: { before: q ? 140 : 0, after: q ? 30 : 110 }, keepNext: q, keepLines: true, children: R(t) })); }
}
const doc = new Document({ creator: "Umar Qasim", title: "PSX Insight: viva guide", styles: { default: { document: { run: { font: F, size: 22 } } } },
  numbering: { config: [{ reference: "n", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 400 } } } }] }] },
  sections: [{ properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1200, bottom: 1200, left: 1440, right: 1440 } } }, children: out }] });
const f = path.join(L.ROOT, "report", "PSX_Insight_Viva_Guide.docx");
Packer.toBuffer(doc).then(b => { fs.writeFileSync(f, b); console.log("Wrote", f); });
