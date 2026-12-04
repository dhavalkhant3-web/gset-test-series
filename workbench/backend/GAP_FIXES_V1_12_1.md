# GSET Workbench V1.12.1 — gaps found and fixed

| Gap | Fix |
|---|---|
| Paper-I was never processed (only Paper-II/III) | Paper-I booklets (heading "PAPER-I", no Paper-II/III mentioned, or filename `…p1<code>`) are classified, extracted, verified and exported (`gset_<code>_PaperI_verified.json`). |
| Two-column **scanned** pages were read line-by-line across both columns | Layout detected from Tesseract word boxes; such pages are OCRed column by column (two page modes) and only column readings can verify them. |
| Key parser only looked up to the last extracted question number, so questions the first read missed were never searched for | The whole key is read; missing question numbers are recovered from the PDF. |
| Figures on **scanned** pages could not be attached | Every scanned (or OCR-read) question gets a "question as printed" snapshot located from OCR line positions; the figure is inside it. |
| OCR misreads formulas on scans (x² → "x?", H₂O → "[1.0", α → "0") and both passes can agree | Such text is marked `math: complex`; every OCR-verified question must have its snapshot and the export says `display: "image"` so the app shows the exact printed question. OCR text with letters of another script is an exception. |
| Hindi / Gujarati / Sanskrit questions got no tip | Tips in the question's own language for NOT/incorrect, match, statements, assertion-reason, sequence, author-work and key terms (generator 1.1; automatic tips are refreshed, human tips kept). |
| `gset_run.py --subject ALL` filed unidentified PDFs under subject 04 | They go to "Unassigned". |
| Test `.bat` files had a fixed `G:\GSET\v19_update\…` path | The test database folder is found automatically (`backend\data_migration_test_*`, old path, else `data_test`); the PDF folder is asked for if not found. |
| Progress report listed "no Paper-III PDFs" for subjects that never had Paper-III, and the holding bucket "00" | Only papers with files are listed. |

## App (Flutter) — what to show
`media.display == "image"` → show `media.question_image` (exact printed question); else show `question`
(+ `media.figures` below it). `media.text_source == "OCR_CONSENSUS"` marks text read by OCR.

## Combined test run (79 synthetic PDFs: English, messy layouts, figures/math, Hindi, Gujarati, Sanskrit,
## scanned, two-column scanned, Paper-I)
337 of 339 questions verified; 2 correct exceptions (figure not on the page, answer missing from the key);
2 file exceptions (conflicting duplicate file, blank scan). Integrity ok; 0 verified records without approval /
official key; 0 OCR-verified records without snapshot. 310 automated tests pass.
