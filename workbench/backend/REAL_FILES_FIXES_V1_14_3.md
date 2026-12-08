# GSET Workbench V1.14.3 — checked against the real files (accuracy first)

## 1. Accuracy check of run dea92314 (v1.14.1, 954 verified)
`tools/compare_export.py` on `app_export\...\life_sciences\questions.json` against the independent
950-question Paper-II transcription: **644 exported Paper-II questions compared, 0 wrong answers.**
But 5 exported records had incomplete or foreign question text:
* Nov 2022 Q6: text "Egg cell formation." + options "2, 1, 5, 3, 4, 6" = the tail of a sequence question, not Q6.
* Nov 2023 Q16, Q21, Q30, Q68: match questions whose two columns were not read (options "A-1, B-3 ...").
(Answers were right - they come from the key by number - but the text was not.)

**New gate** (`autonomous.missing_list_items`): options that only refer to list labels ("2, 1, 5, 3",
"A-1, B-3", "i-a; ii-c", "1 – iv") need those labels in the question text; otherwise the record is an exception
("options refer to list items that are not in the question text"). On the 954 exported records it flags
exactly these 5 and nothing else.
**Re-check of earlier automatic approvals** (`_recheck_auto_approved`): every run checks AUTO-approved records
again; one that fails a newer check loses its automatic approval (audit log). Human approvals never touched.
**Statement lists**: "1. … 2. … 3." kept inside a question (v1.14.1) no longer trigger "question text contains
another question number"; the list cue also knows "order / arrange / events / steps / stages".

## 2. Sept 2013 Paper-III key (scanned; scanner line through column 1)
Four Tesseract readings of the real key: v1.14.1 attached answers to wrong numbers (Q30-35 in two readings that
then AGREED; Q16, Q72, Q73 in others) - the 90 % coverage gate had kept them out of the export.
Fixes in `parse_key_table`:
* a number read on several rows ("34" for 32-36) is not an anchor;
* a readable number 1-3 away from its row's number proves a lost row: rows between the confirming anchors get
  no answer;
* shifted runs are judged against the previous run (several lost rows add up), misreads such as "652" ignored;
* answers with scan specks ("D-", "B·", "Cc:") are read;
* a short row's cell is placed only in the column its readable number continues (it was put in column 1).
Result on the real key: every reading 0 wrong; consensus **71 of 75 answers, 0 wrong** (was 60 with 4 wrong).
Whole pipeline on sept13p304 + key: **58 verified, all 58 answers equal to the key read by eye**, text checked
against the page images; was 0 (paper blocked at 83 %).

## 3. Oct 2010 Paper-III = descriptive (essay) paper
"Answer in 500 / 50 words", no options, no MCQ key: not usable for the app. Such papers are now reported once
as a file exception `DESCRIPTIVE_PAPER` instead of question exceptions ("options missing"). Probably also
oct11p304 and jan02p304 (old Paper-III pattern) - not seen here.

## Tests
363 passed, 0 skipped (Linux). New: `tests/test_v1143_real_key_and_gates.py` with the 4 real OCR readings of
the Sept 2013 key (`tests/data_sept13p3_key_ocr.json`).
