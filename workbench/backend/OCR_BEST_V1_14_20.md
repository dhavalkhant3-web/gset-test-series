# GSET Workbench V1.14.20 - the workbench corrects the reading mistakes found by eye (two-language papers)

User request (2026-12-12): make the automation do what the eye check did. Rule: write only what the paper
prints; nothing new. Every change below either reads the page better or takes a printed element from the
other column of the SAME page; anything that does not match stays an exception.

1. Better free OCR models: `gset_get_ocr_models.py` downloads Tesseract "best" models (eng, guj, hin, san)
   once into `tessdata_best/` (AUTO_GSET.bat calls it; offline -> standard models). The Indic column of a
   two-language page is read with them ("ટી.એચ." instead of "dl. wa.").
2. Option letters in the Indic column restored only as the next expected letter, now also "(6)"/"(5)" for
   (A), "(છ)" for (B), "(ઝ" without bracket for (D).
3. List labels (a. b. c. d. / i. ii.) of the Indic column are printed exactly as in the English column:
   misread labels ("થ." "9." "૦.") are replaced by the English ones when both columns have the same count
   (`scan_layout.align_indic_column`, stacked papers: `_align_list_labels`). A misread label inside the
   Gujarati block of a stacked paper no longer starts a new question.
4. Statement lines "a. ... b. ..." first taken as options go back to the question when the printed options
   "(A) ..." follow.
5. A code option ("a, c and d", "i ii iv iii", OCR "a,candd") is the same in both columns: the English one is
   kept (no Gujarati OCR junk).
6. Recovery: pages the extraction read column by column count as two-column pages, so two independent
   column readings can confirm a record (before: full-page readings, never agreeing).
7. More checks (record stays an exception): an acronym/Latin word in the Gujarati text that the English text
   does not have ("રોબર્ટ MARL", "(MAA)"), symbols like "%" not in the English text, a virama followed by a
   vowel sign ("ર્ી"), a superscript misread in the English text ('83" Amendment').
8. AUTO_GSET writes only the subjects of the PDF folder given now (`gset_export_app --subjects`): a
   Political Science run no longer rewrites Life Sciences in the app.

Measured here, Political Science Nov 2025 (100 questions): v1.14.19 19 clean -> v1.14.20 22 clean after the
stricter checks (28 before them); incomplete records 36 -> 12. All answers from the official key.
Remaining limit: two OCR readings of the Gujarati column still disagree for most questions, so most records
stay exceptions; the eye check of the page stays the way to 100 %.
