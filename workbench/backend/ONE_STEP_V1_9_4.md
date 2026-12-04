# GSET Workbench V1.9.4 — PDF upload karo, baaki badhu automatic

## Navu shu chhe
| Area | Change |
|---|---|
| One step | `/review` par upar **⚡ PDF upload → badhu automatic** box (ane `/` par **Upload + Complete Processing**). PDF pasand karo → upload → classify, pair, extract (OCR), official key match, syllabus, tips, verification, JSON export automatic background ma chale chhe. Progress live dekhay chhe. API: `POST /api/process/upload` (files, `subject_code` = `04` athva `AUTO`). Processing pehla thi chalu hoy to upload pachhi te puru thay tyare fari chale chhe. |
| Options ek line ma | `(A) x (B) y (C) z (D) w`, `A) x B) y ...`, ane aakho prashna ek line ma `12. Stem? (1) a (2) b (3) c (4) d` have saacha 4 options tarike vanchay chhe. Stem `Match (A) with (B)` kyarey todato nathi. |
| Answer key table | Column-wise save thayeli table (`1 2 3 … C A B …`) have word position parthi row-by-row vanchay chhe (`key_read_mode = row_by_row`). |
| Multi-series key | Key ma dar row par chaar series na answer hoy (`1  C A D B`), to question paper par chhapeli **Booklet Series** (e.g. `Booklet Series : B`) ni column vaparay chhe. Series na male to key apply thati nathi – badha AMBIGUOUS + karan (fail closed, khota answer nahi). |
| Batch approval | Workspaces table ma dar paper mate **Approve clean questions**: tame paper source PDF sathe tapasi lo pachhi ek click. Fakt clean prashno (text + 4 options, incomplete nahi, OCR flag nahi, official FINAL key answer, unique qno, paper/key pair OK) approve thay chhe; baaki karan sathe list thay chhe. Pachhi verification ane verified JSON turant update. API: `POST /api/questions/approve-clean` `{"workspace_id": "...", "dry_run": true}`. |

## Je hajuy manushya e karvanu chhe (design mujab)
* Paper ne source PDF sathe ek vaar jovu ane **Approve clean questions** dabavu – app pote kyarey approve kartu nathi.
* Skip thayela prashno (incomplete, OCR shanka, key ma answer nathi / AMBIGUOUS / deleted) – review queue ma karan sathe.
* Filename ma paper number na hoy evi PDF (e.g. `dec0204.pdf`) – Review table ma ek vaar paper pasand karo.

## Test
`run_tests.bat` → 250 tests pass (Linux, Python 3.13, PyMuPDF, Tesseract eng+guj sathe chalavya).
Badha test PDFs synthetic chhe; tamara asli GSET PDFs par haju chalavya nathi.
