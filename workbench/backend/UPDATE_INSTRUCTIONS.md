# V1.14.14 → V1.14.15 (one click: AUTO_GSET.bat)
Copy as before. From now on run only AUTO_GSET.bat (see ONE_CLICK_V1_14_15.md).

---

# V1.14.13 → V1.14.14 (units in the app)
Copy as before, run_tests.bat, process_and_export.bat. See APP_UNITS_V1_14_14.md.

---

# V1.14.12 → V1.14.13 (earlier mappings checked again)
Copy as before, run_tests.bat, process_and_export.bat. See MAPPING_RECHECK_V1_14_13.md.

---

# V1.14.11 → V1.14.12 (stricter mapping)
Copy as before, run_tests.bat, process_and_export.bat. See MAPPING_MARGIN_V1_14_12.md.

---

# V1.14.10 → V1.14.11 (all syllabus units read)
Copy as before, run_tests.bat, process_and_export.bat on the same folder. The Life Sciences syllabus is read
again (13 units) and the questions are mapped again. See SYLLABUS_UNITS_V1_14_11.md.

---

# V1.14.9 → V1.14.10 (syllabus mapping safety)
Copy as before, run_tests.bat, process_and_export.bat on the same folder. The wrong Life Sciences mapping
is withdrawn (questions stay unmapped until the syllabus is read completely). See SYLLABUS_TRUST_V1_14_10.md.

---

# V1.14.8 → V1.14.9 (Dec 2024 weak scan)
Copy as before, run_tests.bat, then process_and_export.bat on the same folder (do not rename data).
dec2404.pdf should now be processed. Send the 3 reports + app_export\assets\subjects\life_sciences\questions.json.
Do NOT run export_to_app.bat before the check. See WEAK_SCAN_V1_14_9.md.

---

# V1.14.7 → V1.14.8 (improvements reach the app)
Copy as before, run_tests.bat. Put the official SYLLABUS PDF of each subject into the PDF folder, then
process_and_export.bat and export_to_app.bat. Workbench sessions already in the app are written again
(mapping / better text), other sessions are kept. See REFRESH_V1_14_8.md.

---

# V1.14.6 → V1.14.7 (check the outside transcription)
Copy as before, run_tests.bat. Then check_transcription.bat: give the full path of files_23.zip.
Send the 3 files from backend\transcription_check. Nothing in data is changed. See TRANSCRIPTION_CHECK_V1_14_7.md.

---

# V1.14.5 → V1.14.6 (app export: text only)
Copy as before, run_tests.bat. Nothing to re-run: Life Sciences is already in the app (fixed on the app branch).
Future export_to_app.bat runs write no question images. See APP_TEXT_ONLY_V1_14_6.md.

---

# V1.14.4 → V1.14.5 (Paper-II/III label safety)
Copy as before, run_tests.bat, then process_and_export.bat on the same folder (do NOT rename data).
sept1804.pdf (Sept 2018 Paper-II, exported as Paper-III before) becomes an exception: mark it Paper-II in the UI.
Do NOT run export_to_app.bat yet. See PAPER_LABEL_V1_14_5.md.

---

# V1.14.3 → V1.14.4 (scanned keys safer)
Copy as before, run_tests.bat, then process_and_export.bat on the same folder (do NOT rename data): wrong
automatic Paper-III answers (Sept 2013 Q31, Oct 2014 Q34/Q36) are withdrawn/corrected. Send questions.json,
questions_paper_iii_archive.json and the reports. Do NOT run export_to_app.bat before the check. See KEY_SAFETY_V1_14_4.md.

---

# V1.14.2 → V1.14.3 (accuracy fixes from the real files)
Copy as before (unzip, copy the files INTO backend, Replace). run_tests.bat. Then process_and_export.bat on the
same folder WITHOUT renaming `data`: earlier automatic approvals are checked again (5 records with incomplete
text lose their approval). Send the 3 report files + questions.json. See REAL_FILES_FIXES_V1_14_3.md.

---

# V1.14.1 → V1.14.2 (faster)
Copy as before (unzip, copy the files INTO backend, Replace all). Run run_tests.bat. Keep the `data` folder
(do not rename it): OCR results are now reused. See SPEED_V1_14_2.md.

---

# V1.14.0 → V1.14.1 (fixes for the biggest exception groups)
1. Copy as before (robocopy). 2. `run_tests.bat`. 3. Rename the old `backend\data` folder to `data_v1_14_0`
(backup; the first-pass records of the old run contain the split statement questions). 4. `process_and_export.bat`
on the Life Sciences folder again. 5. Send `app_export\EXPORT_REPORT.md`, `data\exports\exceptions_ALL.json`,
`data\exports\autonomous_report_ALL.md`. See EXCEPTION_FIXES_V1_14_1.md.

---

# V1.13.x → V1.14 (faster + direct export to the app)
Copy as before (robocopy). Then: `process_and_export.bat` (PDF folder → app JSON) and `export_to_app.bat`
(copy into your app repository, with backup). See APP_EXPORT_V1_14.md.

---

# V1.12.1 → V1.12.2 (tests on Windows)
Only test files and run_tests.bat changed: Tesseract in C:\Program Files is found by the tests, Hindi/Gujarati test
PDFs use Windows fonts (Nirmala UI / Mangal / Shruti), OCR-dependent tests check safety instead of exact counts.
Copy the files as before and run run_tests.bat again.

---

# V1.12 → V1.12.1 (gap fixes: Paper-I, two-column scans, scanned figures, Hindi/Gujarati tips, .bat paths)
Same copy steps (backup code → robocopy new files → run_tests.bat → dry_run.bat → start_workbench.bat).
See GAP_FIXES_V1_12_1.md.

---

# V1.11 → V1.12 (Hindi, Gujarati, Sanskrit + OCR fixes)
1. Same copy steps as below (backup code → robocopy new files → run_tests.bat → dry_run.bat → start_workbench.bat).
2. Tesseract: add Hindi, Sanskrit and Gujarati language data (see INDIC_LANGUAGES_V1_12.md).
3. Old OCR results are read again once (better settings) - the first run after updating takes longer.
See INDIC_LANGUAGES_V1_12.md.

---

# V1.10 → V1.11 (figures crop + math equations)
Same copy steps as V1.10 below (backup code → robocopy new files → run_tests.bat → dry_run.bat → start_workbench.bat).
Database migrates to schema 7 automatically (backup first). Figures: `data\figures\` and `data\exports\figures\`.
See FIGURES_MATH_V1_11.md.

---

# V1.9.4 → V1.10 (AUTONOMOUS MODE)
1. Server bandh karo (Ctrl+C). Code backup: `robocopy "G:\GSET\v19_2_update\backend" "G:\GSET\BACKUP_before_v110\backend_code" /E /XD data .venv __pycache__`
2. Navi files copy: `robocopy "<extract folder>\backend" "G:\GSET\v19_2_update\backend" /E /XD data .venv __pycache__`
3. `run_tests.bat` → 268 passed.
4. Pehla DRY RUN (kai badlatu nathi): `dry_run.bat` → report `gset_dryrun_report_<time>` folder ma.
5. `start_workbench.bat` → http://127.0.0.1:8000/review. PDF upload box ma nakho, athva `data\inbox` folder ma copy karo — baaki badhu automatic.
   Pehli vaar database schema 6 ma migrate thashe (backup pehla).
See AUTONOMOUS_V1_10.md.

---

# V1.9.3 → V1.9.4 (PDF upload → automatic processing)
1. Server bandh karo (Ctrl+C). Code backup lo (data folder ZIP ma nathi, tene kai thatu nathi):
   `robocopy "G:\GSET\v19_2_update\backend" "G:\GSET\BACKUP_before_v194\backend_code" /E /XD data .venv __pycache__`
2. V1.9.4 ni files `backend` upar copy karo: `robocopy "<extract folder>\backend" "G:\GSET\v19_2_update\backend" /E /XD data .venv __pycache__`
3. `run_tests.bat` (temporary folders j vapre chhe).
4. `start_workbench_test.bat` → http://127.0.0.1:8002/review → upar **⚡ PDF upload → badhu automatic** ma PDFs pasand karo → **Upload + Process**.
   Database schema badlatu nathi (5 j rahe chhe).
See ONE_STEP_V1_9_4.md.

---

# V1.9.2 → V1.9.3 (tips + one-command automation) — Windows, isolated test database first

1. Stop the running server (Ctrl+C). Back up code and the test data folder:
   `robocopy "G:\GSET\v19_2_update\backend" "G:\GSET\BACKUP_before_v193\backend_code" /E /XD data .venv __pycache__`
2. Copy the V1.9.3 files over `G:\GSET\v19_2_update\backend` (`data` and `.venv` are not in the ZIP).
3. Tests: `run_tests.bat` (temporary folders only).
4. Check the paths at the top of `run_complete_test.bat` / `start_workbench_test.bat`, then double-click
   `run_complete_test.bat` (CLI) or `start_workbench_test.bat` and open http://127.0.0.1:8002/review →
   **RUN COMPLETE GSET PROCESSING**. The test DB is backed up and migrated to schema 5 on first open.
See AUTOMATION_TIPS_V1_9_3.md.

---

# V1.9.2 — truthful pipeline + OCR for scanned answer keys
1. Diagnose first (read-only, writes only to diagnose_report):
   `.venv\Scripts\python.exe gset_diagnose.py --pdfs "G:\04 life science" --out diagnose_report`
2. If it says PDFs are scans and Tesseract is missing: `winget install -e --id UB-Mannheim.TesseractOCR`,
   close and reopen cmd, run the diagnose again.
3. RUN COMPLETE GSET PROCESSING now reports INCOMPLETE + exact blockers instead of a false COMPLETED.

---

# V1.8 → V1.9 update (one-click complete processing)
Same copy steps as below (back up `data` first; `data` and `.venv` are not in the ZIP). On first start the DB is
backed up and migrated to schema 4 (additive). Then open `/review` → **RUN COMPLETE GSET PROCESSING**.
Optional: `set GSET_APP_DIR=G:\GSET\app for app\<flutter project>` so the run checks the app project folder.
See COMPLETE_PROCESSING_V1_9.md.

---

# V1.7.1 → V1.8 update (automatic PDF classification) — Windows

Close the running server first (Ctrl+C). Your `data` folder and `.venv` are not in the ZIP and are not touched.

```bat
robocopy "G:\GSET\app for app\backend\data" "G:\GSET\BACKUP_before_v18\data" /E
robocopy "G:\GSET\app for app\backend" "G:\GSET\BACKUP_before_v18\backend_code" /E /XD data .venv __pycache__
robocopy "G:\GSET\v18_update\backend" "G:\GSET\app for app\backend" /E /XD data .venv __pycache__
cd /d "G:\GSET\app for app\backend"
.venv\Scripts\python.exe -m pytest -rs tests
```

**Dry run first (writes only to `classification_report`; DB opened read-only, PDFs untouched):**
```bat
.venv\Scripts\python.exe gset_autoclassify.py --pdfs data\uploads --db data\workbench.sqlite3 --out classification_report
```
Open `classification_report\classification.csv`. When satisfied, start the app and on `/review` press
**Re-check all PDFs (dry run)**, then **Apply re-check all PDFs** (DB is backed up to `data\backups\` first;
on first start the schema is migrated v2 → v3, additive only, also after a backup).
Optional OCR for scanned PDFs: install Tesseract to `C:\Program Files\Tesseract-OCR\`. See AUTO_CLASSIFICATION_V1_8.md.

---

# V1.5 → V1.6 update (Windows), without losing `backend\data`

Close the running server first (Ctrl+C in its window).

## 1. Make your own extra backup (in addition to the automatic one)
```bat
robocopy "G:\GSET\app for app\backend\data" "G:\GSET\BACKUP_before_v16\data" /E
robocopy "G:\GSET\app for app\backend" "G:\GSET\BACKUP_before_v16\backend_code" /E /XD data .venv __pycache__
```

## 2. Copy the new files over the old ones
Extract the ZIP to `G:\GSET\v16_update`, then:
```bat
robocopy "G:\GSET\v16_update\gset_workbench_v1.6\backend" "G:\GSET\app for app\backend" /E /XD data .venv __pycache__
```
- `/E` copies new and changed files only. Without `/MIR`, robocopy deletes nothing.
- `data`, `.venv` and your `static\index.html` are not in the ZIP and stay as they are.

## 3. Run the tests (they use temporary folders, never `backend\data`)
Double-click `backend\run_tests.bat`, or run:
```bat
cd /d "G:\GSET\app for app\backend"
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -rs tests
```
Expected: all tests pass and **0 skipped**. On your PC, FastAPI and httpx are installed, so the real HTTP test runs.

## 4. Start the app
Double-click `backend\start_workbench.bat`, or run:
```bat
cd /d "G:\GSET\app for app\backend"
.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```
On first start the database is backed up to `data\backups\` and migrated (additive only).
- Main app: http://127.0.0.1:8000
- Review dashboard: http://127.0.0.1:8000/review → press **Re-check stored PDFs**

## 5. Optional read-only report (changes nothing)
```bat
.venv\Scripts\python.exe gset_recheck.py --pdfs data\uploads --db data\workbench.sqlite3 --out recheck_report
```

## Roll back
Stop the server, then copy the backup back:
```bat
copy /Y "G:\GSET\app for app\backend\data\backups\<backup file>.sqlite3" "G:\GSET\app for app\backend\data\workbench.sqlite3"
robocopy "G:\GSET\BACKUP_before_v16\backend_code" "G:\GSET\app for app\backend" /E
```
