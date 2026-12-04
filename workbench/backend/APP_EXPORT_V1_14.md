# GSET Workbench V1.14 — faster, and straight to the app's JSON

## One click
* `process_and_export.bat` — asks for a PDF folder (any subjects, any number), processes everything,
  writes app files to `backend\app_export\assets\subjects\<subject>\` (questions.json, papers.json,
  subject_metadata.json, figures\, Paper-III in questions_paper_iii_archive.json). Your app repository is not touched.
* `export_to_app.bat` — asks for your app repository folder (with pubspec.yaml) and copies the results in:
  sessions the repository already has are kept unchanged and not exported again; replaced files are backed up
  to `_workbench_backup_<time>\`; new figure folders are added to pubspec.yaml; counts in subjects.json updated.
  Then check and commit with GitHub Desktop.

## What is exported
Default: VERIFIED records only (official question paper + official final key + complete record).
`answer` = letter, `Z` = not evaluated. `image_asset` = printed question (scans, complex formulas) or the cropped
figure. `source_verified` = true only when the text came from the PDF's text layer; scanned questions are
verified against the official key by two agreeing OCR readings, keep `source_verified: false` and show the
printed image (`--ocr-as-verified` changes that). `--include-review` also exports the rest with review_flag.

## Faster
Scanned pages: one shared line layout per page (instead of three Tesseract runs) for two-column detection,
question positions and snapshots. Measured on the 6 real papers (3 scanned papers + keys): whole run 368 s,
figures step 12 s; results unchanged (207 verified). On the 55-PDF Life Science folder the figures step took
914 s before this change.
