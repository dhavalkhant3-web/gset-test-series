# GSET Workbench V1.9 — one-click complete processing, speed, strict verification

## RUN COMPLETE GSET PROCESSING
Dashboard button (`/review`) or `POST /api/pipeline/run` (`subject_code=04`, or `ALL`; runs in the background;
progress at `GET /api/pipeline/status`). Steps, each checkpointed in table `pipeline_runs`:

1. `scan_classify_pair` – hash (cached), dedupe (never deletes), classify (filename + text + OCR), pair.
2. `extract_questions` – only workspaces whose question paper is confirmed; cross-page questions joined;
   pages without text are OCRed (cached); incomplete questions flagged, never filled in.
3. `reconcile_keys` – only workspaces with a matched FINAL key; approved answers are never changed.
4. `map_syllabus` – provisional suggestions (`syllabus_suggestion*` columns); `syllabus_unit` is never written.
5. `verify_and_audit` – strict 8-condition gate → `verification_status` / `verification_reasons`.
6. `exports` – `data/exports/gset_<code>_PaperII|PaperIII_verified|draft.json`.
7. `app_data_check` – schema validation, no draft in verified, no Paper-II/III mixing; checks the app project
   folder if `GSET_APP_DIR` is set.
8. `report` – counts saved in `pipeline_runs.report_json`.

Resumable: if a step fails, the next run continues from it. Idempotent: a second run adds nothing.
The DB is backed up before every run. Nothing is approved automatically.

## Strict verification gate (VERIFIED only if all hold)
1 source PDF is a confirmed official question paper · 2 human-approved, four options, not incomplete, OCR flag
cleared by a human · 3 answer from the official FINAL key (`OFFICIAL_KEY`/`OFFICIAL_APPROVED`; a manual answer is
not enough) · 4 numeric, unique question number · 5 confirmed session + Paper-II/III and matched paper/key pair ·
6 Gujarati + English text present for bilingual-medium subjects · 7 no CONFLICT/AMBIGUOUS/DELETED status ·
8 no review flag. Verified exports use the same gate.

## Speed
* SHA-256 cache (path + size + mtime) – unchanged files are never re-read.
* OCR cache per (PDF SHA-256, page, dpi, language) in `ocr_cache` – a page is OCRed once, ever.
* PDFs read/rendered serially (PyMuPDF is not thread-safe); Tesseract runs in parallel
  (`GSET_WORKERS`, default min(4, CPUs-1)), one OpenMP thread each.
* Classification reads only the first 3 pages; batched DB writes; indexes on status/sha.
* `eng+guj` OCR automatically when Tesseract's Gujarati language is installed.

Benchmark (69 PDFs / 238 MB incl. scans): cold classify 43.8 s → 20.1 s; forced re-classify 40.2 s → 0.33 s;
dashboard 0.40 s → 0.006 s per call; unchanged re-check 0.61 s → 0.02 s.

## Syllabus suggestions
IDF-weighted keyword matching against the official units of the same subject (from the syllabus PDF).
PROVISIONAL needs score ≥ 0.30, ≥ 2 distinctive terms and a clear margin; otherwise REVIEW / NO_MATCH.
No embedding model is used (none available offline).
