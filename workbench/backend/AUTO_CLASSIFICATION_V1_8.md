# GSET Workbench V1.8 — Automatic PDF classification (Life Science, code 04)

## What it does
Every stored PDF is classified from three independent sources, and each decision keeps its evidence:

| Source | What is read |
|---|---|
| Filename | `dec02p304` → December 2002, **Paper-III**, subject **04**. `p2`/`p3` = paper; the trailing `04` is the subject code, never the paper. `aug1704` → paper **UNKNOWN**. ` (1)`, ` - Copy` are ignored. |
| PDF text layer | All pages are read; page 1 (+ page 2 if page 1 is a bare cover) is the heading for subject, paper and session. |
| OCR (Tesseract) | Only when the text layer is empty/too short. First 2 pages at 300 dpi. Mean word confidence is recorded. |

Stored per file (table `pdf_files`, new nullable columns): `detected_subject`, `detected_subject_code`,
`detected_paper`, `detected_document_type`, `detected_session`, `confidence_score`, `evidence_text`,
`evidence_json` (all sources + conflicts), `classification_method` (filename / pdf_text / OCR / combined),
`auto_classified`, `text_source`, `conflict_count`, `key_kind` (FINAL / PROVISIONAL / UNSPECIFIED).

## When a file is auto-classified (status OK)
All of these must hold, otherwise the file is **REVIEW_REQUIRED**:
1. The document type comes from the PDF's own content (not from the filename).
2. Nothing conflicts between filename and content (subject, session, paper, type).
3. Question papers / answer keys: the paper number is stated by **both** filename and content, and they agree.
4. OCR (if used) has mean confidence ≥ 60.
5. Confidence score ≥ 0.85. Answer keys must not be provisional.

Confidence = weighted evidence (type 0.35, paper 0.25, subject 0.20, session 0.20; a single source earns
less than agreement; OCR evidence is scaled by OCR confidence; any conflict caps the score at 0.49).

## Conflicts and unknowns
* Filename and content disagree → the attribute becomes UNKNOWN, file goes to the **Needs review** holding
  workspace, both values are saved in `evidence_json` and shown in red on the dashboard. Nothing is overwritten silently.
* Paper only in content (e.g. `aug1704.pdf` whose cover says PAPER-III) → paper stays UNKNOWN with a *suggestion*.
* OCR uncertain → OCR evidence is not used; paper stays UNKNOWN unless the filename states it (still REVIEW).

## Answer keys
* Recognised only from an answer-key **title line** in the PDF's own heading ("FINAL ANSWER KEY"…),
  and only when the document has no question-paper structure.
* Options, "Ans: B" lines, or a sentence like "the answer key will be published" never make a question paper a key.
* A key without a title, or a title on a question-paper layout, is not auto-classified.
* A workspace pairing is OK only for exactly one OK question paper + one OK key with the same subject,
  session and paper, and the key's text says FINAL/official (or a human confirmed it via manual correction).
* Verified JSON export and "export ready" now additionally require that pairing to be OK.

## Using it
* Review dashboard (`/review`): **Re-check all PDFs (dry run)** shows counts and every DB change it *would* make;
  writes nothing. **Apply re-check all PDFs** backs up the DB first, re-classifies everything except manual
  corrections, and rebuilds workspaces/pairings. Filters: Subject, Paper, Session, Doc type, Status, Method.
* API: `POST /api/classification/recheck-all` (`dry_run=true` default), `GET /api/classification/files?subject=&paper_type=&session=&doc_type=&status=&method=`,
  `GET /api/classification/ocr-status`.
* Read-only report from the command line (writes only to `--out`):
  ```bat
  .venv\Scripts\python.exe gset_autoclassify.py --pdfs data\uploads --db data\workbench.sqlite3 --out classification_report
  ```

## OCR on Windows (optional but needed for scanned PDFs)
Install Tesseract (e.g. the UB-Mannheim build) to `C:\Program Files\Tesseract-OCR\` — it is found automatically,
or set `GSET_TESSERACT_CMD` to the full path of `tesseract.exe`. Without Tesseract, scanned PDFs are sent to
review with the reason "OCR unavailable". `GSET_OCR=0` disables OCR.

## Safety
* PDFs are never modified, moved or deleted; duplicates are only reported.
* Schema v2 → v3 is additive (new nullable columns); the DB is backed up before migration and before every apply.
* Manual corrections (`manual_override=1`) are never re-classified. Questions are never auto-approved.
* Dry run opens the database read-only and does not migrate it.
