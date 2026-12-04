"""
GSET legacy filename classifier, answer-key pairing and read-only inventory.

Drop-in module for the GSET Master Automation Workbench (V1.5).
Pure standard library; PDF text is read with PyMuPDF (fitz) or pypdf if
either is installed, otherwise content checks are skipped and reported.

Rules implemented (see README_GSET_FIX.md):
  * dec02p204 -> December 2002, Paper-II, subject 04
  * dec02p304 -> December 2002, Paper-III, subject 04  (304 is never a year)
  * p1/p2/p3 -> Paper-I/II/III; trailing two digits -> subject code
  * " (1)", " (2)", " - Copy" suffixes are stripped for parsing only and
    are NEVER evidence that a file is an answer key
  * ambiguous names get paper=None and REVIEW_REQUIRED, never a guess
  * the original filename is always preserved
"""
from __future__ import annotations

import hashlib
import os
import re
from collections import defaultdict
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable, Iterable, Optional

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------
MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11,
    "dec": 12, "december": 12,
    # legacy GSET abbreviations seen in V1.5 code: jy0604 = July 2006, ja = January
    "jy": 7, "ja": 1,
}
MONTH_NAMES = ["", "January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December"]
PAPER_LABEL = {1: "Paper-I", 2: "Paper-II", 3: "Paper-III"}

QUESTION_PAPER = "QUESTION_PAPER"
ANSWER_KEY = "ANSWER_KEY"
SYLLABUS = "SYLLABUS"
UNIDENTIFIED = "UNIDENTIFIED"

OK = "OK"
REVIEW = "REVIEW_REQUIRED"

# words that, as separate tokens, mark an answer key / syllabus
_KEY_WORDS = r"(?:answer[\s_-]*key|answerkey|anskey|final[\s_-]*key|key|ans|answers?|ak)"
_SYL_WORDS = r"(?:syllabus|syllabi|syl|curriculum)"

# duplicate suffixes added by browsers/Windows: " (1)", "(2)", " - Copy", "_copy"
_DUP_SUFFIX = re.compile(r"(?:\s*\(\d+\)|\s*-\s*copy(?:\s*\(\d+\))?|[\s_]copy)+$", re.I)

_MONTH_ALT = "|".join(sorted(MONTHS, key=len, reverse=True))

# core legacy pattern: <month><yy|yyyy>p<1-3><code2>
_CORE = re.compile(
    rf"(?<![a-z])(?P<mon>{_MONTH_ALT})[\s_.-]*"
    rf"(?P<yr>\d{{4}}|\d{{2}})[\s_.-]*"
    rf"p(?:aper)?[\s_.-]*(?P<paper>[1-3])[\s_.-]*"
    rf"(?P<code>\d{{2}})(?!\d)",
    re.I,
)
# a token like p2041 / p3045 (paper + 3-digit tail) is ambiguous: refuse
_AMBIG_TAIL = re.compile(rf"(?<![a-z])(?:{_MONTH_ALT})[\s_.-]*\d{{2,4}}[\s_.-]*p[1-3]\d{{3,}}", re.I)


# legacy names without a paper token: dec0204, jy0604, dec2002 04
_LEGACY_NOPAPER = re.compile(
    rf"(?<![a-z])(?P<mon>{_MONTH_ALT})[\s_.-]*(?P<d>\d{{2,6}})(?:[\s_.-]+(?P<code>\d{{2}}))?(?!\d)", re.I)


@dataclass
class FileInfo:
    original_filename: str
    month: Optional[int] = None
    year: Optional[int] = None
    paper: Optional[int] = None
    subject_code: Optional[str] = None
    doc_type: str = UNIDENTIFIED
    status: str = REVIEW
    reasons: list = field(default_factory=list)
    duplicate_suffix: Optional[str] = None
    doc_type_source: str = "none"   # filename | content | none
    suggestion: Optional[str] = None

    @property
    def session(self) -> Optional[str]:
        if self.month and self.year:
            return f"{MONTH_NAMES[self.month]} {self.year}"
        return None

    @property
    def paper_label(self) -> Optional[str]:
        return PAPER_LABEL.get(self.paper) if self.paper else None

    @property
    def session_key(self):
        """Key used for pairing: subject + session + paper."""
        return (self.subject_code, self.year, self.month, self.paper)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["session"] = self.session
        d["paper_label"] = self.paper_label
        return d


# --------------------------------------------------------------------------
# Filename parsing
# --------------------------------------------------------------------------
def _expand_year(yr: str) -> Optional[int]:
    if len(yr) == 4:
        y = int(yr)
        return y if 1990 <= y <= 2099 else None
    y = int(yr)
    return 2000 + y if y <= 60 else 1900 + y


def parse_filename(filename: str) -> FileInfo:
    """Parse a legacy GSET PDF filename. Never guesses."""
    info = FileInfo(original_filename=filename)
    stem = Path(filename).stem if filename.lower().endswith(".pdf") else Path(filename).name
    if not filename.lower().endswith(".pdf"):
        info.reasons.append("not a .pdf file")

    m_dup = _DUP_SUFFIX.search(stem)
    if m_dup and m_dup.group(0).strip():
        info.duplicate_suffix = m_dup.group(0).strip()
        stem = stem[: m_dup.start()]
    norm = stem.strip().lower()

    is_syl = re.search(rf"(?:^|[^a-z]){_SYL_WORDS}(?:[^a-z]|$)", norm) is not None
    # key markers: as separate token, or glued as prefix/suffix of the core code
    is_key = (
        re.search(rf"(?:^|[^a-z]){_KEY_WORDS}(?:[^a-z]|$)", norm) is not None
        or re.search(rf"^{_KEY_WORDS}[\s_.-]*(?:{_MONTH_ALT})\d", norm) is not None
        or re.search(rf"p[1-3]\d{{2}}[\s_.-]*{_KEY_WORDS}$", norm) is not None
    )

    if _AMBIG_TAIL.search(norm):
        info.reasons.append("paper/subject digits are ambiguous (more than 3 digits after 'p')")
        info.status = REVIEW
        _set_type(info, is_key, is_syl)
        return info

    # a glued key prefix (ansdec02p204, keydec02p204) must not hide the month
    core_text = re.sub(rf"^{_KEY_WORDS}[\s_.-]*(?=(?:{_MONTH_ALT})\d)", " ", norm)
    matches = list(_CORE.finditer(core_text))
    if len(matches) > 1:
        info.reasons.append("filename contains more than one session/paper code")
        _set_type(info, is_key, is_syl)
        return info

    if matches:
        m = matches[0]
        info.month = MONTHS[m.group("mon").lower()]
        info.year = _expand_year(m.group("yr"))
        info.paper = int(m.group("paper"))
        info.subject_code = m.group("code")
        if info.year is None:
            info.reasons.append(f"year '{m.group('yr')}' out of range")
    elif not is_syl and _legacy_nopaper(re.sub(rf"^{_KEY_WORDS}[\s_.-]*(?=(?:{_MONTH_ALT})\d)", " ", norm), info):
        pass
    else:
        # syllabus files often carry only a subject code
        mc = re.search(r"(?:^|[^0-9])(\d{2})(?:[^0-9]|$)", norm)
        if is_syl and mc:
            info.subject_code = mc.group(1)
        if not is_syl:
            info.reasons.append("filename does not match <mon><yy>p<paper><code> pattern")

    _set_type(info, is_key, is_syl)

    if info.doc_type == SYLLABUS:
        info.paper = None if not matches else info.paper
        if info.subject_code and not info.reasons:
            info.status = OK
    elif info.doc_type in (QUESTION_PAPER, ANSWER_KEY):
        if all([info.month, info.year, info.paper, info.subject_code]) and not info.reasons:
            info.status = OK
    return info


def _legacy_nopaper(norm: str, info: FileInfo) -> bool:
    """dec0204 -> December 2002, subject 04, paper unknown (never guessed)."""
    m = _LEGACY_NOPAPER.search(norm)
    if not m:
        return False
    d, code = m.group("d"), m.group("code")
    if code:
        yr = d if len(d) in (2, 4) else None
    elif len(d) == 4:
        if d[:2] == "19" and int(d) < 1980:
            # V1.13: "dec1904" - GSET did not exist in 1904, so it is 2019 + subject 04 (no real ambiguity)
            yr, code = d[:2], d[2:]
        elif d[:2] in ("19", "20"):
            info.reasons.append(f"'{m.group(0)}' is ambiguous: year {d} or year {d[:2]} + subject {d[2:]}")
            return True
        yr, code = d[:2], d[2:]
    elif len(d) == 6 and d[:2] in ("19", "20"):
        yr, code = d[:4], d[4:]
    else:
        return False
    if yr is None:
        return False
    info.month = MONTHS[m.group("mon").lower()]
    info.year = _expand_year(yr)
    info.subject_code = code
    info.reasons.append("filename has no paper number (p2/p3); paper must be confirmed")
    return True


def _set_type(info: FileInfo, is_key: bool, is_syl: bool) -> None:
    if is_key and is_syl:
        info.doc_type = UNIDENTIFIED
        info.reasons.append("filename has both answer-key and syllabus markers")
    elif is_syl:
        info.doc_type, info.doc_type_source = SYLLABUS, "filename"
    elif is_key:
        info.doc_type, info.doc_type_source = ANSWER_KEY, "filename"
    elif info.paper is not None:
        # bare legacy code with no marker: treated as question paper; content
        # check (classify_with_content) may override to ANSWER_KEY.
        info.doc_type, info.doc_type_source = QUESTION_PAPER, "filename"


# --------------------------------------------------------------------------
# Content evidence
# --------------------------------------------------------------------------
_ROMAN_PAPER = re.compile(r"paper\s*[-–:]?\s*(iii|ii|i|3|2|1)\b", re.I)


def read_pdf_text(path: str, max_pages: int = 2) -> Optional[str]:
    """First pages of text, or None if no PDF library / unreadable."""
    try:
        import fitz  # type: ignore
        with fitz.open(path) as doc:
            return "\n".join(doc[i].get_text() for i in range(min(max_pages, len(doc))))
    except ImportError:
        pass
    except Exception:
        return None
    try:
        from pypdf import PdfReader  # type: ignore
        r = PdfReader(path)
        return "\n".join((r.pages[i].extract_text() or "") for i in range(min(max_pages, len(r.pages))))
    except ImportError:
        return None
    except Exception:
        return None


def content_evidence(text: Optional[str]) -> dict:
    """Doc type and paper number stated in the PDF text, if any."""
    ev = {"text_available": bool(text and text.strip()), "doc_type": None, "papers": set()}
    if not ev["text_available"]:
        return ev
    t = text.lower()
    if re.search(r"answer\s*key|final\s*key|key\s*answers?|provisional\s*key", t):
        ev["doc_type"] = ANSWER_KEY
    elif re.search(r"\bsyllabus\b", t) and not re.search(r"question\s*booklet|test\s*booklet", t):
        ev["doc_type"] = SYLLABUS
    elif re.search(r"question\s*booklet|test\s*booklet|instructions\s*for\s*the\s*candidates|"
                   r"number\s*of\s*questions|roll\s*no", t):
        ev["doc_type"] = QUESTION_PAPER
    roman = {"i": 1, "ii": 2, "iii": 3, "1": 1, "2": 2, "3": 3}
    for m in _ROMAN_PAPER.finditer(text):
        ev["papers"].add(roman[m.group(1).lower()])
    return ev


def classify_with_content(filename: str, text: Optional[str]) -> FileInfo:
    """Combine filename parse with PDF-text evidence. Conflicts -> REVIEW."""
    info = parse_filename(filename)
    ev = content_evidence(text)
    if not ev["text_available"]:
        if info.doc_type == QUESTION_PAPER and info.doc_type_source == "filename":
            info.reasons.append("no PDF text available to confirm question paper vs answer key")
            info.status = REVIEW
        return info

    if ev["doc_type"] and ev["doc_type"] != info.doc_type:
        if info.doc_type_source == "filename" and info.doc_type in (ANSWER_KEY, SYLLABUS):
            info.reasons.append(f"filename says {info.doc_type} but content looks like {ev['doc_type']}")
            info.status = REVIEW
        else:
            info.doc_type, info.doc_type_source = ev["doc_type"], "content"

    papers = ev["papers"] - {1}  # Paper-I often mentioned in general instructions
    if info.paper is None and len(papers) == 1 and info.doc_type != SYLLABUS:
        info.suggestion = f"PDF text indicates {PAPER_LABEL[next(iter(papers))]}; confirm before use"
    if info.doc_type == ANSWER_KEY and {2, 3} <= papers:
        info.reasons.append("answer-key PDF mentions both Paper-II and Paper-III")
        info.status = REVIEW
    if info.paper in (2, 3) and papers and info.paper not in papers:
        info.reasons.append(
            f"filename says {PAPER_LABEL[info.paper]} but content mentions "
            + ", ".join(PAPER_LABEL[p] for p in sorted(papers)))
        info.status = REVIEW
    return info


# --------------------------------------------------------------------------
# Pairing
# --------------------------------------------------------------------------
@dataclass
class Pairing:
    subject_code: Optional[str]
    session: Optional[str]
    paper_label: Optional[str]
    question_papers: list
    answer_keys: list
    status: str
    reason: str


def pair_documents(infos: Iterable[FileInfo]) -> list[Pairing]:
    """Pair question papers with answer keys on (subject, year, month, paper).

    Only an exact 1:1 match inside the same key is paired. Anything else is
    REVIEW_REQUIRED with a reason. Paper-II and Paper-III are different keys,
    so they can never be paired with each other.
    """
    groups: dict = defaultdict(lambda: {"qp": [], "key": []})
    for i in infos:
        if i.doc_type not in (QUESTION_PAPER, ANSWER_KEY):
            continue
        if None in i.session_key:
            continue  # incomplete metadata: reported by inventory, never paired
        groups[i.session_key]["qp" if i.doc_type == QUESTION_PAPER else "key"].append(i)

    out = []
    for key in sorted(groups, key=lambda k: (k[0], k[1], k[2], k[3])):
        g = groups[key]
        code, year, month, paper = key
        qp = [x.original_filename for x in g["qp"]]
        ak = [x.original_filename for x in g["key"]]
        flagged = [x for x in g["qp"] + g["key"] if x.status != OK]
        if len(qp) == 1 and len(ak) == 1 and not flagged:
            st, why = OK, "exact match on subject, session and paper"
        elif len(qp) == 1 and len(ak) == 1:
            st, why = REVIEW, "one paper and one key, but a member is flagged: " + \
                "; ".join(r for x in flagged for r in x.reasons)
        elif not ak:
            st, why = REVIEW, "no answer key found for this paper"
        elif not qp:
            st, why = REVIEW, "answer key has no matching question paper"
        else:
            st, why = REVIEW, f"{len(qp)} question papers and {len(ak)} answer keys for one session/paper"
        out.append(Pairing(code, f"{MONTH_NAMES[month]} {year}", PAPER_LABEL[paper], qp, ak, st, why))
    return out


# --------------------------------------------------------------------------
# Read-only inventory / idempotent re-check
# --------------------------------------------------------------------------
def sha256_file(path: str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def inventory(folder: str, use_content: bool = True,
              text_reader: Callable[[str], Optional[str]] = read_pdf_text) -> dict:
    """Walk a folder of stored PDFs (read-only) and report true counts.

    Pure function of the files on disk: running it any number of times gives
    the same result and writes nothing.
    """
    files = []
    for root, _dirs, names in os.walk(folder):
        for n in names:
            if n.lower().endswith(".pdf"):
                files.append(os.path.join(root, n))
    files.sort()

    by_hash: dict = defaultdict(list)
    for p in files:
        by_hash[sha256_file(p)].append(p)

    unique = []
    for h, paths in sorted(by_hash.items()):
        rep = sorted(paths, key=lambda p: (_DUP_SUFFIX.search(Path(p).stem) is not None, len(p), p))[0]
        text = text_reader(rep) if use_content else None
        info = classify_with_content(os.path.basename(rep), text) if use_content \
            else parse_filename(os.path.basename(rep))
        unique.append({"sha256": h, "path": rep, "copies": paths, "info": info})

    infos = [u["info"] for u in unique]
    pairings = pair_documents(infos)
    # same metadata, different content -> two distinct files that need a human look
    meta = defaultdict(list)
    for u in unique:
        i = u["info"]
        if i.doc_type in (QUESTION_PAPER, ANSWER_KEY) and None not in i.session_key:
            meta[(i.doc_type,) + i.session_key].append(u)
    same_name_diff_content = [[os.path.basename(x["path"]) for x in v] for v in meta.values() if len(v) > 1]

    counts = {
        "pdf_files_on_disk": len(files),
        "unique_physical_files_sha256": len(unique),
        "duplicate_files": len(files) - len(unique),
        "question_papers": sum(i.doc_type == QUESTION_PAPER for i in infos),
        "answer_keys": sum(i.doc_type == ANSWER_KEY for i in infos),
        "syllabi": sum(i.doc_type == SYLLABUS for i in infos),
        "unidentified": sum(i.doc_type == UNIDENTIFIED for i in infos),
        "paper_II_documents": sum(i.paper == 2 for i in infos),
        "paper_III_documents": sum(i.paper == 3 for i in infos),
        "review_required_documents": sum(i.status != OK for i in infos),
        "sessions": len({(i.year, i.month) for i in infos if i.year and i.month}),
        "session_paper_workspaces": len({(i.subject_code, i.year, i.month, i.paper)
                                         for i in infos if None not in i.session_key}),
        "pairs_ok": sum(p.status == OK for p in pairings),
        "pairs_review": sum(p.status != OK for p in pairings),
        "pdf_text_library": _pdf_lib(),
    }
    return {"counts": counts, "files": unique, "pairings": pairings,
            "same_metadata_different_content": same_name_diff_content}


def _pdf_lib() -> str:
    for mod in ("fitz", "pypdf"):
        try:
            __import__(mod)
            return mod
        except ImportError:
            continue
    return "none (content checks skipped)"


def sqlite_summary(db_path: str) -> dict:
    """Read-only overview of any SQLite DB: tables, row counts, duplicate hashes/filenames."""
    import sqlite3
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    try:
        out = {}
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        for t in tables:
            cols = [r[1] for r in con.execute(f'PRAGMA table_info("{t}")')]
            entry = {"rows": con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0], "columns": cols}
            for c in cols:
                if c.lower() in ("sha256", "file_hash", "hash", "checksum", "filename",
                                 "original_filename", "file_name", "stored_path", "path"):
                    dup = con.execute(
                        f'SELECT COUNT(*) FROM (SELECT "{c}" FROM "{t}" WHERE "{c}" IS NOT NULL '
                        f'GROUP BY "{c}" HAVING COUNT(*)>1)').fetchone()[0]
                    entry[f"duplicate_values_in_{c}"] = dup
            out[t] = entry
        return out
    finally:
        con.close()
