# Report folder

Everything written for the course is here, in four folders.

## submission/ (hand these in)

| File | What it is |
|---|---|
| `PSX_Insight_Final_Report.pdf` | Final report, IEEE format, A4, 7 pages. Submit this as the soft copy and print it for the hard copy |
| `PSX_Insight_Final_Report.docx` | The same report as a Word file, only if an editable copy is asked for |
| `PSX_Insight_Presentation.pptx` | Presentation slides (14), with speaker notes under each slide |
| `PSX_Insight_Presentation.pdf` | The same slides as a PDF backup |

**Printing the report:** print the PDF on A4 at actual size (100%), in colour if possible, and staple at the top left.

## study/ (to learn and prepare)

| File | What it is |
|---|---|
| `PSX_Insight_Project_Explained.pdf` | The whole project in one file: how it works, why the result is about 52%, what was tried, how it can be better, viva answers |
| `PSX_Insight_Presentation_Script.pdf` | What to say on each slide, the app demo, and the most likely questions |
| `PSX_Insight_Viva_Guide.pdf` | Likely viva questions with answers |

## records/ (other project documents)

| File | What it is |
|---|---|
| `PSX_Insight_Progress_Report.pdf` | The progress report already submitted during the semester (not changed since) |
| `PSX_Insight_Project_Documentation.pdf` | Requirements, design, test report and user guide |

## build/ (scripts that make the files above)

The documents are built from the project's own results, so the numbers always match the code. Run from the project folder:

```
node report/build/build_report.js     # final report    -> submission/
node report/build/build_slides.js     # presentation    -> submission/
node report/build/build_docs.js       # study and records documents
node report/build/build_progress.js   # progress report -> records/
```

These need the Node.js packages `docx` and `pptxgenjs`. The PDF copies are made from the Word and PowerPoint files with "Save as PDF".
