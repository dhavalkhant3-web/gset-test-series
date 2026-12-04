# GSET Workbench V1.9.3 — question-wise tips, truthful OCR status, one-command run

## What is new
| Area | Change |
|---|---|
| Extraction error | `UNIQUE constraint failed: extraction_flags.id` fixed: atomic upsert on the stable flag id (paper, file, page, kind) + one extraction per workspace at a time (a double click waits, then adds nothing). |
| Tips | Every question gets `tip`, `tip_status`, `tip_source`, `tip_review_required` (schema 5, additive). |
| Pipeline | New step `generate_tips` between `map_syllabus` and `verify_and_audit`. Resumes as before. |
| OCR | Tesseract found on PATH, `GSET_TESSERACT_CMD` or `C:\Program Files\Tesseract-OCR\tesseract.exe`. Missing English data (`eng.traineddata`) is reported and blocks the run; missing Gujarati data is a warning. Pages that still have no text when OCR cannot run block the run. |
| Dashboard | `/review`: progress table per paper, tip cards, question review queue with an editable Tip column, single and batch tip approval. |
| CLI | `gset_run.py` = RUN COMPLETE GSET PROCESSING from the command line (refuses the production `backend\data` folder). |
| Exports | Draft and verified JSON carry the four tip fields; JSON can be re-imported to restore tips (`POST /api/tips/import`). |

## Tip rules (enforced in `tip_generator.py`)
* The generator never receives the official answer, answer status or approval; changing the answer cannot change the tip.
* Built only from the question text, options, a figure on the source page, and the syllabus unit (official, or a provisional suggestion labelled "provisional").
* Formulas come only from a fixed table of standard textbook relations (Hardy-Weinberg, Michaelis-Menten, Henderson-Hasselbalch, Nernst, Beer-Lambert, ...). Otherwise numerical questions get the first calculation step.
* Assertion-reason, statement, match-the-following, sequence and NOT/EXCEPT questions get a method hint; conceptual questions get the key terms of the question plus a recall prompt (no facts asserted).
* A tip never quotes the full text of any option.
* `REVIEW_REQUIRED` (empty or "PRELIMINARY (verify against the source page): ..." tip) when the question is empty/very short, options are missing or marked incomplete, OCR confidence < 70 or unknown, characters are corrupted, or the question depends on a figure.
* Automatic tips are `DRAFT`. Only a human makes a tip `APPROVED` (preliminary or empty tips cannot be approved until edited). Human-edited and approved tips are never overwritten by regeneration. Every change is logged in `tip_history`.
* Tips are not part of the verification gate: a tip never verifies or un-verifies a question, and approving a tip does not approve the question.

## Database migration (schema 4 → 5)
Automatic on first start, after a timestamped backup in `data\backups\`. Additive only:
* `questions`: `tip`, `tip_status`, `tip_source`, `tip_review_required`, `tip_reasons`, `tip_input_hash`, `tip_generator_version`, `tip_updated_at`, `tip_approved_at`
* new table `tip_history`
No existing row or column is changed. Rollback = restore the backup.

## API
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/review/questions?subject=04&paper_type=&tip_status=` | review queue with tips |
| PATCH | `/api/questions/{id}/tip` `{"tip": "...", "approve": true}` | edit / approve one tip |
| POST | `/api/tips/approve` `{"ids": [...]}` | batch approval (empty/preliminary skipped with reason) |
| POST | `/api/tips/generate` (form `subject_code`, `force`) | create/refresh automatic tips |
| POST | `/api/tips/import` (exported JSON) | restore tips from an export |
| GET | `/api/progress?subject=04` | per-paper progress + blockers |
| GET | `/api/ocr/status` | Tesseract path, languages, problems |

## Export fields (added to every question)
`tip` (string), `tip_status` (`DRAFT` / `REVIEW_REQUIRED` / `APPROVED` / `NOT_GENERATED`), `tip_source` (e.g. `question_structure+question_content+syllabus`, `formula_reference`, `manual`), `tip_review_required` (boolean). `schema_version` stays `1.0` (fields added, none removed).
