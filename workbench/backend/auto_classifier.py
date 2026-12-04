"""
GSET automatic PDF classification: filename + PDF text layer + OCR, with evidence
and a confidence score for every decision (V1.8).

Design rules (enforced here, tested in tests/test_auto_classifier.py):
  * The filename parser in gset_classifier is reused unchanged:
      dec02p304 -> December 2002, Paper-III, subject 04  (the trailing 04 is the
      subject code, never the paper); aug1704 -> paper UNKNOWN.
      " (1)" / " - Copy" are never evidence of paper number or document type.
  * PDF content is read from the text layer of every page; page 1 (and page 2
    when page 1 is a near-empty cover) is the "heading" used for subject,
    paper and session. When the text layer is empty or too short, the first
    pages are OCRed with Tesseract (if installed).
  * Each attribute (document type, subject, paper, session) is collected from
    filename and content separately. Agreement raises confidence; any
    disagreement is a CONFLICT: the attribute is set to UNKNOWN (None), the
    file is REVIEW_REQUIRED and both values are kept in the evidence.
  * A file is auto-classified (status OK) only when the document type comes
    from the PDF's own content, nothing conflicts, the paper number (for
    question papers / answer keys) is confirmed by BOTH filename and content,
    and the confidence score is >= AUTO_THRESHOLD.
  * A paper number seen in only one source is never promoted: from content
    only -> paper stays UNKNOWN with a suggestion; from OCR below
    OCR_MIN_CONFIDENCE -> discarded.
  * An answer key is recognised only by an answer-key title in its own
    heading, and only when the document does NOT have question-paper
    structure. Options, "Ans:" lines or a sentence like "the answer key will
    be published" never make a question paper an answer key.
  * A provisional key is classified as ANSWER_KEY but REVIEW_REQUIRED: only a
    final/official key may be used to verify questions.

No database or file writes happen in this module.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Callable, Optional

import gset_classifier as gc
from subject_catalog import SUBJECTS

AUTO_CLASSIFIER_VERSION = "1.8.0"
AUTO_THRESHOLD = 0.85
OCR_MIN_CONFIDENCE = 60.0          # mean Tesseract word confidence (0-100)
MIN_TEXT_CHARS = 40                # alphanumeric chars on heading pages before OCR is tried
HEADING_LINES = 30
OCR_PAGES = 2
OCR_DPI = 300

METHOD_FILENAME, METHOD_TEXT, METHOD_OCR, METHOD_COMBINED = "filename", "pdf_text", "OCR", "combined"
UNKNOWN = "UNKNOWN"
KEY_FINAL, KEY_PROVISIONAL, KEY_UNSPECIFIED = "FINAL", "PROVISIONAL", "UNSPECIFIED"

# weights (sum = 1.0 for question papers / answer keys)
W_DOC_STRONG, W_DOC_MODERATE, W_DOC_FILENAME = 0.35, 0.25, 0.10
W_AGREE, W_SINGLE = {"paper": 0.25, "subject": 0.20, "session": 0.20}, {"paper": 0.10, "subject": 0.10,
                                                                        "session": 0.10}
PAPER_LABEL = gc.PAPER_LABEL


# --------------------------------------------------------------------------
# Result
# --------------------------------------------------------------------------
@dataclass
class Classification:
    filename: str
    detected_subject: Optional[str] = None
    detected_subject_code: Optional[str] = None
    detected_paper: Optional[str] = None            # "Paper-II" / "Paper-III" / None (= UNKNOWN)
    detected_document_type: str = gc.UNIDENTIFIED
    detected_session: Optional[str] = None          # "December 2002"
    year: Optional[int] = None
    month: Optional[int] = None
    confidence_score: float = 0.0
    evidence_text: str = ""
    classification_method: str = METHOD_FILENAME
    status: str = gc.REVIEW                         # OK = auto-classified, else REVIEW_REQUIRED
    reasons: list = field(default_factory=list)
    conflicts: list = field(default_factory=list)
    suggestion: Optional[str] = None
    key_kind: Optional[str] = None
    text_source: str = "none"                       # pdf_text | OCR | none
    ocr: dict = field(default_factory=dict)
    sources: dict = field(default_factory=dict)     # per attribute: {"filename": v, "content": v}
    snippets: list = field(default_factory=list)

    @property
    def auto_classified(self) -> bool:
        return self.status == gc.OK

    @property
    def paper_number(self) -> Optional[int]:
        return {v: k for k, v in PAPER_LABEL.items()}.get(self.detected_paper)

    def evidence_json(self) -> str:
        return json.dumps({"sources": self.sources, "conflicts": self.conflicts, "snippets": self.snippets,
                           "reasons": self.reasons, "ocr": self.ocr, "text_source": self.text_source,
                           "key_kind": self.key_kind, "suggestion": self.suggestion,
                           "classifier_version": AUTO_CLASSIFIER_VERSION}, ensure_ascii=False, default=str)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["detected_paper"] = self.detected_paper or UNKNOWN
        d["auto_classified"] = self.auto_classified
        return d


# --------------------------------------------------------------------------
# Text layer and OCR
# --------------------------------------------------------------------------
CLASSIFY_PAGES = 3   # classification only needs the heading pages and a little body text


def read_text_head(path, max_pages: Optional[int] = CLASSIFY_PAGES) -> tuple[list[str], int]:
    """(text layer of the first `max_pages` pages, total page count). One open per PDF.
    PyMuPDF preferred, pypdf fallback. Raises if unreadable."""
    try:
        import fitz  # type: ignore
    except ImportError:
        fitz = None
    if fitz is not None and hasattr(fitz, "open"):
        doc = fitz.open(str(path))
        try:
            n = len(doc) if max_pages is None else min(max_pages, len(doc))
            return [doc.load_page(i).get_text("text") or "" for i in range(n)], len(doc)
        finally:
            doc.close()   # explicit: Windows keeps an open PDF locked
    from pypdf import PdfReader  # type: ignore
    with open(path, "rb") as fh:
        r = PdfReader(fh)
        n = len(r.pages) if max_pages is None else min(max_pages, len(r.pages))
        return [(r.pages[i].extract_text() or "") for i in range(n)], len(r.pages)


def read_text_pages(path, max_pages: Optional[int] = None) -> list[str]:
    return read_text_head(path, max_pages)[0]


def heading_needs_ocr(pages: list[str]) -> bool:
    head = pages[:2] if pages and _alnum(pages[0]) < MIN_TEXT_CHARS else pages[:1]
    return sum(_alnum(p) for p in head) < MIN_TEXT_CHARS


def _alnum(s: str) -> int:
    return sum(ch.isalnum() for ch in s or "")


def find_tesseract() -> Optional[str]:
    cand = [os.environ.get("GSET_TESSERACT_CMD"), shutil.which("tesseract"),
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]
    for c in cand:
        if c and os.path.isfile(c):
            return c
    return None


def ocr_available() -> dict:
    t = find_tesseract()
    try:
        import fitz  # type: ignore
        render = hasattr(fitz, "open") and hasattr(fitz, "Matrix")
    except ImportError:
        render = False
    return {"tesseract": t, "renderer": "pymupdf" if render else None, "available": bool(t and render)}


def tesseract_ocr(path, pages: int = OCR_PAGES, dpi: int = OCR_DPI) -> dict:
    """OCR the first `pages` pages (standalone use; the Workbench uses a cached OcrService)."""
    av = ocr_available()
    if not av["available"]:
        missing = "Tesseract" if not av["tesseract"] else "PyMuPDF renderer"
        return {"available": False, "pages": [], "mean_confidence": None, "error": f"{missing} not installed"}
    import gset_classifier as _g
    from ocr_engine import OcrService
    svc = OcrService(av["tesseract"], dpi=dpi)
    sha = _g.sha256_file(str(path))
    want = list(range(1, pages + 1))
    svc.prefetch([(path, sha, want)])
    got = [p for p in want if svc.get(sha, p)]
    return svc.result_for(sha, got) if got else {"available": True, "pages": [], "mean_confidence": None,
                                                  "error": "no pages rendered"}


def _tsv_to_text(tsv: str, confs: list) -> str:
    lines: dict = {}
    for row in tsv.splitlines()[1:]:
        parts = row.split("\t")
        if len(parts) < 12 or not parts[11].strip():
            continue
        try:
            conf = float(parts[10])
        except ValueError:
            continue
        if conf >= 0:
            confs.append(conf)
        key = (int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4]))
        lines.setdefault(key, []).append(parts[11])
    return "\n".join(" ".join(w) for _k, w in sorted(lines.items()))


# --------------------------------------------------------------------------
# Content detectors (pure functions of text)
# --------------------------------------------------------------------------
def _lines(text: str) -> list[str]:
    return [ln.strip() for ln in (text or "").splitlines() if ln.strip()]


def _snip(s: str, n: int = 90) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


_AK_TITLE = re.compile(r"\b(?:(final|provisional|revised|official|model)\s+)?(?:answer\s*keys?|key\s*answers?|ans(?:wer)?\.?\s*key)\b"
                       r"|\b(final|provisional)\s+key\b", re.I)
_QP_MARKERS = re.compile(r"question\s*booklet|test\s*booklet|instructions?\s+(?:for|to)\s+(?:the\s+)?candidates|"
                         r"roll\s*no|number\s+of\s+questions|o\.?m\.?r\.?\s+(?:sheet|answer)|time\s+allowed|"
                         r"maximum\s+marks|do\s+not\s+open\s+this|booklet\s+(?:no|series|code)", re.I)
_OPTION = re.compile(r"^\(?\s*([A-D]|[1-4])\s*\)\s*\S.{2,}|^([A-D])[.)]\s+\S.{2,}")
_STEM = re.compile(r"^(?:Q\.?\s*)?\d{1,3}\s*[.)]\s+\S.{10,}")
_KEY_PAIR = re.compile(r"(?<![\w.])(?:Q\.?\s*)?\d{1,3}\s*[-–.:)]?\s*\(?\s*[A-Da-d1-4]\s*\)?(?![\w])")
_SENTENCE = re.compile(r"\b(?:will|shall|would|be|is|are|published|available|displayed|website|candidates?)\b", re.I)
_SYL_HEAD = re.compile(r"\bsyllab(?:us|i)\b|\bcurriculum\b", re.I)
_UNIT_LINE = re.compile(r"^\s*unit\s*[-–:.]?\s*(?:[0-9]{1,2}|[IVXL]{1,6})\b", re.I)


def detect_document_type(heading: list[str], body: list[str]) -> dict:
    """Returns {"type", "strength": strong|moderate|None, "key_kind", "evidence": [..], "note"}."""
    head = "\n".join(heading)
    ev, note = [], None
    ak = None
    for ln in heading:   # a title line, not a sentence such as "the answer key will be published"
        m = _AK_TITLE.search(ln)
        if m and len(ln) <= len(m.group(0)) + 45 and not _SENTENCE.search(ln):
            ak = m
            break
    markers = sorted({m.group(0).lower() for m in _QP_MARKERS.finditer("\n".join(body))})
    options = sum(1 for ln in body if _OPTION.match(ln))
    stems = sum(1 for ln in body if _STEM.match(ln))
    key_lines = [ln for ln in body if _KEY_PAIR.search(ln) and not re.search(r"[A-Za-z]{4,}", ln)]
    key_pairs = sum(len(_KEY_PAIR.findall(ln)) for ln in key_lines)
    qp_structure = options >= 8 and stems >= 3
    syl = _SYL_HEAD.search(head)
    units = sum(1 for ln in body if _UNIT_LINE.match(ln))

    if ak:
        word = (ak.group(1) or ak.group(2) or "").lower()
        kind = KEY_FINAL if word in ("final", "official", "revised") else \
            KEY_PROVISIONAL if word in ("provisional", "model") else KEY_UNSPECIFIED
        if qp_structure or markers:
            return {"type": gc.UNIDENTIFIED, "strength": None, "key_kind": None,
                    "evidence": [f"answer-key title '{_snip(ak.group(0))}'",
                                 f"question-paper structure: {options} option lines, {stems} question stems"
                                 + (f", markers {markers}" if markers else "")],
                    "note": "heading says answer key but the document has question-paper structure"}
        ev.append(f"answer-key title '{_snip(ak.group(0))}' in heading")
        if key_pairs:
            ev.append(f"{key_pairs} question-answer pairs")
        return {"type": gc.ANSWER_KEY, "strength": "strong" if key_pairs >= 5 else "moderate",
                "key_kind": kind, "evidence": ev, "note": None}
    if markers or qp_structure:
        if markers:
            ev.append("question-paper markers: " + ", ".join(markers[:4]))
        if options or stems:
            ev.append(f"{stems} question stems, {options} option lines")
        strong = bool(markers) and (qp_structure or stems >= 1)
        if re.search(r"answer\s*key|key\s*answers?", "\n".join(body), re.I):
            note = "mentions 'answer key' in body text only; treated as question paper"
        return {"type": gc.QUESTION_PAPER, "strength": "strong" if strong else "moderate", "key_kind": None,
                "evidence": ev, "note": note}
    if syl:
        ev.append(f"syllabus heading '{_snip(syl.group(0))}'")
        if units:
            ev.append(f"{units} unit lines")
        return {"type": gc.SYLLABUS, "strength": "strong" if units else "moderate", "key_kind": None,
                "evidence": ev, "note": None}
    if key_pairs >= 20 and options < 4:
        return {"type": None, "strength": None, "key_kind": None,
                "evidence": [f"{key_pairs} question-answer pairs but no answer-key title"],
                "note": "looks like an answer table without a title; not classified as answer key"}
    return {"type": None, "strength": None, "key_kind": None, "evidence": [], "note": None}


_ROMAN = {"i": 1, "ii": 2, "iii": 3, "1": 1, "2": 2, "3": 3}
_PAPER_RX = re.compile(r"\bpaper\s*[-–—:.]?\s*(iii|ii|i|3|2|1)\b", re.I)
# common OCR misreads of roman numerals (l, |, 1 for I)
_PAPER_OCR_RX = re.compile(r"\bpaper\s*[-–—:.]?\s*([il1|]{1,3})(?![a-z0-9])", re.I)


def detect_paper(heading: list[str], full: str, ocr: bool) -> dict:
    found, ev = [], []
    for scope_name, text in (("heading", "\n".join(heading)), ("text", full)):
        for m in _PAPER_RX.finditer(text):
            found.append((scope_name, _ROMAN[m.group(1).lower()], m.group(0)))
        if ocr:
            for m in _PAPER_OCR_RX.finditer(text):
                tok = m.group(1).lower()
                if not re.fullmatch(r"i{1,3}|[123]", tok):
                    found.append((scope_name, len(tok), m.group(0) + " (OCR-normalised)"))
        if any(p != 1 for s, p, _ in found if s == scope_name):
            break  # heading evidence wins over body evidence
    papers = {p for _s, p, _t in found} - {1}   # Paper-I is the common paper, often mentioned in instructions
    ev = sorted({t for _s, p, t in found if p != 1})
    if not papers and any(s == "heading" and p == 1 for s, p, _t in found):
        # V1.12: a Paper-I booklet - "PAPER-I" in its own heading and no Paper-II/III anywhere
        return {"paper": 1, "evidence": sorted({t for s, p, t in found if p == 1 and s == "heading"}),
                "ambiguous": False}
    if len(papers) == 1:
        return {"paper": next(iter(papers)), "evidence": ev, "ambiguous": False}
    return {"paper": None, "evidence": ev, "ambiguous": len(papers) > 1}


def _subject_patterns():
    out = []
    for s in SUBJECTS:
        name = s["name"].replace("&", "and")
        words = [w for w in re.split(r"[\s/\-]+", name) if w]
        rx = r"[\s\-/&]+".join(re.escape(w).replace("and", "(?:and|&)") for w in words)
        rx = re.sub(r"Sciences$", "Sciences?", rx)
        generic = len(words) == 1   # single words (English, Law, History...) appear in ordinary text
        out.append((s["code"], s["name"], re.compile(rf"(?<![A-Za-z]){rx}(?![A-Za-z])", re.I), generic))
    return out


_SUBJECT_RX = _subject_patterns()
_CODE_RX = [re.compile(r"subject\s*(?:code)?\s*(?:no\.?)?\s*[:\-–]?\s*\(?\s*(\d{2})\b(?!\d)", re.I),
            re.compile(r"\bcode\s*(?:no\.?)?\s*[:\-–]\s*(\d{2})\b(?!\d)", re.I)]


def detect_subject(heading: list[str]) -> dict:
    hits, codes, ev = {}, [], []
    for ln in heading:
        for rx in _CODE_RX:
            for m in rx.finditer(ln):
                codes.append(m.group(1))
                ev.append(f"'{_snip(m.group(0))}'")
        for code, name, rx, generic in _SUBJECT_RX:
            m = rx.search(ln)
            if not m:
                continue
            tail = ln[m.end():]
            mcode = re.match(r"\s*[\(\[]\s*(\d{2})\s*[\)\]]", tail) or re.search(r"(?<!\d)(\d{2})\s*[-–:]\s*$", ln[:m.start()])
            ctx = re.search(r"subject", ln, re.I) or mcode
            short = len(ln) <= len(m.group(0)) + (25 if generic else 45)
            if generic and not (ctx or len(ln) <= len(m.group(0)) + 3):
                continue
            if not (short or ctx):
                continue
            hits.setdefault(code, (name, ln))
            if mcode:
                codes.append(mcode.group(1))
                ev.append(f"'{_snip(ln)}'")
    # a longer subject name containing a shorter one (e.g. Physical Education vs Education)
    for a in list(hits):
        for b in list(hits):
            if a != b and a in hits and b in hits and \
                    re.search(re.escape(hits[b][0].split()[-1]), hits[a][0], re.I) and len(hits[a][0]) > len(hits[b][0]) \
                    and hits[a][1] == hits[b][1]:
                hits.pop(b)
    names = sorted(hits)
    ev += [f"'{_snip(hits[c][1])}'" for c in names]
    code_set = set(codes)
    res = {"subject": None, "code": None, "code_explicit": None, "evidence": sorted(set(ev)), "ambiguous": False,
           "note": None}
    if len(code_set) > 1:
        res["ambiguous"], res["note"] = True, f"PDF text shows several subject codes {sorted(code_set)}"
    elif code_set:
        res["code_explicit"] = next(iter(code_set))
    if len(names) > 1:
        res["ambiguous"] = True
        res["note"] = (res["note"] + "; " if res["note"] else "") + \
            "several subject names in heading: " + ", ".join(hits[c][0] for c in names)
        return res
    if names:
        res["subject"], res["code"] = hits[names[0]][0], names[0]
        if res["code_explicit"] and res["code_explicit"] != names[0]:
            res["ambiguous"] = True
            res["note"] = (f"subject name '{hits[names[0]][0]}' (catalog code {names[0]}) but PDF shows code "
                           f"{res['code_explicit']}")
            res["code"] = None
    elif res["code_explicit"]:
        res["code"] = res["code_explicit"]
    return res


_MONTH_ALT = "|".join(sorted((k for k in gc.MONTHS if len(k) >= 3), key=len, reverse=True))
_SESSION_RX = re.compile(rf"(?<![a-z])({_MONTH_ALT})\.?[\s,.\-–/']*((?:19|20)\d{{2}})(?!\d)", re.I)
_YEAR_RX = re.compile(r"(?:gset|set|eligibility\s+test|examination|exam)\s*[-–:,]?\s*((?:19|20)\d{2})(?!\d)", re.I)


def detect_session(heading: list[str]) -> dict:
    text = "\n".join(heading)
    sess = []
    for m in _SESSION_RX.finditer(text):
        sess.append((gc.MONTHS[m.group(1).lower()], int(m.group(2)), m.group(0)))
    distinct = {(mo, y) for mo, y, _ in sess}
    if len(distinct) == 1:
        mo, y = next(iter(distinct))
        return {"month": mo, "year": y, "evidence": sorted({_snip(t) for *_x, t in sess}), "ambiguous": False}
    if len(distinct) > 1:
        return {"month": None, "year": None, "evidence": sorted({_snip(t) for *_x, t in sess}), "ambiguous": True}
    years = {int(m.group(1)) for m in _YEAR_RX.finditer(text)}
    if len(years) == 1:
        return {"month": None, "year": next(iter(years)), "evidence": [f"year {next(iter(years))} (no month)"],
                "ambiguous": False}
    return {"month": None, "year": None, "evidence": [], "ambiguous": len(years) > 1}


# --------------------------------------------------------------------------
# Combination
# --------------------------------------------------------------------------
OcrFn = Callable[[str], dict]


def classify_pdf(path, filename: Optional[str] = None, use_ocr: bool = True,
                 ocr_fn: Optional[OcrFn] = None, text_pages: Optional[list] = None) -> Classification:
    """Classify one PDF. `text_pages` / `ocr_fn` may be injected (tests, caching)."""
    filename = filename or os.path.basename(str(path))
    reasons = []
    if text_pages is None:
        try:
            text_pages = read_text_pages(path, CLASSIFY_PAGES)
        except Exception as e:
            text_pages = None
            reasons.append(f"PDF could not be read ({type(e).__name__})")
    pages = text_pages or []
    head_pages = pages[:2] if pages and _alnum(pages[0]) < MIN_TEXT_CHARS else pages[:1]
    text_source, ocr_info = ("pdf_text" if sum(_alnum(p) for p in head_pages) >= MIN_TEXT_CHARS else "none"), {}
    if text_source == "none" and text_pages is not None:
        if use_ocr:
            o = (ocr_fn or tesseract_ocr)(str(path))
            ocr_info = {"available": o.get("available"), "mean_confidence": o.get("mean_confidence"),
                        "error": o.get("error"), "pages_ocred": len(o.get("pages") or [])}
            if o.get("available") and sum(_alnum(p) for p in o.get("pages") or []) >= MIN_TEXT_CHARS:
                pages = list(o["pages"]) + pages[len(o["pages"]):]
                head_pages = pages[:2]
                text_source = "OCR"
            elif not o.get("available"):
                reasons.append(f"no text layer and OCR unavailable ({o.get('error')})")
            else:
                reasons.append("no text layer and OCR found no usable text")
        else:
            reasons.append("no text layer (OCR disabled for this run)")
    return combine(filename, pages, head_pages, text_source, ocr_info, reasons)


def classify_text(filename: str, text: Optional[str], text_source: str = "pdf_text",
                  ocr_confidence: Optional[float] = None) -> Classification:
    """Convenience for callers that already have text (one string = page 1)."""
    pages = [text] if text else []
    ocr = {"available": True, "mean_confidence": ocr_confidence} if text_source == "OCR" else {}
    src = text_source if text and _alnum(text) >= MIN_TEXT_CHARS else "none"
    return combine(filename, pages, pages[:1], src, ocr, [] if src != "none" else ["no usable PDF text"])


# V1.12: Hindi / Sanskrit / Gujarati headings -> the English words the detectors look for (classification only;
# stored text is never changed)
_INDIC_WORDS = [
    (r"उत्तर\s*-?\s*कुंजी|उत्तरकुंजी|आन्सर\s*की|જવાબ\s*ચાવી|ઉત્તર\s*ચાવી|આન્સર\s*કી", "answer key"),
    (r"अंतिम|अन्तिम|फाइनल|આખરી|અંતિમ|ફાઇનલ|ફાઈનલ", "final"),
    (r"अस्थायी|प्रोविजनल|अनंतिम|કામચલાઉ|પ્રોવિઝનલ|પ્રોવિઝનલ", "provisional"),
    (r"प्रश्न\s*-?\s*पुस्तिका|પ્રશ્ન\s*-?\s*પુસ્તિકા|प्रश्नपुस्तिका|પ્રશ્નપુસ્તિકા", "question booklet"),
    (r"अनुक्रमांक|રોલ\s*નં|બેઠક\s*(?:ક્રમાંક|નંબર)", "roll no"),
    (r"पाठ्यक्रम|पाठ्यचर्या|અભ્યાસક્રમ", "syllabus"),
    (r"प्रश्न\s*-?\s*पत्र|પ્રશ્ન\s*-?\s*પત્ર|પેપર|पेपर", "paper"),
    (r"हिन्दी|हिंदी|હિન્દી|હિંદી", "Hindi"), (r"ગુજરાતી|गुजराती", "Gujarati"), (r"संस्कृत|સંસ્કૃત", "Sanskrit"),
    (r"इकाई|એકમ", "unit"),
    (r"जनवरी|જાન્યુઆરી", "January"), (r"फ़रवरी|फरवरी|ફેબ્રુઆરી", "February"), (r"मार्च|માર્ચ", "March"),
    (r"अप्रैल|એપ્રિલ", "April"), (r"\bमई\b|\bમે\b", "May"), (r"जून|જૂન|જુન", "June"),
    (r"जुलाई|જુલાઈ|જુલાઇ", "July"), (r"अगस्त|ઓગસ્ટ|ઑગસ્ટ", "August"),
    (r"सितंबर|सितम्बर|સપ્ટેમ્બર", "September"), (r"अक्टूबर|अक्तूबर|ઓક્ટોબર|ઑક્ટોબર", "October"),
    (r"नवंबर|नवम्बर|નવેમ્બર", "November"), (r"दिसंबर|दिसम्बर|ડિસેમ્બર", "December"),
]
_INDIC_WORDS = [(re.compile(a), b) for a, b in _INDIC_WORDS]
_DIGITS = str.maketrans("०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯", "01234567890123456789")


def indic_to_english(text: str) -> str:
    if not text or not re.search(r"[\u0900-\u097F\u0A80-\u0AFF]", text):
        return text
    text = text.translate(_DIGITS)
    for rx, en in _INDIC_WORDS:
        text = rx.sub(f" {en} ", text)
    return text


def combine(filename, pages, head_pages, text_source, ocr_info, reasons) -> Classification:
    pages = [indic_to_english(p) for p in pages]
    head_pages = [indic_to_english(p) for p in head_pages]
    fi = gc.parse_filename(filename)
    r = Classification(filename=filename, text_source=text_source, ocr=ocr_info)
    r.reasons = list(reasons)
    ocr_weak = text_source == "OCR" and (ocr_info.get("mean_confidence") is None
                                         or ocr_info["mean_confidence"] < OCR_MIN_CONFIDENCE)
    ocr_factor = 1.0
    if text_source == "OCR":
        ocr_factor = min(1.0, (ocr_info.get("mean_confidence") or 0) / 100 + 0.1)
        if ocr_weak:
            r.reasons.append(f"OCR confidence {ocr_info.get('mean_confidence')} below {OCR_MIN_CONFIDENCE}: "
                             "content evidence treated as uncertain")

    has_content = text_source != "none"
    heading = [ln for p in head_pages for ln in _lines(p)][:HEADING_LINES] if has_content else []
    body = [ln for p in pages[:3] for ln in _lines(p)] if has_content else []
    full_head = "\n".join(head_pages) if has_content else ""

    dt = detect_document_type(heading, body) if has_content else {"type": None, "strength": None, "key_kind": None,
                                                                    "evidence": [], "note": None}
    pp = detect_paper(heading, full_head, text_source == "OCR") if has_content else {"paper": None, "evidence": [],
                                                                                       "ambiguous": False}
    sj = detect_subject(heading) if has_content else {"subject": None, "code": None, "evidence": [],
                                                       "ambiguous": False, "note": None}
    se = detect_session(heading) if has_content else {"month": None, "year": None, "evidence": [],
                                                       "ambiguous": False}
    tag = "OCR" if text_source == "OCR" else "pdf_text"
    if fi.duplicate_suffix:
        r.reasons.append(f"filename suffix '{fi.duplicate_suffix}' ignored (not evidence of paper or type)")
    for why in fi.reasons:
        r.reasons.append("filename: " + why)
    score, possible = 0.0, 0.0

    # ---- document type
    fn_type = fi.doc_type if fi.doc_type_source == "filename" and fi.doc_type in (gc.ANSWER_KEY, gc.SYLLABUS) else None
    ct_type = dt["type"] if dt["type"] != gc.UNIDENTIFIED else None
    r.sources["document_type"] = {"filename": fn_type or (gc.QUESTION_PAPER + " (default, not evidence)"
                                                          if fi.doc_type == gc.QUESTION_PAPER else None),
                                  tag: ct_type}
    r.snippets += [f"{tag}: {e}" for e in dt["evidence"]]
    if dt["note"]:
        r.reasons.append(dt["note"])
    if ct_type and fn_type and ct_type != fn_type:
        r.conflicts.append({"attribute": "document_type", "filename": fn_type, tag: ct_type})
        r.detected_document_type = gc.UNIDENTIFIED
    elif dt["type"] == gc.UNIDENTIFIED:
        r.detected_document_type = gc.UNIDENTIFIED          # content is ambiguous: never fall back to a guess
    elif ct_type:
        r.detected_document_type = ct_type
        w = W_DOC_STRONG if dt["strength"] == "strong" else W_DOC_MODERATE
        score += w * ocr_factor
        r.key_kind = dt["key_kind"]
    elif fn_type:
        r.detected_document_type = fn_type
        score += W_DOC_FILENAME
        r.reasons.append(f"document type {fn_type} from filename only; PDF content does not confirm it")
    elif fi.doc_type == gc.QUESTION_PAPER:
        r.detected_document_type = gc.QUESTION_PAPER
        r.reasons.append("document type not confirmed by PDF content (filename has no type marker)")
    else:
        r.detected_document_type = gc.UNIDENTIFIED
    possible += W_DOC_STRONG
    dtype = r.detected_document_type
    needs_paper = dtype in (gc.QUESTION_PAPER, gc.ANSWER_KEY)

    # ---- subject
    fn_code = fi.subject_code
    ct_code = None if sj["ambiguous"] else sj["code"]
    if ocr_weak:
        ct_code = None
    r.sources["subject_code"] = {"filename": fn_code, tag: sj["code"], "subject_name_in_pdf": sj["subject"]}
    r.snippets += [f"{tag}: subject {e}" for e in sj["evidence"]]
    if sj.get("note"):
        r.reasons.append(sj["note"])
    s, ok = _field(r, "subject_code", fn_code, ct_code, tag, ocr_factor)
    score += s
    r.detected_subject_code = ok
    r.detected_subject = (next((x["name"] for x in SUBJECTS if x["code"] == ok), None) if ok else None)
    possible += W_AGREE["subject"]

    # ---- session
    fn_sess = (fi.year, fi.month) if fi.year and fi.month else None
    ct_sess = (se["year"], se["month"]) if se["year"] and se["month"] and not ocr_weak else None
    r.sources["session"] = {"filename": fi.session, tag: _sess_label(se["year"], se["month"]) if se["year"] else None}
    r.snippets += [f"{tag}: session '{e}'" for e in se["evidence"]]
    if se["ambiguous"]:
        r.reasons.append("PDF text shows more than one session/year")
    if dtype != gc.SYLLABUS:
        possible += W_AGREE["session"]
        year_only = fn_sess and not ct_sess and se["year"] and not se["month"] and not ocr_weak
        if year_only and se["year"] != fn_sess[0]:
            r.conflicts.append({"attribute": "session", "filename": fi.session, tag: f"year {se['year']}"})
            val = None
        elif year_only:
            # year confirmed by PDF, month from filename only
            score += W_SINGLE["session"] + 0.05
            val = fn_sess
        else:
            s, val = _field(r, "session", fn_sess, ct_sess, tag, ocr_factor, label=lambda v: _sess_label(*v))
            score += s
        if val:
            r.year, r.month = val
            r.detected_session = _sess_label(*val)

    # ---- paper
    fn_paper = fi.paper if fi.paper in (1, 2, 3) else None
    ct_paper = pp["paper"]
    if pp["ambiguous"]:
        r.reasons.append("PDF text mentions both Paper-II and Paper-III")
    r.sources["paper"] = {"filename": PAPER_LABEL.get(fi.paper) if fi.paper else None,
                          tag: PAPER_LABEL.get(ct_paper) if ct_paper else None}
    r.snippets += [f"{tag}: '{e}'" for e in pp["evidence"]]
    if ocr_weak and ct_paper:
        r.reasons.append(f"OCR read {PAPER_LABEL[ct_paper]} but OCR is uncertain; not used")
        ct_paper = None
    if needs_paper:
        possible += W_AGREE["paper"]
        if fn_paper and ct_paper and fn_paper != ct_paper:
            r.conflicts.append({"attribute": "paper", "filename": PAPER_LABEL[fn_paper], tag: PAPER_LABEL[ct_paper]})
        elif fn_paper and ct_paper:
            r.detected_paper = PAPER_LABEL[fn_paper]
            score += W_AGREE["paper"] * (1 if tag == "pdf_text" else ocr_factor)
        elif fn_paper:
            r.detected_paper = PAPER_LABEL[fn_paper]
            score += W_SINGLE["paper"]
            r.reasons.append(f"{PAPER_LABEL[fn_paper]} from filename only; PDF content does not state the paper")
        elif ct_paper:
            r.suggestion = f"PDF text indicates {PAPER_LABEL[ct_paper]}; confirm before use"
            r.reasons.append(f"paper UNKNOWN: filename has no paper number, PDF text says {PAPER_LABEL[ct_paper]} "
                             "(single source, not auto-assigned)")
        else:
            r.reasons.append("paper UNKNOWN: neither filename nor PDF content states Paper-II/Paper-III")
        if pp["ambiguous"] and dtype == gc.ANSWER_KEY:
            r.conflicts.append({"attribute": "paper", "filename": PAPER_LABEL.get(fn_paper),
                                tag: "both Paper-II and Paper-III"})
            r.detected_paper = None

    for cf in r.conflicts:
        r.reasons.append(f"CONFLICT on {cf['attribute']}: " + ", ".join(f"{k}={v}" for k, v in cf.items()
                                                                       if k != "attribute"))

    # ---- method, score, decision
    used_fn = any(v.get("filename") for k, v in r.sources.items() if k != "document_type") or bool(fn_type)
    used_ct = has_content and (bool(ct_type) or bool(sj["code"]) or bool(se["year"]) or bool(pp["paper"]))
    r.classification_method = METHOD_COMBINED if used_fn and used_ct else \
        (METHOD_OCR if text_source == "OCR" else METHOD_TEXT) if used_ct else METHOD_FILENAME
    r.confidence_score = round(min(1.0, score / possible) if possible else 0.0, 2)
    if r.conflicts:
        r.confidence_score = min(r.confidence_score, 0.49)
    if r.key_kind == KEY_PROVISIONAL:
        r.reasons.append("provisional answer key: cannot be used to verify answers")

    gates = [bool(ct_type) and ct_type == dtype, dtype != gc.UNIDENTIFIED, not r.conflicts, not ocr_weak,
             r.confidence_score >= AUTO_THRESHOLD, r.key_kind != KEY_PROVISIONAL,
             bool(r.detected_subject_code)]
    if needs_paper:
        gates += [bool(fn_paper and ct_paper and fn_paper == ct_paper), bool(r.detected_session)]
    r.status = gc.OK if all(gates) else gc.REVIEW
    if r.status != gc.OK and not r.reasons:
        r.reasons.append(f"confidence {r.confidence_score} below auto-classification threshold {AUTO_THRESHOLD}")
    r.evidence_text = _evidence_text(r, fi)
    return r


def _sess_label(year, month):
    if year and month:
        return f"{gc.MONTH_NAMES[month]} {year}"
    return f"year {year}" if year else None


def _field(r: Classification, name, fn_val, ct_val, tag, ocr_factor, label=str):
    """Score one attribute; record conflicts. Returns (score, agreed-or-single value or None)."""
    if fn_val is not None and ct_val is not None:
        if fn_val != ct_val:
            r.conflicts.append({"attribute": name, "filename": label(fn_val), tag: label(ct_val)})
            return 0.0, None
        return W_AGREE[name if name != "subject_code" else "subject"] * (1 if tag == "pdf_text" else ocr_factor), fn_val
    key = name if name != "subject_code" else "subject"
    if fn_val is not None:
        return W_SINGLE[key], fn_val
    if ct_val is not None:
        return W_SINGLE[key] * (1 if tag == "pdf_text" else ocr_factor), ct_val
    return 0.0, None


def _evidence_text(r: Classification, fi: gc.FileInfo) -> str:
    parts = []
    fparts = [x for x in (fi.session, fi.paper_label, f"code {fi.subject_code}" if fi.subject_code else None) if x]
    parts.append(f"filename '{r.filename}': " + (", ".join(fparts) if fparts else "no usable metadata"))
    if r.text_source == "OCR":
        parts.append(f"OCR (mean confidence {r.ocr.get('mean_confidence')})")
    if r.snippets:
        parts.append("; ".join(r.snippets[:8]))
    elif r.text_source == "none":
        parts.append("no PDF text")
    if r.conflicts:
        parts.append("CONFLICTS: " + "; ".join(
            f"{c['attribute']}: " + " vs ".join(f"{k}={v}" for k, v in c.items() if k != "attribute")
            for c in r.conflicts))
    return " | ".join(parts)


def to_file_info(r: Classification) -> gc.FileInfo:
    """Bridge to the existing workbench model (gset_classifier.FileInfo)."""
    return gc.FileInfo(original_filename=r.filename, month=r.month, year=r.year, paper=r.paper_number,
                       subject_code=r.detected_subject_code, doc_type=r.detected_document_type, status=r.status,
                       reasons=list(r.reasons), doc_type_source=r.classification_method, suggestion=r.suggestion)
