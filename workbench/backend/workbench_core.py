"""
GSET Master Automation Workbench - core logic (V1.6).

No FastAPI imports here, so every rule can be tested without a web server.
app.py routes are thin wrappers around the Workbench class.

Data-safety rules (enforced in code):
  * never deletes a database row, an uploaded PDF or the database
  * timestamped SQLite backup before every schema migration and every
    data-correcting operation (re-check, upload, extraction, key import,
    manual correction); identical consecutive backups are skipped
  * schema changes are additive only (new tables / new nullable columns),
    so the V1.5 code can still open the database; rollback = restore backup
  * an approved (human-verified) answer is never changed silently
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
import uuid
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, Iterable, Optional

import gset_classifier as gc
import auto_classifier as ac
import ocr_engine
import syllabus_mapper
import threading
import tip_generator as tips
from subject_catalog import BY_CODE as GSET_SUBJECTS

CORE_SCHEMA_VERSION = 7
OFFICIAL_KEY_STATUSES = ("OFFICIAL_KEY", "OFFICIAL_APPROVED")
TESSERACT_INSTALL = ("winget install -e --id UB-Mannheim.TesseractOCR   (then reopen the terminal; for Gujarati "
                     "also copy guj.traineddata into C:\\Program Files\\Tesseract-OCR\\tessdata)")
PIPELINE_STEPS = ("scan_classify_pair", "auto_resolve_classification", "extract_questions", "reconcile_keys",
                  "recover_and_resolve", "figures_and_math", "map_syllabus", "auto_map_syllabus",
                  "generate_tips", "auto_approve", "verify_and_audit", "exports", "app_data_check",
                  "integrity_check", "report")
_PIPELINE_LOCK = threading.Lock()
_EXTRACT_LOCKS: dict = {}                 # workspace id -> lock; one extraction per workspace at a time
_EXTRACT_LOCKS_GUARD = threading.Lock()
CLASSIFIER_VERSION = ac.AUTO_CLASSIFIER_VERSION   # bump => every non-manual file is re-classified
APP_VERSION = "1.14.22"
# V1.14.22 (user decision 2026-12-12): subjects printed in two languages - the automation reads and checks the
# English text; the Gujarati / Hindi text is read from the official page by the reviewer (reviewed_text GU lines),
# never taken from OCR. A question reaches the app only with both.
SECOND_LANGUAGE_FROM_REVIEW = True

PAPER_TYPES = ("Paper-I", "Paper-II", "Paper-III")
KIND_BY_TYPE = {gc.QUESTION_PAPER: "question", gc.ANSWER_KEY: "key",
                gc.SYLLABUS: "syllabus", gc.UNIDENTIFIED: "unknown"}
TYPE_BY_KIND = {v: k for k, v in KIND_BY_TYPE.items()}
HOLDING_SESSION, HOLDING_PAPER = "Needs review", "Unassigned"
SESSION_RE = re.compile(r"^(January|February|March|April|May|June|July|August|September|October|"
                        r"November|December) (19|20)\d{2}$")
ANSWER_VALUES = ("A", "B", "C", "D", "1", "2", "3", "4")

BASE_SCHEMA = """
CREATE TABLE IF NOT EXISTS papers(
  id TEXT PRIMARY KEY, subject_code TEXT, subject_name TEXT, exam_session TEXT,
  paper_type TEXT, question_pdf TEXT, key_pdf TEXT, syllabus_pdf TEXT,
  created_at TEXT, status TEXT DEFAULT 'Draft'
);
CREATE TABLE IF NOT EXISTS questions(
  id TEXT PRIMARY KEY, paper_id TEXT, qno TEXT, question TEXT,
  option_a TEXT, option_b TEXT, option_c TEXT, option_d TEXT,
  official_answer TEXT, extracted_answer TEXT, syllabus_unit TEXT,
  source_file TEXT, source_page INTEGER, confidence REAL DEFAULT 0,
  review_flag INTEGER DEFAULT 1, review_note TEXT DEFAULT 'Needs verification',
  approved INTEGER DEFAULT 0,
  FOREIGN KEY(paper_id) REFERENCES papers(id)
);
CREATE TABLE IF NOT EXISTS syllabus_units(
  id TEXT PRIMARY KEY, paper_id TEXT, unit_name TEXT, description TEXT
);
CREATE TABLE IF NOT EXISTS documents(
  id TEXT PRIMARY KEY, paper_id TEXT, kind TEXT, original_name TEXT,
  stored_name TEXT, exam_session TEXT, uploaded_at TEXT,
  FOREIGN KEY(paper_id) REFERENCES papers(id)
);
"""

ADDED_COLUMNS = {
    "papers": [("workspace_key", "TEXT"), ("merged_into", "TEXT"), ("archived", "INTEGER DEFAULT 0"),
               ("pairing_status", "TEXT"), ("pairing_reason", "TEXT"), ("updated_at", "TEXT")],
    "documents": [("sha256", "TEXT"), ("active", "INTEGER DEFAULT 1"), ("duplicate_of", "TEXT"),
                  ("paper_type", "TEXT"), ("subject_code", "TEXT"), ("status", "TEXT"),
                  ("review_reason", "TEXT")],
    "questions": [("paper_type", "TEXT"), ("exam_session", "TEXT"), ("subject_code", "TEXT"),
                  ("source_sha256", "TEXT"), ("answer_status", "TEXT"), ("answer_source_file", "TEXT"),
                  ("answer_source_page", "INTEGER"), ("ocr_flag", "INTEGER DEFAULT 0"),
                  ("created_at", "TEXT"),
                  # V1.9 (schema 4)
                  ("extraction_method", "TEXT"), ("ocr_confidence", "REAL"), ("end_page", "INTEGER"),
                  ("incomplete", "INTEGER DEFAULT 0"),
                  ("syllabus_suggestion", "TEXT"), ("syllabus_suggestion_unit_id", "TEXT"),
                  ("syllabus_confidence", "REAL"), ("syllabus_method", "TEXT"), ("syllabus_evidence", "TEXT"),
                  ("syllabus_status", "TEXT"), ("verification_status", "TEXT"), ("verification_reasons", "TEXT"),
                  # V1.9.3 (schema 5): question-wise tip / hint, separate from the official answer
                  ("tip", "TEXT"), ("tip_status", "TEXT"), ("tip_source", "TEXT"),
                  ("tip_review_required", "INTEGER DEFAULT 0"), ("tip_reasons", "TEXT"), ("tip_input_hash", "TEXT"),
                  ("tip_generator_version", "TEXT"), ("tip_updated_at", "TEXT"), ("tip_approved_at", "TEXT"),
                  # V1.10 (schema 6): autonomous mode - who approved, human locks, auto syllabus, recovery
                  ("approval_source", "TEXT"), ("approved_at", "TEXT"), ("auto_approval_blocked", "INTEGER DEFAULT 0"),
                  ("human_edited", "INTEGER DEFAULT 0"), ("syllabus_unit_source", "TEXT"),
                  ("recovery_method", "TEXT"), ("auto_validation_reasons", "TEXT"),
                  # V1.11 (schema 7): cropped figures, math notation, question snapshot
                  ("question_latex", "TEXT"), ("options_latex", "TEXT"), ("figures", "TEXT"),
                  ("has_figure", "INTEGER DEFAULT 0"), ("math_level", "TEXT"), ("question_image", "TEXT"),
                  ("media_version", "TEXT"), ("media_hash", "TEXT")],
    "syllabus_units": [("subject_code", "TEXT"), ("source_sha256", "TEXT"), ("source_page", "INTEGER"),
                       ("unit_no", "TEXT"), ("status", "TEXT"), ("created_at", "TEXT")],
}

# V1.8 (schema 3): classification evidence, one value per unique file. Additive, nullable.
EVIDENCE_COLUMNS = [("detected_subject", "TEXT"), ("detected_subject_code", "TEXT"), ("detected_paper", "TEXT"),
                    ("detected_document_type", "TEXT"), ("detected_session", "TEXT"), ("confidence_score", "REAL"),
                    ("evidence_text", "TEXT"), ("evidence_json", "TEXT"), ("classification_method", "TEXT"),
                    ("auto_classified", "INTEGER DEFAULT 0"), ("text_source", "TEXT"), ("conflict_count", "INTEGER"),
                    ("key_kind", "TEXT")]
EVIDENCE_FIELDS = [n for n, _t in EVIDENCE_COLUMNS]

NEW_TABLES = """
CREATE TABLE IF NOT EXISTS pdf_files(
  sha256 TEXT PRIMARY KEY, stored_name TEXT, original_name TEXT, size INTEGER, page_count INTEGER,
  doc_type TEXT, subject_code TEXT, exam_session TEXT, year INTEGER, month INTEGER, paper_type TEXT,
  status TEXT, review_reason TEXT, suggestion TEXT, classification_source TEXT,
  manual_override INTEGER DEFAULT 0, classifier_version TEXT, first_seen TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS answer_history(
  id TEXT PRIMARY KEY, question_id TEXT, old_answer TEXT, new_answer TEXT,
  changed_at TEXT, source TEXT, reason TEXT
);
CREATE TABLE IF NOT EXISTS extraction_flags(
  id TEXT PRIMARY KEY, paper_id TEXT, sha256 TEXT, page INTEGER, kind TEXT, detail TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS recheck_runs(
  id TEXT PRIMARY KEY, ran_at TEXT, trigger TEXT, backup_file TEXT, db_changes INTEGER, counts_json TEXT
);
CREATE TABLE IF NOT EXISTS file_hash_cache(
  path TEXT PRIMARY KEY, size INTEGER, mtime_ns INTEGER, sha256 TEXT, checked_at TEXT
);
CREATE TABLE IF NOT EXISTS ocr_cache(
  sha256 TEXT, page INTEGER, dpi INTEGER, lang TEXT, text TEXT, mean_conf REAL, words INTEGER, error TEXT,
  created_at TEXT, PRIMARY KEY(sha256, page, dpi, lang)
);
CREATE TABLE IF NOT EXISTS pipeline_runs(
  id TEXT PRIMARY KEY, started_at TEXT, finished_at TEXT, status TEXT, subject_code TEXT,
  steps_json TEXT, report_json TEXT
);
CREATE TABLE IF NOT EXISTS tip_history(
  id TEXT PRIMARY KEY, question_id TEXT, old_tip TEXT, new_tip TEXT, old_status TEXT, new_status TEXT,
  source TEXT, changed_at TEXT
);
CREATE TABLE IF NOT EXISTS audit_log(
  id TEXT PRIMARY KEY, at TEXT, actor TEXT, action TEXT, entity TEXT, entity_id TEXT, details TEXT
);
CREATE TABLE IF NOT EXISTS question_archive(
  id TEXT PRIMARY KEY, question_id TEXT, paper_id TEXT, row_json TEXT, archived_at TEXT, reason TEXT,
  kept_question_id TEXT
);
CREATE TABLE IF NOT EXISTS recovery_attempts(
  key TEXT PRIMARY KEY, paper_id TEXT, sha256 TEXT, method TEXT, version TEXT, at TEXT, result_json TEXT
);
CREATE INDEX IF NOT EXISTS ix_audit_entity ON audit_log(entity_id);
CREATE INDEX IF NOT EXISTS ix_documents_sha ON documents(sha256);
CREATE INDEX IF NOT EXISTS ix_pdf_files_status ON pdf_files(status);
CREATE INDEX IF NOT EXISTS ix_questions_sha ON questions(source_sha256);
CREATE INDEX IF NOT EXISTS ix_documents_paper ON documents(paper_id);
CREATE INDEX IF NOT EXISTS ix_questions_paper ON questions(paper_id);
"""


class WorkbenchError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def now() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")


def sha256_bytes_stream(stream: BinaryIO, out: BinaryIO, chunk: int = 1 << 20) -> tuple[str, int]:
    h, n = hashlib.sha256(), 0
    while True:
        b = stream.read(chunk)
        if not b:
            break
        h.update(b)
        out.write(b)
        n += len(b)
    return h.hexdigest(), n


def _stable_id(*parts) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:32]


def _upsert_flag(c, fid, pid, sha, page, kind, detail) -> int:
    """Atomic, deterministic upsert of one extraction_flags row keyed by its stable id.

    Returns 1 when the row is new, 0 when it already existed. An existing flag keeps its
    created_at; only a changed detail is refreshed. Only a conflict on the primary key is
    absorbed (every other constraint still raises), and a conflicting row whose
    paper/file/page/kind differ is refused rather than overwritten."""
    cur = c.execute("INSERT INTO extraction_flags(id,paper_id,sha256,page,kind,detail,created_at) "
                    "VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING",
                    (fid, pid, sha, page, kind, detail, now()))
    if cur.rowcount == 1:
        return 1
    same = c.execute("SELECT 1 FROM extraction_flags WHERE id=? AND paper_id IS ? AND sha256 IS ? "
                     "AND page IS ? AND kind IS ?", (fid, pid, sha, page, kind)).fetchone()
    if same is None:
        raise sqlite3.IntegrityError(f"extraction_flags id {fid} already belongs to a different flag record")
    c.execute("UPDATE extraction_flags SET detail=? WHERE id=? AND detail IS NOT ?", (detail, fid, detail))
    return 0


# --------------------------------------------------------------------------
# PDF access (PyMuPDF preferred, pypdf fallback). Files are always closed.
# --------------------------------------------------------------------------
def _fitz_page_record(doc, i: int) -> tuple[int, str, int]:
    """Text + image count of one page. The Page object is local to this call, so no page
    reference survives the document (a live Page keeps MuPDF's file handle open)."""
    page = doc[i]
    try:
        try:
            imgs = len(page.get_images(full=True))
        except Exception:
            imgs = 0
        return (i + 1, page.get_text("text") or "", imgs)
    finally:
        del page


def probe_pdf_bytes(data: bytes) -> Optional[str]:
    """Validate PDF bytes held in memory. Returns None if readable, else a short reason.
    No file handle is opened and no exception (with its traceback) escapes, so the caller
    can always delete its temporary file afterwards - also on Windows."""
    if not data:
        return "empty file"
    reason = None
    try:
        import fitz  # type: ignore
    except ImportError:
        fitz = None
    try:
        if fitz is not None and hasattr(fitz, "open") and hasattr(fitz, "Matrix"):
            doc = fitz.open(stream=data, filetype="pdf")
            try:
                if len(doc) < 1:
                    reason = "PDF has no pages"
                else:
                    _fitz_page_record(doc, 0)
            finally:
                doc.close()
        else:
            import io
            from pypdf import PdfReader  # type: ignore
            r = PdfReader(io.BytesIO(data))
            if len(r.pages) < 1:
                reason = "PDF has no pages"
            else:
                r.pages[0].extract_text()
    except Exception as e:
        reason = f"{type(e).__name__}: {e}"[:200]
        del e
    return reason


def pdf_text_from_bytes(data: bytes, max_pages: int = 2) -> tuple[Optional[str], Optional[str]]:
    """(text of the first pages, None) or (None, reason). In-memory only, like probe_pdf_bytes."""
    if not data:
        return None, "empty file"
    try:
        import fitz  # type: ignore
    except ImportError:
        fitz = None
    try:
        if fitz is not None and hasattr(fitz, "open") and hasattr(fitz, "Matrix"):
            doc = fitz.open(stream=data, filetype="pdf")
            try:
                return "\n".join(_fitz_page_record(doc, i)[1] for i in range(min(max_pages, len(doc)))), None
            finally:
                doc.close()
        import io
        from pypdf import PdfReader  # type: ignore
        r = PdfReader(io.BytesIO(data))
        return "\n".join((r.pages[i].extract_text() or "") for i in range(min(max_pages, len(r.pages)))), None
    except Exception as e:
        reason = f"{type(e).__name__}: {e}"[:200]
        del e
        return None, reason


def remove_temp_file(path: Path, attempts: int = 8, delay: float = 0.05) -> None:
    """Delete one of OUR temporary files. On Windows a just-closed handle (antivirus, indexer,
    a not-yet-collected PDF object) can hold the file briefly, so retry with backoff after a
    garbage collection. If it still cannot be deleted, raise - never silently ignore."""
    import gc as _gc
    import time as _time
    last = None
    for i in range(attempts):
        try:
            Path(path).unlink(missing_ok=True)
            return
        except PermissionError as e:   # WinError 32: file in use
            last = e
            _gc.collect()
            _time.sleep(delay * (2 ** i))
    raise WorkbenchError(500, f"temporary file {Path(path).name} is still locked by another process and "
                              f"could not be removed ({last}); close programs using it and retry")


def pdf_pages(path, max_pages: Optional[int] = None) -> list[tuple[int, str, int]]:
    """[(page_no, text, image_count)]. Raises on unreadable PDF."""
    try:
        import fitz  # type: ignore
    except ImportError:
        fitz = None
    out = []
    if fitz is not None:
        doc = fitz.open(str(path))
        try:
            n = len(doc) if max_pages is None else min(max_pages, len(doc))
            for i in range(n):
                out.append(_fitz_page_record(doc, i))
        finally:
            doc.close()      # explicit: releases the OS file handle (Windows locks open files)
        return out
    from pypdf import PdfReader  # type: ignore
    with open(path, "rb") as fh:
        r = PdfReader(fh)
        n = len(r.pages) if max_pages is None else min(max_pages, len(r.pages))
        for i in range(n):
            p = r.pages[i]
            try:
                imgs = len(p.images)
            except Exception:
                imgs = 0
            out.append((i + 1, p.extract_text() or "", imgs))
    return out


def pdf_rows(path) -> list[tuple[int, str, int]]:
    """V1.9.4: [(page_no, text, image_count)] with the text rebuilt ROW BY ROW from word positions.
    Answer-key tables are often stored column by column ("1 2 3 ... C A B ..."), which breaks a plain
    text read; grouping words by their vertical position restores "1 C 2 A". PyMuPDF only; [] otherwise."""
    try:
        import fitz  # type: ignore
        if not hasattr(fitz, "Matrix"):
            return []
    except ImportError:
        return []
    out = []
    doc = fitz.open(str(path))
    try:
        for i in range(len(doc)):
            page = doc[i]
            try:
                words = page.get_text("words") or []
            finally:
                del page
            rows: list = []
            for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
                yc, h = (w[1] + w[3]) / 2, max(1.0, w[3] - w[1])
                if rows and abs(rows[-1][0] - yc) <= h * 0.45:
                    rows[-1][1].append(w)
                else:
                    rows.append([yc, [w]])
            text = "\n".join(" ".join(x[4] for x in sorted(r[1], key=lambda w: w[0])) for r in rows)
            out.append((i + 1, text, 0))
    finally:
        doc.close()
    return out


_SERIES_ROW = re.compile(r"^\s*(?:Q(?:\.|uestion)?\s*(?:No\.?)?\s*)?(\d{1,3})\s*[-.:)]?\s+"
                         r"((?:[A-D*X]\s+){1,7}[A-D*X])\s*$")   # letters only: "1 C 2 A" is not a series row
_SERIES_HEAD = re.compile(r"(?:series|set|booklet|code|version)", re.I)
_PAPER_SERIES = re.compile(r"(?<![A-Za-z])(?:booklet\s*(?:series|code|set)?|question\s*booklet\s*(?:series|set|code)|"
                           r"paper\s*(?:set|series|code)|series|set)\s*(?:no\.?)?\s*[:\-]?\s*\(?\s*([A-DWXYZ])\s*\)?(?![A-Za-z])",
                           re.I)


def detect_paper_series(text: str) -> Optional[str]:
    """Booklet series printed on the question paper (e.g. "Booklet Series : B"); None if absent."""
    found = {m.group(1).upper() for m in _PAPER_SERIES.finditer(text or "")}
    return found.pop() if len(found) == 1 else None


def key_series_layout(pages: list[tuple[int, str, int]]) -> Optional[dict]:
    """Detect a key that lists one answer per booklet series on each row ("1  C A D B").
    Returns {"columns": [...series labels...] or None, "rows": n} or None if the key is single-series."""
    multi, single, head = 0, 0, None
    for _p, t, _i in pages:
        for ln in (t or "").splitlines():
            m = _SERIES_ROW.match(ln)
            if m:
                if len(m.group(2).split()) >= 2:
                    multi += 1
                else:
                    single += 1
            elif head is None and _SERIES_HEAD.search(ln):
                toks = re.findall(r"(?<![A-Za-z])([A-DWXYZ])(?![A-Za-z])", ln)
                if len(toks) >= 2:
                    head = [x.upper() for x in toks]
    if multi >= 5 and multi > single:
        return {"columns": head, "rows": multi}
    return None


def parse_series_key(pages: list[tuple[int, str, int]], column: int, max_qno: int = 300) -> dict:
    res: dict = {}
    for p, t, _i in pages:
        for ln in (t or "").splitlines():
            m = _SERIES_ROW.match(ln)
            if not m:
                continue
            vals = m.group(2).split()
            q = int(m.group(1))
            if column >= len(vals) or not 1 <= q <= max_qno:
                continue
            v = vals[column].upper()
            e = res.setdefault(str(q), {"answers": set(), "pages": set(), "special": False})
            e["pages"].add(p)
            if v in ("*", "X"):
                e["special"] = True
            else:
                e["answers"].add(v)
    return res


def pdf_page_count(path) -> Optional[int]:
    try:
        import fitz  # type: ignore
        d = fitz.open(str(path))
        try:
            return len(d)
        finally:
            d.close()
    except ImportError:
        pass
    except Exception:
        return None
    try:
        from pypdf import PdfReader  # type: ignore
        with open(path, "rb") as fh:
            return len(PdfReader(fh).pages)
    except Exception:
        return None


_STORED_PREFIX = [
    re.compile(r"^[0-9a-f]{32}_(?P<n>.+)$", re.I),                                  # V1.5 bulk
    re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}_"
               r"(?P<k>question|key|syllabus)_(?P<n>.+)$", re.I),                    # V1.5 single
    re.compile(r"^[0-9a-f]{16}_(?P<n>.+)$", re.I),                                  # V1.6
]


def original_from_stored(stored: str) -> str:
    for rx in _STORED_PREFIX:
        m = rx.match(stored)
        if m:
            return m.group("n")
    return stored


def safe_filename(name: str) -> str:
    name = Path(name.replace("\\", "/")).name
    name = re.sub(r"[<>:\"/\\|?*\x00-\x1f]", "_", name).strip(" .")
    return name or "upload.pdf"


# --------------------------------------------------------------------------
# Question-candidate parser (V1.5 heuristic kept, page-aware, symbols kept)
# --------------------------------------------------------------------------
_Q_START = re.compile(r"^(?:Q(?:uestion)?\.?\s*)?(\d{1,3})\s*[\).:]\s*(.+)$", re.I)
_OPT = re.compile(r"^\(?([A-D])\)?\s*[\).:](?!\s*[,;])\s*(.*)$", re.I)   # "(D), who ..." is text, not an option
_OPT_NUM = re.compile(r"^\(([1-4])\)\s*(.*)$")


_FOOTER = re.compile(r"^(?:[-–\[(]?\s*\d{1,3}\s*[-–\])]?|page\s*\d+(?:\s*of\s*\d+)?|\[?\s*p\.?\s*t\.?\s*o\.?\s*\]?|"
                     r"turn\s+over|space\s+for\s+rough\s+work|rough\s+work)$", re.I)


_INLINE_MARK = re.compile(r"(?:(?<=\s)|^)(\(\s*([A-Da-d1-4])\s*\)|([A-D])\))(?=\s|$)")


def split_inline_options(line: str) -> list[str]:
    """V1.9.4: real papers often print options on one line: "(A) x (B) y (C) z (D) w", or the whole
    question "12. Stem? (1) a (2) b (3) c (4) d". Split such a line into one line per option.
    Fails safe: a line that does not START with an option marker is split only when it holds all four
    markers in order (A-D or 1-4), so a stem such as "Match (A) with (B)" is never broken up."""
    marks = []
    for m in _INLINE_MARK.finditer(line):
        tok = (m.group(2) or m.group(3) or "").upper()
        marks.append((m.start(), "ABCD".index(tok) if tok in "ABCD" else int(tok) - 1, tok.isdigit()))
    if len(marks) < 2:
        return [line]
    # longest run of consecutive markers of one notation (A,B,C.. or 1,2,3..)
    best, run = [], [marks[0]]
    for prev, cur in zip(marks, marks[1:]):
        if cur[2] == prev[2] and cur[1] == prev[1] + 1:
            run.append(cur)
        else:
            best, run = (run if len(run) > len(best) else best), [cur]
    best = run if len(run) > len(best) else best
    starts_with_option = best[0][0] == 0 or not line[:best[0][0]].strip()
    full_set = len(best) == 4 and best[0][1] == 0
    if len(best) < 2 or not (starts_with_option or full_set):
        return [line]
    cuts = [b[0] for b in best]
    parts = [line[:cuts[0]]] + [line[a:b] for a, b in zip(cuts, cuts[1:] + [len(line)])]
    return [x.strip() for x in parts if x.strip()]


# --------------------------------------------------------------------------
# V1.12 Indic papers (Hindi / Sanskrit / Gujarati): digits, option markers, answer letters
# --------------------------------------------------------------------------
_INDIC_DIGITS = str.maketrans("०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯", "01234567890123456789")
_IND_Q_PREFIX = re.compile(r"^(\s*)(?:प्रश्न|प्र\.|પ્રશ્ન|પ્ર\.)?\s*([0-9०-९૦-૯]{1,3})(\s*[.)\]:।])", re.M)
# option-letter sets, decided per page: ka-kha-ga-gha, or a-ba-sa-da (Hindi) / a-ba-ka-da (Gujarati)
_OPT_SETS = (("खघ", "कखगघ"), ("सद", "अबसद"), ("ખઘ", "કખગઘ"), ("બડ", "અબકડ"))
_IND_LETTER = "[\u0900-\u097F\u0A80-\u0AFF]"


def _option_sets(text: str) -> list:
    """Letter sets used on this page. The two Devanagari sets share no letter, so both may apply; the two
    Gujarati sets share ક, so only the first one found is used."""
    out, guj = [], False
    for tell, letters in _OPT_SETS:
        is_guj = "\u0A80" <= letters[0] <= "\u0AFF"
        if is_guj and guj:
            continue
        if re.search(r"\(\s*[" + tell + r"]\s*\)|(?:^|\s)[" + tell + r"]\s*\)", text, re.M):
            out.append(letters)
            guj = guj or is_guj
    return out


def normalize_indic_markers(text: str) -> str:
    """Question numbers in Devanagari/Gujarati digits (१. / ૧.) or with the word प्रश्न/પ્રશ્ન, and option
    markers (क)(ख)(ग)(घ), (अ)(ब)(स)(द), (ક)(ખ)(ગ)(ઘ), (અ)(બ)(ક)(ડ), (१)..(४) become 1. / (A)-(D) so the
    normal parser can read them. Only the markers change - the question and option text stay as printed."""
    if not text or not re.search(r"[\u0900-\u097F\u0A80-\u0AFF]", text):
        return text
    text = _IND_Q_PREFIX.sub(lambda m: m.group(1) + m.group(2).translate(_INDIC_DIGITS) + m.group(3)
                             .replace("।", "."), text)
    text = re.sub(r"\(\s*([१-४૧-૪])\s*\)", lambda m: "(" + m.group(1).translate(_INDIC_DIGITS) + ")", text)
    sets = _option_sets(text)
    if not sets:
        return text
    out = []
    for ln in text.split("\n"):
        for letters in sets:
            marks = re.findall(r"\(\s*([" + letters + r"])\s*\)", ln)
            # a question line keeps "(क) और (ख)" in its text unless it carries all four options
            if re.match(r"^\s*(?:Q\.?\s*)?\d{1,3}\s*[.)\]:]", ln) and "".join(marks) != letters:
                continue
            ln = re.sub(r"\(\s*([" + letters + r"])\s*\)", lambda m: "(" + "ABCD"[letters.index(m.group(1))] + ")", ln)
            ln = re.sub(r"(^|\s)([" + letters + r"])\s*\)(?=\s)",
                        lambda m: m.group(1) + "ABCD"[letters.index(m.group(2))] + ")", ln)
        out.append(ln)
    return "\n".join(out)


def normalize_indic_key(text: str) -> str:
    """Answer-key text: Indic digits -> 0-9 and stand-alone option letters (क/ख/ग/घ, अ/ब/स/द, ક/ખ/ગ/ઘ,
    અ/બ/ક/ડ) -> A-D."""
    if not text or not re.search(r"[\u0900-\u097F\u0A80-\u0AFF]", text):
        return text
    text = text.translate(_INDIC_DIGITS)
    alone = lambda chars: r"(?<!" + _IND_LETTER + r")([" + chars + r"])(?!" + _IND_LETTER + r")"
    for tell, letters in _OPT_SETS:
        if re.search(alone(tell), text):
            return re.sub(alone(letters), lambda m: "ABCD"[letters.index(m.group(1))], text)
    return text


_OCR_LEAD = re.compile(r"^[\s|¦“”\"'‘’`:;.,\-_~*•»«]+(?=[\w(\[{©@])")
_OCR_TRAIL = re.compile(r"[\s|¦“”\"‘’`_~*•»«]+$")
_PTO = re.compile(r"P\s*\.?\s*T\s*\.?\s*O\b", re.I)
# running header/footer of GSET booklets: "Life Sci.–III 3 [P.T.O.]", "Life Sciences - II 3 04"
_RUNNING = re.compile(r"^\W*[A-Z][A-Za-z.]+(?:\s+[A-Za-z.]+){0,3}\s*[-–—~]+\s*(?:III|II|I|Ill|Il|lI|ll|l|1{1,3}|[IlL1|\]\[]{1,4})(?![A-Za-z])[\s\d|\[\]().,~]*$")   # also OCR'd "Life Sei~II] 6 |"
_GOOD_MARK = re.compile(r"^\(?\s*([A-Da-d])\s*\)")
_FUZZY_MARK = re.compile(r"[\(\{\[]\s*[A-Za-z0-9©@&$]{1,2}\s*[\)\]\}]")


def _fix_ocr_markers(lines: list) -> list:
    """Option letters misread by OCR - "(8)" for (B), "(0)"/"©)" for (D), "(4)" for (A) - are restored from
    their position: the next letter after the previous option of the same question. Only for OCR text."""
    out, last, prev_script = [], None, None
    for ln in lines:
        if re.match(r"^(?:Q\.?\s*)?\d{1,3}\s*[.)]\s+\S", ln):
            last = None
            out.append(ln)
            continue
        script = _script_of(ln)
        if script == "guj" and prev_script == "lat":
            last = None         # V1.14.21: the Gujarati version of the question starts its own (A)-(D)
        if script in ("lat", "guj"):
            prev_script = script
        if script == "guj":
            # V1.14.21: Indic line - every marker on the line (also the second one, "(8) રૂસો (૭) એરિસ્ટોટલ")
            # restored only as the next expected letter
            ln, last = _repair_second_language_markers(ln, last)
            out.append(ln)
            continue
        g = _GOOD_MARK.match(ln)
        if not g:
            f = re.match(r"^\(?\s*[A-Za-z0-9©@&$]{0,2}\s*[\)\]\}](?=\s)|^[\(\{\[]\s*[A-Za-z0-9©@&$]{1,2}\s*[\)\]\}]", ln)
            keyrow = f and re.search(r"(?:^|\s)\d{1,3}\s+[A-DZa-dz2]{1,2}(?:\s|$)", ln[f.end():])   # "2] Cc lI 59 D"
            if f and not keyrow and (last in ("A", "B", "C") or last is None and out and not _GOOD_MARK.match(out[-1])):
                nxt = "ABCD"["ABCD".index(last) + 1] if last else "A"
                ln = f"({nxt})" + ln[f.end():]
                g = _GOOD_MARK.match(ln)
        if g:
            last = g.group(1).upper()
            rest = ln[g.end():]
            if last in ("A", "C") and not re.search(r"\(\s*" + "ABCD"["ABCD".index(last) + 1] + r"\s*\)", rest, re.I):
                m = _FUZZY_MARK.search(rest)
                if m and m.start() > 1 and re.search(r"\w", rest[:m.start()]):
                    nxt = "ABCD"["ABCD".index(last) + 1]
                    ln = ln[:g.end()] + rest[:m.start()] + f"({nxt})" + rest[m.end():]
                    last = nxt
            elif last in ("A", "C"):
                last = "ABCD"["ABCD".index(last) + 1]
        out.append(ln)
    return out


def clean_ocr_text(text: str) -> str:
    """OCR output clean-up (OCR text only): zero-width joiners in Indic words; stray characters at line
    starts / ends ("| 4. Okazaki ... |"); stray-bracket lines; page footers / running heads such as
    "Life Sci.–III 3 [P.T.O.]" (they must never be glued onto an option); misread option letters."""
    text = (text or "").replace("\u200d", "").replace("\u200c", "")
    keep = []
    raw_lines = text.splitlines()
    for idx, ln in enumerate(raw_lines):
        edge = idx < 2 or idx >= len(raw_lines) - 2          # running heads / footers sit at the page edges
        ln = re.sub(r"^\s*\S{1,2}\s*\|\s*(?=\()", "", ln)                 # "7 | (C) Insalin" -> "(C) Insalin"
        ln = re.sub(r"^\s*[)\]}]\s+(?=[(\[{])", "", ln)                    # ") (A) Glutanine" -> "(A) Glutanine"
        ln = re.sub(r"[{}\[\]|¦]+(?=\(\s*[A-Da-d1-4]\s*\))", " ", ln)        # "Arginine {(C) Proline" -> "... (C) ..."
        ln = re.sub(r"(?<=\S)\s+[|¦]+(?=\s)", "", ln)                     # column-rule pipes inside a line
        ln = _OCR_TRAIL.sub("", _OCR_LEAD.sub("", ln))
        ln = re.sub(r"(?<=\))\s*[_*|•¦]+\s+", " ", ln)                  # "(B) _ phosphodiester"
        m = re.search(r"(?:\s+[*_|•¦:.,;'‘’]+)+$", ln)                   # "vertebrates * : ."
        if m and (re.search(r"[*_|•¦]", m.group()) or len(m.group().split()) >= 2):
            ln = ln[:m.start()]
        if re.fullmatch(r"[\s()\[\]{}|~\-–—=_.,:;'\"`]*", ln):
            continue
        letters = len(re.findall(r"[A-Za-z\u0900-\u097F\u0A80-\u0AFF]", ln))
        if letters <= 3 and re.search(r"[~|=_]|——", ln):      # page-edge noise such as "नी ~——"
            continue
        if _PTO.search(ln) or (edge and len(ln) < 50 and _RUNNING.match(ln)):
            continue                                            # running footer or header
        keep.append(ln)
    # last line of the page: a short line that is neither a question nor an option and carries digits or
    # mostly non-letters is the page footer ("Pash We ee 64]", "Lif@Sci—IIl . 4")
    # (one line only; never a key pair such as "4 D"; a bare page number only at the top or bottom)
    # a line made only of answer-key pairs ("4D", "4 D", "12-C || 39 B") is never a footer; "Pash We ee 64]" is
    pair = re.compile(r"(?:\s*(?:\|\|?)?\s*\d{1,3}\s*[-.:)]?\s*\(?[A-DZ1-4*]\)?(?!\w))+\s*(?:\|\|?)?\s*")
    if keep and re.fullmatch(r"\W*\d{1,3}\W*", keep[0]) and len(keep) > 1 and not pair.fullmatch(keep[1]):
        keep.pop(0)
    if keep:
        ln = keep[-1]
        letters = len(re.findall(r"[A-Za-z\u0900-\u097F\u0A80-\u0AFF]", ln))
        if len(ln) < 40 and not re.match(r"^\(?\s*[A-Da-d1-4]\s*\)|^\d{1,3}\s*[.)]\s", ln) and \
                not pair.fullmatch(ln) and (re.search(r"\d", ln) or letters < 0.6 * len(ln.replace(" ", ""))):
            keep.pop()
    return "\n".join(_fix_ocr_markers(normalize_indic_markers("\n".join(keep)).split("\n")))


_OPT_GARBLED = re.compile(r"^\(?\s*[^\s()\u0900-\u097F\u0A80-\u0AFF]{0,2}\s*\)\s*(\S.*)$")


def _script_of(text: str) -> str:
    g = len(re.findall(r"[\u0A80-\u0AFF]", text or ""))
    l = len(re.findall(r"[A-Za-z]", text or ""))
    return "guj" if g > 2 * l and g >= 5 else "lat" if l > 2 * g and l >= 5 else "mixed"


_LIST_CUE = re.compile(r"(?::|statements?|following|below|list\s*[-–]?\s*(?:i{1,2}|1|2)|column\s*[-–]?\s*(?:i{1,2}|1|2)|"
                       r"assertion|reason|sequence|order|arrange|events|steps|stages)\W{0,3}$", re.I)


def _sub_item(cur: dict, n: int, page_no: int, out: list) -> bool:
    """True when a numbered line "n. ..." is an item of a list inside the current question (statements 1-4,
    List-II 1-4) and not the start of the next question. Strict: same page, the list must start at 1 (or 2:
    OCR may lose the first line) right after a stem that announces it (ends with ':' / 'statements' /
    'following' / 'List-II' ...), continues one by one, never the next question number before the list
    started, and never on an instruction-like page (several numbered lines without options)."""
    if page_no != cur["end"] or cur.get("sub_done"):
        return False
    if cur.get("sub") is not None:
        return n in (cur["sub"] + 1, cur["sub"] + 2)
    try:
        q = int(cur["qno"])
    except ValueError:
        return False
    if n not in (1, 2) or n == q + 1:
        return False
    if sum(1 for x in out if x["source_page"] == page_no and len(x["missing_options"]) >= 3) >= 3:
        return False
    body = " ".join(cur["body"]).strip()
    if any(cur["opts"].values()):     # lettered List-I already read as options: only a matching question
        return bool(re.search(r"\b(?:list|column|match)", body, re.I))
    return bool(_LIST_CUE.search(body))


# V1.14.19: option letters of the Gujarati block of a stacked bilingual paper, as an English+Gujarati model
# misreads them. A token is restored only when it is the NEXT letter expected (A -> B -> C -> D).
_SECOND_MARK = re.compile(r"(^|\s)(?:\(\s*([^\s()]{1,3})\s*\)?|([^\s()]{1,3})\))(?=\s|$)")
_SECOND_LOOKS = {"A": {"&", "4", "ઢ", "હહ", "હ6&", "6&", "8", "6", "5"}, "B": {"8", "3", "૩", "ઝ", "68", "ઉ68", "૩3", "૭", "છ"},
                 "C": {"0", "૦", "O", "o", "©", "૦9", "9", "ઠ", "CC"}, "D": {"»", "ઝે", "@", "2", "ડ", "D", "9)", "છે", "ઝ", "ઝિ", "0"}}


def _repair_markers_in_sequence(lines: list) -> list:
    """V1.14.21: an option letter misread on a scanned page ("@) Bodin" for "(D) Bodin", "(CC) Laski") is
    restored only where it is the next letter expected after the previous option of the same question;
    the expected sequence restarts at every question number and at every Indic line block."""
    out, last = [], None
    for ln in lines:
        if _Q_START.match(ln):
            last = None
        if _script_of(ln) == "guj":
            out.append(ln)              # the Indic block has its own sequence (second-language parser)
            last = None
            continue
        fixed, last = _repair_second_language_markers(ln, last)
        out.append(fixed)
    return out


def _repair_second_language_markers(line: str, last):
    def fix(m):
        nonlocal last
        tok = m.group(2) or m.group(3)
        if m.group(2) and not m.group(0).rstrip().endswith(")") and tok in ("A", "B", "C", "D"):
            return m.group(0)                 # "(A" without its bracket: leave as read
        if tok in ("A", "B", "C", "D"):
            last = tok
            return f"{m.group(1)}({tok})"
        want = {None: "A", "A": "B", "B": "C", "C": "D"}.get(last)
        if want and tok in _SECOND_LOOKS[want]:
            last = want
            return f"{m.group(1)}({want})"
        return m.group(0)
    return _SECOND_MARK.sub(fix, line), last


_LABEL_EN = re.compile(r"(?:^|\s)((?:[a-h]|i{1,3}|iv|vi{0,3}|ix|x))\.\s", re.I)
_LABEL_LINE = re.compile(r"^(\s*)([^\s.]{1,3})\.(\s+\S)")
_CODE_L = r"(?:[a-h]|i{1,3}|iv|vi{0,3}|ix|x|\d{1,3})"
# a code token; OCR glues "c and d" into "candd"
_CODE_WORD = re.compile(r"(?i)^(?:" + _CODE_L + r"(?:and" + _CODE_L + r")*(?:and)?|and|only|both|all|none)$")


def _code_only(text: str) -> bool:
    """V1.14.20: an option made only of list codes ('a, c and d', 'i ii iv iii', '1 2 3 4')."""
    toks = re.findall(r"[A-Za-z0-9]+", text or "")
    glued = len(toks) == 1 and "and" in toks[0].lower() and toks[0].lower() != "and"
    return (len(toks) >= 2 or glued) and all(_CODE_WORD.match(t) for t in toks) and \
        not re.search(r"[\u0900-\u0AFF]", text)


def _align_list_labels(eng_text: str, ind_lines: list) -> Optional[str]:
    """V1.14.20: list labels of the Indic version (OCR reads 'a.' as 'થ.', 'b.' as '9.') replaced by the
    labels of the English version, in order - only when both have the same number of labelled lines."""
    labels = [m.group(1) for m in _LABEL_EN.finditer(eng_text or "")]
    idx = [i for i, ln in enumerate(ind_lines) if i > 0 and _LABEL_LINE.match(ln)]
    if len(labels) < 2 or len(labels) != len(idx):
        return None
    lines = list(ind_lines)
    for lab, i in zip(labels, idx):
        lines[i] = _LABEL_LINE.sub(lambda m: f"{m.group(1)}{lab}.{m.group(3)}", lines[i], count=1)
    return " ".join(lines).strip()


def parse_candidates_from_pages(pages: list[tuple[int, str, int]]) -> list[dict]:
    """Question candidates across all pages. A question that continues on the next page keeps its
    options: lines before the first question on a page are attached to the previous question only
    if they are option lines (for an option still missing) or, before any option was seen, stem
    text. Anything else there (running headers/footers) is ignored. Nothing is invented: missing
    parts are reported in `missing_options` / `incomplete`."""
    out, cur = [], None

    def close(q):
        if q is None:
            return
        opts = q["opts"]
        question = " ".join(q["body"]).strip()
        missing = [k for k, v in opts.items() if not v]
        prev = out[-1] if out else None
        if not (prev and prev["qno"] == q["qno"]):
            # V1.14.19: two-column bilingual page read column by column (English 5, 6 ... then Gujarati 5, 6 ...):
            # the other language of the same question is an earlier, not yet merged record on this or the
            # previous page
            prev = next((x for x in reversed(out[-12:]) if x["qno"] == q["qno"] and not x.get("bilingual_merged")
                         and x["source_page"] in (q["page"], q["page"] - 1)), prev)
        if prev and prev["qno"] == q["qno"] and prev["source_page"] in (q["page"], q["page"] - 1) and \
                {_script_of(prev["question"]), _script_of(question)} == {"lat", "guj"}:
            # V1.10: bilingual paper - the Gujarati version of the same question follows the English one
            # (or vice versa) under the same number: one record with both languages
            eng, guj = (prev, None) if _script_of(prev["question"]) == "lat" else (None, prev)
            new_q = {"question": question, **{"option_" + k.lower(): v for k, v in opts.items()}}
            if eng is not None:
                # V1.14.20: the Indic text is the second one: its list labels (a. b. c. / i. ii.) are printed
                # exactly as in the English text, so they are taken from there when the counts agree
                new_q["question"] = _align_list_labels(eng["question"], q["body"]) or question
            eng, guj = (eng or new_q), (guj or new_q)
            prev["question"] = f"{eng['question']}\n{guj['question']}".strip()
            for k in "abcd":
                e, g = (eng["option_" + k] or "").strip(), (guj["option_" + k] or "").strip()
                if _code_only(e):
                    g = ""          # V1.14.20: "a, c and d" / "i ii iv iii" is the same in both languages
                prev["option_" + k] = e if (not g or re.sub(r"\W+", "", e.lower()) == re.sub(r"\W+", "", g.lower())) \
                    else (f"{e} / {g}" if e else g)
            prev["missing_options"] = [k.upper() for k in "abcd" if not prev["option_" + k]]
            prev["incomplete"] = bool(prev["missing_options"] or not prev["question"])
            prev["end_page"] = max(prev["end_page"], q["end"])
            prev["bilingual_merged"] = True
            return
        out.append({"qno": q["qno"], "question": question,
                    "option_a": opts["A"], "option_b": opts["B"], "option_c": opts["C"], "option_d": opts["D"],
                    "source_page": q["page"], "end_page": q["end"],
                    "confidence": 0.55 if question and not missing else 0.3 if question else 0.1,
                    "missing_options": missing, "incomplete": bool(missing or not question)})

    for page_no, text, _imgs in pages:
        text = normalize_indic_markers(text or "")
        lines = [re.sub(r"[ \t\u00a0]+", " ", x).strip() for x in (text or "").splitlines() if x.strip()]
        lines = _repair_markers_in_sequence(lines)
        lines = [part for ln in lines for part in split_inline_options(ln)]
        # OCR lost the letter of option A ("ch) महाकाव्य") but the next line is a clean option B
        for i in range(len(lines) - 1):
            if _OPT_GARBLED.match(lines[i]) and not _OPT.match(lines[i]) and \
                    re.match(r"^\(?\s*B\s*\)", lines[i + 1]):
                lines[i] = "(A) " + _OPT_GARBLED.match(lines[i]).group(1)
        seen_start = False
        queue = list(lines)
        while queue:
            ln = queue.pop(0)
            m = _Q_START.match(ln)
            om = _OPT.match(ln)
            on = None if om else _OPT_NUM.match(ln)
            if m and not om and cur is not None and cur.get("second") and \
                    int(m.group(1)) not in (int(cur["qno"]) + 1, int(cur["qno"]) + 2):
                m = None        # V1.14.20: a misread list label ("9." for "b.") inside the Gujarati block
            if m and not om and cur is not None and _sub_item(cur, int(m.group(1)), page_no, out):
                # V1.14.1: "1. ... 2. ... 3. ..." statements / List-II items INSIDE a question are stem text,
                # not new questions (they used to split the real question and create fake duplicates)
                if any(cur["opts"].values()):          # the lettered lines before were List-I, not options
                    cur["body"].extend(f"({x}) {cur['opts'][x]}" for x in "ABCD" if cur["opts"][x])
                    cur["opts"] = dict.fromkeys("ABCD", "")
                    cur["last"] = None
                cur["sub"] = int(m.group(1))
                cur["body"].append(ln)
                cur["end"] = page_no
                continue
            if m and not om:
                close(cur)
                cur = {"qno": str(int(m.group(1))), "body": [m.group(2)], "opts": dict.fromkeys("ABCD", ""),
                       "page": page_no, "end": page_no, "last": None}
                seen_start = True
                continue
            if cur is None or _FOOTER.match(ln):
                continue
            if cur.get("second"):
                ln = re.sub(r"^\s*[^\s(]{1,2}\s+(?=\([A-D]\))", "", ln)    # "છ (C) ..." -> "(C) ..." (OCR speck)
                ln, cur["last_mark"] = _repair_second_language_markers(ln, cur.get("last_mark"))
                parts = split_inline_options(ln)
                if len(parts) > 1:
                    ln, queue[0:0] = parts[0], parts[1:]
                om = _OPT.match(ln)
                on = None if om else _OPT_NUM.match(ln)
            elif not om and all(cur["opts"].values()) and _script_of(ln) == "guj" and \
                    _script_of(" ".join(cur["body"])) == "lat":
                # V1.14.19: stacked bilingual paper - the English question with its four options is followed
                # by the Gujarati version WITHOUT its own number: that version is read as a second block of
                # the same number and merged with the English one in close()
                close(cur)
                cur = {"qno": cur["qno"], "body": [ln], "opts": dict.fromkeys("ABCD", ""), "page": page_no,
                       "end": page_no, "last": None, "second": True, "last_mark": None}
                continue
            carry = not seen_start and cur["page"] != page_no
            gm = None
            if not (om or on) and cur["last"] and cur["last"] != "D" and not carry:
                gm = _OPT_GARBLED.match(ln)     # OCR lost the option letter: ") बिहारी", "ch) महाकाव्य"
                nxt = "ABCD"["ABCD".index(cur["last"]) + 1]
                if gm and cur["opts"][nxt]:
                    gm = None
            if om or on or gm:
                key = om.group(1).upper() if om else "ABCD"[int(on.group(1)) - 1] if on else nxt
                val = om.group(2) if om else on.group(2) if on else gm.group(1)
                if carry and cur["opts"][key]:
                    continue                       # option letter already filled: not a continuation
                # V1.14.20: statement labels "a. ... b. ... c. ... d. ..." read as options; the printed options
                # "(A) ... (B) ..." follow: the labelled lines go back to the question text
                style = "upper" if om and ln.lstrip().startswith("(") and om.group(1).isupper() else \
                    "lowdot" if om and om.group(1).islower() and not ln.lstrip().startswith("(") else "other"
                styles = cur.setdefault("styles", {})
                if style == "upper" and key == "A" and any(cur["opts"].values()) and \
                        all(styles.get(x) == "lowdot" for x in "ABCD" if cur["opts"][x]):
                    cur["body"].extend(f"{x.lower()}. {cur['opts'][x]}" for x in "ABCD" if cur["opts"][x])
                    cur["opts"] = dict.fromkeys("ABCD", "")
                    styles.clear()
                styles[key] = style
                later = "ABCD"["ABCD".index(key) + 1:]
                old = cur["opts"][key]
                stem_like = len(old) > 45 or old.rstrip().endswith(("?", ":")) or re.search(r"[.?]\s+[A-Z(]", old)
                if old and stem_like and not any(cur["opts"][x] for x in later) and not carry:
                    # the same letter again before the next ones: the earlier "(A) ..." was part of the question
                    # ("... marries a man (A) with normal vision ...") - give it back to the stem
                    redo = [f"({x}) {cur['opts'][x]}" for x in "ABCD" if cur["opts"][x]
                            and "ABCD".index(x) >= "ABCD".index(key)]
                    earlier = [f"({x}) {cur['opts'][x]}" for x in "ABCD" if cur["opts"][x]
                               and "ABCD".index(x) < "ABCD".index(key)]
                    cur["body"].extend(earlier + redo)
                    cur["opts"] = dict.fromkeys("ABCD", "")
                cur["opts"][key] = val
                cur["last"] = key
                if cur.get("sub") is not None:
                    cur["sub"], cur["sub_done"] = None, True   # options after the list: the list is over
                cur["end"] = page_no
            elif carry:
                if not any(cur["opts"].values()):
                    cur["body"].append(ln)         # stem continues before its options
                    cur["end"] = page_no
                # else: header/footer of the new page -> ignored
            elif cur["last"]:
                cur["opts"][cur["last"]] += " " + ln   # wrapped option text
            else:
                cur["body"].append(ln)
    close(cur)
    # V1.13: a booklet's instruction page has numbered lines ("1. Write your Roll No ...") but no options:
    # a page with 4+ numbered items of which at most 1 in 5 has options is not a question page
    by_page: dict = defaultdict(list)
    for q in out:
        by_page[q["source_page"]].append(q)
    drop = {pg for pg, qs in by_page.items()
            if len(qs) >= 4 and sum(1 for q in qs if len(q["missing_options"]) <= 2) <= len(qs) // 5}
    return [q for q in out if q["source_page"] not in drop]


# --------------------------------------------------------------------------
# Answer-key parser (fails closed: conflicting values -> AMBIGUOUS)
# --------------------------------------------------------------------------
_KEY_LETTER = re.compile(r"(?<![\d.])(\d{1,3})\s*[-–:.)]?\s*\(?\s*([A-Da-d])\s*\)?(?![A-Za-z0-9])")
_KEY_DIGIT = re.compile(r"(?<![\d.])(\d{1,3})\s*[-–:.)]\s*\(?\s*([1-4])\s*\)?(?![A-Za-z0-9])")
_KEY_SPECIAL = re.compile(r"(?<![\d.])(\d{1,3})\s*[-–:.)]?\s*(\*|X|Z|DEL(?:ETED)?|DROPPED|BONUS|ALL)(?![A-Za-z])",
                          re.I)


def parse_answer_key(pages: list[tuple[int, str, int]], max_qno: int = 300) -> dict:
    """{qno: {"answers": set, "pages": set, "special": bool}}"""
    text_pages = [(p, normalize_indic_key(t)) for p, t, _ in pages]
    letters = sum(len(_KEY_LETTER.findall(t)) for _, t in text_pages)
    digits = sum(len(_KEY_DIGIT.findall(t)) for _, t in text_pages)
    # use the notation the key actually uses (A-D letters or 1-4 digits); short keys included
    rx = _KEY_LETTER if letters and letters >= digits else _KEY_DIGIT
    res: dict = {}
    for p, t in text_pages:
        for m in rx.finditer(t):
            q = int(m.group(1))
            if 1 <= q <= max_qno:
                e = res.setdefault(str(q), {"answers": set(), "pages": set(), "special": False})
                e["answers"].add(m.group(2).upper())
                e["pages"].add(p)
        for m in _KEY_SPECIAL.finditer(t):
            q = int(m.group(1))
            if 1 <= q <= max_qno:
                e = res.setdefault(str(q), {"answers": set(), "pages": set(), "special": False})
                e["special"] = True
                e["pages"].add(p)
    return res


# --------------------------------------------------------------------------
# V1.13.2 GSET key table: "Q.NO. CORRECT CHOICE || Q.NO. CORRECT CHOICE [|| ...]"
# --------------------------------------------------------------------------
_TABLE_HEAD = re.compile(r"CORRECT\s*(?:CHOICE|ANS)|Q\s*\.?\s*NO\b|@\s*\.?\s*NO\b", re.I)
_TABLE_END = re.compile(r"not\s+considered|question\s+num", re.I)
_ANS_TOKEN = {"A": "A", "B": "B", "C": "C", "D": "D", "Z": "Z", "a": "A", "b": "B", "c": "C", "d": "D", "z": "Z",
              "Cc": "C", "cC": "C", "CC": "C", "zZ": "Z", "Zz": "Z", "ZZ": "Z", "8B": "B", "B8": "B", "BB": "B",
              "AA": "A", "DD": "D"}


def _ans_token(tok: str, after_number: bool) -> Optional[str]:
    t = tok.strip(".,;:'\"`-–—·•~_*°^")       # V1.14.3: scan specks after the letter ("D-", "B·", "Cc:")
    if t in _ANS_TOKEN and (after_number or t.isupper()):   # lower-case noise ("a") only right after a number
        return _ANS_TOKEN[t]
    if after_number and t == "2":            # 'Z' read as '2' - only directly after a question number
        return "Z"
    return None


def _align_key_column(readable: list, length: int, base: int) -> tuple[dict, int]:
    """V1.14.1: question numbers of one key-table column: {position: qno}, and the next column's first number.
    A scan that loses (or doubles) one row used to shift every later answer of the column (and every later
    column) by one, so answers were attached to the wrong question numbers. Now the readable printed numbers
    anchor the structure: an isolated misread number is ignored, but two or more consecutive readable numbers
    with the same offset prove a shift; rows between two anchors that disagree get NO number (the lost row
    is somewhere there), rows after a proven shift follow the new offset."""
    offs = [(pos, n - pos) for pos, n in readable]
    # an anchor whose offset differs from both neighbours is a misread number, not evidence of a shift
    good = [offs[i] for i in range(len(offs))
            if len(offs) < 3 or offs[i][1] == base or
            (i > 0 and offs[i - 1][1] == offs[i][1]) or (i + 1 < len(offs) and offs[i + 1][1] == offs[i][1])]
    runs: list = []                         # [first_pos, last_pos, offset]
    for pos, o in good:
        if runs and runs[-1][2] == o:
            runs[-1][1] = pos
        else:
            runs.append([pos, pos, o])
    # a shifted run needs two readable numbers, and a shift of a few rows at most (S82 / 652 are misreads)
    kept, prev = [], base
    for r in runs:
        if (r[2] == prev and (r[2] == base or r[1] > r[0] or kept)) or (r[1] > r[0] and abs(r[2] - prev) <= 5):
            kept.append(r)
            prev = r[2]
    runs = kept or [[0, 0, base]]
    nums, cur = {}, base
    first = runs[0]
    if first[2] == base:
        for pos in range(0, first[0]):
            nums[pos] = base + pos
    for i, (a, b, o) in enumerate(runs):
        for pos in range(a, b + 1):
            nums[pos] = o + pos
        nxt = runs[i + 1] if i + 1 < len(runs) else None
        stop = nxt[0] if nxt else length
        if nxt is None or nxt[2] == o:      # same offset up to the next anchor / the end of the column
            for pos in range(b + 1, stop):
                nums[pos] = o + pos
        cur = o
    # V1.14.3: a readable number 1-3 away from the number given to its row proves a lost / doubled row near it:
    # no number for the rows between the closest confirming anchors on each side (fail closed)
    agree = sorted(pos for pos, n in readable if nums.get(pos) == n)
    for pos, n in readable:
        if pos in nums and 0 < abs(nums[pos] - n) <= 3:
            lo = max([a for a in agree if a < pos], default=-1)
            hi = min([a for a in agree if a > pos], default=length)
            for x in range(lo + 1, hi):
                nums.pop(x, None)
    return nums, cur + length


def parse_key_table(text: str) -> Optional[dict]:
    """{qno: 'A'..'D' or 'Z'} from the standard GSET final-key table, or None when the text is not such a table
    or fails a check. Question numbers come from the table STRUCTURE (column 1 starts at 1, each next column
    continues where the previous one ended) and are cross-checked against every number that is readable,
    because scanned keys often have unreadable numbers (a scanner line through the first column)."""
    lines = (text or "").splitlines()
    try:
        start = next(i for i, ln in enumerate(lines) if _TABLE_HEAD.search(ln) and "CORRECT" in ln.upper())
    except StopIteration:
        return None
    rows = []
    for ln in lines[start + 1:]:
        if _TABLE_END.search(ln):
            break
        toks = ln.split()
        groups, num = [], None
        for i, tok in enumerate(toks):
            a = _ans_token(tok, num is not None)
            if a and (num is not None or not re.search(r"\d", tok)):
                groups.append((num, a))
                num = None
            elif re.fullmatch(r"[0-9][0-9A-Za-z\]\[|)(]{0,2}|[A-Za-z|][0-9]{1,2}", tok):
                num = tok                       # a (possibly garbled) question number
            # anything else (|| separators, scan noise) is ignored
        if groups:
            rows.append(groups)
    if len(rows) < 5:
        return None
    ncol = max(len(g) for g in rows)
    if ncol < 1 or sum(len(g) == ncol for g in rows) < len(rows) * 0.5:
        return None
    clean = lambda t: int(t) if t and t.isdigit() else None
    cols = [[] for _ in range(ncol)]
    full_after = [any(len(g) == ncol for g in rows[i + 1:]) for i in range(len(rows))]
    for i, g in enumerate(rows):
        if len(g) == ncol:
            for j, e in enumerate(g):
                cols[j].append(e)
        else:
            # short row: one cell was lost (scan) or a column ended. V1.14.3: placed only by a readable number
            # that continues a column (its last readable number + 1..3), or - at the end of the table, where
            # the shorter columns end - by position. Otherwise the cell is dropped: placed in the wrong column
            # it gave answers to wrong question numbers.
            for k, e in enumerate(g):
                n = clean(e[0])
                cand = []
                for j in range(ncol):
                    last = next((clean(x[0]) for x in reversed(cols[j]) if clean(x[0]) is not None), None)
                    if n is not None and last is not None and 0 < n - last <= 3:
                        cand.append((n - last, j))
                if cand:
                    cols[min(cand)[1]].append(e)
                elif not full_after[i] and n is None:
                    cols[k].append(e)
    out, base, aligned = {}, 1, []
    for j, col in enumerate(cols):
        readable = [(pos, clean(e[0])) for pos, e in enumerate(col) if clean(e[0]) is not None]
        if not readable:
            return None
        # V1.14.3: a number read on several rows of the column ("34" for 32-36 under a scanner line) is noise
        seen = Counter(n for _p, n in readable)
        readable = [(pos, n) for pos, n in readable if seen[n] == 1]
        if not readable:
            return None
        nums, end = _align_key_column(readable, len(col), base)
        exact = sum(1 for pos, n in readable if nums.get(pos) == n)
        tens_ok = sum(1 for pos, n in readable if str(n)[0] == str(nums.get(pos, base + pos))[0])
        # every column needs real confirmation: most readable numbers exact, or (garbled scans) a few exact
        # and the leading digit right for nearly all of them; rows dropped around a proven lost row (V1.14.3)
        # do not count against the column
        shifted = sum(1 for pos, n in readable if pos not in nums)
        rest = len(readable) - shifted
        if not (exact >= 0.8 * rest and exact >= min(3, rest) and exact >= 0.5 * len(readable)
                or (exact >= 3 and tens_ok >= 0.8 * rest)):
            return None
        aligned.append((col, nums, sorted(pos for pos, n in readable if nums.get(pos) == n)))
        base = end
    # V1.14.4: every answer must be BRACKETED by printed numbers that were read: rows between two confirming
    # anchors (row count = number difference), rows before a column's first anchor only when that anchor
    # continues the previous column exactly, rows after its last anchor only when the next column's first
    # anchor continues it exactly. Two readings that lost the same row (and could not read the numbers after
    # it) used to agree on shifted answers; now those rows have no answer at all.
    def start_of(j):        # first number of column j, proven by its first anchor (or 1 for column 1)
        col, nums, conf = aligned[j]
        return nums[conf[0]] - conf[0] if conf else None

    def end_of(j):          # number after column j's last row, proven by its last anchor
        col, nums, conf = aligned[j]
        return nums[conf[-1]] + (len(col) - conf[-1]) if conf else None
    for j, (col, nums, conf) in enumerate(aligned):
        if not conf:
            continue
        head_ok = start_of(j) == (1 if j == 0 else end_of(j - 1))
        tail_ok = j + 1 < len(aligned) and end_of(j) == start_of(j + 1)
        for pos, (_n, a) in enumerate(col):
            if pos not in nums:
                continue
            if pos < conf[0] and not head_ok:
                continue
            if pos > conf[-1] and not tail_ok:
                continue
            out[nums[pos]] = a
    # the note under the table ("Question Number 3, 4 and 71 are not considered") must agree with the Z's
    note = " ".join(lines[start:])
    m = re.search(r"Question\s+Num\w*\s+([\d,\sand&]+?)\s+(?:is|are)\s+not\s+considered", note, re.I)
    if m:
        listed = {int(x) for x in re.findall(r"\d+", m.group(1))}
        if listed and listed != {q for q, a in out.items() if a == "Z"}:
            return None
    return out


KEY_LOCAL_WINDOW = 4          # questions on each side
KEY_LOCAL_AGREEMENT = 0.75    # share of neighbouring answers two readings must share


def key_table_consensus(tables: list) -> tuple[dict, list]:
    """V1.14.1: ({qno: answer}, [qno without agreement]) from independent OCR readings of one key table.
    An answer is accepted only where two readings give the same answer AND those two readings also agree on
    most of the neighbouring answers (a reading that lost a row is shifted against the other one: there the
    answers agree only by chance, about one time in four, and such chance matches are never accepted). If two
    trusted pairs give different answers for a question, it stays without an answer."""
    vals: dict = defaultdict(set)
    allq = set().union(*[set(t) for t in tables]) if tables else set()
    for i in range(len(tables)):
        for j in range(i + 1, len(tables)):
            a, b = tables[i], tables[j]
            both = sorted(set(a) & set(b))
            same = {q for q in both if a[q] == b[q]}
            for q in same:
                near = [x for x in both if abs(x - q) <= KEY_LOCAL_WINDOW]
                if sum(1 for x in near if x in same) >= KEY_LOCAL_AGREEMENT * len(near):
                    vals[q].add(a[q])
    out = {}
    for q, v in vals.items():
        if len(v) != 1:
            continue
        a = next(iter(v))
        # V1.14.4: any reading that gives ANOTHER answer for q blocks it unless at least three readings agree
        # and outnumber the others two to one (two readings that lost the same row can agree on a wrong answer)
        same = sum(1 for t in tables if t.get(q) == a)
        other = sum(1 for t in tables if q in t and t[q] != a)
        if other == 0 or (same >= 3 and same >= 2 * other):
            out[q] = a
    return out, sorted(q for q in allq if q not in out)


def _table_to_parsed(tab: dict, page: int) -> dict:
    return {str(q): {"answers": set() if a == "Z" else {a}, "pages": {page}, "special": a == "Z"}
            for q, a in tab.items()}


_UNIT = re.compile(r"^\s*(?:unit|इकाई|एकक|ईकाई|એકમ|ઘટક)\s*[-–:.]?\s*([0-9]{1,2}|[IVXL]{1,6})(?![0-9A-Za-z])\s*[-–:.)]*\s*(.*)$",
                   re.I)


# heading word of an Indic syllabus, then at most 3 non-letter characters (an unreadable number, dash, colon),
# then the unit name in Devanagari / Gujarati
_UNIT_INDIC_LOOSE = re.compile(r"^\s*(?:इकाई|एकक|ईकाई|એકમ|ઘટક)(?![\u0900-\u097F\u0A80-\u0AFF])"
                               r"[^\u0900-\u097F\u0A80-\u0AFFA-Za-z]{0,6}([\u0900-\u097F\u0A80-\u0AFF].*)$")


def parse_syllabus_units(pages: list[tuple[int, str, int]]) -> list[dict]:
    units, cur = [], None
    for p, t, _ in pages:
        for ln in t.splitlines():
            s = ln.strip().translate(_INDIC_DIGITS)
            if not s:
                continue
            m = _UNIT.match(s)
            mi = None if m else _UNIT_INDIC_LOOSE.match(s)
            if m:
                cur = {"unit_no": m.group(1).upper(), "unit_name": m.group(2).strip(), "page": p, "lines": []}
                units.append(cur)
            elif mi:
                # V1.12.4: "इकाई-<number>" whose number did not extract (font without that digit glyph, or a
                # stray mark): numbered in order of appearance; the name is still the text printed in the PDF
                cur = {"unit_no": str(len(units) + 1), "unit_name": mi.group(1).strip(), "page": p, "lines": []}
                units.append(cur)
            elif cur is not None:
                if not cur["unit_name"]:
                    cur["unit_name"] = s
                else:
                    cur["lines"].append(s)
    return [{"unit_no": u["unit_no"], "unit_name": u["unit_name"] or f"Unit {u['unit_no']}",
             "description": "\n".join(u["lines"]), "page": u["page"]} for u in units]


# --------------------------------------------------------------------------
# Export schema (also written to docs/export_schema.json)
# --------------------------------------------------------------------------
EXPORT_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "gset-workbench/paper-export/1.0",
    "title": "GSET Workbench paper export",
    "type": "object",
    "additionalProperties": False,
    "required": ["schema_version", "generated_at", "subject_code", "subject_name", "paper_type",
                 "export_kind", "questions", "summary"],
    "properties": {
        "schema_version": {"const": "1.0"},
        "generated_at": {"type": "string"},
        "subject_code": {"type": "string", "pattern": "^[0-9]{2}$"},
        "subject_name": {"type": "string"},
        "paper_type": {"enum": ["Paper-I", "Paper-II", "Paper-III"]},
        "export_kind": {"enum": ["VERIFIED_ONLY", "DRAFT_REVIEW_REQUIRED"]},
        "summary": {
            "type": "object", "additionalProperties": False,
            "required": ["exported", "verified", "review_required", "excluded", "excluded_by_reason"],
            "properties": {
                "exported": {"type": "integer", "minimum": 0},
                "verified": {"type": "integer", "minimum": 0},
                "review_required": {"type": "integer", "minimum": 0},
                "excluded": {"type": "integer", "minimum": 0},
                "excluded_by_reason": {"type": "object", "additionalProperties": {"type": "integer"}},
            },
        },
        "questions": {"type": "array", "items": {"$ref": "#/$defs/question"}},
    },
    "$defs": {
        "question": {
            "type": "object", "additionalProperties": False,
            "required": ["id", "subject_code", "paper_type", "exam_session", "question_no", "question",
                         "options", "official_answer", "answer_source", "syllabus_unit", "source",
                         "verification_status", "review_reasons", "tip", "tip_status", "tip_source",
                         "tip_review_required"],
            "properties": {
                "id": {"type": "string", "minLength": 1},
                "subject_code": {"type": "string", "pattern": "^[0-9]{2}$"},
                "paper_type": {"enum": ["Paper-I", "Paper-II", "Paper-III"]},
                "exam_session": {"type": "string"},
                "question_no": {"type": "string", "pattern": "^[0-9]{1,3}$"},
                "question": {"type": "string"},
                "options": {"type": "object", "additionalProperties": False,
                            "required": ["A", "B", "C", "D"],
                            "properties": {k: {"type": "string"} for k in "ABCD"}},
                "official_answer": {"type": ["string", "null"]},
                "answer_source": {"type": "object", "additionalProperties": False,
                                  "required": ["file", "page", "status"],
                                  "properties": {"file": {"type": ["string", "null"]},
                                                 "page": {"type": ["integer", "null"]},
                                                 "status": {"type": ["string", "null"]}}},
                "syllabus_unit": {"type": ["string", "null"]},
                "source": {"type": "object", "additionalProperties": False,
                           "required": ["file", "sha256", "page"],
                           "properties": {"file": {"type": ["string", "null"]},
                                          "sha256": {"type": ["string", "null"]},
                                          "page": {"type": ["integer", "null"]}}},
                "verification_status": {"enum": ["VERIFIED", "REVIEW_REQUIRED"]},
                "review_reasons": {"type": "array", "items": {"type": "string"}},
                "tip": {"type": "string"},
                "tip_status": {"enum": list(tips.TIP_STATUSES)},
                "tip_source": {"type": ["string", "null"]},
                "tip_review_required": {"type": "boolean"},
                # V1.11 optional: cropped official figures, question snapshot, LaTeX for math rendering
                "media": {"type": "object", "additionalProperties": False,
                          "required": ["figures", "question_image", "question_latex", "options_latex", "math"],
                          "properties": {"figures": {"type": "array", "items": {"type": "string"}},
                                         "question_image": {"type": ["string", "null"]},
                                         "question_latex": {"type": ["string", "null"]},
                                         "options_latex": {"type": ["object", "null"]},
                                         "math": {"enum": ["none", "inline", "complex"]},
                                         "text_source": {"enum": ["pdf_text", "OCR_CONSENSUS"]},
                                         "display": {"enum": ["text", "image"]}}},
            },
        }
    },
}


def validate_export(doc: dict) -> list[str]:
    """Strict built-in validator for EXPORT_SCHEMA (no external dependency)."""
    errs: list[str] = []
    top = EXPORT_SCHEMA["properties"]
    allowed = set(top)
    for k in EXPORT_SCHEMA["required"]:
        if k not in doc:
            errs.append(f"missing top-level field '{k}'")
    for k in doc:
        if k not in allowed:
            errs.append(f"unexpected top-level field '{k}'")
    if doc.get("schema_version") != "1.0":
        errs.append("schema_version must be '1.0'")
    if not re.fullmatch(r"[0-9]{2}", str(doc.get("subject_code", ""))):
        errs.append("subject_code must be two digits")
    if doc.get("paper_type") not in PAPER_TYPES:
        errs.append("paper_type invalid")
    if doc.get("export_kind") not in ("VERIFIED_ONLY", "DRAFT_REVIEW_REQUIRED"):
        errs.append("export_kind invalid")
    s = doc.get("summary", {})
    for k in ("exported", "verified", "review_required", "excluded"):
        if not isinstance(s.get(k), int) or isinstance(s.get(k), bool) or s.get(k) < 0:
            errs.append(f"summary.{k} must be a non-negative integer")
    if not isinstance(s.get("excluded_by_reason"), dict):
        errs.append("summary.excluded_by_reason must be an object")
    qdef = EXPORT_SCHEMA["$defs"]["question"]
    seen = set()
    for i, q in enumerate(doc.get("questions", [])):
        p = f"questions[{i}]"
        if not isinstance(q, dict):
            errs.append(f"{p} must be an object")
            continue
        for k in qdef["required"]:
            if k not in q:
                errs.append(f"{p} missing '{k}'")
        for k in q:
            if k not in qdef["properties"]:
                errs.append(f"{p} unexpected field '{k}'")
        if q.get("id") in seen:
            errs.append(f"{p} duplicate id {q.get('id')}")
        seen.add(q.get("id"))
        if q.get("paper_type") != doc.get("paper_type"):
            errs.append(f"{p} paper_type {q.get('paper_type')} does not match export {doc.get('paper_type')}")
        if q.get("subject_code") != doc.get("subject_code"):
            errs.append(f"{p} subject_code mismatch")
        if not re.fullmatch(r"[0-9]{1,3}", str(q.get("question_no", ""))):
            errs.append(f"{p} question_no invalid")
        opts = q.get("options", {})
        if not isinstance(opts, dict) or set(opts) != set("ABCD") or not all(isinstance(v, str) for v in opts.values()):
            errs.append(f"{p} options must have string A, B, C, D")
        st = q.get("verification_status")
        if st not in ("VERIFIED", "REVIEW_REQUIRED"):
            errs.append(f"{p} verification_status invalid")
        if st == "VERIFIED":
            if q.get("official_answer") not in ANSWER_VALUES:
                errs.append(f"{p} VERIFIED record needs an official answer A-D/1-4")
            if q.get("review_reasons"):
                errs.append(f"{p} VERIFIED record must not carry review reasons")
            if doc.get("export_kind") == "VERIFIED_ONLY" and not q.get("question"):
                errs.append(f"{p} VERIFIED record has empty question text")
        if doc.get("export_kind") == "VERIFIED_ONLY" and st != "VERIFIED":
            errs.append(f"{p} VERIFIED_ONLY export contains a non-verified record")
        for sub, keys in (("answer_source", ("file", "page", "status")), ("source", ("file", "sha256", "page"))):
            v = q.get(sub)
            if not isinstance(v, dict) or set(v) != set(keys):
                errs.append(f"{p}.{sub} must have exactly {keys}")
        if not isinstance(q.get("review_reasons"), list):
            errs.append(f"{p} review_reasons must be a list")
        if not isinstance(q.get("tip"), str):
            errs.append(f"{p} tip must be a string")
        if q.get("tip_status") not in tips.TIP_STATUSES:
            errs.append(f"{p} tip_status invalid")
        if not isinstance(q.get("tip_review_required"), bool):
            errs.append(f"{p} tip_review_required must be a boolean")
        if q.get("tip_source") is not None and not isinstance(q.get("tip_source"), str):
            errs.append(f"{p} tip_source must be a string or null")
    if isinstance(s.get("exported"), int) and s.get("exported") != len(doc.get("questions", [])):
        errs.append("summary.exported does not equal number of questions")
    return errs


def classification_counts(rows: list) -> dict:
    """Counts over pdf_files-shaped rows (one per unique file)."""
    rows = list(rows)
    return {
        "unique_files": len(rows),
        "auto_classified": sum(r.get("status") == gc.OK for r in rows),
        "review_required": sum(r.get("status") != gc.OK for r in rows),
        "with_conflicts": sum((r.get("conflict_count") or 0) > 0 for r in rows),
        "manual_overrides_kept": sum(bool(r.get("manual_override") or r.get("manual_override_kept")) for r in rows),
        "by_document_type": dict(Counter(r.get("doc_type") or gc.UNIDENTIFIED for r in rows)),
        "by_paper": dict(Counter(r.get("paper_type") or ac.UNKNOWN for r in rows)),
        "by_subject_code": dict(Counter(r.get("subject_code") or ac.UNKNOWN for r in rows)),
        "by_method": dict(Counter(r.get("classification_method") or r.get("classification_source") or "none"
                                  for r in rows)),
        "by_text_source": dict(Counter(r.get("text_source") or "none" for r in rows)),
        "auto_classified_by_type_and_paper": dict(Counter(
            f"{r.get('doc_type')} | {r.get('paper_type') or '-'}" for r in rows if r.get("status") == gc.OK)),
    }


# --------------------------------------------------------------------------
# Workbench
# --------------------------------------------------------------------------
class Workbench:
    def __init__(self, data_dir, use_ocr: Optional[bool] = None, ocr_fn=None, autonomous: Optional[bool] = None):
        self.data = Path(data_dir)
        # V1.10 autonomous mode: recovery, auto classification resolution, auto syllabus mapping and
        # automatic approval of records that pass authoritative validation. GSET_AUTONOMOUS=0 = review mode.
        self.autonomous = (os.environ.get("GSET_AUTONOMOUS", "0") == "1") if autonomous is None else autonomous
        # OCR is used for PDFs without a usable text layer; GSET_OCR=0 disables it.
        self.use_ocr = (os.environ.get("GSET_OCR", "1") != "0") if use_ocr is None else use_ocr
        self.ocr_fn = ocr_fn
        self.workers = ocr_engine.default_workers()
        self._hash_mem: dict = {}          # abs path -> (size, mtime_ns, sha256)
        self._hash_loaded = False
        self._ocr: Optional[ocr_engine.OcrService] = None
        self.perf: dict = {}
        self.uploads = self.data / "uploads"
        self.backups = self.data / "backups"
        self.exports = self.data / "exports"
        self.db = self.data / "workbench.sqlite3"
        for d in (self.data, self.uploads):
            d.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------- database
    @contextmanager
    def connect(self):
        c = sqlite3.connect(self.db)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def backup(self, reason: str) -> Optional[str]:
        """Consistent copy via SQLite backup API. Skips if DB unchanged since last backup."""
        if not self.db.exists():
            return None
        if getattr(self, "_run_backup", None) and reason != "before_complete_processing":
            return self._run_backup        # inside a pipeline run: one backup at the start covers every step
        self.backups.mkdir(parents=True, exist_ok=True)
        live = hashlib.sha256(self.db.read_bytes()).hexdigest()
        marker = self.backups / "last_backup.json"
        try:
            last = json.loads(marker.read_text(encoding="utf-8"))
        except Exception:
            last = {}
        if last.get("db_sha256") == live and (self.backups / last.get("file", "")).exists():
            return last["file"]
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        name = f"workbench_{ts}_{re.sub(r'[^a-z0-9_]+', '_', reason.lower())[:40]}.sqlite3"
        src = sqlite3.connect(self.db)
        dst = sqlite3.connect(self.backups / name)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        marker.write_text(json.dumps({"file": name, "db_sha256": live, "at": now()}), encoding="utf-8")
        return name

    def schema_version(self) -> int:
        with self.connect() as c:
            return c.execute("PRAGMA user_version").fetchone()[0]

    def migrate(self) -> dict:
        """Create V1.5 base schema if missing, then additive V1.6 changes."""
        existed = self.db.exists() and self.db.stat().st_size > 0
        with self.connect() as c:
            ver = c.execute("PRAGMA user_version").fetchone()[0]
        if ver >= CORE_SCHEMA_VERSION:
            return {"migrated": False, "schema_version": ver, "backup": None}
        backup = self.backup(f"before_migration_v{CORE_SCHEMA_VERSION}") if existed else None
        added = []
        with self.connect() as c:
            c.executescript(BASE_SCHEMA)
            for table, cols in ADDED_COLUMNS.items():
                have = {r[1] for r in c.execute(f'PRAGMA table_info("{table}")')}
                for name, typ in cols:
                    if name not in have:
                        c.execute(f'ALTER TABLE "{table}" ADD COLUMN {name} {typ}')
                        added.append(f"{table}.{name}")
            c.executescript(NEW_TABLES)
            have = {r[1] for r in c.execute('PRAGMA table_info("pdf_files")')}
            for name, typ in EVIDENCE_COLUMNS + [("override_source", "TEXT")]:
                if name not in have:
                    c.execute(f'ALTER TABLE "pdf_files" ADD COLUMN {name} {typ}')
                    added.append(f"pdf_files.{name}")
            # backfill new descriptive columns only where empty
            c.execute("""UPDATE questions SET
                           paper_type=COALESCE(paper_type,(SELECT paper_type FROM papers p WHERE p.id=questions.paper_id)),
                           exam_session=COALESCE(exam_session,(SELECT exam_session FROM papers p WHERE p.id=questions.paper_id)),
                           subject_code=COALESCE(subject_code,(SELECT subject_code FROM papers p WHERE p.id=questions.paper_id))""")
            c.execute("""UPDATE questions SET answer_status=CASE
                           WHEN official_answer IS NULL OR official_answer='' THEN 'MISSING'
                           ELSE 'IMPORTED_V15_UNVERIFIED' END
                         WHERE answer_status IS NULL""")
            c.execute("UPDATE documents SET active=1 WHERE active IS NULL")
            c.execute("UPDATE papers SET archived=0 WHERE archived IS NULL")
            c.execute(f"PRAGMA user_version={CORE_SCHEMA_VERSION}")
        return {"migrated": True, "schema_version": CORE_SCHEMA_VERSION, "backup": backup, "added_columns": added}

    def _has_table(self, c, name) -> bool:
        return c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None

    def _cols(self, c, table) -> set:
        return {r[1] for r in c.execute(f'PRAGMA table_info("{table}")')}

    # ------------------------------------------------------------- disk scan
    def _disk_files(self) -> dict:
        """{sha256: [stored relative names]} of every PDF under uploads/."""
        self._load_hash_cache()
        by_sha = defaultdict(list)
        for p in sorted(self.uploads.rglob("*")):
            if p.is_file() and p.suffix.lower() == ".pdf" and not p.name.startswith(".incoming_"):
                rel = p.relative_to(self.uploads).as_posix()
                st = p.stat()
                hit = self._hash_mem.get(rel)
                if hit and hit[0] == st.st_size and hit[1] == st.st_mtime_ns:
                    sha = hit[2]
                else:   # new or changed file: hash it (unchanged files are never re-read)
                    sha = gc.sha256_file(str(p))
                    self._hash_mem[rel] = (st.st_size, st.st_mtime_ns, sha, "new")
                by_sha[sha].append(rel)
        return by_sha

    def _load_hash_cache(self):
        if self._hash_loaded:
            return
        self._hash_loaded = True
        if not self.db.exists():
            return
        try:
            con = self._connect_ro()
            try:
                for path, size, mt, sha in con.execute("SELECT path,size,mtime_ns,sha256 FROM file_hash_cache"):
                    self._hash_mem.setdefault(path, (size, mt, sha))
            finally:
                con.close()
        except sqlite3.Error:
            pass        # older schema: table not there yet

    def _persist_caches(self, c):
        """Write new hash/OCR cache entries (batched, inside the caller's transaction)."""
        if not self._has_table(c, "file_hash_cache"):
            return
        new = [(k, v[0], v[1], v[2], now()) for k, v in self._hash_mem.items() if len(v) == 4]
        if new:
            c.executemany("INSERT OR REPLACE INTO file_hash_cache(path,size,mtime_ns,sha256,checked_at) "
                          "VALUES(?,?,?,?,?)", new)
            for k, *_r in new:
                self._hash_mem[k] = self._hash_mem[k][:3]
        if self._ocr and self._ocr.new:
            c.executemany("INSERT OR REPLACE INTO ocr_cache(sha256,page,dpi,lang,text,mean_conf,words,error,created_at)"
                          " VALUES(?,?,?,?,?,?,?,?,?)",
                          [(k[0], k[1], k[2], k[3], v["text"], v["conf"], v["words"], v.get("error"), now())
                           for k, v in self._ocr.new.items()])
            self._ocr.new.clear()

    def ocr_service(self) -> "ocr_engine.OcrService":
        """Lazily created; cache preloaded read-only from ocr_cache."""
        if self._ocr is None:
            cache = {}
            if self.db.exists():
                try:
                    con = self._connect_ro()
                    try:
                        for r in con.execute("SELECT sha256,page,dpi,lang,text,mean_conf,words,error FROM ocr_cache"):
                            cache[(r[0], r[1], r[2], r[3])] = {"text": r[4], "conf": r[5], "words": r[6],
                                                               "error": r[7]}
                    finally:
                        con.close()
                except sqlite3.Error:
                    pass
            cmd = ac.find_tesseract() if ac.ocr_available()["available"] else None
            langs = ocr_engine.tesseract_langs(cmd) if cmd else ()
            if langs and "eng" not in langs:      # Tesseract without English data cannot OCR these papers
                cmd = None
            self._ocr = ocr_engine.OcrService(cmd, workers=self.workers, cache=cache)
        return self._ocr

    # ------------------------------------------------------------- stats
    def stats(self, subject_code: Optional[str] = None) -> dict:
        """Counts that work on both a V1.5 and a V1.6 database. Read-only."""
        disk = self._disk_files()
        disk_files = sum(len(v) for v in disk.values())
        on_disk = {n for v in disk.values() for n in v}
        out = {"pdf_files_on_disk": disk_files, "unique_physical_files_sha256": len(disk),
               "duplicate_physical_copies": disk_files - len(disk)}
        if not self.db.exists():
            return out
        with self.connect() as c:
            if not self._has_table(c, "documents"):
                return out
            dcols, pcols = self._cols(c, "documents"), self._cols(c, "papers")
            out["document_records"] = c.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            out["document_records_missing_file"] = sum(
                1 for (s,) in c.execute("SELECT stored_name FROM documents") if s not in on_disk)
            if "active" in dcols:
                out["active_document_records"] = c.execute(
                    "SELECT COUNT(*) FROM documents WHERE COALESCE(active,1)=1").fetchone()[0]
            out["workspaces_total"] = c.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
            if "merged_into" in pcols:
                out["workspaces_active"] = c.execute(
                    "SELECT COUNT(*) FROM papers WHERE merged_into IS NULL AND COALESCE(archived,0)=0").fetchone()[0]
                out["workspaces_merged"] = c.execute(
                    "SELECT COUNT(*) FROM papers WHERE merged_into IS NOT NULL").fetchone()[0]
                out["workspaces_archived"] = c.execute(
                    "SELECT COUNT(*) FROM papers WHERE COALESCE(archived,0)=1").fetchone()[0]
            else:
                out["workspaces_active"] = out["workspaces_total"]
            out["workspaces_by_label"] = dict(Counter(
                f"{r['exam_session']} | {r['paper_type']}" for r in c.execute(
                    "SELECT exam_session, paper_type FROM papers" +
                    (" WHERE merged_into IS NULL AND COALESCE(archived,0)=0" if "merged_into" in pcols else ""))))
            if self._has_table(c, "pdf_files") and c.execute("SELECT COUNT(*) FROM pdf_files").fetchone()[0]:
                rows = [r for r in c.execute("SELECT * FROM pdf_files") if r["sha256"] in disk]
                out["classification_source"] = "pdf_files (V1.6, one row per unique file)"
                out["question_papers"] = sum(r["doc_type"] == gc.QUESTION_PAPER for r in rows)
                out["answer_keys"] = sum(r["doc_type"] == gc.ANSWER_KEY for r in rows)
                out["syllabi"] = sum(r["doc_type"] == gc.SYLLABUS for r in rows)
                out["unidentified"] = sum(r["doc_type"] == gc.UNIDENTIFIED for r in rows)
                out["paper_II_documents"] = sum(r["paper_type"] == "Paper-II" for r in rows)
                out["paper_III_documents"] = sum(r["paper_type"] == "Paper-III" for r in rows)
                out["review_required_documents"] = sum(r["status"] != gc.OK for r in rows)
            else:
                # V1.5: one classification per stored_name (copies counted separately)
                rows = {r["stored_name"]: r for r in c.execute("SELECT * FROM documents")}
                ptype = {r["id"]: r["paper_type"] for r in c.execute("SELECT id, paper_type FROM papers")}
                vals = list(rows.values())
                out["classification_source"] = "documents.kind (V1.5, per stored copy)"
                out["question_papers"] = sum(r["kind"] == "question" for r in vals)
                out["answer_keys"] = sum(r["kind"] == "key" for r in vals)
                out["syllabi"] = sum(r["kind"] == "syllabus" for r in vals)
                out["unidentified"] = sum(r["kind"] == "unknown" for r in vals)
                out["paper_II_documents"] = sum(ptype.get(r["paper_id"]) == "Paper-II" for r in vals)
                out["paper_III_documents"] = sum(ptype.get(r["paper_id"]) == "Paper-III" for r in vals)
                out["review_required_documents"] = sum(
                    r["kind"] == "unknown" or r["exam_session"] in (None, "", "Session not identified")
                    for r in vals)
            out["questions_total"] = c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            out["questions_approved"] = c.execute("SELECT COUNT(*) FROM questions WHERE approved=1").fetchone()[0]
            out["questions_with_official_answer"] = c.execute(
                "SELECT COUNT(*) FROM questions WHERE official_answer IS NOT NULL AND official_answer!=''").fetchone()[0]
            out["duplicate_question_groups"] = c.execute(
                "SELECT COUNT(*) FROM (SELECT paper_id,qno FROM questions GROUP BY paper_id,qno HAVING COUNT(*)>1)"
            ).fetchone()[0]
        return out

    # ------------------------------------------------------------- classify / register
    def _classify(self, path: Path, names: list[str], sha: Optional[str] = None, head=None
                  ) -> tuple[gc.FileInfo, Optional[int], list[str], "ac.Classification"]:
        """Filename + PDF text + OCR classification (auto_classifier) of one unique file.
        `head` = (first pages' text, page count) already read by _classify_many."""
        clean = sorted(set(names), key=lambda n: (gc._DUP_SUFFIX.search(Path(n).stem) is not None, len(n), n))
        pages, count = head if head else (None, None)
        ocr_fn = self.ocr_fn
        if ocr_fn is None and sha and self.use_ocr:
            svc = self.ocr_service()
            want = list(range(1, min(ac.OCR_PAGES, count or ac.OCR_PAGES) + 1))
            ocr_fn = (lambda _p: svc.result_for(sha, want))
        res = ac.classify_pdf(path, clean[0], use_ocr=self.use_ocr, ocr_fn=ocr_fn, text_pages=pages)
        info = ac.to_file_info(res)
        extra = []
        if len(clean) > 1:
            sigs = {}
            for n in clean:
                i = gc.parse_filename(n)
                sigs[n] = (i.doc_type, i.session_key)
            if len(set(sigs.values())) > 1:
                extra.append("same file content was uploaded under conflicting names: " + ", ".join(clean))
        return info, (count if head else pdf_page_count(path)), extra, res

    @staticmethod
    def _clean_name(names) -> str:
        return sorted(set(names), key=lambda n: (gc._DUP_SUFFIX.search(Path(n).stem) is not None, len(n), n))[0]

    def _names_for(self, stored_list, docs_by_stored) -> list:
        names = []
        for s in stored_list:
            row_names = [r["original_name"] for r in docs_by_stored.get(s) or [] if r["original_name"]]
            names.extend(row_names or [original_from_stored(Path(s).name)])
        return names

    def _classify_many(self, jobs: list) -> dict:
        """jobs: [(sha, stored, names)] -> {sha: pdf_files row}. PDFs are read serially (PyMuPDF is
        not thread-safe); all OCR needed by the batch runs in one parallel, cached pass."""
        import time
        t0 = time.perf_counter()
        heads, req = {}, []
        for sha, stored, _names in jobs:
            path = self.uploads / stored
            try:
                heads[sha] = ac.read_text_head(path)
            except Exception:
                heads[sha] = None
                continue
            pages, count = heads[sha]
            if self.use_ocr and self.ocr_fn is None and ac.heading_needs_ocr(pages):
                req.append((path, sha, list(range(1, min(ac.OCR_PAGES, count) + 1))))
        if req:
            self.ocr_service().prefetch(req)
        out = {sha: self._proposed_row(sha, stored, names, heads.get(sha)) for sha, stored, names in jobs}
        self.perf["classified_files"] = self.perf.get("classified_files", 0) + len(jobs)
        self.perf["classify_seconds"] = self.perf.get("classify_seconds", 0.0) + time.perf_counter() - t0
        return out

    def _proposed_row(self, sha, stored, names, head=None) -> dict:
        """Classification of one unique file as a pdf_files row (no DB access)."""
        info, pages, extra, res = self._classify(self.uploads / stored, names, sha, head)
        reasons = info.reasons + extra
        status = gc.OK if info.status == gc.OK and not extra else gc.REVIEW
        sugg = {"_names": sorted(set(names))}
        if info.suggestion:
            sugg["text"] = info.suggestion
        return {"sha256": sha, "stored_name": stored, "original_name": info.original_filename,
                "size": (self.uploads / stored).stat().st_size, "page_count": pages, "doc_type": info.doc_type,
                "subject_code": info.subject_code, "exam_session": info.session, "year": info.year,
                "month": info.month, "paper_type": info.paper_label, "status": status,
                "review_reason": "; ".join(reasons) or None, "suggestion": json.dumps(sugg),
                "classification_source": res.classification_method, "classifier_version": CLASSIFIER_VERSION,
                "detected_subject": res.detected_subject, "detected_subject_code": res.detected_subject_code,
                "detected_paper": res.detected_paper or ac.UNKNOWN,
                "detected_document_type": res.detected_document_type,
                "detected_session": res.detected_session, "confidence_score": res.confidence_score,
                "evidence_text": res.evidence_text, "evidence_json": res.evidence_json(),
                "classification_method": res.classification_method,
                "auto_classified": 1 if status == gc.OK else 0, "text_source": res.text_source,
                "conflict_count": len(res.conflicts), "key_kind": res.key_kind}

    _ROW_FIELDS = ["stored_name", "original_name", "size", "page_count", "doc_type", "subject_code", "exam_session",
                   "year", "month", "paper_type", "status", "review_reason", "suggestion", "classification_source",
                   "classifier_version"] + EVIDENCE_FIELDS

    def _register_files(self, c, force: bool = False) -> dict:
        """Upsert pdf_files from disk; fill documents.sha256. Returns {sha: row}.
        Rows with manual_override=1 (human corrections) are never re-classified."""
        disk = self._disk_files()
        docs_by_stored = defaultdict(list)
        for r in c.execute("SELECT * FROM documents ORDER BY uploaded_at, id"):
            docs_by_stored[r["stored_name"]].append(r)
        existing = {r["sha256"]: r for r in c.execute("SELECT * FROM pdf_files")}
        jobs = []
        c.executemany("UPDATE documents SET sha256=? WHERE stored_name=? AND (sha256 IS NULL OR sha256!=?)",
                      [(sha, s, sha) for sha, sl in disk.items() for s in sl])
        for sha, stored_list in disk.items():
            names = self._names_for(stored_list, docs_by_stored)
            stored = sorted(stored_list, key=lambda s: (gc._DUP_SUFFIX.search(Path(s).stem) is not None, s))[0]
            ex = existing.get(sha)
            if ex and ex["stored_name"] in stored_list:
                stored = ex["stored_name"]
            if ex and ex["manual_override"]:
                if ex["stored_name"] != stored:
                    c.execute("UPDATE pdf_files SET stored_name=?,updated_at=? WHERE sha256=?", (stored, now(), sha))
                continue
            clean_name = self._clean_name(names)
            if not force and ex and ex["classifier_version"] == CLASSIFIER_VERSION and ex["original_name"] == clean_name \
                    and ex["stored_name"] == stored and set(names) == set(json.loads(ex["suggestion"] or "{}").get(
                        "_names", names)):
                continue
            jobs.append((sha, stored, names, ex))
        rows = self._classify_many([(j[0], j[1], j[2]) for j in jobs])
        for sha, stored, names, ex in jobs:
            row = rows[sha]
            vals = tuple(row[k] for k in self._ROW_FIELDS)
            if ex:
                old = tuple(ex[k] for k in self._ROW_FIELDS)
                if old != vals:
                    c.execute(f"UPDATE pdf_files SET {', '.join(k + '=?' for k in self._ROW_FIELDS)}, updated_at=? "
                              "WHERE sha256=?", vals + (now(), sha))
            else:
                cols = self._ROW_FIELDS + ["first_seen", "updated_at", "sha256"]
                c.execute(f"INSERT INTO pdf_files({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                          vals + (now(), now(), sha))
        self._persist_caches(c)
        return {r["sha256"]: r for r in c.execute("SELECT * FROM pdf_files") if r["sha256"] in disk}

    # ------------------------------------------------------------- bulk classification (dry run / apply)
    def _connect_ro(self):
        return sqlite3.connect(Path(self.db).resolve().as_uri() + "?mode=ro", uri=True)

    def classify_all(self, dry_run: bool = True, subject_code: str = "04",
                     subject_name: Optional[str] = "Life Science") -> dict:
        """'Re-check all PDFs'. dry_run=True writes nothing (DB opened read-only, no backup, no
        migration) and reports what WOULD change. dry_run=False backs up the DB and re-classifies
        every file except manual corrections (force), then rebuilds workspaces and pairings."""
        if not dry_run:
            r = self.recheck(subject_code, subject_name, trigger="recheck_all_pdfs", force=True)
            with self.connect() as c:
                rows = [dict(x) for x in c.execute("SELECT * FROM pdf_files")]
            disk = self._disk_files()
            rows = [x for x in rows if x["sha256"] in disk]
            return {"dry_run": False, "backup": r["backup"], "db_changes": r["db_changes"],
                    "counts": classification_counts(rows), "pairings": r["pairings"],
                    "workspaces_created": r["workspaces_created"], "after": r["after"]}
        disk = self._disk_files()
        existing, docs_by_stored = {}, defaultdict(list)
        if self.db.exists():
            con = self._connect_ro()
            con.row_factory = sqlite3.Row
            try:
                tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if "documents" in tables:
                    for r in con.execute("SELECT * FROM documents"):
                        docs_by_stored[r["stored_name"]].append(r)
                if "pdf_files" in tables:
                    existing = {r["sha256"]: dict(r) for r in con.execute("SELECT * FROM pdf_files")}
            finally:
                con.close()
        rows, changes = [], []
        plan = []
        for sha, stored_list in sorted(disk.items()):
            names = self._names_for(stored_list, docs_by_stored)
            stored = sorted(stored_list, key=lambda s: (gc._DUP_SUFFIX.search(Path(s).stem) is not None, s))[0]
            plan.append((sha, stored, names))
        proposed = self._classify_many(plan)     # OCR results stay in memory only (dry run writes nothing)
        for sha, stored_list in sorted(disk.items()):
            ex = existing.get(sha)
            row = proposed[sha]
            row["copies_on_disk"] = len(stored_list)
            if ex and ex.get("manual_override"):
                row["manual_override_kept"] = True
                row["current"] = {k: ex.get(k) for k in ("doc_type", "exam_session", "paper_type", "subject_code",
                                                         "status")}
            elif ex:
                diff = {k: {"current": ex.get(k), "proposed": row[k]}
                        for k in ("doc_type", "subject_code", "exam_session", "paper_type", "status")
                        if ex.get(k) != row[k]}
                if diff:
                    changes.append({"sha256": sha, "filename": row["original_name"], "changes": diff})
            else:
                changes.append({"sha256": sha, "filename": row["original_name"], "changes": "new file (not in DB)"})
            rows.append(row)
        return {"dry_run": True, "writes": "none (database opened read-only; PDFs not modified)",
                "ocr": {**ac.ocr_available(), "enabled": self.use_ocr},
                "counts": classification_counts(rows), "would_change": changes, "files": rows}

    # ------------------------------------------------------------- workspaces
    def _subject_name(self, c, code: str, fallback: Optional[str]) -> str:
        r = c.execute("""SELECT subject_name FROM papers WHERE subject_code=? AND subject_name IS NOT NULL
                         AND subject_name!='' ORDER BY created_at LIMIT 1""", (code,)).fetchone()
        return fallback or (r["subject_name"] if r else GSET_SUBJECTS.get(str(code), {}).get("name", f"Subject {code}"))

    def _get_or_create_workspace(self, c, code: str, session: str, paper_type: str, subject_name: str,
                                 created: list) -> str:
        wkey = f"{code}|{session}|{paper_type}"
        rows = c.execute("""SELECT p.*, (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id) AS nq
                            FROM papers p WHERE p.workspace_key=? OR (p.subject_code=? AND p.exam_session=?
                            AND p.paper_type=?) ORDER BY p.created_at, p.id""",
                         (wkey, code, session, paper_type)).fetchall()
        live = [r for r in rows if not r["merged_into"]]
        keyed = [r for r in live if r["workspace_key"] == wkey]
        if keyed:
            canon = keyed[0]
        elif live:
            canon = sorted(live, key=lambda r: (-r["nq"], r["created_at"] or "", r["id"]))[0]
        else:
            pid = str(uuid.uuid4())
            c.execute("""INSERT INTO papers(id,subject_code,subject_name,exam_session,paper_type,created_at,status,
                         workspace_key,archived,updated_at) VALUES(?,?,?,?,?,?,?,?,0,?)""",
                      (pid, code, subject_name, session, paper_type, now(),
                       "Created by re-check - verify documents before extraction", wkey, now()))
            created.append({"id": pid, "exam_session": session, "paper_type": paper_type, "subject_code": code})
            return pid
        if canon["workspace_key"] != wkey or canon["archived"]:
            c.execute("UPDATE papers SET workspace_key=?, archived=0, updated_at=? WHERE id=?", (wkey, now(), canon["id"]))
        if not canon["subject_name"]:
            c.execute("UPDATE papers SET subject_name=? WHERE id=?", (subject_name, canon["id"]))
        for r in live:
            if r["id"] != canon["id"]:
                c.execute("""UPDATE papers SET merged_into=?, workspace_key=NULL, updated_at=?,
                             status=? WHERE id=?""",
                          (canon["id"], now(), f"Merged into {canon['id'][:8]} by re-check (kept for history)", r["id"]))
        return canon["id"]

    def _assign(self, c, files: dict, subject_code: str, subject_name: Optional[str]) -> dict:
        created: list = []
        targets: dict = defaultdict(set)      # sha -> {pid}
        canon_by_subject: dict = defaultdict(set)
        holding: dict = {}

        def holding_for(code):
            if code not in holding:
                holding[code] = self._get_or_create_workspace(
                    c, code, HOLDING_SESSION, HOLDING_PAPER, self._subject_name(c, code, None), created)
            return holding[code]

        for sha, f in sorted(files.items(), key=lambda kv: kv[1]["original_name"] or ""):
            if f["doc_type"] in (gc.QUESTION_PAPER, gc.ANSWER_KEY) and f["subject_code"] and f["exam_session"] \
                    and f["paper_type"] in PAPER_TYPES:
                name = self._subject_name(c, f["subject_code"],
                                          subject_name if f["subject_code"] == subject_code else None)
                pid = self._get_or_create_workspace(c, f["subject_code"], f["exam_session"], f["paper_type"],
                                                    name, created)
                targets[sha].add(pid)
                canon_by_subject[f["subject_code"]].add(pid)
        for sha, f in files.items():
            if sha in targets:
                continue
            if f["doc_type"] == gc.SYLLABUS and f["subject_code"]:
                continue  # linked below once all workspaces are known
            targets[sha].add(holding_for(f["subject_code"] or subject_code))
        for sha, f in files.items():
            if f["doc_type"] == gc.SYLLABUS and f["subject_code"]:
                ws = canon_by_subject.get(f["subject_code"])
                if ws:
                    targets[sha] |= ws
                elif f["status"] != gc.OK:
                    targets[sha].add(holding_for(f["subject_code"]))

        # documents links: exactly one active row per (sha, workspace)
        for sha, pids in targets.items():
            f = files[sha]
            rows = c.execute("SELECT * FROM documents WHERE sha256=? ORDER BY uploaded_at, id", (sha,)).fetchall()
            used = []
            spare = [r for r in rows if r["paper_id"] not in pids]
            for pid in sorted(pids):
                mine = [r for r in rows if r["paper_id"] == pid]
                mine.sort(key=lambda r: (0 if (r["active"] in (1, None)) else 1, r["uploaded_at"] or "", r["id"]))
                if mine:
                    row = mine[0]
                elif spare:
                    row = spare.pop(0)
                else:
                    rid = str(uuid.uuid4())
                    c.execute("""INSERT INTO documents(id,paper_id,kind,original_name,stored_name,exam_session,
                                 uploaded_at,sha256,active) VALUES(?,?,?,?,?,?,?,?,1)""",
                              (rid, pid, KIND_BY_TYPE[f["doc_type"]], f["original_name"], f["stored_name"],
                               f["exam_session"], now(), sha))
                    row = c.execute("SELECT * FROM documents WHERE id=?", (rid,)).fetchone()
                used.append(row["id"])
                want = (pid, KIND_BY_TYPE[f["doc_type"]], f["exam_session"], f["paper_type"], f["subject_code"],
                        f["status"], f["review_reason"], 1, None)
                have = (row["paper_id"], row["kind"], row["exam_session"], row["paper_type"], row["subject_code"],
                        row["status"], row["review_reason"], row["active"], row["duplicate_of"])
                if want != have:
                    c.execute("""UPDATE documents SET paper_id=?,kind=?,exam_session=?,paper_type=?,subject_code=?,
                                 status=?,review_reason=?,active=?,duplicate_of=? WHERE id=?""", want + (row["id"],))
            for r in rows:
                if r["id"] not in used and (r["active"] != 0 or r["duplicate_of"] != used[0]):
                    c.execute("UPDATE documents SET active=0, duplicate_of=? WHERE id=?", (used[0], r["id"]))

        # rows whose file is gone from disk stay untouched (never deleted); reported in stats.
        canon_ids = {p for s in targets.values() for p in s}
        pair_info = self._refresh_workspaces(c, canon_ids, files)
        self._retire_empty_workspaces(c, canon_ids)
        return {"created": created, "pairings": pair_info}

    def _refresh_workspaces(self, c, pids: set, files: dict) -> list:
        infos = []
        for sha, f in files.items():
            if f["doc_type"] in (gc.QUESTION_PAPER, gc.ANSWER_KEY):
                i = gc.FileInfo(original_filename=f["original_name"], month=f["month"], year=f["year"],
                                paper={"Paper-I": 1, "Paper-II": 2, "Paper-III": 3}.get(f["paper_type"]),
                                subject_code=f["subject_code"], doc_type=f["doc_type"], status=f["status"],
                                reasons=[f["review_reason"]] if f["review_reason"] else [])
                infos.append(i)
        pairings = gc.pair_documents(infos)
        by_key = {(p.subject_code, p.session, p.paper_label): p for p in pairings}
        for pid in pids:
            p = c.execute("SELECT * FROM papers WHERE id=?", (pid,)).fetchone()
            links = c.execute("""SELECT kind, stored_name FROM documents WHERE paper_id=? AND COALESCE(active,1)=1
                                 ORDER BY original_name""", (pid,)).fetchall()
            upd = {}
            for kind, col in (("question", "question_pdf"), ("key", "key_pdf"), ("syllabus", "syllabus_pdf")):
                names = [r["stored_name"] for r in links if r["kind"] == kind]
                if len(names) == 1 and p[col] != names[0]:
                    upd[col] = names[0]
                elif len(names) == 0 and p[col] and kind != "syllabus":
                    # legacy column pointed at a file that is no longer linked here
                    if not c.execute("SELECT 1 FROM documents WHERE paper_id=? AND stored_name=? "
                                     "AND COALESCE(active,1)=1", (pid, p[col])).fetchone():
                        upd[col] = None
            pr = by_key.get((p["subject_code"], p["exam_session"], p["paper_type"]))
            if p["exam_session"] == HOLDING_SESSION:
                st, why = gc.REVIEW, "holding workspace for documents that need classification"
            elif pr:
                st, why = pr.status, pr.reason
                if st == gc.OK:
                    keys = [f for f in files.values() if f["doc_type"] == gc.ANSWER_KEY
                            and (f["subject_code"], f["exam_session"], f["paper_type"]) ==
                            (p["subject_code"], p["exam_session"], p["paper_type"])]
                    weak = [f for f in keys if not f["manual_override"]
                            and ("key_kind" in f.keys() and f["key_kind"] != ac.KEY_FINAL)]
                    if weak:
                        st = gc.REVIEW
                        why = ("answer key does not state FINAL/official in its own text (" +
                               ", ".join(f["original_name"] for f in weak) +
                               "); confirm it is the official final key via manual correction")
            else:
                st, why = gc.REVIEW, "no question paper or answer key classified for this workspace"
            if p["pairing_status"] != st:
                upd["pairing_status"] = st
            if p["pairing_reason"] != why:
                upd["pairing_reason"] = why
            if upd:
                upd["updated_at"] = now()
                c.execute(f"UPDATE papers SET {', '.join(k + '=?' for k in upd)} WHERE id=?", (*upd.values(), pid))
        return [p.__dict__ for p in pairings]

    def _retire_empty_workspaces(self, c, canon_ids: set):
        for r in c.execute("""SELECT p.id, p.archived, p.status,
                                (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id) nq,
                                (SELECT COUNT(*) FROM documents d WHERE d.paper_id=p.id AND COALESCE(d.active,1)=1) nd
                              FROM papers p WHERE p.merged_into IS NULL""").fetchall():
            if r["id"] in canon_ids:
                continue
            if r["nq"] == 0 and r["nd"] == 0 and not r["archived"]:
                c.execute("UPDATE papers SET archived=1, status=?, updated_at=? WHERE id=?",
                          ("Superseded by re-check (no active documents, no questions; kept for history)", now(),
                           r["id"]))

    # ------------------------------------------------------------- public: re-check
    def recheck(self, subject_code: str = "04", subject_name: Optional[str] = "Life Science",
                trigger: str = "recheck", force: bool = False) -> dict:
        self.migrate()
        before = self.stats()
        backup = self.backup(f"before_{trigger}")
        with self.connect() as c:
            start = c.total_changes
            files = self._register_files(c, force=force)
            res = self._assign(c, files, subject_code, subject_name)
            self._extract_syllabus_units(c, files)
            changes = c.total_changes - start
        after = self.stats()
        with self.connect() as c:
            c.execute("INSERT INTO recheck_runs(id,ran_at,trigger,backup_file,db_changes,counts_json) VALUES(?,?,?,?,?,?)",
                      (str(uuid.uuid4()), now(), trigger, backup, changes, json.dumps(after)))
        return {"before": before, "after": after, "db_changes": changes, "backup": backup,
                "workspaces_created": res["created"], "pairings": res["pairings"]}

    # ------------------------------------------------------------- public: upload
    def ingest(self, items: Iterable[tuple[str, BinaryIO]], subject_code: str = "04",
               subject_name: Optional[str] = "Life Science") -> dict:
        self.migrate()
        self.backup("before_upload")
        known = set(self._disk_files())
        results, new_saved, seen_now = [], 0, {}
        received = 0
        for filename, stream in items:
            received += 1
            name = safe_filename(filename or "")
            if not name.lower().endswith(".pdf"):
                results.append({"filename": filename, "result": "SKIPPED", "reason": "not a .pdf file"})
                continue
            tmp = self.uploads / f".incoming_{uuid.uuid4().hex}.tmp"
            with tmp.open("wb") as out:                       # closed before anything else touches it
                sha, size = sha256_bytes_stream(stream, out)
            # 1) SHA-256 duplicate check first: a duplicate is never opened as a PDF
            if sha in known or sha in seen_now:
                remove_temp_file(tmp)                         # our own temp copy, never a stored upload
                results.append({"filename": filename, "result": "DUPLICATE", "sha256": sha,
                                "reason": "identical content already stored" if sha in known
                                else f"identical to {seen_now[sha]} in this upload"})
                continue
            # 2) validate from memory: no PDF library ever holds a handle on the temp file
            reason = "empty file" if size == 0 else probe_pdf_bytes(tmp.read_bytes())
            if reason:
                remove_temp_file(tmp)
                results.append({"filename": filename, "result": "REJECTED", "reason": f"unreadable PDF ({reason})"})
                continue
            stored = f"{sha[:16]}_{name}"
            os.replace(tmp, self.uploads / stored)
            seen_now[sha] = filename
            new_saved += 1
            with self.connect() as c:
                c.execute("""INSERT INTO documents(id,paper_id,kind,original_name,stored_name,exam_session,
                             uploaded_at,sha256,active) VALUES(?,?,?,?,?,?,?,?,1)""",
                          (str(uuid.uuid4()), None, "unknown", filename, stored, None, now(), sha))
            results.append({"filename": filename, "result": "SAVED", "sha256": sha, "stored": stored})
        rc = self.recheck(subject_code, subject_name, trigger="upload")
        with self.connect() as c:
            meta = {r["sha256"]: r for r in c.execute("SELECT * FROM pdf_files")}
        for r in results:
            m = meta.get(r.get("sha256"))
            if m:
                r.update({"kind": KIND_BY_TYPE.get(m["doc_type"], "unknown"), "doc_type": m["doc_type"],
                          "session": m["exam_session"], "paper_type": m["paper_type"],
                          "subject_code": m["subject_code"], "status": m["status"],
                          "review_reason": m["review_reason"]})
        return {"files_uploaded_in_operation": received,
                "new_unique_files_saved": new_saved,
                "duplicate_files_in_operation": sum(r["result"] == "DUPLICATE" for r in results),
                "rejected_or_skipped": sum(r["result"] in ("REJECTED", "SKIPPED") for r in results),
                "files": results, "recheck": rc}

    def attach_to_workspace(self, pid: str, kind: str, filename: str, stream: BinaryIO) -> dict:
        """Single upload into a chosen workspace, with conflict checks."""
        self.migrate()
        if kind not in ("question", "key", "syllabus"):
            raise WorkbenchError(400, "kind must be question, key, or syllabus")
        name = safe_filename(filename or "")
        if not name.lower().endswith(".pdf"):
            raise WorkbenchError(400, "Please upload a PDF file")
        with self.connect() as c:
            p = c.execute("SELECT * FROM papers WHERE id=?", (pid,)).fetchone()
        if not p:
            raise WorkbenchError(404, "Paper not found")
        if p["merged_into"]:
            raise WorkbenchError(409, f"This workspace was merged into {p['merged_into']}; upload there")
        tmp = self.uploads / f".incoming_{uuid.uuid4().hex}.tmp"
        with tmp.open("wb") as out:
            sha, size = sha256_bytes_stream(stream, out)
        text, bad = pdf_text_from_bytes(tmp.read_bytes(), max_pages=2)   # no handle on the temp file
        if bad:
            remove_temp_file(tmp)
            raise WorkbenchError(400, f"Unreadable PDF ({bad})")
        info = gc.classify_with_content(name, text)
        problems = []
        want_type = TYPE_BY_KIND[kind]
        strong = info.doc_type_source == "content" or info.doc_type in (gc.ANSWER_KEY, gc.SYLLABUS)
        if info.doc_type not in (gc.UNIDENTIFIED, want_type) and strong:
            problems.append(f"file looks like {info.doc_type}, not {want_type}")
        if kind != "syllabus":
            if info.paper_label and p["paper_type"] in PAPER_TYPES and info.paper_label != p["paper_type"]:
                problems.append(f"file is {info.paper_label} but workspace is {p['paper_type']}")
            if info.session and p["exam_session"] and SESSION_RE.match(p["exam_session"] or "") \
                    and info.session != p["exam_session"]:
                problems.append(f"file is {info.session} but workspace is {p['exam_session']}")
            if info.subject_code and info.subject_code != p["subject_code"]:
                problems.append(f"file is subject {info.subject_code} but workspace is {p['subject_code']}")
            if p["paper_type"] not in PAPER_TYPES or not SESSION_RE.match(p["exam_session"] or ""):
                problems.append("workspace has no confirmed session/paper; fix the workspace first")
        if problems:
            remove_temp_file(tmp)
            raise WorkbenchError(409, "Upload refused: " + "; ".join(problems))
        disk = self._disk_files()
        if sha in disk:
            remove_temp_file(tmp)
            stored = disk[sha][0]
            duplicate = True
        else:
            stored = f"{sha[:16]}_{name}"
            os.replace(tmp, self.uploads / stored)
            duplicate = False
        self.backup("before_single_upload")
        with self.connect() as c:
            confirmed = info.status == gc.OK and info.doc_type == want_type
            status = gc.OK if confirmed else gc.REVIEW
            reason = None if confirmed else "assigned manually by upload to workspace; filename/content did not confirm: " + \
                "; ".join(info.reasons or ["no evidence"])
            fields = (stored, name, size, pdf_page_count(self.uploads / stored), want_type, p["subject_code"],
                      None if kind == "syllabus" else p["exam_session"],
                      None if kind == "syllabus" else info.year, None if kind == "syllabus" else info.month,
                      None if kind == "syllabus" else p["paper_type"], status, reason, "{}", "manual_upload",
                      CLASSIFIER_VERSION)
            if c.execute("SELECT 1 FROM pdf_files WHERE sha256=?", (sha,)).fetchone():
                c.execute("""UPDATE pdf_files SET stored_name=?,original_name=?,size=?,page_count=?,doc_type=?,
                             subject_code=?,exam_session=?,year=?,month=?,paper_type=?,status=?,review_reason=?,
                             suggestion=?,classification_source=?,classifier_version=?,manual_override=1,updated_at=?
                             WHERE sha256=?""", fields + (now(), sha))
            else:
                c.execute("""INSERT INTO pdf_files(stored_name,original_name,size,page_count,doc_type,subject_code,
                             exam_session,year,month,paper_type,status,review_reason,suggestion,classification_source,
                             classifier_version,manual_override,first_seen,updated_at,sha256)
                             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?,?,?)""", fields + (now(), now(), sha))
            if not c.execute("SELECT 1 FROM documents WHERE sha256=? AND paper_id=?", (sha, pid)).fetchone():
                c.execute("""INSERT INTO documents(id,paper_id,kind,original_name,stored_name,exam_session,uploaded_at,
                             sha256,active,paper_type,subject_code,status,review_reason) VALUES(?,?,?,?,?,?,?,?,1,?,?,?,?)""",
                          (str(uuid.uuid4()), pid, kind, name, stored, p["exam_session"], now(), sha,
                           p["paper_type"], p["subject_code"], status, reason))
            c.execute(f"UPDATE papers SET {kind}_pdf=? WHERE id=?", (stored, pid))
        return {"filename": filename, "stored": stored, "kind": kind, "duplicate_content": duplicate,
                "status": status, "review_reason": reason}

    # ------------------------------------------------------------- workspaces API helpers
    def create_workspace(self, subject_code, subject_name, exam_session, paper_type) -> dict:
        self.migrate()
        if paper_type not in PAPER_TYPES:
            raise WorkbenchError(400, "paper_type must be Paper-I, Paper-II or Paper-III")
        if exam_session and not SESSION_RE.match(exam_session):
            raise WorkbenchError(400, "exam_session must look like 'December 2002'")
        if not re.fullmatch(r"\d{2}", subject_code or ""):
            raise WorkbenchError(400, "subject_code must be two digits, e.g. 04")
        if not exam_session:
            pid = str(uuid.uuid4())
            with self.connect() as c:
                c.execute("""INSERT INTO papers(id,subject_code,subject_name,exam_session,paper_type,created_at,
                             archived,updated_at) VALUES(?,?,?,?,?,?,0,?)""",
                          (pid, subject_code, subject_name, "", paper_type, now(), now()))
            return {"id": pid, "message": "Workspace created (session not set)", "existing": False}
        created: list = []
        with self.connect() as c:
            pid = self._get_or_create_workspace(c, subject_code, exam_session, paper_type, subject_name, created)
        return {"id": pid, "existing": not created,
                "message": "Workspace created" if created else "Workspace already exists; reusing it"}

    def list_workspaces(self, subject=None, session=None, paper_type=None, include_merged=False) -> list:
        self.migrate()
        q = """SELECT p.*, (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id) AS question_count,
                 (SELECT COUNT(*) FROM documents d WHERE d.paper_id=p.id AND COALESCE(d.active,1)=1) AS document_count
               FROM papers p WHERE 1=1"""
        args = []
        if not include_merged:
            q += " AND p.merged_into IS NULL AND COALESCE(p.archived,0)=0"
        for col, val in (("subject_code", subject), ("exam_session", session), ("paper_type", paper_type)):
            if val:
                q += f" AND p.{col}=?"
                args.append(val)
        q += " ORDER BY p.subject_code, p.paper_type, p.exam_session, p.created_at DESC"
        with self.connect() as c:
            return [dict(r) for r in c.execute(q, args)]

    def list_documents(self, pid=None, subject=None, session=None, paper_type=None, doc_type=None,
                       status=None, include_inactive=False) -> list:
        self.migrate()
        q = """SELECT d.*, f.doc_type, f.review_reason AS file_review_reason, f.suggestion, f.manual_override
               FROM documents d LEFT JOIN pdf_files f ON f.sha256=d.sha256 WHERE 1=1"""
        args = []
        if not include_inactive:
            q += " AND COALESCE(d.active,1)=1"
        for col, val in (("d.paper_id", pid),
                         ("COALESCE(d.subject_code,(SELECT subject_code FROM papers WHERE id=d.paper_id))", subject),
                         ("d.exam_session", session),
                         ("d.paper_type", paper_type), ("f.doc_type", doc_type), ("d.status", status)):
            if val:
                q += f" AND {col}=?"
                args.append(val)
        q += " ORDER BY d.kind, d.original_name"
        with self.connect() as c:
            return [dict(r) for r in c.execute(q, args)]

    def _paper(self, c, pid):
        p = c.execute("SELECT * FROM papers WHERE id=?", (pid,)).fetchone()
        if not p:
            raise WorkbenchError(404, "Paper not found")
        return p

    # ------------------------------------------------------------- extraction
    def extract(self, pid: str) -> dict:
        """Serialised per workspace: a second click waits for the first and then finds nothing new,
        so concurrent clicks can never insert the same question or flag twice."""
        with _EXTRACT_LOCKS_GUARD:
            lock = _EXTRACT_LOCKS.setdefault(pid, threading.Lock())
        with lock:
            return self._extract_locked(pid)

    def _extract_locked(self, pid: str) -> dict:
        self.migrate()
        with self.connect() as c:
            p = self._paper(c, pid)
            if p["merged_into"]:
                raise WorkbenchError(409, f"Workspace merged into {p['merged_into']}; extract there")
            if p["paper_type"] not in PAPER_TYPES or not SESSION_RE.match(p["exam_session"] or ""):
                raise WorkbenchError(400, "Workspace session/paper number not confirmed; resolve review items first")
            docs = c.execute("""SELECT d.*, f.paper_type AS f_paper, f.exam_session AS f_session,
                                f.subject_code AS f_code FROM documents d LEFT JOIN pdf_files f ON f.sha256=d.sha256
                                WHERE d.paper_id=? AND d.kind='question' AND COALESCE(d.active,1)=1""",
                             (pid,)).fetchall()
            docs = [dict(d) for d in docs]
            if not docs and p["question_pdf"]:
                docs = [{"stored_name": p["question_pdf"], "original_name": original_from_stored(p["question_pdf"]),
                         "sha256": None, "f_paper": None, "f_session": None, "f_code": None}]
        if not docs:
            raise WorkbenchError(400, "No question-paper PDF attached to this workspace")
        self.backup("before_extraction")
        report = {"question_pdfs": 0, "skipped_pdfs": [], "draft_questions_created": 0,
                  "already_present_skipped": 0, "flags_added": 0, "pages_without_text": [],
                  "pages_with_figures": []}
        with self.connect() as c:
            for d in docs:
                if d["f_paper"] and (d["f_paper"] != p["paper_type"] or d["f_session"] != p["exam_session"]
                                     or d["f_code"] != p["subject_code"]):
                    report["skipped_pdfs"].append({"file": d["original_name"], "reason":
                                                   f"file is {d['f_code']} {d['f_session']} {d['f_paper']}, "
                                                   f"workspace is {p['subject_code']} {p['exam_session']} {p['paper_type']}"})
                    continue
                path = self.uploads / d["stored_name"]
                if not path.exists():
                    report["skipped_pdfs"].append({"file": d["original_name"], "reason": "PDF file missing on disk"})
                    continue
                sha = d["sha256"] or gc.sha256_file(str(path))
                pages, ocr_conf, _no_ocr = self._pages_with_ocr(path, sha, p["subject_code"])
                report["question_pdfs"] += 1
                report["ocr_pages"] = report.get("ocr_pages", 0) + len(ocr_conf)
                for pno, text, imgs in pages:
                    if pno in ocr_conf:
                        report["flags_added"] += self._flag(c, pid, sha, pno, "OCR_PAGE",
                                                            f"page text from OCR (confidence {ocr_conf[pno]}); "
                                                            "verify every question on this page against the image")
                    elif not text.strip():
                        report["pages_without_text"].append(pno)
                        report["flags_added"] += self._flag(c, pid, sha, pno, "NO_TEXT_LAYER",
                                                            "page has no text layer; OCR/manual entry required")
                    if imgs:
                        report["pages_with_figures"].append(pno)
                        report["flags_added"] += self._flag(c, pid, sha, pno, "FIGURE_ON_PAGE",
                                                            f"{imgs} image(s) on page; check figure-based questions")
                cands = parse_candidates_from_pages(pages)
                qcount = Counter(q["qno"] for q in cands)
                for q in cands:
                    exists = c.execute("""SELECT id FROM questions WHERE paper_id=? AND qno=? AND source_page=?
                                          AND (source_sha256=? OR (source_sha256 IS NULL AND source_file IN (?,?)))""",
                                       (pid, q["qno"], q["source_page"], sha, d["original_name"],
                                        d["stored_name"])).fetchone()
                    if exists:
                        report["already_present_skipped"] += 1
                        continue
                    if c.execute("SELECT 1 FROM question_archive WHERE question_id=?",
                                 (_stable_id(pid, sha, q["source_page"], q["qno"], q["question"][:40]),)).fetchone():
                        report["already_present_skipped"] += 1     # archived duplicate: never re-created
                        continue
                    notes = ["Auto-extracted draft; verify against source PDF."]
                    ocr = 0
                    q_ocr = [ocr_conf[p] for p in range(q["source_page"], q["end_page"] + 1) if p in ocr_conf]
                    method = "OCR" if q_ocr else "pdf_text"
                    if q_ocr:
                        ocr = 1
                        notes.append("text from OCR; compare with page image")
                    if q["end_page"] != q["source_page"]:
                        notes.append(f"continues on page {q['end_page']}")
                    if q["missing_options"]:
                        notes.append("INCOMPLETE: missing option(s) " + ",".join(q["missing_options"]))
                        ocr = 1
                    if qcount[q["qno"]] > 1:
                        notes.append("question number appears more than once in this PDF")
                    if not q["question"]:
                        ocr = 1
                    c.execute("""INSERT INTO questions(id,paper_id,qno,question,option_a,option_b,option_c,option_d,
                                 source_file,source_page,confidence,review_flag,review_note,approved,paper_type,
                                 exam_session,subject_code,source_sha256,answer_status,ocr_flag,created_at,
                                 extraction_method,ocr_confidence,end_page,incomplete,verification_status)
                                 VALUES(?,?,?,?,?,?,?,?,?,?,?,1,?,0,?,?,?,?,'MISSING',?,?,?,?,?,?,'REVIEW_REQUIRED')""",
                              (_stable_id(pid, sha, q["source_page"], q["qno"], q["question"][:40]), pid, q["qno"],
                               q["question"], q["option_a"], q["option_b"], q["option_c"], q["option_d"],
                               d["original_name"], q["source_page"], q["confidence"], " ".join(notes),
                               p["paper_type"], p["exam_session"], p["subject_code"], sha, ocr, now(),
                               method, min(q_ocr) if q_ocr else None, q["end_page"], 1 if q["incomplete"] else 0))
                    report["draft_questions_created"] += 1
                nums = sorted({int(q["qno"]) for q in cands})
                if nums:
                    missing = sorted(set(range(1, nums[-1] + 1)) - set(nums))
                    if missing:
                        report["flags_added"] += self._flag(c, pid, sha, None, "MISSING_QNO",
                                                            "question numbers not found: " + ",".join(map(str, missing)))
                elif pages:
                    report["flags_added"] += self._flag(c, pid, sha, None, "NO_QUESTIONS_FOUND",
                                                        "no question candidates found; scanned PDF or unusual layout")
            c.execute("UPDATE papers SET status='Extracted - review required', updated_at=? WHERE id=?", (now(), pid))
            self._persist_caches(c)
        report["answer_key"] = self.reconcile_keys(pid, _backup=False)
        report["ocr_attempted"] = bool(self.use_ocr and self.ocr_service().available)
        report["tips"] = self.generate_tips(pid=pid)
        report["note"] = "All extracted questions and imported answers remain unverified until human source review."
        return report

    # V1.12: OCR language and expected script by subject medium
    _SCRIPT_RX = {"deva": re.compile(r"[\u0900-\u097F]"), "guj": re.compile(r"[\u0A80-\u0AFF]")}
    # shaped Indic text whose ligatures have no Unicode mapping extracts as Latin-1/IPA garbage glued to
    # Indic letters ("Ēȱ १." for "प्रश्न १.", "कʏ" for "की")
    BROKEN_INDIC = re.compile(r"(?<=[\u0900-\u097F\u0A80-\u0AFF])[\u00A1-\u02FF]|[\u00A1-\u02FF](?=[\u0900-\u097F\u0A80-\u0AFF])")
    LEGACY_FONTS = re.compile(r"kruti|devlys|dev ?lys|shusha|terafont|lmg|gopika|saral|chanakya|akruti|shree[-_ ]?dev|"
                              r"krishna|bhasha|ghanshyam|harikrishna|nilkanth|ekatra|aakar|gujarati[-_ ]?saral|"
                              r"kap\d|walkman|kundli|sanskrit[-_ ]?2003", re.I)
    # not listed on purpose: Shruti, Mangal, Nirmala UI, Kokila, Aparajita, Utsaah, Lohit, Noto - Unicode fonts

    def ocr_profile(self, subject_code: Optional[str]) -> tuple:
        """(tesseract language string or None for the default, expected script key or None)."""
        medium = (GSET_SUBJECTS.get(str(subject_code), {}) or {}).get("medium") or ""
        svc = self.ocr_service()
        if medium == "Hindi":
            return svc.lang_for(("hin", "eng")), "deva"
        if medium == "Sanskrit":
            return svc.lang_for(("san", "hin", "eng")), "deva"
        if medium == "Gujarati":
            return svc.lang_for(("guj", "eng")), "guj"
        if "Gujarati" in medium:
            return svc.lang_for(("eng", "guj")), "guj"
        return svc.lang_for(("eng",)), None

    @staticmethod
    def legacy_font_pages(path) -> set:
        """Pages using a non-Unicode Indic font (Kruti Dev, Shusha, Terafont, LMG ...): their text layer is
        Latin garbage for Hindi/Gujarati text."""
        out = set()
        try:
            import fitz  # type: ignore
            doc = fitz.open(str(path))
            try:
                for i in range(len(doc)):
                    if any(Workbench.LEGACY_FONTS.search(f[3] or "") for f in doc.get_page_fonts(i)):
                        out.add(i + 1)
            finally:
                doc.close()
        except Exception:
            pass
        return out

    def _pages_with_ocr(self, path, sha, subject_code: Optional[str] = None) -> tuple[list, dict, list]:
        """All pages of a PDF: text layer, with OCR (cached per page) for pages whose text layer is
        empty - and, for Hindi / Sanskrit / Gujarati text, pages whose text layer lacks the expected script
        or uses a legacy (non-Unicode) font. Such a page's text is replaced only when OCR actually reads the
        expected script. Returns (pages, {page: ocr_confidence}, [pages still without text])."""
        pages = pdf_pages(path)
        lang, script = self.ocr_profile(subject_code) if subject_code else (None, None)
        rx = self._SCRIPT_RX.get(script)
        empty = [pno for pno, text, _i in pages if len(text.strip()) < 20]
        suspect = []
        if rx:
            legacy = self.legacy_font_pages(path)
            # V1.14.19: a subject printed in two languages ("English & Gujarati") has real pages in English only
            # (answer keys, English pages): a text layer without the Indic script is not suspect there
            two_lang = "&" in ((GSET_SUBJECTS.get(str(subject_code), {}) or {}).get("medium") or "")
            suspect = [pno for pno, text, _i in pages if pno not in empty and len(text.strip()) >= 20
                       and (pno in legacy or (not rx.search(text) and not two_lang)
                            or len(self.BROKEN_INDIC.findall(text)) >= 3)]
        ocr_conf = {}
        if (empty or suspect) and self.use_ocr:
            svc = self.ocr_service()
            if svc.available:
                svc.prefetch([(path, sha, empty + suspect)], lang=lang)   # each page OCRed at most once, ever
                fixed = []
                for pno, text, imgs in pages:
                    e = svc.get(sha, pno, lang) if pno in empty or pno in suspect else None
                    ok = e and e["text"].strip() and (pno in empty or len(rx.findall(e["text"])) >= 10)
                    if ok:
                        ocr_conf[pno] = e["conf"]
                        fixed.append((pno, clean_ocr_text(e["text"]), imgs))
                    else:
                        fixed.append((pno, text, imgs))
                pages = fixed
                pages = self._bilingual_columns(path, sha, pages, set(ocr_conf), lang, subject_code)
        still = [pno for pno, text, _i in pages if len(text.strip()) < 20]
        return pages, ocr_conf, still

    _IND = re.compile(r"[\u0900-\u097F\u0A80-\u0AFF]")

    @classmethod
    def interleaved_bilingual(cls, text: str) -> bool:
        """V1.14.19: a full-page reading of a two-column bilingual page (English column beside the Gujarati or
        Hindi column) gives lines that carry both scripts ("5. Which of ... 5. ટી.એચ. માર્શલનાં ...")."""
        lines = [ln for ln in (text or "").splitlines() if len(ln.strip()) >= 12]
        both = sum(1 for ln in lines if len(re.findall(r"[A-Za-z]", ln)) >= 6 and len(cls._IND.findall(ln)) >= 6)
        return len(lines) >= 10 and both >= 8 and both >= 0.4 * len(lines)

    @staticmethod
    def columns_lang(lang) -> str:
        """Cache language key of a column-wise reading (V1.14.20: best models, markers and labels as printed)."""
        return f"{lang}#cols3" + ("e" if SECOND_LANGUAGE_FROM_REVIEW else "")

    @staticmethod
    def stacked_lang(lang) -> str:
        """Cache language key of a stacked two-language page read line by line in its own language."""
        return f"{lang}#stack1" + ("e" if SECOND_LANGUAGE_FROM_REVIEW else "")

    def column_read_pages(self, sha, pages, lang) -> set:
        """V1.14.20: pages of this PDF that were read column by column (two-language pages); V1.14.21: or
        line by line in their own language (stacked two-language pages)."""
        svc = self.ocr_service()
        return {pg for pg in pages if svc.get(sha, pg, self.columns_lang(lang))} | self.stacked_read_pages(sha, pages, lang)

    def stacked_read_pages(self, sha, pages, lang) -> set:
        svc = self.ocr_service()
        return {pg for pg in pages if svc.get(sha, pg, self.stacked_lang(lang))}

    def _bilingual_columns(self, path, sha, pages, ocr_pages: set, lang, subject_code) -> list:
        """V1.14.19 (any subject printed in two languages side by side): an OCR page whose full-page reading
        interleaves the two columns is read column by column instead (left column, then right column; the
        English column with the English model). The column reading is cached like any OCR page."""
        medium = (GSET_SUBJECTS.get(str(subject_code), {}) or {}).get("medium") or ""
        if "&" not in medium or not lang or "+" not in lang:
            return pages
        svc = self.ocr_service()
        clang = self.columns_lang(lang)
        out = []
        import scan_layout
        for pno, text, imgs in pages:
            mode = None
            if pno in ocr_pages and self.interleaved_bilingual(text):
                mode, key_lang = "cols", clang
            elif pno in ocr_pages and scan_layout.is_stacked_bilingual(text):
                mode, key_lang = "stack", self.stacked_lang(lang)     # V1.14.21: English first, then Gujarati
            if mode:
                e = svc.get(sha, pno, key_lang)
                if e is None:
                    try:
                        reader = scan_layout.column_text if mode == "cols" else scan_layout.stacked_text
                        e = {"text": reader(svc.cmd, path, pno, lang, "6"), "conf": None, "words": 0, "error": None}
                    except Exception as ex:      # pragma: no cover - render failure: keep the full-page text
                        e = {"text": "", "conf": None, "words": 0, "error": f"{type(ex).__name__}"}
                    if e["text"].strip():
                        k = svc.key(sha, pno, key_lang)
                        svc.cache[k] = e
                        svc.new[k] = e
                if e and e["text"].strip():
                    out.append((pno, clean_ocr_text(e["text"]), imgs))
                    continue
            out.append((pno, text, imgs))
        return out

    def _flag(self, c, pid, sha, page, kind, detail) -> int:
        """Record one extraction flag; returns 1 if a new flag row was created, else 0.

        One logical flag = (paper_id, sha256, page, kind); its id is the stable hash of that key,
        so re-running extraction never duplicates a flag. The write is an atomic upsert on the
        primary key: the earlier SELECT-then-INSERT raced when two extractions of the same
        workspace ran at once (e.g. a double click) - both SELECTs saw no row and the second
        INSERT failed with "UNIQUE constraint failed: extraction_flags.id"."""
        return _upsert_flag(c, _stable_id(pid, sha, page, kind), pid, sha, page, kind, detail)

    # ------------------------------------------------------------- answer keys
    def _set_answer(self, c, q, ans, status, src_file, src_page, source_label, report) -> None:
        if q["approved"] and q["official_answer"] and q["official_answer"] != ans:
            report["conflicts"].append({"qno": q["qno"], "approved_answer": q["official_answer"], "key_answer": ans})
            if q["answer_status"] != "CONFLICT":
                c.execute("""UPDATE questions SET answer_status='CONFLICT', review_flag=1,
                             review_note=? WHERE id=?""",
                          (f"Approved answer {q['official_answer']} differs from {source_label} answer {ans}; "
                           "approved answer kept - resolve manually.", q["id"]))
            return
        if q["official_answer"] == ans:
            target = "OFFICIAL_APPROVED" if q["approved"] else status
            if (q["answer_status"], q["answer_source_file"], q["answer_source_page"]) != (target, src_file, src_page):
                c.execute("UPDATE questions SET answer_status=?, answer_source_file=?, answer_source_page=? WHERE id=?",
                          (target, src_file, src_page, q["id"]))
            report["matched"] += 1
            return
        c.execute("INSERT INTO answer_history(id,question_id,old_answer,new_answer,changed_at,source,reason) "
                  "VALUES(?,?,?,?,?,?,?)", (str(uuid.uuid4()), q["id"], q["official_answer"], ans, now(),
                                            source_label, f"{src_file} p.{src_page}"))
        c.execute("""UPDATE questions SET official_answer=?, answer_status=?, answer_source_file=?, answer_source_page=?,
                     review_flag=1, review_note=? WHERE id=?""",
                  (ans, status, src_file, src_page, f"Answer from {source_label}; verify against official final key.",
                   q["id"]))
        report["imported"] += 1

    def _drop_unsupported_key_answer(self, c, q, e, key_file):
        """V1.14.4: an answer that came AUTOMATICALLY from this key file (auto-approved or not approved) but that
        the current reading of the key no longer gives (no answer, deleted/bonus, several answers or another
        letter) is withdrawn: approval removed, answer cleared, history + audit kept. Human-approved or
        human-edited answers are never touched (they become a CONFLICT as before). Returns the fresh row."""
        if not q["official_answer"] or q["answer_source_file"] != key_file:
            return q
        auto = (not q["approved"]) or q["approval_source"] == "AUTO_VALIDATED"
        if not auto or q["human_edited"]:
            return q
        same = e and not e["special"] and e["answers"] == {q["official_answer"]}
        if same:
            return q
        why = ("current reading of the official key gives "
               + ("no answer" if not e else "deleted/bonus" if e["special"] else ",".join(sorted(e["answers"])))
               + f" for Q{q['qno']} (was {q['official_answer']})")
        c.execute("INSERT INTO answer_history(id,question_id,old_answer,new_answer,changed_at,source,reason) "
                  "VALUES(?,?,?,?,?,?,?)", (str(uuid.uuid4()), q["id"], q["official_answer"], None, now(),
                                            "key re-read (automatic answer withdrawn)", why))
        c.execute("""UPDATE questions SET official_answer=NULL, answer_status='MISSING', approved=0, review_flag=1,
                     approval_source=NULL, approved_at=NULL, review_note=? WHERE id=?""",
                  ("Automatic answer withdrawn: " + why, q["id"]))
        self.audit(c, "AUTO", "automatic_answer_withdrawn", "question", q["id"], {"reason": why})
        return c.execute("SELECT * FROM questions WHERE id=?", (q["id"],)).fetchone()

    def _mark(self, c, q, status, note):
        if q["approved"]:
            return
        if q["answer_status"] != status:
            c.execute("UPDATE questions SET answer_status=?, review_flag=1, review_note=? WHERE id=?",
                      (status, note, q["id"]))

    def reconcile_keys(self, pid: str, _backup: bool = True) -> dict:
        self.migrate()
        if _backup:
            self.backup("before_key_reconciliation")
        report = {"answer_key_pdfs": 0, "imported": 0, "matched": 0, "missing": [], "ambiguous": [],
                  "deleted_or_bonus": [], "conflicts": [], "key_without_question": [], "skipped_keys": [],
                  "status": None}
        with self.connect() as c:
            p = self._paper(c, pid)
            keys = c.execute("""SELECT d.*, f.paper_type AS f_paper, f.exam_session AS f_session,
                                f.subject_code AS f_code, f.status AS f_status FROM documents d
                                LEFT JOIN pdf_files f ON f.sha256=d.sha256
                                WHERE d.paper_id=? AND d.kind='key' AND COALESCE(d.active,1)=1""", (pid,)).fetchall()
            good = []
            for k in keys:
                if (k["f_paper"], k["f_session"], k["f_code"]) != (p["paper_type"], p["exam_session"], p["subject_code"]):
                    report["skipped_keys"].append({"file": k["original_name"],
                                                   "reason": "key metadata does not match workspace"})
                elif k["f_status"] != gc.OK:
                    report["skipped_keys"].append({"file": k["original_name"], "reason": "key document needs review"})
                elif not (self.uploads / k["stored_name"]).exists():
                    report["skipped_keys"].append({"file": k["original_name"], "reason": "key PDF missing on disk"})
                else:
                    good.append(k)
            report["answer_key_pdfs"] = len(good)
            qs = c.execute("SELECT * FROM questions WHERE paper_id=?", (pid,)).fetchall()
            by_qno = defaultdict(list)
            for q in qs:
                by_qno[str(q["qno"]).lstrip("0") or "0"].append(q)
            if len(good) != 1:
                report["status"] = "NO_VERIFIED_KEY" if not good else "MULTIPLE_KEYS"
                for q in qs:
                    if not q["official_answer"]:
                        self._mark(c, q, "MISSING", "No single verified official key attached to this workspace.")
                report["missing"] = sorted({q["qno"] for q in qs if not q["official_answer"]}, key=_qsort)
                return report
            k = good[0]
            kpath = self.uploads / k["stored_name"]
            pages, kocr, kblank = self._pages_with_ocr(kpath, k["sha256"] or gc.sha256_file(str(kpath)),
                                                       p["subject_code"])
            # an OCRed key page is used only if OCR is confident; otherwise its answers stay missing
            weak = {p for p, cf in kocr.items() if cf is None or cf < ac.OCR_MIN_CONFIDENCE}
            pages = [(pno, "" if pno in weak else t, im) for pno, t, im in pages]
            report["key_ocr_pages"] = len(kocr)
            report["_key_ocr_page_numbers"] = sorted(set(kocr) - weak)
            report["key_ocr_pages_rejected_low_confidence"] = sorted(weak)
            report["key_pages_without_text"] = sorted(set(kblank) | weak)
            source_label = "official answer-key PDF" + (" (OCR - verify against key image)" if kocr else "")
            maxq = max([int(x) for x in by_qno if x.isdigit()] or [300])
            # read the whole key (up to 300): numbers the question paper's first read missed are reported in
            # key_without_question, so automatic recovery knows which questions to look for
            parsed = self._parse_key_best(c, p, kpath, pages, by_qno, max(maxq, 300), report)
            if parsed is None:          # multi-series key, series of this paper unknown: fail closed
                for qno, rows in by_qno.items():
                    for q in rows:
                        if q["answer_status"] not in OFFICIAL_KEY_STATUSES:
                            self._mark(c, q, "AMBIGUOUS", report["key_series_problem"])
                report["ambiguous"] = [{"qno": q, "reason": report["key_series_problem"]}
                                       for q in sorted(by_qno, key=_qsort)]
                report["status"] = gc.REVIEW
                return report
            for qno, rows in by_qno.items():
                e = parsed.get(qno)
                rows = [self._drop_unsupported_key_answer(c, q, e, k["original_name"]) for q in rows]
                if len(rows) > 1:
                    report["ambiguous"].append({"qno": qno, "reason": f"{len(rows)} extracted questions share this number"})
                    for q in rows:
                        self._mark(c, q, "AMBIGUOUS", "Several extracted questions share this number; key not applied.")
                    continue
                q = rows[0]
                if not e:
                    if not q["official_answer"] or q["answer_status"] in ("MISSING", None):
                        report["missing"].append(qno)
                        self._mark(c, q, "MISSING", "Official key has no answer for this question number.")
                    continue
                if e["special"]:
                    report["deleted_or_bonus"].append(qno)
                    self._mark(c, q, "DELETED_OR_BONUS", "Key marks this question deleted/bonus; review manually.")
                    continue
                if len(e["answers"]) != 1:
                    report["ambiguous"].append({"qno": qno, "reason": "key lists answers " + ",".join(sorted(e["answers"]))})
                    self._mark(c, q, "AMBIGUOUS", "Key shows more than one answer; review manually.")
                    continue
                ans = next(iter(e["answers"]))
                self._set_answer(c, q, ans, "OFFICIAL_KEY", k["original_name"], min(e["pages"]),
                                 source_label, report)
            report["key_without_question"] = sorted([q for q in parsed if q not in by_qno], key=_qsort)
            report["missing"] = sorted(report["missing"], key=_qsort)
            report["status"] = "OK" if not (report["missing"] or report["ambiguous"] or report["conflicts"]
                                            or report["deleted_or_bonus"]) else gc.REVIEW
        return report

    def official_key_answers(self, pid: str) -> dict:
        """V1.14.7: read-only - what the workspace's single confirmed official key says for every question number:
        {"status": ..., "file": ..., "answers": {qno: "A".."D" | None (no single answer / deleted)}}.
        Nothing in the database is changed; the same key reading as reconcile_keys is used."""
        out = {"status": None, "file": None, "answers": {}}
        with self.connect() as c:
            p = self._paper(c, pid)
            keys = c.execute("""SELECT d.*, f.paper_type AS f_paper, f.exam_session AS f_session,
                                f.subject_code AS f_code, f.status AS f_status, f.manual_override AS f_mo
                                FROM documents d LEFT JOIN pdf_files f ON f.sha256=d.sha256
                                WHERE d.paper_id=? AND d.kind='key' AND COALESCE(d.active,1)=1""", (pid,)).fetchall()
            good = [k for k in keys if (k["f_paper"], k["f_session"], k["f_code"]) ==
                    (p["paper_type"], p["exam_session"], p["subject_code"])
                    and (k["f_status"] == gc.OK or k["f_mo"]) and (self.uploads / k["stored_name"]).exists()]
            if len(good) != 1:
                out["status"] = "NO_VERIFIED_KEY" if not good else "MULTIPLE_KEYS"
                return out
            k = good[0]
            out["file"] = k["original_name"]
            kpath = self.uploads / k["stored_name"]
            pages, kocr, _kb = self._pages_with_ocr(kpath, k["sha256"] or gc.sha256_file(str(kpath)), p["subject_code"])
            weak = {pn for pn, cf in kocr.items() if cf is None or cf < ac.OCR_MIN_CONFIDENCE}
            pages = [(pno, "" if pno in weak else t, im) for pno, t, im in pages]
            by_qno = defaultdict(list)
            for q in c.execute("SELECT * FROM questions WHERE paper_id=?", (pid,)).fetchall():
                by_qno[str(q["qno"]).lstrip("0") or "0"].append(q)
            report = {}
            parsed = self._parse_key_best(c, p, kpath, pages, by_qno, 300, report)
            if parsed is None:
                out["status"] = "KEY_SERIES_UNKNOWN"
                return out
            for qno, e in parsed.items():
                ok = e and not e["special"] and len(e["answers"]) == 1
                out["answers"][str(qno)] = next(iter(e["answers"])) if ok else None
            out["status"] = "OK"
        return out

    def _parse_key_best(self, c, p, kpath, pages, by_qno, maxq, report) -> Optional[dict]:
        """Plain text read first; if it misses questions, the row-by-row read of the same PDF (tables
        stored column by column). Multi-series keys use the column of this paper's booklet series."""
        wanted = {q for q in by_qno if q.isdigit()}
        cover = (lambda d: len(wanted & set(d)) if wanted else len(d))
        try:
            rows = pdf_rows(kpath)
        except Exception:
            rows = []
        # keep OCRed text for pages without a text layer (rows are empty there)
        if rows:
            rows = [(pno, rt if rt.strip() else t, im) for (pno, t, im), (_p2, rt, _i) in zip(pages, rows)]
        layout = key_series_layout(rows or pages)
        if layout:
            qpaper = c.execute("""SELECT d.stored_name FROM documents d WHERE d.paper_id=? AND d.kind='question'
                                  AND COALESCE(d.active,1)=1 LIMIT 1""", (p["id"],)).fetchone()
            series = None
            if qpaper and (self.uploads / qpaper["stored_name"]).exists():
                try:
                    series = detect_paper_series("\n".join(t for _n, t, _i in
                                                            pdf_pages(self.uploads / qpaper["stored_name"], 2)))
                except Exception:
                    series = None
            cols = layout["columns"] or ["A", "B", "C", "D"]
            report["key_series_columns"] = cols
            report["paper_series"] = series
            if not series or series not in cols:
                report["key_series_problem"] = (
                    "Official key lists a separate answer for each booklet series (" + ", ".join(cols) + ") but "
                    "the booklet series of this question paper " + ("was not found on its first pages"
                                                                     if not series else f"({series}) is not in the key")
                    + "; key not applied. Enter the series' answers manually.")
                return None
            report["key_series_used"] = series
            return parse_series_key(rows or pages, cols.index(series), maxq)
        # V1.13.2: the standard GSET key table, read by its structure. For a SCANNED key two independent OCR
        # readings must give the same answer for a question; a key read by OCR is never parsed number-by-number
        # (misread numbers would attach answers to the wrong questions).
        ocr_pages = set(report.get("_key_ocr_page_numbers") or [])
        if ocr_pages:
            try:
                ksha = gc.sha256_file(str(kpath))
            except Exception:
                ksha = str(kpath)
            texts = {pno: t for pno, t, _i in pages if pno in ocr_pages}
            alt = {}
            try:
                svc = self.ocr_service()
                lang = self.ocr_profile(p["subject_code"])[0] or svc.lang
                alt = {pg: clean_ocr_text(r["text"] or "") for pg, r in
                       ocr_engine.ocr_pages_alt_cached(c, svc.cmd, kpath, ksha, sorted(ocr_pages),
                                                       lang=lang).items()}
            except Exception:
                alt = {}
            agreed: dict = {}
            disagree = []
            extra_readings = 0
            for pg in sorted(ocr_pages):
                tabs = [t for t in (parse_key_table(texts.get(pg, "")), parse_key_table(alt.get(pg, ""))) if t]
                got, bad = key_table_consensus(tabs)
                if True:    # V1.14.4: a scanned key always gets four readings (cached; a key has 1-2 pages)
                    # V1.14.1: the two readings disagree (or one is not a readable table): two more independent
                    # readings (400 dpi, psm 4 and 6); an answer still needs two readings that agree
                    for dpi, psm in ((400, "4"), (400, "6")):
                        try:
                            r = ocr_engine.ocr_pages_alt_cached(c, svc.cmd, kpath, ksha, [pg], dpi=dpi, psm=psm,
                                                                lang=lang).get(pg)
                        except Exception:
                            r = None
                        t = parse_key_table(clean_ocr_text((r or {}).get("text") or "")) if r else None
                        if t:
                            tabs.append(t)
                            extra_readings += 1
                    got, bad = key_table_consensus(tabs)
                for q, a in got.items():
                    agreed.update(_table_to_parsed({q: a}, pg))
                disagree += bad
            if agreed:
                report["key_read_mode"] = "table_ocr_consensus"
                report["key_extra_ocr_readings"] = extra_readings
                report["key_answers_disagreeing_readings"] = sorted(set(disagree) - set(int(q) for q in agreed))
                text_pages = [x for x in pages if x[0] not in ocr_pages]
                if text_pages:
                    for q, e in parse_answer_key(text_pages, max_qno=maxq).items():
                        agreed.setdefault(q, e)
                return agreed
            # not the standard table (e.g. a plain "1 A / 2 B" list): an answer is used only where BOTH OCR
            # readings give the same single answer for the same question number
            p1 = parse_answer_key([(pg, texts.get(pg, ""), 0) for pg in sorted(ocr_pages)], max_qno=maxq)
            p2 = parse_answer_key([(pg, alt.get(pg, ""), 0) for pg in sorted(ocr_pages)], max_qno=maxq)
            both = {q: e for q, e in p1.items() if q in p2 and e["special"] == p2[q]["special"]
                    and e["answers"] == p2[q]["answers"] and len(e["answers"]) <= 1}
            report["key_read_mode"] = "list_ocr_consensus" if both else "ocr_key_unreadable"
            report["key_answers_disagreeing_readings"] = sorted(set(p1) ^ set(p2) | {q for q in set(p1) & set(p2)
                                                                                 if q not in both}, key=_qsort)
            rest = parse_answer_key([x for x in pages if x[0] not in ocr_pages], max_qno=maxq)
            rest.update(both)
            return rest
        tables = {}
        for pno, t, _i in pages:
            tab = parse_key_table(t)
            if tab:
                tables.update(_table_to_parsed(tab, pno))
        plain = parse_answer_key(pages, max_qno=maxq)
        if tables and cover(tables) >= cover(plain):
            report["key_read_mode"] = "table"
            return tables
        if rows and cover(plain) < len(wanted):
            by_rows = parse_answer_key(rows, max_qno=maxq)
            if cover(by_rows) > cover(plain):
                report["key_read_mode"] = "row_by_row"
                return by_rows
        report["key_read_mode"] = "text"
        return plain

    def import_key_text(self, pid: str, raw: str) -> dict:
        self.migrate()
        self.backup("before_key_text_import")
        pairs = re.findall(r"(?:Q\s*)?(\d{1,3})\s*[-:.)]\s*\(?([A-D1-4])\)?", raw or "", re.I)
        found = defaultdict(set)
        for qno, a in pairs:
            found[str(int(qno))].add(a.upper())
        report = {"pairs_detected": len(pairs), "imported": 0, "matched": 0, "conflicts": [], "ambiguous": [],
                  "not_found": []}
        with self.connect() as c:
            self._paper(c, pid)
            for qno, answers in found.items():
                rows = c.execute("SELECT * FROM questions WHERE paper_id=? AND CAST(qno AS INTEGER)=?",
                                 (pid, int(qno))).fetchall()
                if not rows:
                    report["not_found"].append(qno)
                elif len(rows) > 1 or len(answers) > 1:
                    report["ambiguous"].append(qno)
                else:
                    self._set_answer(c, rows[0], next(iter(answers)), "IMPORTED_FROM_TEXT", "pasted key text", None,
                                     "pasted key text", report)
        report["questions_updated"] = report["imported"]
        report["note"] = "Imported answers remain unapproved pending official-key review."
        return report

    def audit(self, c, actor: str, action: str, entity: str, entity_id: Optional[str], details=None) -> None:
        c.execute("INSERT INTO audit_log(id,at,actor,action,entity,entity_id,details) VALUES(?,?,?,?,?,?,?)",
                  (str(uuid.uuid4()), now(), actor, action, entity, entity_id,
                   json.dumps(details, ensure_ascii=False, default=str) if details is not None else None))

    def update_question(self, qid: str, payload: dict) -> dict:
        self.migrate()
        payload = dict(payload)
        tip_keys = {k: payload.pop(k) for k in ("tip", "approve_tip") if k in payload}
        if tip_keys:
            res = self.update_tip(qid, tip_keys.get("tip"), bool(tip_keys.get("approve_tip")))
            if not any(k in payload for k in ("qno", "question", "option_a", "option_b", "option_c", "option_d",
                                              "official_answer", "extracted_answer", "syllabus_unit", "review_flag",
                                              "review_note", "approved", "ocr_flag", "incomplete")):
                return res
        allowed = {"qno", "question", "option_a", "option_b", "option_c", "option_d", "official_answer",
                   "extracted_answer", "syllabus_unit", "review_flag", "review_note", "approved",
                   "ocr_flag", "incomplete"}   # a human clears OCR/incomplete flags after checking the page image
        updates = {k: v for k, v in payload.items() if k in allowed}
        if not updates:
            raise WorkbenchError(400, "No editable fields supplied")
        with self.connect() as c:
            row = c.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
            if not row:
                raise WorkbenchError(404, "Question not found")
            if "official_answer" in updates:
                a = updates["official_answer"]
                a = a.strip().upper() if isinstance(a, str) else a
                updates["official_answer"] = a
                if a not in (None, "") and a not in ANSWER_VALUES:
                    raise WorkbenchError(400, "Official answer must be A-D or 1-4")
                if a != row["official_answer"]:
                    if row["approved"] and not (payload.get("confirm_verified_change") and payload.get("change_reason")):
                        raise WorkbenchError(409, "This answer is approved. Send confirm_verified_change=true and a "
                                                  "change_reason to change it; approval will be removed.")
                    c.execute("INSERT INTO answer_history(id,question_id,old_answer,new_answer,changed_at,source,reason) "
                              "VALUES(?,?,?,?,?,?,?)", (str(uuid.uuid4()), qid, row["official_answer"], a, now(),
                                                        "manual edit", payload.get("change_reason")))
                    updates["answer_status"] = "MANUAL_ENTRY"
                    if row["approved"] and updates.get("approved") not in (1, True):
                        updates["approved"] = 0
                        updates["review_flag"] = 1
            if updates.get("approved") in (1, True):
                merged = dict(row)
                merged.update(updates)
                if not merged["question"] or not merged["official_answer"]:
                    raise WorkbenchError(400, "Cannot approve: question text and official final-key answer are required")
                if merged["official_answer"] not in ANSWER_VALUES:
                    raise WorkbenchError(400, "Official answer must be A-D or 1-4")
                if merged.get("answer_status") in ("CONFLICT", "AMBIGUOUS") and "official_answer" not in payload:
                    raise WorkbenchError(409, f"Answer status is {merged['answer_status']}; set the official answer "
                                              "explicitly before approving")
                updates["approved"] = 1
                updates["review_flag"] = 0
                updates["review_note"] = "Approved by human reviewer after source verification."
                if merged.get("answer_status") in ("CONFLICT", "AMBIGUOUS", "MISSING", None):
                    updates["answer_status"] = "MANUAL_ENTRY"
                elif merged.get("answer_status") == "OFFICIAL_KEY":
                    updates["answer_status"] = "OFFICIAL_APPROVED"
            content = {"qno", "question", "option_a", "option_b", "option_c", "option_d", "official_answer"}
            if any(k in updates and updates[k] != row[k] for k in content):
                updates["human_edited"] = 1                     # never overwritten by automatic recovery
            if updates.get("approved") in (1, True) and not row["approved"]:
                updates["approval_source"] = payload.get("_approval_source") or "HUMAN"
                updates["approved_at"] = now()
            elif "approved" in payload and not payload["approved"] and (row["approved"] or payload.get("reject")):
                updates["auto_approval_blocked"] = 1            # a human withdrew approval: never auto-approve again
                updates["approval_source"] = None
            sql = ", ".join(f"{k}=?" for k in updates)
            c.execute(f"UPDATE questions SET {sql} WHERE id=?", (*updates.values(), qid))
            self.audit(c, payload.get("_approval_source") or "HUMAN", "edit_question", "question", qid,
                       {k: (row[k] if k in row.keys() else None, v) for k, v in updates.items()})
        return {"updated": True}

    # ------------------------------------------------------------- syllabus
    def _extract_syllabus_units(self, c, files: dict) -> None:
        for sha, f in files.items():
            if f["doc_type"] != gc.SYLLABUS or not f["subject_code"]:
                continue
            if c.execute("SELECT 1 FROM syllabus_units WHERE source_sha256=?", (sha,)).fetchone():
                continue
            if c.execute("SELECT 1 FROM extraction_flags WHERE id=?", (_stable_id("syl", sha, "NO_UNITS"),)).fetchone():
                continue
            try:
                units = parse_syllabus_units(pdf_pages(self.uploads / f["stored_name"]))
            except Exception:
                units = []
            if not units:
                _upsert_flag(c, _stable_id("syl", sha, "NO_UNITS"), None, sha, None, "SYLLABUS_NO_UNITS",
                             "no 'Unit' headings found; enter units manually")
                continue
            for i, u in enumerate(units):
                c.execute("""INSERT INTO syllabus_units(id,paper_id,unit_name,description,subject_code,source_sha256,
                             source_page,unit_no,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                          (f"{sha[:16]}-u{i + 1}", None, u["unit_name"], u["description"], f["subject_code"], sha,
                           u["page"], u["unit_no"], "AUTO_EXTRACTED_REVIEW_REQUIRED", now()))

    def syllabus_units(self, pid: str) -> list:
        self.migrate()
        with self.connect() as c:
            p = self._paper(c, pid)
            return [dict(r) for r in c.execute(
                """SELECT * FROM syllabus_units WHERE paper_id=? OR (paper_id IS NULL AND subject_code=?)
                   ORDER BY source_sha256, CAST(unit_no AS INTEGER), unit_no, unit_name""",
                (pid, p["subject_code"]))]

    def add_unit(self, pid: str, name: str, description: str) -> dict:
        self.migrate()
        name = (name or "").strip()
        if not name:
            raise WorkbenchError(400, "unit_name required")
        uid = str(uuid.uuid4())
        with self.connect() as c:
            p = self._paper(c, pid)
            c.execute("""INSERT INTO syllabus_units(id,paper_id,unit_name,description,subject_code,status,created_at)
                         VALUES(?,?,?,?,?,?,?)""", (uid, pid, name, description or "", p["subject_code"],
                                                     "MANUAL", now()))
        return {"id": uid, "unit_name": name}

    # ------------------------------------------------------------- review
    def correct_file(self, sha: str, doc_type: str, subject_code: Optional[str], exam_session: Optional[str],
                     paper_type: Optional[str], note: str = "", clear_override: bool = False) -> dict:
        self.migrate()
        with self.connect() as c:
            f = c.execute("SELECT * FROM pdf_files WHERE sha256=?", (sha,)).fetchone()
        if not f:
            raise WorkbenchError(404, "File not found; run re-check first")
        if clear_override:
            with self.connect() as c:
                c.execute("UPDATE pdf_files SET manual_override=0, classifier_version=NULL WHERE sha256=?", (sha,))
            return self.recheck(f["subject_code"] or "04", None, trigger="clear_manual_override")
        if doc_type not in (gc.QUESTION_PAPER, gc.ANSWER_KEY, gc.SYLLABUS, gc.UNIDENTIFIED):
            raise WorkbenchError(400, "doc_type must be QUESTION_PAPER, ANSWER_KEY, SYLLABUS or UNIDENTIFIED")
        if not re.fullmatch(r"\d{2}", subject_code or ""):
            raise WorkbenchError(400, "subject_code must be two digits")
        year = month = None
        if doc_type in (gc.QUESTION_PAPER, gc.ANSWER_KEY):
            if paper_type not in PAPER_TYPES:
                raise WorkbenchError(400, "paper_type must be Paper-I, Paper-II or Paper-III")
            m = SESSION_RE.match(exam_session or "")
            if not m:
                raise WorkbenchError(400, "exam_session must look like 'December 2002'")
            month = gc.MONTH_NAMES.index(exam_session.split()[0])
            year = int(exam_session.split()[1])
        else:
            exam_session = paper_type = None
        self.backup("before_manual_correction")
        status = gc.OK if doc_type != gc.UNIDENTIFIED else gc.REVIEW
        with self.connect() as c:
            c.execute("""UPDATE pdf_files SET doc_type=?, subject_code=?, exam_session=?, year=?, month=?, paper_type=?,
                         status=?, review_reason=?, classification_source='manual', manual_override=1, updated_at=?
                         WHERE sha256=?""",
                      (doc_type, subject_code, exam_session, year, month, paper_type, status,
                       f"Manually corrected{': ' + note if note else ''}" if status == gc.OK else (note or None),
                       now(), sha))
        return self.recheck(subject_code, None, trigger="manual_correction")

    @staticmethod
    def _evidence_fields(f) -> dict:
        ev = {}
        try:
            ev = json.loads(f["evidence_json"] or "{}") if "evidence_json" in f.keys() else {}
        except Exception:
            ev = {}
        g = (lambda k: f[k] if k in f.keys() else None)
        return {"detected_subject": g("detected_subject"), "detected_subject_code": g("detected_subject_code"),
                "detected_paper": g("detected_paper"), "confidence_score": g("confidence_score"),
                "classification_method": g("classification_method") or g("classification_source"),
                "evidence_text": g("evidence_text"), "conflicts": ev.get("conflicts", []),
                "text_source": g("text_source"), "key_kind": g("key_kind"),
                "auto_classified": bool(g("auto_classified"))}

    def _file_item(self, f, disk) -> dict:
        return {"sha256": f["sha256"], "filename": f["original_name"], "document_type": f["doc_type"],
                "subject_code": f["subject_code"], "session": f["exam_session"],
                "paper_type": f["paper_type"] or ac.UNKNOWN, "status": f["status"], "reason": f["review_reason"],
                "manual_override": bool(f["manual_override"]), "copies_on_disk": len(disk.get(f["sha256"], [])),
                **self._evidence_fields(f)}

    def classification_files(self, subject=None, paper_type=None, session=None, doc_type=None, status=None,
                             method=None) -> dict:
        """All classified PDFs (one per unique file) with evidence, filtered. Read-only."""
        self.migrate()
        disk = self._disk_files()
        with self.connect() as c:
            rows = [r for r in c.execute("SELECT * FROM pdf_files ORDER BY original_name") if r["sha256"] in disk]
        out = []
        for r in rows:
            if subject and r["subject_code"] != subject:
                continue
            if paper_type and (r["paper_type"] or ac.UNKNOWN) != paper_type:
                continue
            if session and r["exam_session"] != session:
                continue
            if doc_type and r["doc_type"] != doc_type:
                continue
            if status and r["status"] != status:
                continue
            if method and (r["classification_method"] or r["classification_source"]) != method:
                continue
            out.append(self._file_item(r, disk))
        return {"counts": classification_counts([dict(r) for r in rows if r["sha256"] in
                                                 {o["sha256"] for o in out}]), "files": out}

    def dashboard(self, subject_code: Optional[str] = None) -> dict:
        self.migrate()
        st = self.stats()
        with self.connect() as c:
            files = [dict(r) for r in c.execute("SELECT * FROM pdf_files ORDER BY original_name")]
            disk = self._disk_files()
            files = [f for f in files if f["sha256"] in disk and (not subject_code or f["subject_code"] in (subject_code, None))]
            review_items = []
            for f in files:
                if f["status"] == gc.OK:
                    continue
                sugg = json.loads(f["suggestion"] or "{}")
                review_items.append({
                    "sha256": f["sha256"], "filename": f["original_name"], "all_names": sugg.get("_names", []),
                    "detected_session": f["exam_session"], "detected_paper_type": f["paper_type"],
                    "detected_document_type": f["doc_type"], "subject_code": f["subject_code"],
                    "reason": f["review_reason"] or "not classified", "suggested_correction": sugg.get("text"),
                    "copies_on_disk": len(disk.get(f["sha256"], [])), "manual_override": bool(f["manual_override"]),
                    **self._evidence_fields(f)})
            ws_q = """SELECT p.*,
                 (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id) total,
                 (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id AND q.approved=1) approved,
                 (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id AND (q.official_answer IS NULL OR q.official_answer='')) missing,
                 (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id AND q.answer_status IN ('CONFLICT','AMBIGUOUS')) conflicts,
                 (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id AND q.ocr_flag=1) ocr,
                 (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id AND (q.syllabus_unit IS NULL OR q.syllabus_unit='')) unmapped,
                 (SELECT COUNT(*) FROM extraction_flags e WHERE e.paper_id=p.id) flags
               FROM papers p WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0"""
            args = []
            if subject_code:
                ws_q += " AND p.subject_code=?"
                args.append(subject_code)
            ws_q += " ORDER BY p.subject_code, p.paper_type, p.exam_session"
            workspaces = []
            for r in c.execute(ws_q, args):
                d = dict(r)
                # verified only when the official question paper and final answer key are matched (pairing OK)
                d["export_ready"] = bool(d["total"] and d["approved"] == d["total"] and not d["conflicts"]
                                         and d["pairing_status"] == gc.OK)
                workspaces.append(d)
            merged = [dict(r) for r in c.execute(
                """SELECT p.id, p.exam_session, p.paper_type, p.merged_into, p.status,
                     (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id) question_count
                   FROM papers p WHERE p.merged_into IS NOT NULL""")]
            legacy_questions = [dict(r) for r in c.execute(
                """SELECT p.id, p.exam_session, p.paper_type, p.status,
                     (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id) question_count
                   FROM papers p WHERE (p.merged_into IS NOT NULL OR p.exam_session IN ('Session not identified','Needs review')
                     OR p.paper_type NOT IN ('Paper-I','Paper-II','Paper-III'))
                     AND (SELECT COUNT(*) FROM questions q WHERE q.paper_id=p.id)>0""")]
            qw = "FROM questions q JOIN papers p ON p.id=q.paper_id WHERE p.merged_into IS NULL AND " \
                 "COALESCE(p.archived,0)=0" + (" AND p.subject_code=?" if subject_code else "")
            qa = (subject_code,) if subject_code else ()
            qn = lambda cond: c.execute(f"SELECT COUNT(*) {qw} AND {cond}", qa).fetchone()[0]
            qcounts = {"extracted": qn("1=1"), "verified": qn("q.verification_status='VERIFIED'"),
                       "pending_review": qn("COALESCE(q.verification_status,'')!='VERIFIED'"),
                       "approved_by_human": qn("q.approved=1"),
                       "official_key_matched": qn("q.answer_status IN ('OFFICIAL_KEY','OFFICIAL_APPROVED')"),
                       "missing_answers": qn("COALESCE(q.official_answer,'')=''"),
                       "missing_options": qn("(COALESCE(q.option_a,'')='' OR COALESCE(q.option_b,'')='' OR "
                                             "COALESCE(q.option_c,'')='' OR COALESCE(q.option_d,'')='')"),
                       "missing_syllabus_mapping": qn("COALESCE(q.syllabus_unit,'')=''"),
                       "syllabus_provisional": qn("q.syllabus_status='PROVISIONAL'"),
                       "review_flags": qn("q.review_flag=1"), "ocr_questions": qn("q.extraction_method='OCR'"),
                       "tips_generated": qn("COALESCE(q.tip,'')!=''"),
                       "tips_draft": qn("q.tip_status='DRAFT'"),
                       "tips_review_required": qn("q.tip_status='REVIEW_REQUIRED'"),
                       "tips_approved": qn("q.tip_status='APPROVED'"),
                       "tips_missing": qn("q.tip_status IS NULL")}
            flags = Counter(r["kind"] for r in c.execute("SELECT kind FROM extraction_flags"))
            syl_units = c.execute("SELECT COUNT(*) FROM syllabus_units WHERE paper_id IS NULL").fetchone()[0]
            inactive_docs = c.execute("SELECT COUNT(*) FROM documents WHERE active=0").fetchone()[0]
        return {
            "counts": st,
            "correctly_classified_documents": sum(f["status"] == gc.OK for f in files),
            "pairing": {"ok": sum(w["pairing_status"] == gc.OK for w in workspaces),
                        "review": sum(w["pairing_status"] != gc.OK for w in workspaces)},
            "extraction": {"questions": sum(w["total"] for w in workspaces),
                           "ocr_flagged_questions": sum(w["ocr"] for w in workspaces),
                           "extraction_flags": dict(flags)},
            "syllabus": {"auto_extracted_units": syl_units,
                         "questions_unmapped": sum(w["unmapped"] for w in workspaces)},
            "duplicates": {"duplicate_physical_copies": st.get("duplicate_physical_copies", 0),
                           "inactive_duplicate_document_records": inactive_docs,
                           "merged_workspaces": len(merged),
                           "duplicate_question_groups": st.get("duplicate_question_groups", 0)},
            "export_ready_workspaces": sum(w["export_ready"] for w in workspaces),
            "review_items": review_items,
            "questions": qcounts,
            "classification": {"counts": classification_counts(files),
                               "files": [self._file_item(f, disk) for f in files],
                               "filters": {k: sorted({str(f[c]) for f in files if f[c]}) for k, c in
                                           (("subjects", "subject_code"), ("papers", "paper_type"),
                                            ("sessions", "exam_session"), ("document_types", "doc_type"),
                                            ("methods", "classification_method"))},
                               "auto_threshold": ac.AUTO_THRESHOLD, "ocr": ac.ocr_available()},
            "workspaces": workspaces,
            "merged_workspaces": merged,
            "workspaces_with_questions_needing_reassignment": legacy_questions,
        }

    # ------------------------------------------------------------- syllabus mapping (suggestions only)
    def map_syllabus(self, subject_code: Optional[str] = None) -> dict:
        """Provisional syllabus suggestions for questions without an official syllabus_unit.
        Writes only syllabus_suggestion* columns; never syllabus_unit."""
        self.migrate()
        out = {"questions_considered": 0, "provisional": 0, "review": 0, "no_match": 0, "no_syllabus": 0,
               "changed": 0}
        with self.connect() as c:
            codes = [subject_code] if subject_code else [r[0] for r in c.execute(
                "SELECT DISTINCT subject_code FROM papers WHERE subject_code IS NOT NULL")]
            for code in codes:
                units = [dict(r) for r in c.execute(
                    """SELECT u.id, u.unit_name, u.description, u.unit_no FROM syllabus_units u
                       LEFT JOIN papers p ON p.id=u.paper_id
                       WHERE COALESCE(u.subject_code, p.subject_code)=?""", (code,))]
                idx = syllabus_mapper.SyllabusIndex(units)
                qs = c.execute("""SELECT q.* FROM questions q JOIN papers p ON p.id=q.paper_id
                                  WHERE p.subject_code=? AND p.merged_into IS NULL AND COALESCE(p.archived,0)=0
                                  AND COALESCE(q.syllabus_unit,'')=''""", (code,)).fetchall()
                upd = []
                for q in qs:
                    out["questions_considered"] += 1
                    text = " ".join(q[k] or "" for k in ("question", "option_a", "option_b", "option_c", "option_d"))
                    sg = idx.suggest(text)
                    st = sg["status"]
                    out[{"PROVISIONAL": "provisional", "REVIEW": "review", "NO_MATCH": "no_match",
                         "NO_SYLLABUS": "no_syllabus"}[st]] += 1
                    best = sg.get("best") or {}
                    vals = (best.get("unit_name") if st in ("PROVISIONAL", "REVIEW") else None,
                            best.get("unit_id") if st in ("PROVISIONAL", "REVIEW") else None,
                            sg.get("confidence"), sg["method"], json.dumps(
                                {"evidence": sg["evidence"], "candidates": sg["candidates"]}, ensure_ascii=False),
                            st)
                    old = (q["syllabus_suggestion"], q["syllabus_suggestion_unit_id"], q["syllabus_confidence"],
                           q["syllabus_method"], q["syllabus_evidence"], q["syllabus_status"])
                    if vals != old:
                        upd.append(vals + (q["id"],))
                if upd:
                    c.executemany("""UPDATE questions SET syllabus_suggestion=?, syllabus_suggestion_unit_id=?,
                                     syllabus_confidence=?, syllabus_method=?, syllabus_evidence=?, syllabus_status=?
                                     WHERE id=?""", upd)
                    out["changed"] += len(upd)
        return out

    # ------------------------------------------------------------- verification status
    def verify_questions(self, subject_code: Optional[str] = None) -> dict:
        """Apply the strict gate to every question and store verification_status/reasons. Never approves."""
        self.migrate()
        counts = Counter()
        reasons_count = Counter()
        with self.connect() as c:
            rows = c.execute("""SELECT q.*, p.subject_code AS ws_code, p.exam_session AS ws_session,
                                  p.paper_type AS ws_paper, p.pairing_status AS ws_pairing,
                                  p.merged_into, p.archived
                                FROM questions q JOIN papers p ON p.id=q.paper_id""" +
                             (" WHERE p.subject_code=?" if subject_code else ""),
                             ((subject_code,) if subject_code else ())).fetchall()
            dup = Counter((r["paper_id"], str(r["qno"]).lstrip("0")) for r in rows)
            ctx = {}
            upd = []
            for r in rows:
                if r["ws_code"] not in ctx:
                    ctx[r["ws_code"]] = self._gate_context(c, r["ws_code"])
                ok_src, medium = ctx[r["ws_code"]]
                reasons = self.gate_reasons(r, r["source_sha256"] in ok_src,
                                            dup[(r["paper_id"], str(r["qno"]).lstrip("0"))] > 1, medium)
                if r["merged_into"] or r["archived"]:
                    reasons.append("in merged/archived workspace")
                st = "VERIFIED" if not reasons else "REVIEW_REQUIRED"
                counts[st] += 1
                reasons_count.update(reasons)
                rj = json.dumps(reasons)
                if (r["verification_status"], r["verification_reasons"]) != (st, rj):
                    upd.append((st, rj, r["id"]))
            if upd:
                c.executemany("UPDATE questions SET verification_status=?, verification_reasons=? WHERE id=?", upd)
        return {"verified": counts["VERIFIED"], "review_required": counts["REVIEW_REQUIRED"],
                "changed": len(upd), "reasons": dict(reasons_count.most_common())}

    # ------------------------------------------------------------- V1.9.4 batch approval of clean questions
    def clean_question_reasons(self, r, source_ok: bool, dup_qno: bool, medium: Optional[str]) -> list:
        """Why a question may NOT be batch-approved. Same gate as verification, minus the two things a
        batch approval itself supplies (human approval, review flag). Empty list = clean."""
        skip = {"not approved by human reviewer", "review flag set"}
        return [x for x in self.gate_reasons(r, source_ok, dup_qno, medium) if x not in skip]

    def approve_clean_questions(self, pid: Optional[str] = None, ids: Optional[list] = None,
                                subject_code: Optional[str] = None, paper_type: Optional[str] = None,
                                dry_run: bool = False) -> dict:
        """Human action "I checked this paper against the source PDF - approve every clean question".
        Only questions with NO automated problem are approved: question text + 4 options, not incomplete,
        no OCR flag, answer from the official FINAL key, unique numeric qno, confirmed paper/key pair,
        bilingual text where required. Everything else is skipped with its reasons. Approved answers are
        never changed. Verification + exports are refreshed afterwards."""
        self.migrate()
        if not (pid or ids or subject_code):
            raise WorkbenchError(400, "Give a workspace, a list of question ids, or a subject")
        if not dry_run:
            self.backup("before_batch_question_approval")
        approved, skipped, already = [], [], 0
        with self.connect() as c:
            sql = """SELECT q.*, p.subject_code AS ws_code, p.exam_session AS ws_session, p.paper_type AS ws_paper,
                            p.pairing_status AS ws_pairing FROM questions q JOIN papers p ON p.id=q.paper_id
                     WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0"""
            args: list = []
            if pid:
                sql += " AND p.id=?"
                args.append(pid)
            if subject_code:
                sql += " AND p.subject_code=?"
                args.append(subject_code)
            if paper_type:
                sql += " AND p.paper_type=?"
                args.append(paper_type)
            rows = c.execute(sql, args).fetchall()
            if ids:
                want = set(ids)
                rows = [r for r in rows if r["id"] in want]
            allq = c.execute("SELECT paper_id, qno FROM questions").fetchall()
            dup = Counter((r["paper_id"], str(r["qno"]).lstrip("0")) for r in allq)
            ctx: dict = {}
            for r in rows:
                if r["approved"]:
                    already += 1
                    continue
                if r["ws_code"] not in ctx:
                    ctx[r["ws_code"]] = self._gate_context(c, r["ws_code"])
                ok_src, medium = ctx[r["ws_code"]]
                why = self.clean_question_reasons(r, r["source_sha256"] in ok_src,
                                                  dup[(r["paper_id"], str(r["qno"]).lstrip("0"))] > 1, medium)
                item = {"id": r["id"], "qno": r["qno"], "session": r["ws_session"], "paper_type": r["ws_paper"]}
                if why:
                    skipped.append({**item, "reasons": why})
                else:
                    approved.append(item)
        if not dry_run:
            for it in approved:
                self.update_question(it["id"], {"approved": 1, "_approval_source": "HUMAN_BATCH"})
        codes = {subject_code} if subject_code else set()
        if not dry_run and approved:
            with self.connect() as c:
                codes |= {r[0] for r in c.execute(
                    "SELECT DISTINCT p.subject_code FROM questions q JOIN papers p ON p.id=q.paper_id WHERE q.id IN (%s)"
                    % ",".join("?" * len(approved)), [a["id"] for a in approved])}
            for sc in codes:
                self.verify_questions(sc)
                self._step_exports(sc, None, {}, None)
        return {"dry_run": dry_run, "approved": len(approved), "already_approved": already,
                "skipped": len(skipped), "skipped_items": skipped[:500], "approved_items": approved[:500],
                "note": "Only questions without any automated problem were approved. Skipped questions need a "
                        "manual check (reasons listed)."}

    # ------------------------------------------------------------- one-click complete processing
    def pipeline_status(self) -> dict:
        self.migrate()
        with self.connect() as c:
            r = c.execute("SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 1").fetchone()
        if not r:
            return {"status": "NEVER_RUN", "running": _PIPELINE_LOCK.locked()}
        d = dict(r)
        d["steps"] = json.loads(d.pop("steps_json") or "{}")
        d["report"] = json.loads(d.pop("report_json") or "null")
        d["running"] = _PIPELINE_LOCK.locked()
        return d

    def run_complete_processing(self, subject_code: Optional[str] = "04", subject_name: Optional[str] = "Life Science",
                                resume: bool = True, app_dir: Optional[str] = None) -> dict:
        """RUN COMPLETE GSET PROCESSING. Resumable (checkpoint after every step), idempotent (every
        step only adds what is missing), safe (backup first, never deletes, never approves).
        subject_code=None processes every subject present."""
        import time
        if not _PIPELINE_LOCK.acquire(blocking=False):
            raise WorkbenchError(409, "Complete processing is already running")
        try:
            self.migrate()
            backup = self.backup("before_complete_processing")
            self._run_backup = backup
            with self.connect() as c:
                last = c.execute("SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 1").fetchone()
                if resume and last and last["status"] in ("RUNNING", "FAILED", "INCOMPLETE") and \
                        (last["subject_code"] or "") == (subject_code or ""):
                    run_id, steps = last["id"], json.loads(last["steps_json"] or "{}")
                    c.execute("UPDATE pipeline_runs SET status='RUNNING' WHERE id=?", (run_id,))
                else:
                    run_id, steps = str(uuid.uuid4()), {}
                    c.execute("INSERT INTO pipeline_runs(id,started_at,status,subject_code,steps_json) "
                              "VALUES(?,?,?,?,?)", (run_id, now(), "RUNNING", subject_code, "{}"))
            t_all = time.perf_counter()
            ocr0 = dict(self.ocr_service().stats)
            rerun = False                      # once a step re-runs, every later step re-runs too
            for step in PIPELINE_STEPS:
                if not rerun and steps.get(step, {}).get("status") == "DONE":
                    continue
                rerun = True
                t0 = time.perf_counter()
                try:
                    result = getattr(self, f"_step_{step}")(subject_code, subject_name, steps, app_dir)
                    blockers = result.pop("blockers", []) if isinstance(result, dict) else []
                    # DONE only when the step really did its job; otherwise BLOCKED with the reason
                    steps[step] = {"status": "BLOCKED" if blockers else "DONE",
                                   "seconds": round(time.perf_counter() - t0, 2), "result": result,
                                   "blockers": blockers}
                except Exception as e:
                    steps[step] = {"status": "FAILED", "seconds": round(time.perf_counter() - t0, 2),
                                   "error": f"{type(e).__name__}: {e}"}
                    with self.connect() as c:
                        c.execute("UPDATE pipeline_runs SET status='FAILED', steps_json=? WHERE id=?",
                                  (json.dumps(steps, default=str), run_id))
                    raise WorkbenchError(500, f"step {step} failed: {e}; run again to resume from this step")
                with self.connect() as c:   # checkpoint
                    c.execute("UPDATE pipeline_runs SET steps_json=? WHERE id=?", (json.dumps(steps, default=str), run_id))
            report = steps["report"]["result"]
            report["total_seconds_this_run"] = round(time.perf_counter() - t_all, 2)
            report["backup"] = backup
            st_now = self.ocr_service().stats
            report["ocr_this_run"] = {"pages_ocred": st_now["pages_ocred"] - ocr0["pages_ocred"],
                                      "pages_from_cache": st_now["pages_from_cache"] - ocr0["pages_from_cache"],
                                      "seconds": round(st_now["seconds"] - ocr0["seconds"], 1),
                                      "tesseract": self.ocr_service().cmd, "languages": self.ocr_service().lang}
            report["blockers"] = [{"step": k, "blocker": b} for k, v in steps.items() for b in v.get("blockers", [])]
            status = "INCOMPLETE" if report["blockers"] else "COMPLETED"
            report["status"] = status
            with self.connect() as c:
                c.execute("UPDATE pipeline_runs SET status=?, finished_at=?, steps_json=?, report_json=? "
                          "WHERE id=?", (status, now(), json.dumps(steps, default=str), json.dumps(report, default=str),
                                         run_id))
            res = {"run_id": run_id, "status": status, "steps": steps, "report": report}
            try:
                __import__("autonomous").write_markdown_report(self, subject_code, res)
            except Exception as e:      # the report file must never fail the run
                report["markdown_report_error"] = f"{type(e).__name__}: {e}"
            return res
        finally:
            self._run_backup = None
            _PIPELINE_LOCK.release()

    def _pipeline_workspaces(self, subject_code):
        ws = [w for w in self.list_workspaces(subject_code) if w["paper_type"] in PAPER_TYPES
              and SESSION_RE.match(w["exam_session"] or "")]
        with self.connect() as c:
            ok_qp = {r["paper_id"] for r in c.execute(
                """SELECT d.paper_id FROM documents d JOIN pdf_files f ON f.sha256=d.sha256
                   WHERE d.kind='question' AND COALESCE(d.active,1)=1 AND f.doc_type=?
                   AND (f.status=? OR f.manual_override=1)""", (gc.QUESTION_PAPER, gc.OK))}
        return [w for w in ws if w["id"] in ok_qp]

    def _step_scan_classify_pair(self, code, name, steps, app_dir):
        r = self.recheck(code or "00", name if code else "Unassigned", trigger="complete_processing")
        a = r["after"]
        blockers = []
        disk = self._disk_files()
        with self.connect() as c:
            rows = [dict(x) for x in c.execute("SELECT * FROM pdf_files") if x["sha256"] in disk]
        rows = [x for x in rows if not code or x["subject_code"] in (code, None)]
        no_text = [x["original_name"] for x in rows if x.get("text_source") == "none"]
        # evidence per file: OCR could not even be attempted (not installed / disabled)
        ocr_missing = [x["original_name"] for x in rows if x.get("text_source") == "none" and
                       re.search(r"OCR unavailable|OCR disabled", x.get("review_reason") or "")]
        if not disk:
            blockers.append(f"no PDF files found in {self.uploads}")
        ocr = self.ocr_status()
        if no_text and ocr["tesseract"] and ocr["english"] is False:   # Tesseract present, English data missing
            blockers.append(f"{len(no_text)} PDF(s) have no text layer and OCR cannot run: "
                            + "; ".join(ocr["problems"]))
        if ocr_missing:
            blockers.append(f"{len(ocr_missing)} PDF(s) have no text layer and OCR is unavailable "
                            f"({'disabled by GSET_OCR=0' if not self.use_ocr else 'Tesseract not installed'}). "
                            f"Install: {TESSERACT_INSTALL}")
        reasons = Counter()
        for x in rows:
            if x["status"] != gc.OK:
                for part in (x["review_reason"] or "not classified").split("; "):
                    reasons[re.sub(r"'[^']*'", "'…'", part)[:120]] += 1
        return {"blockers": blockers, "pdfs_without_text_layer": len(no_text), "ocr": ocr,
                "pdfs_without_text_examples": no_text[:10],
                "classification_methods": dict(Counter(x.get("classification_method") or "none" for x in rows)),
                "text_sources": dict(Counter(x.get("text_source") or "none" for x in rows)),
                "top_review_reasons": dict(reasons.most_common(12)),
                "pdf_files_on_disk": a.get("pdf_files_on_disk"), "unique": a.get("unique_physical_files_sha256"),
                "duplicates": a.get("duplicate_physical_copies"), "review_required": a.get("review_required_documents"),
                "db_changes": r["db_changes"], "pairs_ok": sum(p["status"] == gc.OK for p in r["pairings"]),
                "pairs_review": sum(p["status"] != gc.OK for p in r["pairings"])}

    def _step_extract_questions(self, code, name, steps, app_dir):
        out = {"workspaces": 0, "draft_questions_created": 0, "already_present": 0, "ocr_pages": 0, "errors": [],
               "pages_still_without_text": 0, "blockers": []}
        eligible = self._pipeline_workspaces(code)
        if not eligible:
            with self.connect() as c:
                n_qp = c.execute("SELECT COUNT(*) FROM pdf_files WHERE doc_type=?" +
                                 (" AND subject_code=?" if code else ""),
                                 (gc.QUESTION_PAPER, code) if code else (gc.QUESTION_PAPER,)).fetchone()[0]
            out["blockers"].append(f"no confirmed official question paper to extract from ({n_qp} question-paper "
                                   "file(s) are REVIEW_REQUIRED - see scan_classify_pair.top_review_reasons)")
        for w in eligible:
            try:
                r = self.extract(w["id"])
            except WorkbenchError as e:
                out["errors"].append({"workspace": f"{w['exam_session']} {w['paper_type']}", "error": e.message})
                continue
            out["workspaces"] += 1
            out["draft_questions_created"] += r["draft_questions_created"]
            out["already_present"] += r["already_present_skipped"]
            out["ocr_pages"] += r.get("ocr_pages", 0)
            out["pages_still_without_text"] += len(r.get("pages_without_text", []))
        ocr_ok = bool(self.use_ocr and self.ocr_service().available)
        out["ocr_status"] = ("NOT_NEEDED" if not out["ocr_pages"] and not out["pages_still_without_text"] else
                             "COMPLETE" if not out["pages_still_without_text"] else
                             "INCOMPLETE" if ocr_ok else "UNAVAILABLE")
        if out["pages_still_without_text"] and not ocr_ok:
            out["blockers"].append(f"{out['pages_still_without_text']} page(s) of confirmed question papers have no "
                                   "text and OCR cannot run: " + "; ".join(self.ocr_status()["problems"]))
        with self.connect() as c:
            ids = [w["id"] for w in eligible]
            total = c.execute(f"SELECT COUNT(*) FROM questions WHERE paper_id IN ({','.join('?' * len(ids))})",
                              ids).fetchone()[0] if ids else 0
        out["questions_in_extracted_workspaces"] = total
        if eligible and total == 0:
            out["blockers"].append(f"{len(eligible)} confirmed question paper(s) produced 0 questions "
                                   "(layout not recognised or pages unreadable) - see extraction_flags")
        if out["errors"]:
            out["blockers"].append(f"{len(out['errors'])} workspace(s) failed extraction")
        return out

    def _step_reconcile_keys(self, code, name, steps, app_dir):
        out = Counter()
        key_pages_unread = 0
        eligible = self._pipeline_workspaces(code)
        for w in eligible:
            if w["pairing_status"] != gc.OK or not w["question_count"]:
                out["skipped_no_matched_final_key"] += 1
                continue
            r = self.reconcile_keys(w["id"], _backup=False)
            out["workspaces_reconciled"] += 1
            out["answers_imported"] += r["imported"]
            out["answers_matched"] += r["matched"]
            out["missing"] += len(r["missing"])
            out["ambiguous"] += len(r["ambiguous"])
            out["conflicts_with_approved"] += len(r["conflicts"])
            out["deleted_or_bonus"] += len(r["deleted_or_bonus"])
            out["key_without_question"] += len(r["key_without_question"])
            out["key_ocr_pages"] += r.get("key_ocr_pages", 0)
            key_pages_unread += len(r.get("key_pages_without_text", []))
        res = dict(out)
        res["key_pages_unreadable"] = key_pages_unread
        res["blockers"] = []
        if not out["workspaces_reconciled"]:
            res["blockers"].append("no workspace has a matched official FINAL answer key with extracted questions")
        elif not (out["answers_imported"] + out["answers_matched"]):
            res["blockers"].append(f"{out['workspaces_reconciled']} answer key(s) reconciled but 0 answers read "
                                   f"({key_pages_unread} key page(s) without readable text: scanned key needs OCR, "
                                   "or key layout not recognised)")
        return res

    # V1.10 autonomous steps (no-ops in review mode); logic in autonomous.py
    def _step_auto_resolve_classification(self, code, name, steps, app_dir):
        import autonomous
        return autonomous.step_auto_resolve_classification(self, code, name)

    def _step_recover_and_resolve(self, code, name, steps, app_dir):
        import autonomous
        return autonomous.step_recover_and_resolve(self, code)

    def _step_auto_map_syllabus(self, code, name, steps, app_dir):
        import autonomous
        return autonomous.step_auto_map_syllabus(self, code)

    def _step_auto_approve(self, code, name, steps, app_dir):
        import autonomous
        return autonomous.step_auto_approve(self, code)

    def _step_integrity_check(self, code, name, steps, app_dir):
        import autonomous
        return autonomous.step_integrity_check(self, code, steps)

    def _step_figures_and_math(self, code, name, steps, app_dir):
        import figures_math
        return figures_math.step_figures_and_math(self, code)

    def _step_map_syllabus(self, code, name, steps, app_dir):
        retry = 0
        if self.autonomous:               # retry unit extraction from the official syllabus PDF first
            import autonomous
            with self.connect() as c:
                retry = autonomous._retry_syllabus_units(self, c, code)
        r = self.map_syllabus(code)
        r["syllabus_units_added_by_retry"] = retry
        r["blockers"] = []
        if r["questions_considered"] and r["no_syllabus"] == r["questions_considered"]:
            r["blockers"].append("no official syllabus units for this subject (syllabus PDF missing, unreadable, "
                                 "or its 'Unit' headings were not detected)")
        return r

    def _step_generate_tips(self, code, name, steps, app_dir):
        r = self.generate_tips(code)
        r["blockers"] = []
        if r["questions_total"] and r["tip_missing"]:
            r["blockers"].append(f"{r['tip_missing']} question(s) have no tip record after generation")
        # tips needing review are human work, reported in the dashboard; they do not block the pipeline
        return r

    def _step_verify_and_audit(self, code, name, steps, app_dir):
        import automation_quality as aq
        v = self.verify_questions(code)
        with self.connect() as c:
            rows = [dict(r) for r in c.execute(
                """SELECT q.* FROM questions q JOIN papers p ON p.id=q.paper_id WHERE p.merged_into IS NULL
                   AND COALESCE(p.archived,0)=0""" + (" AND p.subject_code=?" if code else ""),
                (code,) if code else ())]
        audit = aq.audit_question_records(rows, GSET_SUBJECTS.get(str(code), {}).get("medium") if code else None)
        return {"verification": v, "quality_issue_counts": audit["issue_counts"],
                "questions_with_quality_issues": audit["questions_with_issues"]}

    def _step_exports(self, code, name, steps, app_dir):
        files = []
        with self.connect() as c:
            codes = [code] if code else [r[0] for r in c.execute(
                "SELECT DISTINCT p.subject_code FROM papers p JOIN questions q ON q.paper_id=p.id")]
        for sc in codes:
            for pt in PAPER_TYPES:
                if pt == "Paper-I":
                    with self.connect() as c:
                        has = c.execute("SELECT 1 FROM papers p JOIN questions q ON q.paper_id=p.id WHERE "
                                        "p.subject_code=? AND p.paper_type='Paper-I' LIMIT 1", (sc,)).fetchone()
                    if not has:
                        continue          # Paper-I files only when this subject has Paper-I questions
                for kind, incl in (("verified", False), ("draft", True)):
                    doc = self.export_paper(sc, pt, include_review=incl)
                    if not doc["questions"] and kind == "draft":
                        continue
                    fn = f"gset_{sc}_{pt.replace('-', '')}_{kind}.json"
                    self.write_export(fn, doc)
                    for q in doc["questions"]:          # the app gets the figure files next to the JSON
                        m = q.get("media") or {}
                        for rel in m.get("figures", []) + ([m["question_image"]] if m.get("question_image") else []):
                            src = self.data / rel
                            dst = self.exports / rel
                            if src.exists() and (not dst.exists() or dst.stat().st_size != src.stat().st_size):
                                dst.parent.mkdir(parents=True, exist_ok=True)
                                shutil.copy2(src, dst)
                    files.append({"file": fn, "questions": len(doc["questions"]),
                                  "verified": doc["summary"]["verified"]})
        return {"files": files, "folder": str(self.exports)}

    def _step_app_data_check(self, code, name, steps, app_dir):
        problems, checked = [], 0
        for f in steps.get("exports", {}).get("result", {}).get("files", []):
            doc = json.loads((self.exports / f["file"]).read_text(encoding="utf-8"))
            checked += 1
            errs = validate_export(doc)
            if f["file"].endswith("_verified.json"):
                bad = [q["id"] for q in doc["questions"] if q["verification_status"] != "VERIFIED"]
                if bad:
                    errs.append(f"{len(bad)} non-verified questions in verified export")
            pt = doc["paper_type"]
            if any(q["paper_type"] != pt for q in doc["questions"]):
                errs.append("Paper-II and Paper-III mixed")
            problems += [f"{f['file']}: {e}" for e in errs]
        app_dir = app_dir or os.environ.get("GSET_APP_DIR")
        app = {"checked": False, "reason": "GSET_APP_DIR not set (Android/Flutter project path)"}
        if app_dir:
            ap = Path(app_dir)
            app = {"checked": ap.exists(), "path": str(ap),
                   "reason": None if ap.exists() else "folder not found",
                   "flutter_project": (ap / "pubspec.yaml").exists(),
                   "android_project": (ap / "android").exists() or (ap / "app" / "build.gradle").exists()}
        return {"exports_checked": checked, "problems": problems, "app_project": app,
                "blockers": [f"export validation: {p}" for p in problems]}

    def _step_report(self, code, name, steps, app_dir):
        d = self.dashboard(code)
        st = d["counts"]
        with self.connect() as c:
            q = lambda sql, *a: c.execute(sql, a).fetchone()[0]
            where = " WHERE p.subject_code=?" if code else ""
            args = (code,) if code else ()
            base = "FROM questions q JOIN papers p ON p.id=q.paper_id" + where + \
                   (" AND" if where else " WHERE") + " p.merged_into IS NULL AND COALESCE(p.archived,0)=0"
            qs = {
                "questions_extracted": q(f"SELECT COUNT(*) {base}", *args),
                "questions_verified": q(f"SELECT COUNT(*) {base} AND q.verification_status='VERIFIED'", *args),
                "questions_pending_review": q(f"SELECT COUNT(*) {base} AND COALESCE(q.verification_status,'')!='VERIFIED'", *args),
                "questions_approved_by_human": q(f"SELECT COUNT(*) {base} AND q.approved=1", *args),
                "official_key_matched": q(f"SELECT COUNT(*) {base} AND q.answer_status IN ('OFFICIAL_KEY','OFFICIAL_APPROVED')", *args),
                "missing_options": q(f"SELECT COUNT(*) {base} AND (COALESCE(q.option_a,'')='' OR COALESCE(q.option_b,'')='' OR COALESCE(q.option_c,'')='' OR COALESCE(q.option_d,'')='')", *args),
                "incomplete": q(f"SELECT COUNT(*) {base} AND q.incomplete=1", *args),
                "ocr_questions": q(f"SELECT COUNT(*) {base} AND q.extraction_method='OCR'", *args),
                "missing_answers": q(f"SELECT COUNT(*) {base} AND COALESCE(q.official_answer,'')=''", *args),
                "answer_conflicts": q(f"SELECT COUNT(*) {base} AND q.answer_status IN ('CONFLICT','AMBIGUOUS')", *args),
                "missing_syllabus_mapping": q(f"SELECT COUNT(*) {base} AND COALESCE(q.syllabus_unit,'')=''", *args),
                "syllabus_provisional": q(f"SELECT COUNT(*) {base} AND q.syllabus_status='PROVISIONAL'", *args),
                "syllabus_review": q(f"SELECT COUNT(*) {base} AND q.syllabus_status='REVIEW'", *args),
                "tips_generated": q(f"SELECT COUNT(*) {base} AND COALESCE(q.tip,'')!=''", *args),
                "tips_draft": q(f"SELECT COUNT(*) {base} AND q.tip_status='DRAFT'", *args),
                "tips_review_required": q(f"SELECT COUNT(*) {base} AND q.tip_status='REVIEW_REQUIRED'", *args),
                "tips_approved": q(f"SELECT COUNT(*) {base} AND q.tip_status='APPROVED'", *args),
            }
        cl = d["classification"]["counts"]
        return {"subject_code": code or "ALL",
                "pdfs": {"discovered": st.get("pdf_files_on_disk"), "unique": st.get("unique_physical_files_sha256"),
                         "duplicate_copies": st.get("duplicate_physical_copies"),
                         "auto_classified": cl["auto_classified"], "review_required": cl["review_required"],
                         "with_conflicts": cl["with_conflicts"], "paper_II": st.get("paper_II_documents"),
                         "paper_III": st.get("paper_III_documents"), "question_papers": st.get("question_papers"),
                         "answer_keys": st.get("answer_keys"), "syllabi": st.get("syllabi"),
                         "matched_final_keys": d["pairing"]["ok"]},
                "questions": qs, "export_ready_workspaces": d["export_ready_workspaces"],
                "ocr": {**self.ocr_status(),
                        "extraction_ocr_status": steps.get("extract_questions", {}).get("result", {}).get("ocr_status"),
                        "pages_ocred_in_extraction": steps.get("extract_questions", {}).get("result", {}).get("ocr_pages"),
                        "pages_still_without_text": steps.get("extract_questions", {}).get("result", {})
                        .get("pages_still_without_text")},
                "progress": self.progress_report(code)["subjects"],
                "accuracy_note": ("VERIFIED = passed all 8 gate conditions; approval comes from a human or, in "
                                  "autonomous mode, from authoritative validation (official paper text layer or OCR "
                                  "consensus + official FINAL key + complete record). Uncertain records stay "
                                  "REVIEW_REQUIRED.") if self.autonomous else
                                 ("VERIFIED = passed all 8 gate conditions incl. human approval; automated "
                                  "confidence alone never makes a question VERIFIED."),
                "autonomous": __import__("autonomous").summary(self, code, steps),
                "performance": dict(self.perf, **({"ocr": self._ocr.stats} if self._ocr else {}))}

    # ------------------------------------------------------------- question-wise tips
    def _tip_context(self, c, rows) -> tuple:
        """(figure pages, unit descriptions) needed by the tip generator for these questions."""
        pids = sorted({r["paper_id"] for r in rows})
        figs = set()
        for i in range(0, len(pids), 500):
            chunk = pids[i:i + 500]
            figs |= {(r[0], r[1], r[2]) for r in c.execute(
                f"SELECT paper_id, sha256, page FROM extraction_flags WHERE kind='FIGURE_ON_PAGE' AND "
                f"paper_id IN ({','.join('?' * len(chunk))})", chunk)}
        units = {r["id"]: (r["unit_name"] or "") + " " + (r["description"] or "")
                 for r in c.execute("SELECT id, unit_name, description FROM syllabus_units")}
        return figs, units

    @staticmethod
    def _tip_inputs(r, figs, units) -> tuple:
        r = dict(r)
        first = r.get("source_page")
        last = r.get("end_page") or first
        fig = bool(first) and any((r["paper_id"], r.get("source_sha256"), p) in figs
                                  for p in range(int(first), int(last) + 1))
        if (r.get("syllabus_unit") or "").strip():
            label, official = r["syllabus_unit"].strip(), True
        elif r.get("syllabus_status") == "PROVISIONAL" and r.get("syllabus_suggestion"):
            label, official = r["syllabus_suggestion"], False
        else:
            label, official = None, False
        return r, label, official, fig, units.get(r.get("syllabus_suggestion_unit_id"), "")

    def generate_tips(self, subject_code: Optional[str] = None, pid: Optional[str] = None,
                      force: bool = False) -> dict:
        """Create or refresh the automatic tip of every question (idempotent).
        Never touches a human-edited or approved tip, the official answer, approval or verification."""
        self.migrate()
        out = Counter()
        with self.connect() as c:
            q = """SELECT q.* FROM questions q JOIN papers p ON p.id=q.paper_id
                   WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0"""
            args: list = []
            if pid:
                q += " AND q.paper_id=?"
                args.append(pid)
            if subject_code:
                q += " AND p.subject_code=?"
                args.append(subject_code)
            rows = c.execute(q, args).fetchall()
            figs, units = self._tip_context(c, rows)
            upd, hist = [], []
            for row in rows:
                out["questions_considered"] += 1
                if row["tip_status"] == tips.APPROVED or row["tip_source"] == "manual":
                    out["kept_human_tips"] += 1
                    continue
                r, label, official, fig, unit_text = self._tip_inputs(row, figs, units)
                h = tips.input_hash(r, label, fig)
                if not force and row["tip_input_hash"] == h and row["tip_status"]:
                    out["unchanged"] += 1
                    continue
                t = tips.generate_tip(r, label, official, fig, unit_text)
                vals = (t["tip"], t["tip_status"], t["tip_source"], int(t["tip_review_required"]),
                        json.dumps(t["tip_reasons"]), h, tips.TIP_GENERATOR_VERSION)
                old = (row["tip"], row["tip_status"], row["tip_source"], row["tip_review_required"],
                       row["tip_reasons"], row["tip_input_hash"], row["tip_generator_version"])
                if vals == old:
                    out["unchanged"] += 1
                    continue
                upd.append(vals + (now(), row["id"]))
                if row["tip"] and row["tip"] != t["tip"]:
                    hist.append((str(uuid.uuid4()), row["id"], row["tip"], t["tip"], row["tip_status"],
                                 t["tip_status"], "auto_regenerated", now()))
                out["generated" if not row["tip_status"] else "regenerated"] += 1
            if upd:
                c.executemany("""UPDATE questions SET tip=?, tip_status=?, tip_source=?, tip_review_required=?,
                                 tip_reasons=?, tip_input_hash=?, tip_generator_version=?, tip_updated_at=?
                                 WHERE id=?""", upd)
            if hist:
                c.executemany("INSERT INTO tip_history(id,question_id,old_tip,new_tip,old_status,new_status,source,"
                              "changed_at) VALUES(?,?,?,?,?,?,?,?)", hist)
            out.update(self._tip_counts(c, subject_code, pid))
        return dict(out)

    def _tip_counts(self, c, subject_code=None, pid=None) -> dict:
        w = "FROM questions q JOIN papers p ON p.id=q.paper_id WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0"
        a: list = []
        if pid:
            w += " AND q.paper_id=?"
            a.append(pid)
        if subject_code:
            w += " AND p.subject_code=?"
            a.append(subject_code)
        g = lambda cond: c.execute(f"SELECT COUNT(*) {w} AND {cond}", a).fetchone()[0]
        return {"questions_total": g("1=1"), "with_tip": g("COALESCE(q.tip,'')!=''"),
                "tip_draft": g("q.tip_status='DRAFT'"), "tip_review_required": g("q.tip_status='REVIEW_REQUIRED'"),
                "tip_approved": g("q.tip_status='APPROVED'"), "tip_missing": g("q.tip_status IS NULL")}

    def update_tip(self, qid: str, tip: Optional[str] = None, approve: bool = False) -> dict:
        """Human edit and/or approval of one tip. Only tip columns change."""
        self.migrate()
        with self.connect() as c:
            row = c.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
            if not row:
                raise WorkbenchError(404, "Question not found")
            res = self._set_tip(c, row, tip, approve, "manual edit")
        return res

    def _set_tip(self, c, row, tip, approve, source) -> dict:
        new = row["tip"] or ""
        edited = tip is not None
        if edited:
            if not isinstance(tip, str):
                raise WorkbenchError(400, "tip must be text")
            new = re.sub(r"\s+", " ", tip).strip()
            if len(new) > 1000:
                raise WorkbenchError(400, "tip is longer than 1000 characters")
        if approve:
            if not new:
                raise WorkbenchError(400, "Cannot approve an empty tip; write the tip first")
            if new.startswith(tips.PRELIMINARY.strip()[:11]):
                raise WorkbenchError(400, "This is a preliminary tip; check it against the source page and remove "
                                          "the PRELIMINARY marker before approving")
        if not edited and not approve:
            raise WorkbenchError(400, "Send a tip text and/or approve_tip=true")
        status = tips.APPROVED if approve else (tips.DRAFT if new else tips.REVIEW_REQUIRED)
        src = "manual" if edited and new != (row["tip"] or "") else (row["tip_source"] or "manual")
        c.execute("""UPDATE questions SET tip=?, tip_status=?, tip_source=?, tip_review_required=?, tip_reasons=?,
                     tip_updated_at=?, tip_approved_at=? WHERE id=?""",
                  (new, status, src, 0 if new else 1, "[]" if new else json.dumps(["tip is empty"]), now(),
                   now() if approve else None, row["id"]))
        if (new, status) != (row["tip"] or "", row["tip_status"]):
            c.execute("INSERT INTO tip_history(id,question_id,old_tip,new_tip,old_status,new_status,source,changed_at) "
                      "VALUES(?,?,?,?,?,?,?,?)", (str(uuid.uuid4()), row["id"], row["tip"], new, row["tip_status"],
                                                  status, source, now()))
        return {"updated": True, "id": row["id"], "tip": new, "tip_status": status, "tip_source": src,
                "tip_review_required": not bool(new)}

    def approve_tips(self, ids: list) -> dict:
        """Batch approval of tips as they stand. Empty or preliminary tips are skipped with a reason."""
        self.migrate()
        approved, skipped = [], []
        with self.connect() as c:
            for qid in dict.fromkeys(ids or []):
                row = c.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
                if not row:
                    skipped.append({"id": qid, "reason": "question not found"})
                    continue
                if row["tip_status"] == tips.APPROVED:
                    skipped.append({"id": qid, "reason": "already approved"})
                    continue
                try:
                    self._set_tip(c, row, None, True, "batch approval")
                    approved.append(qid)
                except WorkbenchError as e:
                    skipped.append({"id": qid, "reason": e.message})
        return {"approved": len(approved), "skipped": skipped, "approved_ids": approved,
                "note": "Only tip status changed; question approval and verification are unchanged."}

    def import_tips(self, doc: dict) -> dict:
        """Apply tips from an exported JSON document (e.g. edited offline) back to the matching questions.
        Matched by source PDF SHA-256 + question number; only tip columns change. A different tip never
        replaces a human-approved one."""
        self.migrate()
        if not isinstance(doc, dict) or not isinstance(doc.get("questions"), list):
            raise WorkbenchError(400, "Expected an exported paper document with a 'questions' list")
        out = Counter()
        conflicts, unmatched = [], []
        with self.connect() as c:
            for item in doc["questions"]:
                if not isinstance(item, dict) or "tip" not in item:
                    out["without_tip_fields"] += 1
                    continue
                st = item.get("tip_status")
                if st not in tips.TIP_STATUSES or st == tips.NOT_GENERATED:
                    out["not_generated_skipped"] += 1
                    continue
                if st == tips.APPROVED and not (item.get("tip") or "").strip():
                    out["invalid_skipped"] += 1
                    continue
                sha = (item.get("source") or {}).get("sha256")
                qno = str(item.get("question_no") or "")
                rows = c.execute("""SELECT q.* FROM questions q JOIN papers p ON p.id=q.paper_id
                                    WHERE q.source_sha256=? AND p.merged_into IS NULL AND COALESCE(p.archived,0)=0
                                    AND p.subject_code=? AND p.paper_type=?""",
                                 (sha, doc.get("subject_code"), doc.get("paper_type"))).fetchall()
                rows = [r for r in rows if str(r["qno"]).lstrip("0") == qno.lstrip("0")]
                if len(rows) != 1:
                    unmatched.append({"id": item.get("id"), "reason": "no match" if not rows else "ambiguous match"})
                    continue
                row = rows[0]
                new = (item.get("tip") or "").strip()
                if (row["tip"] or "", row["tip_status"], row["tip_source"]) == (new, st, item.get("tip_source")):
                    out["unchanged"] += 1
                    continue
                if row["tip_status"] == tips.APPROVED and new != (row["tip"] or ""):
                    conflicts.append({"id": item.get("id"), "reason": "existing tip is human-approved; not replaced"})
                    continue
                c.execute("""UPDATE questions SET tip=?, tip_status=?, tip_source=?, tip_review_required=?,
                             tip_updated_at=?, tip_approved_at=CASE WHEN ?='APPROVED' THEN ? ELSE tip_approved_at END
                             WHERE id=?""",
                          (new, st, item.get("tip_source") or "import", int(bool(item.get("tip_review_required"))),
                           now(), st, now(), row["id"]))
                c.execute("INSERT INTO tip_history(id,question_id,old_tip,new_tip,old_status,new_status,source,"
                          "changed_at) VALUES(?,?,?,?,?,?,?,?)", (str(uuid.uuid4()), row["id"], row["tip"], new,
                                                                 row["tip_status"], st, "import", now()))
                out["imported"] += 1
        return {**dict(out), "conflicts": conflicts, "unmatched": unmatched,
                "note": "Only tip fields were changed; answers, approval and verification were not touched."}

    def review_questions(self, subject_code: str = "04", paper_type: Optional[str] = None,
                         tip_status: Optional[str] = None, verification: Optional[str] = None,
                         limit: int = 200, offset: int = 0) -> dict:
        """Question review queue with tips (read-only)."""
        self.migrate()
        q = """SELECT q.id, q.qno, q.question, q.option_a, q.option_b, q.option_c, q.option_d, q.official_answer,
                      q.answer_status, q.approved, q.verification_status, q.verification_reasons, q.incomplete,
                      q.ocr_flag, q.extraction_method, q.source_file, q.source_page, q.syllabus_unit,
                      q.syllabus_suggestion, q.syllabus_status, q.tip, q.tip_status, q.tip_source,
                      q.tip_review_required, q.tip_reasons, q.figures, q.question_image, q.math_level,
                      q.question_latex, p.exam_session, p.paper_type
               FROM questions q JOIN papers p ON p.id=q.paper_id
               WHERE p.subject_code=? AND p.merged_into IS NULL AND COALESCE(p.archived,0)=0"""
        args: list = [subject_code]
        if paper_type:
            q += " AND p.paper_type=?"
            args.append(paper_type)
        if tip_status:
            q += " AND " + ("q.tip_status IS NULL" if tip_status == tips.NOT_GENERATED else "q.tip_status=?")
            if tip_status != tips.NOT_GENERATED:
                args.append(tip_status)
        if verification:
            q += " AND COALESCE(q.verification_status,'REVIEW_REQUIRED')=?"
            args.append(verification)
        with self.connect() as c:
            total = c.execute(f"SELECT COUNT(*) FROM ({q})", args).fetchone()[0]
            rows = [dict(r) for r in c.execute(q + " ORDER BY p.paper_type, p.exam_session, CAST(q.qno AS INTEGER) "
                                                   "LIMIT ? OFFSET ?", args + [max(1, min(int(limit), 1000)),
                                                                               max(0, int(offset))])]
        for r in rows:
            r["tip_reasons"] = json.loads(r["tip_reasons"] or "[]")
            r["verification_reasons"] = json.loads(r["verification_reasons"] or "[]")
            r["tip_review_required"] = bool(r["tip_review_required"])
            r["tip_status"] = r["tip_status"] or tips.NOT_GENERATED
        return {"total": total, "questions": rows}

    # ------------------------------------------------------------- OCR status
    def ocr_status(self) -> dict:
        """What OCR can do right now, with the exact problem if it cannot."""
        av = ac.ocr_available()
        cmd = av["tesseract"]
        langs = list(ocr_engine.tesseract_langs(cmd)) if cmd else []
        problems = []
        if not self.use_ocr:
            problems.append("OCR disabled by GSET_OCR=0")
        if not cmd:
            problems.append("Tesseract not found (checked GSET_TESSERACT_CMD, PATH and "
                            r"C:\Program Files\Tesseract-OCR\tesseract.exe). Install: " + TESSERACT_INSTALL)
        elif not av["renderer"]:
            problems.append("PyMuPDF (pip install pymupdf) is needed to render pages for OCR")
        if cmd and langs and "eng" not in langs:
            problems.append(f"Tesseract at {cmd} has no English language data (eng.traineddata missing from "
                            f"tessdata); installed languages: {', '.join(langs)}")
        warnings = []
        if cmd and not langs:
            warnings.append(f"could not list Tesseract languages ({cmd} --list-langs failed)")
        if cmd and langs and "guj" not in langs:
            warnings.append("Gujarati language data (guj.traineddata) not installed: Gujarati text will not be OCRed")
        if cmd and langs and "hin" not in langs:
            warnings.append("Hindi language data (hin.traineddata) not installed: scanned / legacy-font Hindi and "
                            "Sanskrit pages cannot be read")
        if cmd and langs and "san" not in langs:
            warnings.append("Sanskrit language data (san.traineddata) not installed: Sanskrit pages are read with "
                            "Hindi data (less accurate)")
        usable = self.use_ocr and bool(av["available"]) and not (langs and "eng" not in langs)
        return {"usable": usable, "enabled": self.use_ocr, "tesseract": cmd, "renderer": av["renderer"],
                "languages": langs, "english": ("eng" in langs) if langs else None,
                "gujarati": ("guj" in langs) if langs else None,
                "hindi": ("hin" in langs) if langs else None, "sanskrit": ("san" in langs) if langs else None,
                "ocr_language_arg": ocr_engine.lang_arg(cmd) if cmd else None,
                "problems": problems, "warnings": warnings}

    # ------------------------------------------------------------- progress per subject and paper
    def progress_report(self, subject_code: Optional[str] = "04") -> dict:
        """Completed work and exact remaining blockers for each subject and paper (read-only)."""
        self.migrate()
        disk = self._disk_files()
        with self.connect() as c:
            files = [dict(r) for r in c.execute("SELECT sha256, doc_type, subject_code, paper_type, status, "
                                                "manual_override FROM pdf_files") if r["sha256"] in disk]
            ocr_pages = Counter(r[0] for r in c.execute(
                "SELECT sha256 FROM ocr_cache WHERE COALESCE(text,'')!='' AND error IS NULL"))
            codes = [subject_code] if subject_code else sorted({f["subject_code"] for f in files if f["subject_code"]} |
                {r[0] for r in c.execute("SELECT DISTINCT subject_code FROM papers WHERE subject_code IS NOT NULL")})
            last = c.execute("SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 1").fetchone()
            out = []
            for code in codes:
                sfiles = [f for f in files if f["subject_code"] == code]
                syllabi = [f for f in sfiles if f["doc_type"] == gc.SYLLABUS]
                units = c.execute("""SELECT COUNT(*) FROM syllabus_units u LEFT JOIN papers p ON p.id=u.paper_id
                                     WHERE COALESCE(u.subject_code, p.subject_code)=?""", (code,)).fetchone()[0]
                subject_blockers = []
                if not sfiles:
                    subject_blockers.append("no PDFs classified for this subject")
                if not syllabi:
                    subject_blockers.append("no official syllabus PDF identified")
                elif not units:
                    subject_blockers.append("syllabus PDF found but no 'Unit' headings were extracted")
                papers = []
                # only papers this subject actually has files for (newer GSET sessions have no Paper-III;
                # "00" is the holding bucket for files whose subject is not known)
                shown = [x for x in PAPER_TYPES if any(f["paper_type"] == x for f in sfiles)] if code != "00" else []
                if code != "00" and not shown:
                    shown = ["Paper-II", "Paper-III"]      # nothing at all yet: say what is missing
                for pt in shown:
                    pf = [f for f in sfiles if f["paper_type"] == pt]
                    confirmed = lambda t: [f for f in pf if f["doc_type"] == t and
                                           (f["status"] == gc.OK or f["manual_override"])]
                    base = ("FROM questions q JOIN papers p ON p.id=q.paper_id WHERE p.subject_code=? AND "
                            "p.paper_type=? AND p.merged_into IS NULL AND COALESCE(p.archived,0)=0")
                    g = lambda cond: c.execute(f"SELECT COUNT(*) {base} AND {cond}", (code, pt)).fetchone()[0]
                    n = g("1=1")
                    row = {
                        "subject_code": code, "paper_type": pt,
                        "pdfs_scanned": sum(len(disk[f["sha256"]]) for f in pf),
                        "unique_pdfs": len(pf),
                        "question_papers_confirmed": len(confirmed(gc.QUESTION_PAPER)),
                        "answer_keys_confirmed": len(confirmed(gc.ANSWER_KEY)),
                        "pdfs_review_required": sum(f["status"] != gc.OK and not f["manual_override"] for f in pf),
                        "ocr_pages_processed": sum(ocr_pages[f["sha256"]] for f in pf),
                        "questions_extracted": n,
                        "questions_options_complete": g("COALESCE(q.option_a,'')!='' AND COALESCE(q.option_b,'')!='' "
                                                        "AND COALESCE(q.option_c,'')!='' AND COALESCE(q.option_d,'')!=''"
                                                        " AND COALESCE(q.incomplete,0)=0"),
                        "official_key_matches": g("q.answer_status IN ('OFFICIAL_KEY','OFFICIAL_APPROVED')"),
                        "syllabus_mapped_official": g("COALESCE(q.syllabus_unit,'')!=''"),
                        "syllabus_provisional": g("COALESCE(q.syllabus_unit,'')='' AND q.syllabus_status='PROVISIONAL'"),
                        "tips_generated": g("COALESCE(q.tip,'')!=''"),
                        "tips_review_required": g("q.tip_status='REVIEW_REQUIRED'"),
                        "tips_approved": g("q.tip_status='APPROVED'"),
                        "questions_approved": g("q.approved=1"),
                        "questions_verified": g("q.verification_status='VERIFIED'"),
                    }
                    row["questions_remaining"] = n - row["questions_verified"]
                    b = []
                    if not pf:
                        b.append(f"no {pt} PDFs found for subject {code}")
                    else:
                        if not row["question_papers_confirmed"]:
                            b.append("no confirmed official question paper (classification review required)")
                        if not row["answer_keys_confirmed"]:
                            b.append("no confirmed official final answer key")
                        if row["question_papers_confirmed"] and not n:
                            b.append("confirmed question paper(s) but 0 questions extracted")
                        if n and not row["official_key_matches"]:
                            b.append("questions extracted but none matched to an official final key")
                        if row["pdfs_review_required"]:
                            b.append(f"{row['pdfs_review_required']} PDF(s) need classification review")
                    if n and row["questions_options_complete"] < n:
                        b.append(f"{n - row['questions_options_complete']} question(s) with missing options / incomplete")
                    if row["tips_review_required"]:
                        b.append(f"{row['tips_review_required']} tip(s) withheld (not reliable enough to show)"
                                 if self.autonomous else f"{row['tips_review_required']} tip(s) need human review")
                    if n and row["questions_remaining"]:
                        b.append(f"{row['questions_remaining']} exception(s): not resolvable from the official "
                                 "sources (see Exceptions)" if self.autonomous else
                                 f"{row['questions_remaining']} question(s) awaiting human source verification")
                    row["blockers"] = b
                    papers.append(row)
                out.append({"subject_code": code, "syllabus_pdfs": len(syllabi), "syllabus_units": units,
                            "subject_blockers": subject_blockers, "papers": papers})
        pipe = None
        if last:
            steps = json.loads(last["steps_json"] or "{}")
            pipe = {"run_id": last["id"], "status": last["status"], "subject_code": last["subject_code"],
                    "started_at": last["started_at"], "finished_at": last["finished_at"],
                    "failed_steps": [k for k, v in steps.items() if v.get("status") == "FAILED"],
                    "blocked_steps": {k: v.get("blockers", []) for k, v in steps.items()
                                      if v.get("status") == "BLOCKED"},
                    "not_run_steps": [k for k in PIPELINE_STEPS if k not in steps]}
        return {"generated_at": now(), "subjects": out, "pipeline": pipe, "ocr": self.ocr_status()}

    # ------------------------------------------------------------- exports
    def _question_item(self, r, status, reasons, files) -> dict:
        sha = r["source_sha256"]
        return {
            "id": f"{r['subject_code']}-{(r['paper_type'] or '').replace('Paper-', 'P')}-"
                  f"{(r['exam_session'] or 'na').replace(' ', '')}-Q{int(r['qno']) if str(r['qno']).isdigit() else r['qno']}",
            "subject_code": r["subject_code"], "paper_type": r["paper_type"], "exam_session": r["exam_session"],
            "question_no": str(int(r["qno"])) if str(r["qno"]).isdigit() else str(r["qno"]),
            "question": r["question"] or "",
            "options": {"A": r["option_a"] or "", "B": r["option_b"] or "", "C": r["option_c"] or "",
                        "D": r["option_d"] or ""},
            "official_answer": r["official_answer"] or None,
            "answer_source": {"file": r["answer_source_file"], "page": r["answer_source_page"],
                              "status": r["answer_status"]},
            "syllabus_unit": r["syllabus_unit"] or None,
            "source": {"file": r["source_file"], "sha256": sha, "page": r["source_page"]},
            "verification_status": status, "review_reasons": reasons,
            # tip is a study hint, kept separate from the official answer; it never affects verification
            "tip": r.get("tip") or "",
            "tip_status": r.get("tip_status") or tips.NOT_GENERATED,
            "tip_source": r.get("tip_source") or None,
            "tip_review_required": bool(r.get("tip_review_required") or 0),
            **({"media": m} if (m := __import__("figures_math").media_for_export(dict(r))) else {}),
        }

    def gate_reasons(self, r, source_ok: bool, dup_qno: bool, medium: Optional[str]) -> list:
        """STRICT VERIFICATION GATE. A question is VERIFIED only if this returns []. `r` needs the
        question columns plus ws_session, ws_paper, ws_pairing."""
        g = (lambda k: r[k] if k in r.keys() else None)
        reasons = []
        # 1 official source paper confirmed
        if not g("source_sha256"):
            reasons.append("source PDF not linked (no SHA-256)")
        elif not source_ok:
            reasons.append("source PDF is not a confirmed official question paper")
        # 2 text + options source-verified by a human
        if not g("approved"):
            reasons.append("not approved by human reviewer")
        if not (g("question") or "").strip():
            reasons.append("empty question text")
        if any(not (g(k) or "").strip() for k in ("option_a", "option_b", "option_c", "option_d")):
            reasons.append("one or more of the four options is missing")
        if g("incomplete"):
            reasons.append("extraction marked incomplete")
        if g("ocr_flag"):
            reasons.append("OCR/extraction uncertainty not cleared")
        # 3 official final key matched
        if not g("official_answer"):
            reasons.append("no official answer")
        elif g("official_answer") not in ANSWER_VALUES:
            reasons.append("official answer not A-D/1-4")
        if g("answer_status") not in OFFICIAL_KEY_STATUSES:
            reasons.append(f"answer not matched to official final key (status {g('answer_status')})")
        # 4 question number reconciled
        if not str(g("qno") or "").isdigit():
            reasons.append("question number not numeric")
        elif dup_qno:
            reasons.append("duplicate question number in this session")
        # 5 subject and paper confirmed (+ matched official paper and final key)
        if g("ws_paper") not in PAPER_TYPES or not SESSION_RE.match(g("ws_session") or ""):
            reasons.append("subject/session/paper not confirmed")
        if g("ws_pairing") != gc.OK:
            reasons.append("workspace has no matched official question paper + final answer key")
        # 6 bilingual fields (V1.14.22: with SECOND_LANGUAGE_FROM_REVIEW the English text is checked here and
        # the Gujarati text is read from the official page in the review; the app gets the question only then)
        if medium and "Gujarati" in medium and "English" in medium and SECOND_LANGUAGE_FROM_REVIEW:
            text = " ".join(g(k) or "" for k in ("question", "option_a", "option_b", "option_c", "option_d"))
            if not re.search(r"[A-Za-z]{3}", text):
                reasons.append("English text not present")
        elif medium and "Gujarati" in medium and "English" in medium:
            text = " ".join(g(k) or "" for k in ("question", "option_a", "option_b", "option_c", "option_d"))
            if not (re.search(r"[\u0A80-\u0AFF]", text) and re.search(r"[A-Za-z]{3}", text)):
                reasons.append("bilingual (Gujarati + English) text not present")
        # 6b single-language Indic subjects: the text must be in that script (catches legacy-font garbage)
        if medium in ("Hindi", "Sanskrit", "Gujarati"):
            text = " ".join(g(k) or "" for k in ("question", "option_a", "option_b", "option_c", "option_d"))
            rx = r"[\u0900-\u097F]" if medium != "Gujarati" else r"[\u0A80-\u0AFF]"
            if len(re.findall(rx, text)) < 3:
                reasons.append(f"{medium} text not present (legacy font or wrong script)")
        # 7 no unresolved conflict
        if g("answer_status") in ("CONFLICT", "AMBIGUOUS", "DELETED_OR_BONUS"):
            reasons.append(f"answer status {g('answer_status')}")
        # 8 no unresolved critical review flag
        if g("review_flag"):
            reasons.append("review flag set")
        return list(dict.fromkeys(reasons))

    def _gate_context(self, c, subject_code: str) -> tuple:
        ok_src = {r[0] for r in c.execute("SELECT sha256 FROM pdf_files WHERE doc_type=? AND (status=? OR "
                                          "manual_override=1)", (gc.QUESTION_PAPER, gc.OK))}
        medium = GSET_SUBJECTS.get(str(subject_code), {}).get("medium")
        return ok_src, medium

    def _review_reasons(self, r) -> list:
        reasons = []
        if not r["approved"]:
            reasons.append("not approved by human reviewer")
        if not r["official_answer"]:
            reasons.append("no official answer")
        elif r["official_answer"] not in ANSWER_VALUES:
            reasons.append("official answer not A-D/1-4")
        if r["answer_status"] in ("CONFLICT", "AMBIGUOUS", "DELETED_OR_BONUS"):
            reasons.append(f"answer status {r['answer_status']}")
        if not r["question"]:
            reasons.append("empty question text")
        if r["ocr_flag"]:
            reasons.append("OCR/extraction uncertainty")
        return reasons

    def export_paper(self, subject_code: str, paper_type: str, include_review: bool = False) -> dict:
        self.migrate()
        if paper_type not in PAPER_TYPES:
            raise WorkbenchError(400, "paper_type must be Paper-I, Paper-II or Paper-III")
        with self.connect() as c:
            name = self._subject_name(c, subject_code, None)
            ok_src, medium = self._gate_context(c, subject_code)
            rows = c.execute("""SELECT q.*, p.merged_into, p.archived, p.exam_session AS ws_session,
                                  p.paper_type AS ws_paper, p.pairing_status AS ws_pairing
                                FROM questions q JOIN papers p ON p.id=q.paper_id
                                WHERE p.subject_code=? AND p.paper_type=?
                                ORDER BY p.exam_session, CAST(q.qno AS INTEGER)""",
                             (subject_code, paper_type)).fetchall()
        excluded = Counter()
        items, ids = [], Counter()
        cand = []
        for r in rows:
            r = dict(r)
            r["paper_type"] = r["ws_paper"]
            r["exam_session"] = r["ws_session"]
            r["subject_code"] = subject_code
            if r["merged_into"] or r["archived"]:
                excluded["in merged/archived duplicate workspace"] += 1
                continue
            if not SESSION_RE.match(r["exam_session"] or ""):
                excluded["workspace session not confirmed"] += 1
                continue
            if not str(r["qno"]).isdigit():
                excluded["question number not numeric"] += 1
                continue
            cand.append(r)
            ids[(r["exam_session"], int(r["qno"]))] += 1
        for r in cand:
            if ids[(r["exam_session"], int(r["qno"]))] > 1:
                if include_review:
                    items.append(self._question_item(r, "REVIEW_REQUIRED",
                                                     ["duplicate question number in this session"], None))
                excluded["duplicate question number in session"] += 1
                continue
            reasons = self.gate_reasons(r, r["source_sha256"] in ok_src, False, medium)
            if not reasons:
                items.append(self._question_item(r, "VERIFIED", [], None))
            else:
                if include_review:
                    items.append(self._question_item(r, "REVIEW_REQUIRED", reasons, None))
                excluded[reasons[0]] += 1
        # stable unique ids when duplicates are included for review
        seen = Counter()
        for it in items:
            seen[it["id"]] += 1
            if seen[it["id"]] > 1:
                it["id"] = f"{it['id']}-dup{seen[it['id']]}"
        verified = sum(i["verification_status"] == "VERIFIED" for i in items)
        doc = {"schema_version": "1.0", "generated_at": now(), "subject_code": subject_code, "subject_name": name,
               "paper_type": paper_type,
               "export_kind": "DRAFT_REVIEW_REQUIRED" if include_review else "VERIFIED_ONLY",
               "summary": {"exported": len(items), "verified": verified,
                           "review_required": len(items) - verified,
                           "excluded": sum(excluded.values()), "excluded_by_reason": dict(excluded)},
               "questions": items}
        errs = validate_export(doc)
        if errs:
            raise WorkbenchError(500, "Export failed schema validation: " + "; ".join(errs[:10]))
        return doc

    def export_workspace_draft(self, pid: str) -> dict:
        self.migrate()
        with self.connect() as c:
            p = self._paper(c, pid)
            rows = [dict(r) for r in c.execute("SELECT * FROM questions WHERE paper_id=? ORDER BY CAST(qno AS INTEGER)",
                                               (pid,))]
        items, skipped = [], Counter()
        for r in rows:
            if not str(r["qno"]).isdigit():
                skipped["question number not numeric"] += 1
                continue
            r["paper_type"] = p["paper_type"] if p["paper_type"] in PAPER_TYPES else r.get("paper_type")
            r["exam_session"] = p["exam_session"]
            r["subject_code"] = p["subject_code"]
            reasons = self._review_reasons(r)
            items.append(self._question_item(r, "VERIFIED" if not reasons else "REVIEW_REQUIRED", reasons, None))
        seen = Counter()
        for it in items:
            seen[it["id"]] += 1
            if seen[it["id"]] > 1:
                it["id"] = f"{it['id']}-dup{seen[it['id']]}"
        doc = {"schema_version": "1.0", "generated_at": now(), "subject_code": p["subject_code"],
               "subject_name": p["subject_name"] or "", "paper_type": p["paper_type"],
               "export_kind": "DRAFT_REVIEW_REQUIRED",
               "summary": {"exported": len(items), "verified": sum(i["verification_status"] == "VERIFIED" for i in items),
                           "review_required": sum(i["verification_status"] != "VERIFIED" for i in items),
                           "excluded": sum(skipped.values()), "excluded_by_reason": dict(skipped)},
               "questions": items}
        if p["paper_type"] not in PAPER_TYPES:
            raise WorkbenchError(400, "Workspace paper number not confirmed; resolve review items before export")
        errs = validate_export(doc)
        if errs:
            raise WorkbenchError(500, "Export failed schema validation: " + "; ".join(errs[:10]))
        return doc

    def export_syllabus(self, subject_code: str) -> dict:
        self.migrate()
        with self.connect() as c:
            units = [dict(r) for r in c.execute(
                """SELECT u.*, f.original_name FROM syllabus_units u LEFT JOIN pdf_files f ON f.sha256=u.source_sha256
                   WHERE u.subject_code=? OR u.paper_id IN (SELECT id FROM papers WHERE subject_code=?)
                   ORDER BY u.source_sha256, CAST(u.unit_no AS INTEGER), u.unit_no""", (subject_code, subject_code))]
        return {"schema_version": "1.0", "generated_at": now(), "subject_code": subject_code,
                "shared_by": ["Paper-II", "Paper-III"],
                "units": [{"id": u["id"], "unit_no": u["unit_no"], "unit_name": u["unit_name"],
                           "description": u["description"], "status": u["status"] or "MANUAL",
                           "workspace_id": u["paper_id"],
                           "source": {"file": u["original_name"], "sha256": u["source_sha256"],
                                      "page": u["source_page"]}} for u in units],
                "note": "Auto-extracted units keep original wording and stay AUTO_EXTRACTED_REVIEW_REQUIRED until reviewed."}

    def reconciliation_report(self, subject_code: str) -> dict:
        self.migrate()
        with self.connect() as c:
            out = []
            for p in c.execute("""SELECT * FROM papers WHERE subject_code=? AND merged_into IS NULL
                                  AND COALESCE(archived,0)=0 ORDER BY paper_type, exam_session""", (subject_code,)):
                q = Counter(r["answer_status"] or "MISSING" for r in
                            c.execute("SELECT answer_status FROM questions WHERE paper_id=?", (p["id"],)))
                keys = [r["original_name"] for r in c.execute(
                    "SELECT original_name FROM documents WHERE paper_id=? AND kind='key' AND COALESCE(active,1)=1",
                    (p["id"],))]
                qps = [r["original_name"] for r in c.execute(
                    "SELECT original_name FROM documents WHERE paper_id=? AND kind='question' AND COALESCE(active,1)=1",
                    (p["id"],))]
                hist = c.execute("""SELECT COUNT(*) FROM answer_history h JOIN questions q ON q.id=h.question_id
                                    WHERE q.paper_id=?""", (p["id"],)).fetchone()[0]
                out.append({"workspace_id": p["id"], "exam_session": p["exam_session"], "paper_type": p["paper_type"],
                            "question_papers": qps, "answer_keys": keys, "pairing_status": p["pairing_status"],
                            "pairing_reason": p["pairing_reason"], "answer_status_counts": dict(q),
                            "answer_changes_logged": hist})
        return {"generated_at": now(), "subject_code": subject_code, "workspaces": out}

    def review_report(self, subject_code: str) -> dict:
        d = self.dashboard(subject_code)
        with self.connect() as c:
            flags = [dict(r) for r in c.execute(
                """SELECT e.*, p.exam_session, p.paper_type FROM extraction_flags e LEFT JOIN papers p ON p.id=e.paper_id
                   ORDER BY p.paper_type, p.exam_session, e.page""")]
            qrev = [dict(r) for r in c.execute(
                """SELECT q.id, q.qno, q.paper_type, q.exam_session, q.answer_status, q.review_note, q.ocr_flag
                   FROM questions q JOIN papers p ON p.id=q.paper_id
                   WHERE p.subject_code=? AND p.merged_into IS NULL AND q.approved=0
                   ORDER BY q.paper_type, q.exam_session, CAST(q.qno AS INTEGER)""", (subject_code,))]
        return {"generated_at": now(), "subject_code": subject_code, "document_review_items": d["review_items"],
                "workspaces_needing_reassignment": d["workspaces_with_questions_needing_reassignment"],
                "extraction_flags": flags, "unapproved_questions": qrev}

    def write_export(self, name: str, doc: dict) -> Path:
        self.exports.mkdir(parents=True, exist_ok=True)
        out = self.exports / name
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        return out


def _qsort(x):
    return (0, int(x)) if str(x).isdigit() else (1, str(x))
