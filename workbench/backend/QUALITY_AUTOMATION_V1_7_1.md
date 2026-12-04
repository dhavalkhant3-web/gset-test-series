# GSET All-Subject Automation V1.7.1 — Quality Automation Add-on

Built on the user-provided current V1.7 backend archive.

## Added
1. `GET /api/automation/quality-audit`
   - Read-only checks across all 36 subjects.
   - Flags missing question text/options, invalid or duplicate question numbers, missing source filename/page, unreconciled official answer, unapproved/review-required state, and expected Gujarati/Hindi script signals.
   - Does not edit or approve records.
2. `GET /api/automation/syllabus-suggestions`
   - Generates transparent keyword-overlap candidates for questions without a syllabus unit.
   - Returns matched terms and scores; never applies mappings.
3. `GET /api/automation/export-all-verified`
   - Downloads a ZIP of existing verified-only JSON exports for populated Paper-II/Paper-III subject combinations.
   - Excludes review-required questions according to existing export validation.

## UI
The All Subjects dashboard now has:
- Run quality audit
- Suggest syllabus mappings
- Download verified JSON ZIP

## Safety / limitations
- No database schema migration or database write was added.
- No uploaded PDF is deleted or modified.
- No answer key is guessed, no syllabus mapping is auto-applied, and no question is auto-approved.
- Bilingual checks are script-presence signals, not translation or semantic proofreading.
- Syllabus suggestions are lexical candidates, not authoritative topic mapping.
- Full official answer-key reconciliation still depends on confirmed, correctly paired official final-key PDFs and the existing reconciliation workflow.
- This update does not build/sign an Android APK; it creates the verified JSON export bundle from currently approved records.

## Install
1. Stop the server with Ctrl+C.
2. Back up `backend\data`.
3. Extract this ZIP to a temporary folder.
4. Copy `backend` contents over the current `G:\GSET\app for app\backend`, excluding `data`, `.venv`, `__pycache__`, `.pytest_cache`.
5. Run `.venv\Scripts\python.exe -m pytest -q tests`.
6. Restart Uvicorn.
7. Open `/all-subjects`; use the new audit/suggestion/export buttons.

## Validation
`pytest -q tests`: 101 passed.
