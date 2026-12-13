# GSET project state — checkpoint 2026-12-07

Read this first. Everything needed to continue is in this file and the paths it names.
User language: Gujarati (Gujarati script preferred; short, step-by-step answers). User runs everything on
Windows; code lives in `G:\GSET\v19_2_update\backend` (Workbench), real PDFs in
`G:\GSET\New folder (3)\04 life science` (55 PDFs, Life Sciences test subject).

## 1. Two code bases
| | Where | What |
|---|---|---|
| **App** | repo `dhavalkhant3-web/gset-test-series`, branch `main` | Flutter app; data in `assets/subjects/<subject_id>/{questions,papers,subject_metadata}.json`, Paper-I in `assets/questions.json` |
| **Workbench** | same repo, branch **`workbench-automation`**, folder `workbench/backend/` (copy of the user's `backend`) | Python pipeline: PDF → classified, extracted, key-matched, verified → app JSON. Current version **1.14.4** |

Branch `workbench-automation` = `main` + `workbench/` + `CLAUDE.md`. It is NOT merged into main (needs user OK).

## 2. Workbench — how it works (v1.14.9)
* Entry points (Windows .bat in `workbench/backend/`): `process_and_export.bat` (PDF folder → `app_export\`),
  `export_to_app.bat` (merge into app repo with backup, `--apply`), `run_tests.bat`, `dry_run.bat`,
  `start_workbench.bat` (web UI http://127.0.0.1:8000/review, watches `data\inbox`).
* CLI: `gset_run.py --data data --pdfs <folder> --subject ALL [--dry-run] [--allow-production-data]`;
  `gset_export_app.py --data data --out app_export [--repo <app repo> --apply] [--include-review] [--ocr-as-verified]`.
* Pipeline steps (`workbench_core.PIPELINE_STEPS`): scan_classify_pair → auto_resolve_classification →
  extract_questions → reconcile_keys → recover_and_resolve → figures_and_math → map_syllabus → auto_map_syllabus →
  generate_tips → auto_approve → verify_and_audit → exports → app_data_check → integrity_check → report.
* Key modules: `workbench_core.py` (DB schema 7, parsers, key reader, gate), `autonomous.py` (classification
  resolution, recovery, consensus, auto-approve), `ocr_engine.py`, `scan_layout.py` (scanned-page layout),
  `figures_math.py` (figures, math, snapshots), `gset_export_app.py` (app format), `tip_generator.py`,
  `auto_classifier.py`, `gset_classifier.py`.
* Release notes per version: `*_V1_*.md`; upgrade steps: `UPDATE_INSTRUCTIONS.md`.

## 3. Safety decisions (do not undo)
1. Nothing is invented; answers only from the official FINAL key; uncertain → exception with reason.
2. Auto-approve only with authoritative validation (`autonomous.auto_validation_reasons`): text layer or two
   agreeing OCR readings, 4 distinct options, official key answer, unique qno with neighbours, key coverage ≥90 %
   of the paper's real range, no glued/garbled text, figure attached if referenced, snapshot for scans.
3. Scanned keys: GSET table read by structure (`parse_key_table`), two OCR readings must agree per answer; never
   number-by-number (misread numbers attach answers to wrong questions).
4. Human edits / human rejections are never overwritten; every automatic decision in `audit_log`; duplicates
   archived (`question_archive`), never deleted; DB backup before every run.
5. OCR: English subjects `eng` only; psm 6 first pass, psm 4 / 400 dpi cross-checks; pages rendered with 300-dpi
   metadata. OCR'd records exported with `source_verified:false` + `image_asset` (printed question).
6. Folder naming of the user: `dec0204.pdf` = Paper-II (no "p"), `dec02p304.pdf` = Paper-III, `<name> (1).pdf` =
   answer key (often untitled table). A cover reading "Paper-I" is not decided automatically.

## 4. Validation results (latest)
* Tests: **365 passed, 0 skipped** on v1.14.4 (Linux, Tesseract 5.3.4 + Noto fonts) — user's Windows PC: 326 passed + 1 skipped (Node.js) on v1.13.0.
* Real PDFs vs independent transcription (`benchmarks/life_sciences_paper2_transcription_950.json`, 950 Paper-II
  questions, 13 sessions; tool `tools/compare.py`): Nov 2025 98/100 verified, **0 wrong answers**; Dec 2024
  88/100, **0 wrong answers**. Text differences only β/α/₂ symbols on scans.
* Paper-III real: Aug 2017 54/75, Oct 2014 55/75 (scanned key read 75/75 correct).
* Full Life Sciences folder on user PC (v1.13.1 dry run): 597 / 1491 verified.
* v1.14.0 `process_and_export.bat` on user PC (2026-12-07, run 175d1052, ~83 min, recover_and_resolve 3573 s):
  1490 extracted, 1084 key-matched, **618 verified**, 618 exported to app_export (life_sciences). Paper-II: 153
  incomplete options, 613 exceptions; Paper-III: 76 incomplete, 259 exceptions; several papers with key coverage
  75-77 % (paper/key mismatch suspected); extraction OCR status INCOMPLETE. Report files received 2026-12-07.
* Exception analysis of that run (872 questions): key coverage < 90 % 629 (scattered gaps = scanned key rows
  lost/shifted, not wrong keys), MISSING 326, AMBIGUOUS via duplicate qno 78 (nov22/nov23/dec21 Q1-6: statement
  lists "1. 2. 3." inside questions became fake questions), options missing 229, OCR not consensus 317,
  no paper+key pair 40 (oct10p3, jan02p3, oct11p3). Details + fixes: `backend/EXCEPTION_FIXES_V1_14_1.md`.
* v1.14.1 (2026-12-07): statement lists kept inside their question, key-table columns anchored by printed
  numbers, OCR key consensus with neighbour check + 2 extra readings, out-of-sequence duplicates archived.
  Tested synthetically only; real effect needs the user's next run.
* v1.14.1 on user PC (2026-12-07, run dea92314; Windows tests 350 passed + 1 skipped Node.js): 1442 extracted,
  1322 key-matched, **954 verified** (+336 vs 618), 954 exported. Paper-II: 117 incomplete, 280 exceptions
  (was 613); Paper-III: 76 incomplete, 208 exceptions (was 259). One paper still at 38 % key coverage.
  Not yet checked against the 950-question transcription - do that before export_to_app.
  Exceptions of run dea92314 (488 q): options missing 193, OCR not consensus 281 (scanned: sept18p3, dec19,
  jan02, aug17), key coverage < 90 %: oct1404 38 % (Q1-30 mostly no answer) and sept13p3 83 %; no paper+key
  pair 40 (oct10p3, jan02p3, oct11p3 - also only 11-17 of 75 questions extracted); dec21 Q4 duplicate.
* `tools/compare_export.py <app_export questions.json>`: wrong answers vs transcription without the DB.
* v1.14.2 (speed only, results unchanged): raw OCR per page+setting cached in DB (key readings were redone
  3x per paper), scanned-page layout and column readings in parallel (12 pages: 14.6 s → 6.3 s on 4 cores).
  User decision 2026-12-07: NO paid Claude API reader; continue with free OCR only. Do not rename `data` again.
  Installed on user PC 2026-12-07: run_tests 353 passed + 1 skipped (Node.js).
* 2026-12-08 export check (run dea92314 questions.json, compare_export.py): 644 Paper-II compared, **0 wrong
  answers**; 5 records with incomplete/foreign text (nov22 Q6, nov23 Q16/21/30/68) -> v1.14.3 gate + re-check of
  auto approvals. Real sept13p304 key: v1.14.1 readings had shifted answers (kept out only by the 90 % gate);
  v1.14.3: 4 readings 0 wrong, consensus 71/75 0 wrong; pipeline on sept13p304: 58 verified, all correct.
  oct10p304 = descriptive (essay) Paper-III -> reported as DESCRIPTIVE_PAPER file exception (likely oct11p3,
  jan02p3 too). Details: backend/REAL_FILES_FIXES_V1_14_3.md.
* v1.14.3 on user PC (2026-12-08, run 23748e40, same data folder, 0 pages OCRed / 952 from cache, ~17 min
  instead of ~85): 1442 extracted, 1338 key-matched, **1021 verified** (+67), 1021 exported. Paper-II 279
  exceptions, Paper-III 142 (was 208). Check: Paper-II 748 exported, 0 wrong; the 5 bad-text records gone;
  descriptive papers oct10p3/oct11p3/jan02p3 reported as such. BUT Paper-III wrong answers found vs keys read by
  eye: sept13 Q31 (D, key C), oct14 Q34 (A, key B), Q36 (A, key D) - two readings on the user's PC lost the same
  key row. v1.14.4: bracketed answers, 3-of-4 when any reading disagrees, 4 readings always, stale automatic
  answers withdrawn. ALWAYS check Paper-III too: sept13 truth in tests/test_v1143..., oct14 truth in
  tests/test_v113_real_naming.py (OCT14_TRUTH).
* v1.14.4 on user PC (2026-12-08, run 5ac3ffa8): 1301 key-matched, **967 verified** (746 Paper-II + 221 Paper-III).
  Check: Paper-II 0 wrong vs transcription (12 sessions); sept13 P3 64 exported, 0 wrong; oct14 P3 now 0
  exported (key coverage 46 % on the user's OCR -> blocked; was 51 with 2 wrong). NOT independently checked:
  Paper-II oct10/oct11/sept13 (35+36+32), P3 sept16/aug17/sept18 (69+53+35) -> asked user for their 6 key PDFs
  to read by eye before export_to_app.
* Key check by eye (2026-12-08, run 3a93421a export): oct1004 key (P-II, 50) vs OCT2010 P-II 35 exported: 0 wrong.
  sept1804 key (P-II, 100) vs "SEP2018-P3" 35 exported: 0 wrong answers BUT the label was wrong - sept1804.pdf is
  Paper-II (cover, page 3 and key say so); the user's PC read the cover by OCR as Paper-III. v1.14.5: a question
  paper whose OCR cover disagrees with its key's own text, or a key whose text disagrees with its paper, stays an
  exception; earlier AUTOMATIC decisions with that conflict are withdrawn (audit auto_classification_withdrawn).
  Human decision needed in the UI: sept1804.pdf = Paper-II. Key truth strings: backend/PAPER_LABEL_V1_14_5.md.
* App repo audit (`tools/repo_audit.py`, result `state/repo_audit_2026-12-04.txt`): 10,659 Paper-II records,
  class A 0, B 7,206, C 3,313, E 140; 22 subjects not started; Life Sciences not in repo.
* App CI: "Build Universal Debug APK" green (2026-12-04); "Build GSET Android APK", "Flutter app validation",
  "Restore Subject Banks and Build Debug APK" red since 2026-11-27 (log: "Paper-I visual asset validation failed");
  official site downloads fail in CI (gujaratset.ac.in certificate/timeouts).

* 2026-12-10: user ran export_to_app.bat into G:\GSET\gset-test-series (after Discard + Pull), committed and
  pushed to main as 26d6f06 "Life Sciences: 932 verified questions" (746 P-II in questions.json, 186 P-III in
  questions_paper_iii_archive.json, 932 question images, pubspec + subjects.json updated). Universal Debug APK
  run 48524315276 green. The app (lib/main.dart) loads the Paper-III archive only for History, so the 186
  Life Sciences P-III questions are not shown yet (pending 6). sept1804 (35, Sept 2018 P-II) not yet exported.

* 2026-12-11 phone check: question pictures were partly incomplete, shown twice, and the 3 P3 papers showed
  0 questions. User: no picture of the printed question (repeats the text); real figures OK. v1.14.6 export
  writes only real figures (--with-images for question pictures). App fix on branch
  claude/life-sciences-app-fix (192df74): Life Sciences data without images, Paper-II/Paper-III sections like
  History, no duplicate image. NOT merged into main - needs the user's OK after testing the APK.

* 2026-12-11 user sent files_18..23.zip (an outside Life Sciences P-II transcription; 18=19, 20=21, 23 newest):
  700/950 transcribed (DEC2008, AUG2017, DEC2019, DEC2021, NOV2022, NOV2023, DEC2024, NOV2025), all
  'single pass pending review', questions.json empty, syllabus mapping 0/700, 33 review flags. Against the app's
  488 shared questions: 0 answer differences; text 423 same, 49 small, 16 big differences (mostly OCR errors on
  OUR side, e.g. NOV2022 Q44 sentence cut, NOV2025 Q50 options garbled). 212 questions not in the app (DEC2024
  all 100). Proposed: take the zip text where answers agree and text is close; check the 16 big ones by eye;
  add the 212 only after key check; mapping provisional only. Waiting for the user's choice.

* v1.14.7: check_transcription.bat / gset_check_transcription.py (ANY subject, Paper-II and III): an outside
  transcription is accepted only where the workbench's own official-key reading (Workbench.official_key_answers,
  read-only) gives the same single answer AND the workbench read the same question under that number (>=50 %
  word overlap); else exception. User rule (2026-12-11): every change must work for all subjects, never only
  Life Sciences. App branch claude/life-sciences-app-fix cdf6a24: Paper-III section for any subject with
  Paper-III papers in papers.json + questions_paper_iii_archive.json (Hindi archive stays hidden). Next: user
  runs check_transcription.bat with files_23.zip, sends transcription_check\*; then merge accepted records into
  the app branch (better text + new questions), test APK, user OK -> main.

* v1.14.8 (2026-12-11): user wants ONLY official PDFs -> everything automatic (no outside zip). export_to_app.bat
  now uses --refresh: sessions the workbench exported earlier are written again (better text, syllabus units,
  withdrawn answers), sessions from elsewhere untouched, never deleted/duplicated. Mapping needs each subject's
  official syllabus PDF in the PDF folder (Life Sciences app records are all 'unmapped' so far). Open: OCR text
  quality of scanned papers (e.g. NOV2022 Q44 cut, NOV2025 Q50 options garbled) - improve gates/reading next.

* Run 0b711a62 (v1.14.8 + syllabus PDF, 2026-12-11): 932 verified, syllabus auto-mapped 586 (of all 1442
  questions), 470 question exceptions (OCT2014 122, SEP2018 84 = sept1804 needs 'Paper-II' in the UI), 7 file
  exceptions: dec2404.pdf UNIDENTIFIED (OCR conf 52 < 60) -> v1.14.9 decides a weak scan from its confirmed
  '(1)' key + same filename session/subject; sept1604 + key (cover says Paper-I, open question); 3 descriptive.
  Asked user for app_export questions.json to check mapping quality.

### V1.14.16 (reviewed units, tips)
* reviewed_mappings/04.json: 1027 of 1103 Life Sciences questions placed by reading each question into the
  13 official units. App data now: Paper-II 816 reviewed + 11 auto + 41 unmapped (868); Paper-III 211 + 4 + 20 (235).
* Tips: PRELIMINARY mark and wrong provisional "Syllabus area" removed; final unit named; tip_gu never empty.
  Written tips can go in reviewed_tips/<code>.json.
* App data exported on branch claude/life-sciences-app-fix; main only after the user's OK.

### V1.14.17 (Life Sciences completed from the official pages)
* Every missing Life Sciences question was read from the official question paper page by eye
  (reviewed_transcriptions/04_official_page_readings.txt, 337 lines) and checked with gset_check_transcription:
  answer only from the official key. reviewed_keys/04.json: keys read by eye for JUL2006, DEC2003, OCT2011, OCT2010,
  SEP2013, JAN2002, DEC2002, DEC2008, JUL2004, OCT2014 (P-II) and SEP2013, OCT2014 (P-III); an eye key only fills a
  number the automatic key could not give, a difference stays an exception (OCT2014 P-II Q42).
* gset_check_transcription: an own reading with an eye key needs no workspace (jy0404 is processed only on the
  user's PC). gset_export_app --refresh adds checked readings to a workbench session that this run does not export
  again. App check: question text minimum 4 characters ("PCR :").
* App (branch claude/life-sciences-app-fix, commit ba0cb1e): Paper-II 1236 + Paper-III 296 = 1532 questions,
  0 images, 13 units (reviewed 1473, auto 8, unmapped 38). 638 answers re-compared with the eye keys: 0 different.
* Not in the app on purpose: official key Z/'-' (NOV2022 Q69, DEC2024 Q1-4, AUG2017-P3 Q21, OCT2014-P3 Q3, Q4, Q71),
  key looks wrong or symbols unreadable (JAN2002 Q8, Q45, Q49; DEC2002 Q42, Q48; OCT2010 Q50; OCT2011 Q20;
  JUL2004 Q33), OCT2014 P-II Q42 (key conflict), Sept 2016 Paper-II (cover says Paper-I), old descriptive Paper-III.

## 5. Pending (in order)
1. Done: oct1004, sept1804, sept16p304 (P3 69 exported, 0 wrong), aug17p304 (P3 53 exported, 0 wrong; Q21 'Z'
   not exported), oct1104 key (P-II 36 exported, 0 wrong: BACBBABDBBCBBBDBBACACCDDDDDADDADDCBDAABDCDBCACDDCC),
   sept1304 key (P-II 32 exported, 0 wrong: BDDADCBADCAADCDBACDBADCBBABCDDBCBADCACBBDCBACAACDB).
   => ALL exported sessions of run 3a93421a checked: 0 wrong answers. Next: user installs v1.14.5, runs
   process_and_export (sept1804 -> exception / mark Paper-II), then export_to_app.bat, checks in GitHub Desktop. User runs v1.14.5,
   marks sept1804.pdf as Paper-II in the UI (or leaves it an exception). Previously:
   read by eye, compare with run 5ac3ffa8 export (questions.json / questions_paper_iii_archive.json in uploads of
   that session - user may need to resend). Only then export_to_app. Still: oct1404 key (38 %).
2. User: send remaining Life Sciences Paper-II PDFs + keys for benchmarking: jan0204, dec0204, dec0304, jy0404,
   jy0604, dec0804, aug1704, dec1904, dec2104, nov2204, nov2304 (each with "(1)" key). Already here: nov2504,
   dec2404, aug17p304, oct14p304.
3. Open question to user: is `sept1604.pdf` Paper-II? (cover OCR says Paper-I).
4. Fix red app CI workflows (start with Paper-I visual asset validation).
5. Other subject types: one paper + key each — bilingual (History/Economics), Hindi/Gujarati/Sanskrit, Maths.
   `g18_data2-4.py` (Gujarati 2018 partial transcription, needs missing `g18_data.py`) received, unused.
6. App: load `questions_paper_iii_archive.json` for all subjects; merge `workbench-automation` → main (user OK).
7. Repo B→A: syllabus mapping / source verification for existing banks.

## 6. Resume procedure for a new session
1. Clone `dhavalkhant3-web/gset-test-series`, `git checkout workbench-automation`.
2. Read `CLAUDE.md` and this file only. Do NOT re-audit, re-read big JSON or re-run real PDFs unless needed.
3. Tests: `cd workbench/backend && pip install -r requirements.txt -r requirements-dev.txt && python -m pytest -q tests`
   (Tesseract with eng, guj, hin, san needed for OCR tests; apt: tesseract-ocr tesseract-ocr-{eng,guj,hin,san}).
4. Continue with section 5. After each change: bump `APP_VERSION` in `workbench_core.py`, add a release note,
   run tests, zip `workbench/backend` for the user, update this file, commit + push the branch.

### v1.14.10 (2026-12-11): syllabus trust gate
* Run 560658a5 (v1.14.9): 1020 verified. Every answer was checked: 834 Paper-II + 186 Paper-III, 0 wrong
  (Dec 2024: 88 verified).
* The Life Sciences mapping was wrong. Only 3 of the 13 units were read and the rest merged into them
  (CRISPR was mapped under Ecology).
* New gate for every subject (`syllabus_units_trustworthy`): the syllabus needs >=5 units, numbered 1..n,
  and no unit text larger than 4x the median.
* Otherwise there is no automatic mapping, and earlier AUTO_MAPPED mappings are withdrawn.
* Keys checked by eye (2026-12-11): Jul 2006 (30), Nov 2022 (85, Q69 "Z" not exported), Nov 2023 (88): 0 wrong.
* PENDING:
  * Get the official Life Sciences syllabus PDF from the user and fix the unit-heading parser generically.
  * The user must test APK run 48723898154 (branch claude/life-sciences-app-fix) and give an OK before
    the merge to main.
  * sept1804 must be marked as Paper-II in the UI.
  * OCR text quality gate (truncated or garbled text).

### v1.14.11 (2026-12-11): all numbered syllabus units read
* The user sent all Life Sciences PDFs (badhi_pdf.zip, 55 files; 04.pdf is the syllabus).
* `parse_numbered_units` now reads all 13 units:
  * the number on its own line;
  * any letter case;
  * contents list vs section headings: the longest 1..n run is used, and among equal runs the one with
    text under its headings;
  * sub-lists are not counted as units.
* Untrusted old automatic units are read again and replaced, and their mappings are redone.
* On the 834 Paper-II questions: 366 get a provisional unit, spread over all 13 units; mostly right.
* PENDING: the user runs v1.14.11 on the PC and sends the reports and questions.json; then check the
  mapping and give the OK for export.


### v1.14.12 (2026-12-11): mapping margin 0.20
* Run 05ab87c2 (v1.14.11) used all 13 units: 1020 verified, answers unchanged.
* By eye, 80 mapped questions had about 10% wrong units, mostly with a margin below 0.20.
* `MIN_MARGIN` is now 0.20, so 286 of 1020 questions are mapped, and a new sample of 50 had no clear error.
* PENDING:
  * Export `unit_id`/`unit` and a `syllabus_units.json` entry, so the app's unit-wise test shows the
    Life Sciences units (generic, in gset_export_app).
  * The user's OK on APK run 48723898154, then the merge of the app branch and export_to_app.bat.

### v1.14.13 (2026-12-11): stale automatic mappings are rechecked
* Run 4b622933 still had 632 mapped questions: old AUTO_MAPPED mappings were never rechecked.
* Now every AUTO_MAPPED question is checked against the current rules on each run. A stale mapping is
  withdrawn and the question is mapped again only if the result is clear.

### v1.14.14 (2026-12-11): units for the app's unit-wise test
* Run c74ca5d6: 286 of 1020 verified questions mapped (238 Paper-II + 48 Paper-III); answers unchanged.
* The export writes `unit_id` and `unit`. `export_to_app` adds the subject's trusted units to
  syllabus_units.json, only when the app has none for that subject.
* NEXT:
  1. The user's OK on APK run 48723898154.
  2. Merge `claude/life-sciences-app-fix` into main (only after the OK).
  3. The user pulls, runs process_and_export with v1.14.14, then export_to_app.bat.
  4. Rebuild the APK.

### v1.14.15 (2026-12-11): one click (AUTO_GSET.bat), app data check, run done here
* The user asked not to send files back and forth. New `AUTO_GSET.bat` / `gset_auto.py` does processing,
  export, the app data check and the write into the app. Folders are remembered in auto_settings.json.
  Backups go next to the repository. It stops if the local app copy is behind GitHub.
* `check_app_data` blocks the app write when it finds: a duplicate id, a missing paper, a Paper-II/III mix,
  missing text, not 4 options, an answer outside A-D, a question picture, a missing figure, or an unknown unit.
* The full run was done IN THIS CONTAINER on all 55 PDFs (badhi_pdf.zip): 1067 verified.
  * 937 of them were already checked earlier.
  * The 130 new ones were checked against the official keys (8 text keys parsed; oct14p304, dec02, dec03,
    dec08, oct10, oct11 and sept13 keys read by eye): 0 wrong. The new ones include Sept 2018 (40) and
    Oct 2014 Paper-III (55).
* Exported with --refresh into the app branch claude/life-sciences-app-fix (commit 338b66a):
  * 868 Paper-II questions (36 Jul 2004 kept) and 235 Paper-III;
  * 0 pictures, 306 questions with unit_id;
  * syllabus_units.json has the 13 Life Sciences units.
  APK run 48765249939.
* NEXT: the user installs that APK and gives an OK; then merge into main (never without the OK).

### 2026-12-12: tips in the app
* User: tips not visible in Life Sciences. Data had tips (3 empty: OCT2011 Q7, Q29, AUG2017 Q7); the app's
  answer review (after a mock/test) showed only the explanation (empty) and no tip. App branch
  claude/life-sciences-app-fix 162c224: tip in review page, empty explanation/tip hidden, other-language
  fallback (all subjects). APK run 48930185250 green. tip_gu is still English text (open).
* User is running v1.14.17 on Political Science (`G:\GSET\New folder (3)\11 rajniti science baki`, 41 PDFs).
* 2026-12-12: subject banner "Official source verification in progress" = subjects.json source_verified false.
  Life Sciences: answers 1532/1532 from official keys, text source_verified 429/1532 (1103 OCR texts not yet
  matched with the official page). App a4f564b: banner shows these counts for any subject (APK 48935496649).
  User OK'd starting the eye check of the 1103 OCR texts. The PDFs (badhi_pdf.zip) are NOT in a new session's
  container -> asked user once for badhi_pdf.zip. Plan: generic reviewed_text/<code>.json (id -> same /
  corrected text from the official page) applied by gset_export_app -> source_verified true; mismatch = exception.
* 2026-12-12 DONE (v1.14.18): all 1103 OCR texts eye-checked against the official PDF pages
  (gset_text_review.py; reviewed_text/04.json + 04_verdicts.txt): 822 same, 281 corrected (printed
  misspellings kept, scan cut-offs / OCR junk fixed; e.g. SEP2016-P3 Q7 "G2" not "G0", SEP2018 Q68).
  Exported --refresh: 1532/1532 source_verified (1103 verified_page_match + 429 verified_second_reading),
  answers and units unchanged, 0 pictures, subjects.json source_verified true.
  App branch claude/life-sciences-app-fix 2eaa34c, APK run 48938673912. Merge to main only after the user's OK.
  Other subjects: same flow (gset_text_review.py sheet -> eye check -> verdicts -> build -> export).

### v1.14.19 (2026-12-12): two-language subjects (Political Science 11)
* User's PC run (v1.14.17, `11 rajniti science baki`, 41 PDFs, files in RAJNITI_SASTR.zip): Political
  Science 8 verified of 1200. The same AUTO_GSET run also rewrote Life Sciences in the user's local app copy
  with older data -> told the user to Discard those changes (good data only on claude/life-sciences-app-fix).
* Cause + fixes: backend/BILINGUAL_V1_14_19.md. Nov 2025 here: 0 -> 20 verified (aligned, official key).
  Stacked papers (2002-2017): structure fixed, Gujarati OCR noise still blocks all.
* This container (new session) has NO network for pip: PyMuPDF missing -> container-only shim
  /home/claude/shim/fitz (pypdfium2 + pdfplumber), guj.traineddata fetched via git sparse clone of
  tesseract-ocr/tessdata_fast. 146 tests need real PyMuPDF -> user must run run_tests.bat.
* USER DECISION (2026-12-12): a two-language subject goes into the app ONLY with both languages clean
  (current gates stay). To raise the count: full run of all 17 papers here, then the page eye-check flow
  (gset_text_review.py / reviewed_text/11.json) for English AND Gujarati of each question.
* Two chats worked on the same branches on 2026-12-12 (other chat: v1.14.18 text review, Life Sciences
  1532/1532 source_verified, app 2eaa34c). This chat rebased its bilingual work to v1.14.19 (6a3546b).
* TODO: AUTO_GSET should write only the subjects of the given PDF folder (it rewrote Life Sciences).
* 2026-12-12 full Political Science run here (data /home/claude/pdata_all, container only): 1400 records,
  45 pass all checks (answers = official key), details in backend/BILINGUAL_V1_14_19.md. Political Science is
  NOT exported yet: the user requires both languages clean, so every question (English + Gujarati) is to be
  eye-checked against the official page first (reviewed_text flow, Gujarati fields to be added).

### v1.14.20 (2026-12-12): automation does the eye-check corrections (backend/OCR_BEST_V1_14_20.md)
* User: "make the automation do it"; "write only what the paper prints, nothing new".
* Best Tesseract models (tessdata_best, downloaded once by gset_get_ocr_models.py / AUTO_GSET), labels and
  option letters from the English column of the same page, code options, column pages in recovery, more
  noise checks, AUTO_GSET writes only the folder's subjects (--subjects).
* Nov 2025 Political Science: 22 clean (was 19), incomplete 36 -> 12. Not yet re-run on all 19 papers.
* Container: tessdata_best/ (git-ignored) holds eng+guj best models for runs here.
* v1.14.21: user idea "read English first, then Gujarati": stacked pages read with both models line by line
  (scan_layout.stacked_text). Better Gujarati, still small slips -> eye check remains the last step.
  Full suite here: same 146 PyMuPDF-only failures as before, 248 pass.

### v1.14.22 (2026-12-12): USER DECISION - English by the automation, Gujarati read by Claude from the page
* User: "English automation thi, Gujarati Claude mathi" + "write only what the paper prints".
* workbench_core.SECOND_LANGUAGE_FROM_REVIEW = True: for "English & X" subjects checks/consensus use the
  English part only (autonomous.english_view); the Gujarati OCR is never exported. gset_text_review verdicts
  get GU|question|A|B|C|D lines (Gujarati exactly as printed, read from the page image); the export writes a
  two-language question only with OK/FIX + GU (else held: meta waiting_for_second_language_review).
* Workflow per paper: export --include-review to a temp folder -> gset_text_review sheet (page images + English
  + GU OCR draft) -> read page -> verdicts reviewed_text/11_verdicts.txt -> build -> export -> app branch.
* 2026-12-13: Gujarati readings COMPLETE for all 19 Political Science papers in
  backend/reviewed_text/11_gu_readings.txt (format SESSION|qno|q|A|B|C|D, '#' lines = exceptions):
  1295 of 1300 questions read exactly as printed. Exceptions (Gujarati not clean in the print): NOV2023 Q27,
  DEC2021 Q24, JUL2004 Q43 (A/R statements missing in Gujarati), OCT2014 Q6 (C and D both "ગ્રામસી"),
  SEP2013 Q42 (option A smudged). Printed typos/language mismatches kept as printed.
* Container run v1.14.22 on subject 11 (data /home/claude/pdata_v22, log /home/claude/run_v22c.log) restarts
  after each container reset (resumes). NEXT when it finishes: export --include-review to temp -> gu_lines
  (prefix GSET-POLI11) -> reviewed_text/11.json -> export to a NEW app branch (not main) -> app data check ->
  APK workflow. main merge only on user's explicit OK (also pending: Life Sciences 2eaa34c).
* v1.14.23 (2026-12-13, ENGLISH_ONLY_V1_14_23.md): export applies reviewed_text/<code>_gu_readings.txt directly
  by id (GSET-<tag>-<SESSION>-Q###) -> AUTO_GSET alone gives English (automation) + Gujarati (page readings).
  Zip GSET_Workbench_v1.14.23.zip sent to the user to run on his PC (container run was killed again).
  Full suite: same 146 PyMuPDF-only failures, 255 pass.
