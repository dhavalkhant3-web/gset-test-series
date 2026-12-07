# GSET Workbench V1.14.2 — faster runs (free OCR, no new tools)

Run dea92314 (v1.14.1, Life Sciences, 55 PDFs): ~85 min, of which recover_and_resolve 3688 s, extract 632 s,
reconcile_keys 109 s. Results of that run: 954 verified (was 618), 488 question exceptions (was 872).

## What was slow
1. **Answer-key pages were OCRed again on every key reconciliation** — reconcile_keys runs 3 times per paper
   (key step, before and after recovery), each time with 2-4 Tesseract readings per scanned key page.
2. **Scanned-page layout (one Tesseract run per page, two for two-column pages) ran one page after another.**
3. **Column readings of two-column scans ran one page after another.**
4. **A parser improvement made every second reading of a scanned page run again** (the cache held parsed
   questions, not the OCR text).

## Changes
* `ocr_engine.ocr_pages_alt_cached`: the raw Tesseract result of each page and setting (dpi, psm, language) is
  stored in the workspace database once, ever; used for the key readings and the recovery readings
  (ocr_alt / ocr_alt2 / ocr_alt3). Parser changes re-parse the stored text. OCR errors are not stored.
* `scan_layout.prefetch_structures`: layout OCR of all scanned pages of a paper in parallel (threads run only
  Tesseract; all database writes in the main thread). Same results as before (test).
* `scan_layout.column_texts`: column readings of two-column pages in parallel.

Measured here (4 cores, 12 scanned pages): layout 14.6 s → 6.3 s. The gain on your PC depends on its cores.
Biggest gain: from the SECOND run on the same `data` folder (cached OCR) — do not rename `data` any more.

Results are unchanged by these changes (all tests identical); accuracy rules unchanged.

## Tests
354 passed, 0 skipped (Linux), 3 new (cache once-only, failed OCR not cached, parallel = serial layout).
