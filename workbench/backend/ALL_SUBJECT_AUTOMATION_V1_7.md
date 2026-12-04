# GSET All-Subject Automation V1.7

## What is included
- Official GSET 2026 catalog for subject codes 01–36 (`subject_catalog.py`).
- `/all-subjects` dashboard showing per-subject workspaces, documents, review counts, draft question counts, and approved counts.
- `/api/subjects` catalog endpoint.
- `/api/automation/overview` read-only 36-subject overview.
- `/api/automation/bulk-upload` mixed-subject PDF intake. It uses filename/classifier evidence; uncertain files remain in the Unassigned/review queue.
- `/api/automation/recheck-all` re-checks the shared inventory once and routes files with explicit subject codes.
- `/api/automation/extract-all-drafts` extracts only from confirmed Paper-II/Paper-III workspaces into review-required drafts. It never auto-approves questions.

## Safety
- Existing `data` and `.venv` folders are not included in this update archive.
- No database reset or deletion is performed by the new endpoints.
- Original PDFs remain stored in the existing uploads directory; SHA-256 deduplication remains in place.
- Subject identification depends on filename or PDF evidence. Ambiguous files remain in review/Unassigned.
- Extraction is draft-only. Official final answer-key reconciliation and human source verification are still required before approval/export.
- Paper-II and Paper-III remain separate workspaces.

## Install on Windows
1. Stop the running server with Ctrl+C.
2. Make a backup of `G:\GSET\app for app\backend\data` before copying.
3. Extract this archive to a temporary folder.
4. Copy the archive's backend files over `G:\GSET\app for app\backend`, excluding `data`, `.venv`, and `__pycache__`.
5. From CMD:
   ```cmd
   cd /d "G:\GSET\app for app\backend"
   .venv\Scripts\python.exe -m pytest -q tests
   .venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
   ```
6. Open `http://127.0.0.1:8000/all-subjects`.

## Tests
The full automated test suite completed: **97 passed** in the build environment.

## Scope limitation
This is the first all-subject automation foundation, not a claim that all 36 subjects' source PDFs have been ingested or verified. The mixed-subject uploader can route only when reliable subject/session/paper evidence is available. Unknown files require review. No verified JSON should be exported until the relevant source papers, official final keys, and syllabus mappings have been checked.
