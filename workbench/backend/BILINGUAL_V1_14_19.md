# GSET Workbench V1.14.19 - subjects printed in two languages (English & Gujarati / Hindi)

Found on Political Science (11), 41 official PDFs: run on the user's PC gave 8 verified of 1200.
Two layouts, both broke the reading:

* **Side by side (2018-2025):** English column left, Gujarati column right. The full-page OCR read both
  columns into one line, and the English+Gujarati model read "(B)" as "(૩)" and "(C)" as "(૦)".
* **Stacked (2002-2017):** English question with options, then the Gujarati version WITHOUT its own number.
  The Gujarati lines ran into option D of the English question.

## Changes (generic: every subject whose medium is "English & <Indic>")
1. `_bilingual_columns`: an OCR page whose full-page reading interleaves two scripts is read column by
   column (cached as OCR language `<lang>#cols2`).
2. `scan_layout.column_text`: a plainly Latin column is read again with `eng` alone; in the Indic column a
   misread option letter is restored only where it is the NEXT expected letter (`repair_option_markers`).
3. Parser: the second-language record of the same number is merged even when it is not the record right
   before (column-wise reading); a numberless Gujarati block after a complete English question becomes the
   second language of that question (markers restored only as the next expected letter).
4. Checks (`sanity_problems` -> never auto-approved, re-read on every run):
   option marker inside Indic text ("(૦)"); bilingual record with an option in one language only; Indic
   question holding options / another question; Latin letters in the Indic text that are not in the English
   text (OCR noise, acronyms allowed); a lone Indic letter at the end of a field.
5. Recovery: a record with one language only (bilingual subject) and an OCR record failing today's checks
   are re-read; a record numbered 0 is archived (misread list line); in a duplicate group with mixed
   scripts, the one complete two-language record is kept and the fragments archived.
6. Snapshot: on a two-column bilingual page the number found once in each column gives one snapshot of
   both columns (before: "found twice" -> no snapshot -> never approved). MEDIA_VERSION m7.

## Measured here (container, Tesseract 5 + guj fast model, Nov 2025 Political Science, 100 questions)
v1.14.17: 0 verified. v1.14.18: 20 verified, answers from the official key, both languages aligned; 10
more held back by the OCR-noise check. Stacked paper Dec 2002: the structure is now read correctly
(English + Gujarati per option), but OCR noise in the Gujarati text keeps every record an exception.

Tests: `tests/test_v11418_bilingual_columns.py`. Full suite must be run on the user's PC (run_tests.bat):
this container has no PyMuPDF, so the tests that build PDFs could not run here (same 146 as before).
