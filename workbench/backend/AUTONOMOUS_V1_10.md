# GSET Workbench V1.10 — Autonomous mode

**Upload PDF → automatic processing → verified question bank → automatic export.**
Autonomous mode is ON by default in the server (`start_workbench.bat`) and in `gset_run.py`.
`set GSET_AUTONOMOUS=0` (server) or `--review-mode` (CLI) switches back to the old strict human-review mode.

## How PDFs get in (no button needed)
1. **Inbox folder**: copy PDFs into `backend\data\inbox` (or `set GSET_WATCH_DIR=...`). Every 30 s
   (`GSET_WATCH_SECONDS`) new, fully-copied PDFs are imported (read-only, never moved or deleted) and the
   complete processing starts by itself.
2. **Upload box** on `/review` or `/` → processing starts by itself.
3. **CLI**: `gset_run.py --data <folder> --pdfs <folder>` (add `--dry-run` to try it on a temporary copy).

## Pipeline (each step checkpointed, resumable, idempotent)
`scan_classify_pair → auto_resolve_classification → extract_questions → reconcile_keys →
recover_and_resolve → map_syllabus → auto_map_syllabus → generate_tips → auto_approve →
verify_and_audit → exports → app_data_check → integrity_check → report`

| Step | What it does automatically |
|---|---|
| auto_resolve_classification | A file whose only open point is a value its own content states (e.g. `dec1604.pdf`, cover says PAPER-II) is resolved — unless another confirmed file already holds that slot or anything conflicts. Syllabus files with a clear subject are confirmed. |
| recover_and_resolve | Every failing question is re-read with independent methods: word-position rows, sorted text, left/right column split, and for scanned pages a second OCR pass (400 dpi, other segmentation mode). A reading is accepted only if it is complete, not glued to a neighbour (no foreign question number / option marker inside), and corroborated (matches the first read's stem, or two OCR readings agree). Missing question numbers are recovered the same way. Duplicates: identical copies archived, incomplete fragments archived, English + Gujarati halves merged into one record. Then the official key match is retried. Each method runs once per PDF (cached) — bounded, no loops. |
| map_syllabus / auto_map_syllabus | Units re-extracted from the official syllabus if needed (also numbered upper-case headings like `1. MOLECULES AND ...`). Strong matches are written to `syllabus_unit` (`syllabus_unit_source = AUTO_MAPPED`). |
| auto_approve | Approves only records that pass **authoritative validation** (below). |
| integrity_check | SQLite integrity, orphans, no VERIFIED record without approval + official key, no audited record lost, manual overrides intact. |
| report | `exports\autonomous_report_<code>.md`, `exceptions_<code>.json`, verified + draft JSON per paper. |

## Authoritative validation (all must hold for automatic approval)
Confirmed official question paper · text from the native PDF text layer or two agreeing OCR readings ·
question text + four distinct options, not incomplete, no OCR doubt · answer from the official **FINAL** key ·
unique numeric question number, both neighbours present · matched paper/key pair · the key matched ≥ 90 % of
that paper's questions · an independent re-read does not contradict the text · no figure dependence ·
no corrupted / control characters · no option or question glued to another · bilingual text where the
subject requires it · no human rejection.

Anything else becomes an **exception** with its reason (dashboard section "Exceptions", `exceptions_<code>.json`).
Nothing is invented: questions, options, answers and syllabus units come only from the official PDFs.

## Human corrections always win
* A question a human edited is never rewritten by recovery (`human_edited = 1`).
* A human-withdrawn approval is never re-done (`auto_approval_blocked = 1`).
* A manually corrected file is never re-classified.
* Every automatic decision is in `audit_log` (who = AUTO, before/after values); archived records keep their full row in `question_archive`.

## Database
Schema 5 → 6, additive only, automatic backup first. New columns on `questions`: `approval_source`,
`approved_at`, `auto_approval_blocked`, `human_edited`, `syllabus_unit_source`, `recovery_method`,
`auto_validation_reasons`; `pdf_files.override_source`; new tables `audit_log`, `question_archive`,
`recovery_attempts`. One backup per processing run (plus one per upload).

## API
`GET /api/autonomous/status` (mode, inbox watcher, last run) · `GET /api/autonomous/exceptions?subject=04`.
