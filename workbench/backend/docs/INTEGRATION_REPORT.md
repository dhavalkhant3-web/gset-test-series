# GSET Master Automation Workbench V1.6 — integration report

Date: 23 Nov 2026. Basis: the V1.5 `app.py` and `requirements.txt` you uploaded. Your `static/index.html`, `data/` (database and PDFs) and `.venv` arrived as empty placeholders, so **nothing here has been run against your real database or your 55 real PDFs.**

## 1. Audit of V1.5 `app.py` (verified in code)

| # | Where (V1.5 line) | Problem | Effect |
|---|---|---|---|
| 1 | `bulk_upload` L195–198 | Every upload stores the file again under a new random name; no content hash | Re-uploading 55 PDFs 5 times = 275 stored files |
| 2 | `bulk_upload` L218–227 | New workspaces are inserted on every upload; existing ones are never reused | Workspaces multiply (27 per upload in the simulation, 135 after 5 uploads) |
| 3 | `reclassify_existing` L274–276 | "Unique" means unique *stored name*, not unique content | Re-check reports 275 "unique PDFs" |
| 4 | `reclassify_existing` L294–297, L362 | `year_workspaces` = number of session/paper groups, not real workspaces; old duplicates never merged | Count shown does not match the workspaces in the database |
| 5 | `classify_pdf` L176–179 | A `(1)` suffix plus a same-name sibling is treated as an answer key | False keys if `(1)` is a plain duplicate |
| 6 | `detect_paper_type` L128–138 | Paper read only from `p?04` at the very end of the name, else from the first "paper …" in the PDF text | `dec0204.pdf` silently became Paper-III; any other suffix falls back to text guessing |
| 7 | `detect_session` L161–166 | If the name fails, any month and year in the PDF text becomes the session | Wrong session (e.g. a key's publication date) → extra workspaces |
| 8 | `extract_all` L383–393, `extract` L418–425 | Inserts every candidate again on each run | Duplicate questions (50 extra per run in the simulation) |
| 9 | `extract_all` L397–403, `import_key` L477–485 | Weak key regex; overwrites `official_answer` even on approved questions; no history | Verified answers can change silently |
| 10 | `upload_pdf` L105–116 | No document record, no dedupe, no paper/session check | A Paper-III PDF can be attached to a Paper-II workspace |
| 11 | `export_json` L488–505 | Exports every question, approved or not; no schema check | Unverified records in exports |
| 12 | `pdf_text` L47–52 | PDF never closed | File locks on Windows |
| 13 | `health` L89 | Reports version 1.0.0 | Wrong version shown |

The 275 you saw equals exactly 55 × 5, which fits issue 1 + 3 (five uploads of the same set). The 13 and 31 workspaces depend on your real filenames, so I can't confirm them without your data.

## 2. What changed

| File | Status |
|---|---|
| `app.py` | Rewritten as thin routes over `workbench_core.py`. Every V1.5 endpoint kept, same main response keys |
| `workbench_core.py` | **New.** Migration + backups, SHA-256 inventory, idempotent re-check, upload, pairing, extraction, key reconciliation, syllabus, dashboard, exports |
| `gset_classifier.py` | **New** (from the earlier ZIP), plus legacy names `dec0204`/`jy0604`, month-boundary check, content-based suggestions |
| `gset_recheck.py` | **New.** Read-only command-line re-check report |
| `static/review.html` | **New.** Review dashboard at `/review` |
| `docs/export_schema.json` | **New.** JSON Schema for paper exports |
| `requirements-dev.txt`, `run_tests.bat`, `start_workbench.bat` | **New** |
| `tests/` | **New.** 94 tests, plus your original V1.5 `app.py` copy in `tests/legacy_v15/` for the before/after simulation |
| `requirements.txt`, `static/index.html`, `data/` | Not changed / not included |

## 3. How each requirement is now handled

- **Backup**: on first start, the database is copied to `data\backups\workbench_<timestamp>_before_migration_v2.sqlite3` before any change. Every re-check, upload, extraction, key import and manual correction also backs up first. An identical consecutive backup is skipped.
- **Migration**: additive only (new tables `pdf_files`, `answer_history`, `extraction_flags`, `recheck_runs`; new nullable columns). No row is deleted or reset. V1.5 code can still open the database. Rollback = stop the server and copy a backup over `workbench.sqlite3`.
- **Duplicates**: one `pdf_files` row per unique SHA-256. Extra copies stay on disk and in `documents`, marked `active=0, duplicate_of=<id>`, never deleted. Upload refuses to store identical content again.
- **Re-check** (`POST /api/recheck`, and the old `/api/bulk/reclassify`): re-reads stored PDFs without re-upload. Second and later runs make **0 database changes** (tested).
- **Workspaces**: one per subject + session + paper. Duplicate V1.5 workspaces are merged into the one holding the most questions and are hidden but kept (`merged_into`). Empty superseded ones are archived, not deleted. Their questions are never moved or deleted; the dashboard lists them.
- **Paper-II / Paper-III**: never linked across. Single upload refuses a mismatched paper, session or subject (HTTP 409). Extraction and key import skip any file whose metadata does not match the workspace. Each question stores `paper_type`, `exam_session`, `subject_code`.
- **Pairing**: only an exact 1 question paper : 1 key with the same subject, session and paper is OK. Everything else is REVIEW_REQUIRED with a reason. A `(1)` suffix is never evidence; answer keys are recognised from the PDF text.
- **Extraction**: idempotent. Stores source file, SHA-256 and page. Flags pages with no text (OCR needed), pages with images, missing options, repeated or missing question numbers. Symbols such as ² µ ± are kept.
- **Answer keys**: imported only from one verified key whose metadata matches. Conflicting entries → AMBIGUOUS; X/*/deleted → DELETED_OR_BONUS; no answer → MISSING. Approved answers are never changed (→ CONFLICT). Every change is logged in `answer_history`. A manual change to an approved answer needs `confirm_verified_change` + `change_reason` and removes approval.
- **Syllabus**: one shared copy per file, linked to both Paper-II and Paper-III workspaces. "Unit …" headings are extracted with original wording, marked AUTO_EXTRACTED_REVIEW_REQUIRED. Question-to-unit mapping stays manual.
- **Review dashboard** (`/review`): all counts, pairing, extraction, OCR, syllabus, duplicates and export readiness. Each review item shows filename, session, paper, type, reason and evidence-based suggestion, plus a manual-correction form. Filters for subject, session, paper and document type.
- **Exports**: Paper-II and Paper-III separately (verified-only, or draft with review records clearly labelled), syllabus JSON, answer-key reconciliation report, review-required report. Every paper export is validated against `docs/export_schema.json` before it is written.

## 4. Test results (this environment: Linux, Python 3.13)

```
py_compile: OK (app.py, workbench_core.py, gset_classifier.py, gset_recheck.py, tests)
collected 94 items
tests/test_before_after_v15.py ..           (V1.5 simulation + V1.6 on that data)
tests/test_frontend.py .                    (review.html script run in Node with a fake DOM)
tests/test_gset_classifier.py ...... (70)   (filename + content classification)
tests/test_routes.py ..s                    (route handlers; real HTTP test SKIPPED)
tests/test_workbench_core.py ...... (18)    (migration, re-check, upload, pairing, extraction, keys, syllabus, exports)
93 passed, 1 skipped
SKIPPED: test_http_endpoints — fastapi and httpx are not installed in this environment
```

Limits of these results:
- **FastAPI is not installed here** (package installs are blocked). Route handlers were called directly through a test-only stand-in; real HTTP routing, form parsing and file upload were **not** tested. `run_tests.bat` on your PC runs the real HTTP test.
- **PyMuPDF is not installed here.** The code fell back to pypdf. The PyMuPDF path runs only on your PC.
- All PDFs in the tests are synthetic, not your official GSET files.

## 5. Before / after counts (synthetic 55-PDF set, uploaded 5 times with the original V1.5 code)

| Count | V1.5 state | After V1.6 re-check |
|---|---:|---:|
| PDF files on disk | 275 | 275 (none deleted) |
| Unique files (SHA-256) | 55 (V1.5 reported 275) | 55 |
| Duplicate copies | 220 | 220 (marked, kept) |
| Document records | 400 | 400 (80 active) |
| Question papers | 135 | 27 |
| Answer keys | 130 | 26 |
| Syllabi | 5 | 1 |
| Unidentified | 5 | 1 |
| Paper-II documents | 130 | 26 |
| Paper-III documents | 140 | 26 |
| Review required | 10 | 2 |
| Workspaces | 135 | 27 active (108 merged, kept) |
| Questions | 100 (incl. 50 duplicates) | 100 (kept; 10 duplicate groups reported) |
| Approved answers | 1 | 1 (unchanged) |
| Second re-check DB changes | — | 0 |

Your real numbers will differ. To get them: start V1.6 once, which backs up and migrates, then open `/review`, or run `gset_recheck.py` read-only.

## 6. Remaining items (not done or not verifiable here)

1. Not run against your real `workbench.sqlite3` or real 55 PDFs.
2. Real HTTP API tests and PyMuPDF text extraction not run here; run `run_tests.bat`.
3. `static/index.html` was not received: the old UI was not changed or tested. Its API calls keep working because the endpoints and response keys are unchanged.
4. OCR is not performed: scanned pages are flagged NO_TEXT_LAYER for manual entry.
5. Figures are flagged per page, not cut out as images.
6. The answer-key parser was tested only on a simple "number answer" layout. Real final keys with tables or booklet series may come out AMBIGUOUS/MISSING (it fails closed). One real final-key PDF is needed to tune it.
7. Duplicate questions created by V1.5 extraction are kept, not deleted. Deciding which copy to keep is a manual step (the dashboard lists them).
8. Question-to-syllabus-unit mapping is manual by design.
9. Flutter/Android build not tested (no Flutter or Android tools here).
10. Nothing was committed or pushed to GitHub.
