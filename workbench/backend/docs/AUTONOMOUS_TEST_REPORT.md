# V1.10 autonomous mode - test report (synthetic data, Linux, Python 3.13, PyMuPDF, Tesseract 5.3 eng+guj)

## Test suite

```
268 passed, 1 warning in 96.41s (0:01:36)
```

## Final run on the combined test set (63 PDFs: 55-PDF Life Science set + 9-PDF messy set)

Dry run first (real folder unchanged), then the real run, then a second run (idempotent: 0 changes).

### GSET autonomous processing report - subject 04

Status: **COMPLETED**  ·  run 54dbd839  ·  mode AUTONOMOUS

| Item | Count |
|---|---:|
| PDFs (unique) | 63 |
| PDFs auto-classified | 61 |
| Classification auto-resolved from content | 1 |
| Questions extracted | 294 |
| Questions recovered automatically | 11 |
| Duplicate records archived/merged | 2 |
| Official-key matched | 293 |
| Auto-approved (authoritative validation) | 292 |
| Human-approved | 0 |
| **VERIFIED and exported** | **292** |
| Syllabus auto-mapped | 1 |
| Exceptions: files | 2 |
| Exceptions: questions | 2 |

## Why the remaining questions were not verified

* 1 - question depends on a figure/diagram that is not captured as text
* 1 - no official answer

## Pipeline steps

* scan_classify_pair: DONE (0.02 s)
* auto_resolve_classification: DONE (0.01 s)
* extract_questions: DONE (0.28 s)
* reconcile_keys: DONE (0.09 s)
* recover_and_resolve: DONE (0.22 s)
* map_syllabus: DONE (0.01 s)
* auto_map_syllabus: DONE (0.0 s)
* generate_tips: DONE (0.01 s)
* auto_approve: DONE (0.0 s)
* verify_and_audit: DONE (0.02 s)
* exports: DONE (0.03 s)
* app_data_check: DONE (0.01 s)
* integrity_check: DONE (0.0 s)
* report: DONE (0.02 s)

Integrity: {'sqlite_integrity': 'ok', 'problems': []}

Full exception list: exceptions_04.json · verified exports: gset_*_verified.json

## Independent database checks after the run

* PRAGMA integrity_check = ok, schema 6
* 294 questions + 2 archived duplicates (nothing deleted)
* 0 VERIFIED records without approval or official-key answer
* 0 auto-approved records without an audit-log entry
* stored PDFs byte-identical to the source PDFs

## Limits

* All PDFs are synthetic. Not yet run on the real GSET PDFs (official site not reachable from the build machine).
* The 2 exceptions are correct refusals: a figure question and a question whose answer is missing from the official key.
