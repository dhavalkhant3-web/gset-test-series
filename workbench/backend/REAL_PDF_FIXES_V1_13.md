# GSET Workbench V1.13 — fixes from the first run on the real Life Science PDFs

First dry run on the real folder (55 PDFs): 680 questions, **0 verified**. Causes found and fixed:

| Cause (seen in the real files) | Fix |
|---|---|
| Folder naming: `dec0204.pdf` (no "p") = Paper-II, `dec02p304.pdf` = Paper-III, `… (1).pdf` = its key. Paper-II files stayed unconfirmed, so **no Paper-II question was processed**. | Paper-II accepted when the name has no "p" **and** the cover says Paper-II (text or OCR) or the session has a `p3` file. A cover reading "Paper-I" stays an exception. |
| Many final keys are a bare table without the words "ANSWER KEY" → "unknown" or even "question paper". | An answer table (20+ number–letter pairs) **plus** a question paper of the same name without "(1)" → that paper's key. Questions once extracted from such a file are archived. |
| `dec1904.pdf` "ambiguous: year 1904 or 2019 + subject 04". | 1904 is impossible for GSET → December 2019, subject 04. |
| OCR ran English + Gujarati on English papers: "1." → "વ.", "LIFE" → "પ8", "(C)" → "(ઉ)". | English subjects: OCR in English only; Gujarati / Hindi / Sanskrit only for those subjects. |
| Tesseract's automatic layout split bold question numbers and option brackets off their lines. | First pass psm 6; cross-checks psm 4 and 400 dpi; question positions from psm 6 line boxes. |
| Option letters misread: "(8)"=(B), "(0)"/"©)"=(D), "(4)"=(A), "{(C)", ") (A)". | Restored from position (next letter of the same question). |
| Noise: "| 4. Okazaki … |", "7 | (C) …", "_ phosphodiester", "vertebrates * : .". | Cleaned (OCR text only). |
| Page footer glued to option D: "Life Sci.–III 3 [P.T.O.]", "Pash We ee 64]", "Life Sei~II] 6". | Footers / running heads removed at page edges; snapshots stop above the footer. |
| Instruction page numbered 1–13 read as questions 1–13 → duplicates → key blocked for the whole paper. | A page with numbered items but no options is not a question page. |
| Two OCR readings rarely agreed on poor scans. | Up to four readings; any two different readings that agree → accepted (the cleaner text kept). A footer-noise tail on the last question of a page is tolerated (the reading without it is kept). |
| Key: 'Z' = "question not considered". | Recognised (question marked deleted / bonus, not verified). |

## Result on four real PDFs (nov2504 Paper-II 2025, aug17p304 Paper-III 2017, with their keys)
Before: 17 verified. After: **152 of 172 verified** — Paper-II **98 / 100**, Paper-III (old scan) **54 / 75**.
Spot-checked: question number, text and printed snapshot match; answers come only from the official keys.
Scanned questions are exported with `display: "image"` (OCR text can contain small slips such as "G," for G₁).

## V1.13.1 / V1.13.2
* "Key coverage" and "neighbour missing" checks use the paper's real range (highest number with a key answer),
  each number once - OCR junk records (Q83, Q380 in a 50-question paper, duplicates) no longer block a paper.
* New reader for the standard GSET key table ("Q.NO. CORRECT CHOICE || Q.NO. CORRECT CHOICE …"): question
  numbers come from the table structure (column 1 starts at 1, each column continues the previous one) and
  are cross-checked with every readable number and with the "not considered … Z" note. Scanned keys: two
  OCR readings must agree answer by answer; a scanned key is never read number-by-number any more (a
  misread number such as row 7 "1 B" used to attach an answer to the wrong question).
* Oct 2014 Paper-III (scanned key with a scanner line through the first column): 75 / 75 answers read
  correctly by both readings; paper 0 → 55 verified. Six real PDFs: 207 of 243 verified.

## V1.13.3 (checked against an independent transcription of the real papers)
* A question paper whose cover OCR is weak gets its paper number from its same-named, confirmed answer key
  ("dec2404 (1).pdf" says "FINAL ANSWER KEY FOR PAPER-II"); classification takes a second pass for this.
* Letters inside a question are not options: "(D), who is not colour blind" (comma after the marker) and an
  "(A) …" that repeats before (B)–(D) and reads like question text go back into the question (Dec 2024 Q77
  had been verified with a truncated stem). An option ending in "?" blocks automatic approval.
* Compared with the independent Life Science Paper-II transcription: Dec 2024 0 → 88 verified, Nov 2025 98 —
  0 answers different from the transcription; remaining text differences are β/α/subscripts on scans
  (shown as the printed image in the app).
