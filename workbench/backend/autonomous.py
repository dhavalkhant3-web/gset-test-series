"""
GSET Workbench V1.10 - AUTONOMOUS MODE.

Pipeline steps that remove routine manual work while never inventing content:

* auto_resolve_classification - a file whose only open question is a value the PDF's own content
  states (e.g. no paper number in the filename, "PAPER-III" on the cover) is resolved from that
  content, unless another file already holds that slot. Logged; persists across re-checks.
* recover_and_resolve - for every failing question (incomplete, missing options, OCR uncertainty,
  missing question numbers): re-read the source PDF with independent methods (word-position rows,
  sorted text, column split, a second OCR pass at another resolution / segmentation mode), accept a
  reading only when it is complete and corroborated, then resolve duplicate question numbers
  (identical copies archived, Gujarati + English halves of one question merged), retry the official
  key match. Every method runs at most once per PDF and method version (bounded, cached).
* auto_map_syllabus - writes the syllabus unit when the matcher's evidence is strong (PROVISIONAL);
  retries unit extraction from the official syllabus PDF with the numbered-heading layout.
* auto_approve - approves records that pass AUTHORITATIVE VALIDATION: confirmed official question
  paper, text from the native text layer or two agreeing OCR readings, four distinct options, answer
  from the official FINAL key, unique numeric question number with both neighbours present, matched
  paper/key pair, paper-level key coverage >= 90 %, no figure dependence, no corrupted characters,
  no human rejection. Everything else stays REVIEW_REQUIRED with its reasons (exception report).
* integrity_check - SQLite integrity, orphans, and "no record lost" (questions + archive).

Human corrections always win: rows a human edited are never rewritten, a human-withdrawn approval
is never re-done automatically, manual file corrections are never re-classified.
"""
from __future__ import annotations

import json
import re
import uuid
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from typing import Optional

import gset_classifier as gc
import ocr_engine
import scan_layout
import workbench_core as core

AUTO_VERSION = "1.10.0"
RECOVERY_VERSION = "r12"   # V1.14.22: two-language pages: English only by OCR (second language from the review)
NATIVE_METHODS = ("text_rows", "text_sorted", "text_columns")
# independent OCR readings besides the first pass (psm 6 @ 300 dpi): (dpi, page-segmentation mode).
# Measured on real GSET scans: no single setting reads every page completely; two agreeing readings are needed.
OCR_ALT_SETTINGS = {"ocr_alt": (300, "4"), "ocr_alt2": (400, "4"), "ocr_alt3": (400, "6")}
MIN_KEY_COVERAGE = 0.90
MAX_OPTION_LEN = 400
_CORRUPT = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffd\ue000-\uf8ff]|\(cid:\d+\)|"
                      r"(?<=[\u0900-\u097F\u0A80-\u0AFF])[\u00A1-\u02FF]|[\u00A1-\u02FF](?=[\u0900-\u097F\u0A80-\u0AFF])")
_FIGURE = re.compile(r"\b(figure|fig\.|diagram|graph|picture|image|photograph|structure\s+shown|shown\s+(in|above|below))\b",
                     re.I)
_GUJ = re.compile(r"[઀-૿]")
_LAT = re.compile(r"[A-Za-z]")


# ----------------------------------------------------------------------------- helpers
def _norm(s) -> str:
    return re.sub(r"[\W_]+", " ", (s or "").lower()).strip()


def _sim(a, b) -> float:
    a, b = _norm(a), _norm(b)
    if not a and not b:
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def _complete(q) -> bool:
    return bool((q.get("question") or "").strip()) and all((q.get("option_" + k) or "").strip() for k in "abcd")


_EMBEDDED_QNO = re.compile(r"\s\d{1,3}\s*\.\s+[A-Z\u0A80-\u0AFF(]")
_EMBEDDED_OPT = re.compile(r"(?:^|\s)\(\s*(?:[A-Da-d]|[1-4])\s*\)\s")


_LIST_NO = re.compile(r"(?:^|\s)(\d{1,2})\s*[.)]\s+(?=[A-Z\u0A80-\u0AFF(])")
_CODE_TOK = re.compile(r"(?:[A-Da-d]|[1-9]|i{1,3}|iv|vi{0,3}|ix|x)")


def _numbered_list(text) -> bool:
    """V1.14.3: the embedded numbers are a list 1, 2, 3 ... (statements / List-II kept in the question), not
    the number of a following question glued to this one."""
    nums = [int(m.group(1)) for m in _LIST_NO.finditer(text)]
    return len(nums) >= 2 and nums == list(range(1, len(nums) + 1))


def _option_labels(o):
    """Labels referred to by a code-only option ('2, 1, 5, 3', 'A-1, B-3', 'i-a; ii-c', '1 – iv'), else None."""
    t = re.sub(r"[\s,;:.\-–—=>()&]+|\band\b|\bonly\b|\bboth\b|\ball\b|\bnone\b", " ", o or "", flags=re.I).strip()
    toks = t.split()
    if len(toks) < 2 or not all(_CODE_TOK.fullmatch(x) or re.fullmatch(r"[A-Da-d][1-9]|[1-9][A-Da-d]", x)
                                for x in toks):
        return None
    out = set()
    for x in toks:
        out |= {x} if _CODE_TOK.fullmatch(x) else set(re.findall(r"[1-9]|[A-Da-d]", x))
    return out


def missing_list_items(stem, opts) -> list:
    """V1.14.3: options such as '2, 1, 5, 3, 4, 6' or 'A-1, B-3, C-4, D-2' need the numbered / lettered items in
    the question text. Labels the stem does not contain (more than a quarter of them) are returned: the stem
    is incomplete (match columns not read) or belongs to another question. [] = fine or not such options."""
    labs = [_option_labels(o) for o in opts]
    if sum(x is not None for x in labs) < 3:
        return []
    refs = set().union(*[x for x in labs if x])

    def present(lab):
        e = re.escape(lab)
        return re.search(rf"(?:^|[\s(\[]){e}\s*[.)\]:]|\(\s*{e}\s*\)", stem or "",
                         0 if lab.isdigit() else re.I) is not None
    miss = sorted(x for x in refs if not present(x))
    return miss if len(miss) > 0.25 * len(refs) else []


def english_view(q) -> dict:
    """V1.14.22 (user decision 2026-12-12): in a two-language record the English part is checked by the
    automation; the Gujarati / Hindi part is not used from OCR at all - it is read from the official page in
    the review (reviewed_text/<code>.json, GU lines). So checks and agreement look at the English part."""
    stem = q.get("question") or ""
    lines = [ln for ln in stem.split("\n") if ln.strip()]
    if not (core.SECOND_LANGUAGE_FROM_REVIEW and len(lines) >= 2 and _IND_ANY.search(lines[-1])
            and re.search(r"[A-Za-z]{3}", lines[0])):
        return q
    en_lines = [ln for ln in lines if not (_IND_ANY.search(ln) and len(_IND_ANY.findall(ln)) >= len(re.findall(r"[A-Za-z]", ln)))]
    v = dict(q)
    v["question"] = "\n".join(en_lines).strip()
    for k in "abcd":
        o = q.get("option_" + k) or ""
        en, sep, ind = o.partition(" / ")
        v["option_" + k] = en.strip() if sep else ("" if _IND_ANY.search(o) and not re.search(r"[A-Za-z]{2}", o) else o)
    return v


def sanity_problems(q) -> list:
    """Signs that a reading glued two questions / columns together. Used for every recovered candidate
    and for every record before automatic approval."""
    q = english_view(q)
    out = []
    stem = q.get("question") or ""
    head = " " + stem.split("\n")[0][8:] if len(stem) > 8 else ""
    if _EMBEDDED_QNO.search(head) and not _numbered_list(head):
        out.append("question text contains another question number (two questions or columns merged)")
    miss = missing_list_items(stem, [q.get("option_" + k) or "" for k in "abcd"])
    if miss:
        out.append("options refer to list items that are not in the question text (" + ", ".join(miss[:6]) +
                   ") - question text incomplete or taken from another question")
    if _CORRUPT.search(" ".join(q.get(k) or "" for k in ("question", "option_a", "option_b", "option_c", "option_d"))):
        out.append("corrupted / unmapped characters in the text")
    if any((q.get("option_" + k) or "").rstrip().endswith("?") and len(q.get("option_" + k) or "") > 25 for k in "abcd"):
        out.append("an option ends with '?' (probably part of the question text)")
    if any(_EMBEDDED_OPT.search(q.get("option_" + k) or "") or _EMBEDDED_IND_OPT.search(q.get("option_" + k) or "")
           for k in "abcd"):
        out.append("an option contains another option marker (options or columns merged)")
    out += bilingual_problems(q)
    return out


# V1.14.19: an option marker misread inside Indic text ("(૦)" for "(C)", "(૩)" for "(B)", "(ક)")
_EMBEDDED_IND_OPT = re.compile(r"(?:^|\s)\(\s*[\u0966-\u096F\u0AE6-\u0AEF\u0900-\u097F\u0A80-\u0AFF]{1,2}\s*\)\s")
_IND_ANY = re.compile(r"[\u0900-\u097F\u0A80-\u0AFF]")


_FOOTER_WORDS = re.compile(r"(?i)\bpol\.?\s*sc|political\s+science\s*[-–—]\s*(?:i|॥)|\bscience\s*[-–—]\s*(?:i|॥)|"
                           r"\bp\.\s*t\.\s*o\b|\bpaper\s*[-–—]\s*i")
_IND_DIGITS = str.maketrans("०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯", "01234567890123456789")
# option texts that need no translation: list codes ("a, b and d", "i ii iv iii"), numbers
_NEUTRAL_WORDS = {"and", "only", "both", "none", "all"}
# a virama followed by a vowel sign ("ર્ી") does not occur in printed Gujarati / Hindi: OCR artefact
_BAD_SIGN = re.compile(r"[\u094D\u0ACD][\u093E-\u094C\u0ABE-\u0ACC\u0901-\u0903\u0A81-\u0A83]")
_LONE_IND_END = re.compile(r"\s[\u0905-\u0939\u0A85-\u0AB9](?![\u0900-\u0903\u093A-\u094F\u0A81-\u0A83\u0ABC-\u0ACD])"
                           r"[\s.,;:?!|'\"“”’-]*$")


def bilingual_complete(q) -> bool:
    """Question and all four options carry English and an Indic script (or a text that needs no
    translation, e.g. 'a, b and d'), and nothing in it looks like two columns matched wrongly."""
    stem = q.get("question") or ""
    lines = [ln for ln in stem.split("\n") if ln.strip()]
    return (len(lines) >= 2 and bool(re.search(r"[A-Za-z]{3}", lines[0])) and bool(_IND_ANY.search(lines[-1]))
            and not bilingual_problems(q))


def bilingual_problems(q) -> list:
    """V1.14.19: a record that carries two languages (English + Gujarati/Hindi) must carry both in the
    question AND in every option, and the Indic question must not hold option markers of its own: otherwise
    the two columns were matched wrongly (an option of one language under the wrong letter)."""
    stem = q.get("question") or ""
    lines = [ln for ln in stem.split("\n") if ln.strip()]
    if not (len(lines) >= 2 and re.search(r"[A-Za-z]{3}", lines[0]) and _IND_ANY.search(lines[-1])):
        return []
    out = []
    for k in "abcd":
        o = q.get("option_" + k) or ""
        en, _sep, ind = o.partition(" / ")
        if not ind and _IND_ANY.search(o) and re.search(r"[A-Za-z]{3}", o):
            continue                       # one text that is the same in both languages ("a, b and d")
        if not ind or not _IND_ANY.search(ind) and not re.search(r"\d", ind):
            words = re.findall(r"[A-Za-z]+", o)
            if not all(len(w) <= 3 or w.lower() in _NEUTRAL_WORDS for w in words):
                out.append("bilingual record: an option has only one language (columns matched wrongly?)")
                break
    if re.search(r"(?:^|\s)\([A-D]\)\s", lines[-1]) or re.search(r"(?:^|\s)\d{1,3}\s*\.\s+\S", lines[-1][4:]):
        out.append("bilingual record: the second-language question holds options or another question")
    # OCR noise in the Indic text: Latin letters that are not in the English text ("હેના Wloe ના" for
    # Hannah Arendt), or a lone Indic letter standing at the end of a field ("... પ્રોસેસ ર")
    pairs = [("\n".join(lines[:-1]), lines[-1])] + [((q.get("option_" + k) or "").partition(" / ")[0],
                                                    (q.get("option_" + k) or "").partition(" / ")[2]) for k in "abcd"]
    for en, ind in pairs:
        if _IND_ANY.search(en) or _FOOTER_WORDS.search(en) or _FOOTER_WORDS.search(ind):
            out.append("bilingual record: OCR noise in the second-language text")      # page footer / mixed script
            break
        if ind and sorted(re.findall(r"\d+", en)) != sorted(re.findall(r"\d+", ind.translate(_IND_DIGITS))):
            out.append("bilingual record: the numbers differ between the two languages")
            break
        known = {w.lower() for w in re.findall(r"[A-Za-z]+", en)}
        # an acronym is kept only when the English text has it too (USA, MBO); "રોબર્ટ MARL" is OCR noise
        latin = [w for w in re.findall(r"[A-Za-z]{2,}", ind) if w.lower() not in known]
        symbols = set(re.findall(r"[%$#@*^~<>{}\[\]\\]", ind)) - set(en)
        if latin or symbols or _LONE_IND_END.search(ind) or _BAD_SIGN.search(ind) or re.search(r'\d["”]', en):
            out.append("bilingual record: OCR noise in the second-language text")
            break
    return out


def _sane(q) -> bool:
    return _complete(q) and not sanity_problems(q)


def _agree(x, y, t_stem=0.90, t_opt=0.85) -> bool:
    x, y = english_view(x), english_view(y)
    return _sim(x["question"], y["question"]) >= t_stem and all(
        _sim(x["option_" + k], y["option_" + k]) >= t_opt for k in "abcd")


def _script(text) -> str:
    g, l = len(_GUJ.findall(text or "")), len(_LAT.findall(text or ""))
    if g > 2 * l and g >= 5:
        return "guj"
    if l > 2 * g and l >= 5:
        return "lat"
    return "mixed"


def _row_text(r) -> str:
    return " ".join((r[k] or "") for k in ("question", "option_a", "option_b", "option_c", "option_d"))


def _qp_docs(c, pid):
    return [dict(d) for d in c.execute(
        """SELECT d.stored_name, d.original_name, d.sha256 FROM documents d JOIN pdf_files f ON f.sha256=d.sha256
           WHERE d.paper_id=? AND d.kind='question' AND COALESCE(d.active,1)=1""", (pid,))]


def _workspaces(wb, code):
    return [w for w in wb.list_workspaces(code) if w["paper_type"] in core.PAPER_TYPES
            and core.SESSION_RE.match(w["exam_session"] or "")]


def _off(name):
    return {"skipped": True, "reason": "autonomous mode is off (review mode)", "blockers": []}


# ----------------------------------------------------------------------------- classification
def step_auto_resolve_classification(wb, code, name):
    if not wb.autonomous:
        return _off("auto_resolve_classification")
    resolved, left = [], []
    withdrawn = _recheck_auto_resolved(wb, code)
    with wb.connect() as c:
        files = [dict(r) for r in c.execute("SELECT * FROM pdf_files WHERE status=? AND COALESCE(manual_override,0)=0",
                                            (gc.REVIEW,))]
        taken = {(r["doc_type"], r["subject_code"], r["exam_session"], r["paper_type"]) for r in c.execute(
            "SELECT doc_type, subject_code, exam_session, paper_type FROM pdf_files WHERE status=? OR manual_override=1",
            (gc.OK,))}
    disk = wb._disk_files()
    with wb.connect() as c:
        allf = [dict(r) for r in c.execute("SELECT * FROM pdf_files")]
    allf = [x for x in allf if x["sha256"] in disk]
    by_name = {(x["original_name"] or "").lower(): x for x in allf}
    meta = {x["sha256"]: x for x in allf if x["status"] == gc.OK or x["manual_override"]}
    p3_sessions = set()
    for x in allf:
        fi = gc.parse_filename(x["original_name"] or "")
        if fi.paper == 3 and fi.session:
            p3_sessions.add((fi.session, fi.subject_code))
    files.sort(key=lambda x: (bool(gc.parse_filename(x["original_name"] or "").duplicate_suffix),
                              x["original_name"] or ""))      # question papers before their "(1)" keys
    done, left_by = set(), {}
    for f in files + files:          # second pass: papers that need a key resolved in the first pass
        if f["sha256"] in done or f["sha256"] not in disk or (code and f["subject_code"] not in (code, None)):
            continue
        try:
            ev = json.loads(f["evidence_json"] or "{}")
        except ValueError:
            ev = {}
        src = ev.get("sources", {})
        why = None
        if f["doc_type"] == gc.SYLLABUS:
            if ev.get("conflicts") or not f["subject_code"] or f["text_source"] != "pdf_text":
                left_by[f["sha256"]] = {"file": f["original_name"],
                                        "reason": "syllabus subject not determinable without conflict"}
                continue
            wb.backup("before_auto_classification_resolution")
            with wb.connect() as c:
                c.execute("""UPDATE pdf_files SET status=?, manual_override=1, override_source='AUTO_RESOLVED',
                             classification_source='auto_resolved', review_reason=?, updated_at=? WHERE sha256=?""",
                          (gc.OK, "Auto-resolved: official syllabus, subject from filename and content, no conflict",
                           core.now(), f["sha256"]))
                wb.audit(c, "AUTO", "resolve_classification", "pdf_file", f["sha256"],
                         {"file": f["original_name"], "doc_type": gc.SYLLABUS, "subject": f["subject_code"]})
            resolved.append({"file": f["original_name"], "doc_type": gc.SYLLABUS})
            done.add(f["sha256"])
            continue
        dtype, paper, session, subject, why, basis = _resolve_paper_or_key(f, ev, src, by_name, p3_sessions, meta)
        f["doc_type"], f["subject_code"] = dtype, subject
        if not why and (dtype, subject, session, paper) in taken:
            why = f"another confirmed {f['doc_type']} already exists for {session} {paper}"
        if why:
            left_by[f["sha256"]] = {"file": f["original_name"], "reason": why}
            continue
        month = gc.MONTH_NAMES.index(session.split()[0])
        wb.backup("before_auto_classification_resolution")
        with wb.connect() as c:
            c.execute("""UPDATE pdf_files SET doc_type=?, subject_code=?, paper_type=?, exam_session=?, year=?, month=?,
                         status=?, manual_override=1, override_source='AUTO_RESOLVED',
                         classification_source='auto_resolved', review_reason=?, updated_at=? WHERE sha256=?""",
                      (dtype, subject, paper, session, int(session.split()[1]), month, gc.OK,
                       f"Auto-resolved ({dtype}, {paper}, {session}): {basis}; no conflicting evidence",
                       core.now(), f["sha256"]))
            wb.audit(c, "AUTO", "resolve_classification", "pdf_file", f["sha256"],
                     {"file": f["original_name"], "doc_type": dtype, "paper_type": [f["paper_type"], paper],
                      "exam_session": [f["exam_session"], session], "basis": basis, "evidence": src})
        taken.add((dtype, subject, session, paper))
        meta[f["sha256"]] = dict(f, doc_type=dtype, subject_code=subject, paper_type=paper, exam_session=session,
                                 status=gc.OK)
        resolved.append({"file": f["original_name"], "doc_type": dtype, "paper_type": paper, "session": session,
                         "basis": basis})
        done.add(f["sha256"])
    left += [v for k, v in left_by.items() if k not in done]
    if resolved or withdrawn:
        wb.recheck(code or "00", name if code else "Unassigned", trigger="auto_classification_resolution")
    return {"resolved": resolved, "still_review_required": left, "auto_classification_withdrawn": withdrawn,
            "blockers": []}


def _recheck_auto_resolved(wb, code):
    """V1.14.5: an earlier AUTOMATIC paper decision that the evidence now contradicts goes back to review.
    A question paper whose filename has no paper number and whose cover reading disagrees with its answer key's own
    text, or an answer key whose own text disagrees with the paper it was given. Human decisions are never touched."""
    with wb.connect() as c:
        allf = [dict(r) for r in c.execute("SELECT * FROM pdf_files")]
    by_name = {(x["original_name"] or "").lower(): x for x in allf}
    out = []
    for f in allf:
        if f.get("override_source") != "AUTO_RESOLVED" or f["doc_type"] not in (gc.QUESTION_PAPER, gc.ANSWER_KEY) \
                or (code and f["subject_code"] not in (code, None)):
            continue
        name = f["original_name"] or ""
        fi = gc.parse_filename(name)
        if fi.paper is not None:
            continue
        try:
            src = json.loads(f["evidence_json"] or "{}").get("sources", {})
        except ValueError:
            src = {}
        own = _content_value(src, "paper")
        why = None
        if f["doc_type"] == gc.QUESTION_PAPER and not fi.duplicate_suffix:
            kp = _key_own_paper(name, by_name)
            if own in ("Paper-II", "Paper-III") and kp in ("Paper-II", "Paper-III") and own != kp:
                why = f"the cover was read as {own}, but its answer key states {kp} - not decided automatically"
        elif f["doc_type"] == gc.ANSWER_KEY and own in ("Paper-II", "Paper-III") and f["paper_type"] \
                and own != f["paper_type"]:
            why = f"the key's own text says {own}, but it was resolved as {f['paper_type']} - not decided automatically"
        if not why:
            continue
        wb.backup("before_auto_classification_withdrawal")
        with wb.connect() as c:
            c.execute("""UPDATE pdf_files SET status=?, manual_override=0, override_source=NULL, paper_type=NULL,
                         classification_source='auto_withdrawn', review_reason=?, updated_at=? WHERE sha256=?""",
                      (gc.REVIEW, why, core.now(), f["sha256"]))
            wb.audit(c, "AUTO", "auto_classification_withdrawn", "pdf_file", f["sha256"],
                     {"file": name, "paper_type": f["paper_type"], "reason": why})
        out.append({"file": name, "was": f["paper_type"], "reason": why})
    return out


_DUP = re.compile(r"\s*\(\d+\)(?=\.pdf$)", re.I)


def _key_sibling(name, by_name, meta):
    """The confirmed answer key '<name> (1).pdf' of a question paper '<name>.pdf', or None."""
    stem = re.sub(r"\.pdf$", "", name, flags=re.I)
    for n in (f"{stem} (1).pdf", f"{stem}(1).pdf", f"{stem} (2).pdf"):
        k = by_name.get(n.lower())
        if k and k["sha256"] in meta and meta[k["sha256"]]["doc_type"] == gc.ANSWER_KEY \
                and meta[k["sha256"]].get("paper_type") in ("Paper-II", "Paper-III"):
            return meta[k["sha256"]]
    return None


def _key_own_paper(name, by_name):
    """V1.14.5: what the '<name> (1).pdf' answer key's OWN text says about the paper (Paper-II / III), or None."""
    stem = re.sub(r"\.pdf$", "", name, flags=re.I)
    for n in (f"{stem} (1).pdf", f"{stem}(1).pdf", f"{stem} (2).pdf"):
        k = by_name.get(n.lower())
        if k:
            try:
                ev = json.loads(k.get("evidence_json") or "{}")
            except ValueError:
                ev = {}
            v = _content_value(ev.get("sources", {}), "paper")
            if v:
                return v
    return None


def _content_value(src, attr):
    """What the PDF's own text (text layer or OCR) says for an attribute, or None."""
    vals = [v for k, v in (src.get(attr) or {}).items() if k != "filename" and v]
    return vals[0] if len(vals) == 1 else None


def _resolve_paper_or_key(f, ev, src, by_name, p3_sessions, meta):
    """(doc_type, paper, session, subject, why-not or None, basis) for a QUESTION_PAPER / ANSWER_KEY in review.
    Every decision needs two independent signals; anything else stays an exception."""
    name = f["original_name"] or ""
    fi = gc.parse_filename(name)
    reason = f["review_reason"] or ""
    subject = f["subject_code"] or fi.subject_code
    session = f["exam_session"] or fi.session
    paper = f["paper_type"]
    dtype = f["doc_type"]
    sibling = by_name.get(_DUP.sub("", name).lower()) if fi.duplicate_suffix else None
    sib = meta.get(sibling["sha256"]) if sibling else None
    if ev.get("conflicts"):
        return dtype, paper, session, subject, "filename and PDF content disagree", ""
    if f["key_kind"] == "PROVISIONAL":
        return dtype, paper, session, subject, "provisional (not final) answer key", ""
    # 1) an answer table without a title + a same-named question paper => that paper's answer key
    if "answer table without a title" in reason and fi.duplicate_suffix:
        if not sibling:
            return dtype, paper, session, subject, "answer table, but no question paper with the same name", ""
        if not sib or sib["doc_type"] != gc.QUESTION_PAPER:
            return dtype, paper, session, subject, f"answer table; its paper {sibling['original_name']} is not confirmed", ""
        return (gc.ANSWER_KEY, sib["paper_type"], sib["exam_session"], sib["subject_code"], None,
                f"answer table in the PDF + question paper {sib['original_name']} of the same name")
    if dtype == gc.ANSWER_KEY and not paper and sib and sib["doc_type"] == gc.QUESTION_PAPER:
        own = _content_value(src, "paper")
        if own in ("Paper-II", "Paper-III") and own != sib["paper_type"]:
            # V1.14.5: Sept 2018 - the key's own text says Paper-II, its question paper was taken as Paper-III
            return dtype, paper, session, subject, (f"the key's own text says {own}, but its question paper "
                                                    f"{sib['original_name']} was resolved as {sib['paper_type']} - "
                                                    "not decided automatically"), ""
        return (gc.ANSWER_KEY, sib["paper_type"], sib["exam_session"], sib["subject_code"], None,
                f"answer key + question paper {sib['original_name']} of the same name")
    if dtype not in (gc.QUESTION_PAPER, gc.ANSWER_KEY) and "OCR confidence" in reason and not fi.duplicate_suffix:
        # V1.14.9 (Dec 2024: dec2404.pdf): the scan is too weak for its own cover to count, but its confirmed answer
        # key '<name> (1).pdf' states the paper, and the filename names the same session and subject. The key
        # coverage gate (90 %) still checks afterwards that paper and key really belong together.
        k = _key_sibling(name, by_name, meta)
        if k and fi.session and fi.subject_code and k["exam_session"] == fi.session \
                and k["subject_code"] == fi.subject_code:
            return (gc.QUESTION_PAPER, k["paper_type"], k["exam_session"], k["subject_code"], None,
                    f"its confirmed answer key {k['original_name']} states {k['paper_type']}; the filename names "
                    f"the same session and subject; the scan's own OCR was too weak to read the cover")
    if dtype not in (gc.QUESTION_PAPER, gc.ANSWER_KEY):
        return dtype, paper, session, subject, "document type not determinable from filename or content", ""
    if not subject:
        return dtype, paper, session, subject, "subject not determinable", ""
    if not session:
        cs = _content_value(src, "session")
        if cs and core.SESSION_RE.match(cs):
            session = cs
        else:
            return dtype, paper, session, subject, "exam session not stated in filename or content", ""
    basis = "values from filename and PDF content"
    if not paper:
        cp = _content_value(src, "paper")
        kp = _key_own_paper(name, by_name) if dtype == gc.QUESTION_PAPER and not fi.duplicate_suffix else None
        if cp in ("Paper-II", "Paper-III") and kp in ("Paper-II", "Paper-III") and kp != cp:
            return dtype, paper, session, subject, (f"the cover was read as {cp}, but its answer key states {kp} - "
                                                    "not decided automatically"), ""
        if cp in ("Paper-II", "Paper-III"):
            paper, basis = cp, f"the PDF's cover says {cp} (filename has no paper number)"
        elif cp == "Paper-I":
            return dtype, paper, session, subject, ("the cover reads Paper-I, but the filename (no 'p') follows the "
                                                    "Paper-II naming of this folder - not decided automatically"), ""
        elif fi.paper is None and (session, subject) in p3_sessions:
            paper, basis = "Paper-II", "filename without 'p' while the same session has a 'p3' (Paper-III) file"
        elif dtype == gc.QUESTION_PAPER and not fi.duplicate_suffix and _key_sibling(name, by_name, meta):
            k = _key_sibling(name, by_name, meta)
            if k["exam_session"] != session or k["subject_code"] != subject:
                return dtype, paper, session, subject, f"its answer key {k['original_name']} is for another session", ""
            paper = k["paper_type"]
            basis = f"its answer key {k['original_name']} (same name + '(1)') states {paper} in its own text"
        else:
            return dtype, paper, session, subject, "paper number not stated in filename or content", ""
    return dtype, paper, session, subject, None, basis


# ----------------------------------------------------------------------------- recovery
def _native_pages(path, method):
    if method == "text_rows":
        return core.pdf_rows(path)
    import fitz  # type: ignore
    out = []
    doc = fitz.open(str(path))
    try:
        for i in range(len(doc)):
            page = doc[i]
            try:
                if method == "text_sorted":
                    text = page.get_text("text", sort=True) or ""
                else:   # text_columns: left half then right half (two-column layouts)
                    mid = page.rect.width / 2
                    words = page.get_text("words") or []
                    cols = []
                    for side in (lambda w: w[2] <= mid + 2, lambda w: w[0] >= mid - 2 and w[2] > mid + 2):
                        ws = sorted([w for w in words if side(w)], key=lambda w: (round(w[1] / 3), w[0]))
                        lines, last = [], None
                        for w in ws:
                            key = (w[5], w[6]) if len(w) > 6 else round(w[1])
                            if key != last:
                                lines.append([])
                                last = key
                            lines[-1].append(w[4])
                        cols.append("\n".join(" ".join(x) for x in lines))
                    text = "\n".join(cols)
            finally:
                del page
            out.append((i + 1, text, 0))
    finally:
        doc.close()
    return out


def _slim(q):
    return {k: q[k] for k in ("qno", "question", "option_a", "option_b", "option_c", "option_d", "source_page",
                              "end_page")}


def _method_candidates(wb, c, pid, sha, path, method, pages_hint=None, subject=None):
    """Candidates of one re-read method; computed once per (pdf, method, version) and cached."""
    key = f"{sha}:{method}:{RECOVERY_VERSION}" + (":" + ",".join(map(str, pages_hint)) if pages_hint else "")
    row = c.execute("SELECT result_json FROM recovery_attempts WHERE key=?", (key,)).fetchone()
    if row:
        return json.loads(row[0] or "[]"), False
    cands, err = [], None
    try:
        if method in NATIVE_METHODS:
            cands = [_slim(q) for q in core.parse_candidates_from_pages(_native_pages(path, method))]
        elif method in OCR_ALT_SETTINGS:
            svc = wb.ocr_service()
            if svc.available and pages_hint:
                lang = wb.ocr_profile(subject)[0] if subject else None
                dpi, psm = OCR_ALT_SETTINGS[method]
                res = ocr_engine.ocr_pages_alt_cached(c, svc.cmd, path, sha, list(pages_hint), dpi=dpi, psm=psm,
                                                      lang=lang or svc.lang)
                pages = [(p, core.clean_ocr_text(r["text"] or ""), 0) for p, r in sorted(res.items())]
                cands = [_slim(q) for q in core.parse_candidates_from_pages(pages)]
    except Exception as e:   # unreadable page / OCR failure: recorded, never retried in a loop
        err = f"{type(e).__name__}: {e}"[:200]
    c.execute("INSERT OR REPLACE INTO recovery_attempts(key,paper_id,sha256,method,version,at,result_json) "
              "VALUES(?,?,?,?,?,?,?)", (key, pid, sha, method, RECOVERY_VERSION, core.now(), json.dumps(cands)))
    if err:
        wb.audit(c, "AUTO", "recovery_method_failed", "pdf_file", sha, {"method": method, "error": err})
    return cands, True


def _failing(r) -> bool:
    return (not r["approved"] and not r["human_edited"] and
            (r["incomplete"] or r["ocr_flag"] or not (r["question"] or "").strip()
             or any(not (r["option_" + k] or "").strip() for k in "abcd") or _one_language_only(r)
             or _stale_ocr_reading(r)))


def _stale_ocr_reading(r) -> bool:
    """V1.14.19: an OCR record (also one recovered by an earlier version) that fails today's sanity checks is
    read again, so a better reading of a newer version can replace it."""
    try:
        return (r["extraction_method"] or "").upper().startswith("OCR") and bool(sanity_problems(dict(r)))
    except (IndexError, KeyError):
        return False


def _one_language_only(r) -> bool:
    """V1.14.19: a subject printed in two languages (e.g. 'English & Gujarati') needs both in the record; a
    record with only one of them is re-read like an incomplete one (never filled in by us)."""
    try:
        code = r["subject_code"]
    except (IndexError, KeyError):
        return False
    medium = (core.GSET_SUBJECTS.get(str(code), {}) or {}).get("medium") or ""
    if "&" not in medium or core.SECOND_LANGUAGE_FROM_REVIEW:
        return False            # V1.14.22: the second language comes from the page review, not from OCR
    text = _row_text(r)
    ind = r"[\u0A80-\u0AFF]" if "Gujarati" in medium else r"[\u0900-\u097F]"
    return not (re.search(ind, text) and re.search(r"[A-Za-z]{3}", text))


def _tail_is_footer(tail: str) -> bool:
    """Noise read from a page footer / banner: mostly tiny tokens or subject-name fragments."""
    toks = tail.split()
    if not toks:
        return False
    bad = sum(1 for t in toks if len(re.sub(r"\W", "", t)) <= 2 or re.search(r"(?i)sci|life|paper|ence|p\.?t\.?o", t)
              or not re.search(r"[A-Za-z]", t))
    return bad * 2 > len(toks)


def _agree_ocr(x, y, last_on_page) -> Optional[dict]:
    """Agreement of two OCR readings -> the record to keep (fields as read, never trimmed by us), or None.
    On the last question of a page, one reading may carry footer noise after option D; the reading without
    it is kept."""
    if _agree(x, y):
        return _cleaner(x, y)
    if not last_on_page:
        return None
    if _sim(x["question"], y["question"]) < 0.90 or any(_sim(x["option_" + k], y["option_" + k]) < 0.85 for k in "abc"):
        return None
    nx, ny = _norm(x["option_d"]), _norm(y["option_d"])
    for long, short, keep in ((nx, ny, y), (ny, nx, x)):
        if short and long.startswith(short) and long != short and _tail_is_footer(long[len(short):]):
            return dict(_cleaner(x, y), option_d=keep["option_d"])
    return None


def _ocr_pair(by, methods, qno, lo, hi, last_on_page, near) -> Optional[dict]:
    cands = [(m, q) for m in methods if m in by for q in near(m, qno, lo, hi)]
    for i, (m1, x) in enumerate(cands):
        for m2, y in cands[i + 1:]:
            if m1 != m2:
                v = _agree_ocr(x, y, last_on_page)
                if v:
                    return v
    return None


def _junk(s) -> int:
    s = s or ""
    return len(re.findall(r"[|~_=©@{}¦]", s)) + len(re.findall(r"(?:^|\s)[^\sA-Za-z0-9\u0900-\u0AFF]{1,3}(?=\s|$)", s))


def _cleaner(x, y) -> dict:
    """Of two agreeing OCR readings, keep for every field the one with less scan noise."""
    out = dict(x)
    for k in ("question", "option_a", "option_b", "option_c", "option_d"):
        if _junk(y.get(k)) < _junk(x.get(k)):
            out[k] = y[k]
    return out


def _apply(wb, c, r, cand, method, note):
    new = {"question": cand["question"], "option_a": cand["option_a"], "option_b": cand["option_b"],
           "option_c": cand["option_c"], "option_d": cand["option_d"], "incomplete": 0, "ocr_flag": 0,
           "extraction_method": method, "recovery_method": note, "end_page": cand.get("end_page") or r["end_page"],
           "confidence": 0.8}
    before = {k: r[k] for k in new}
    c.execute("UPDATE questions SET " + ", ".join(f"{k}=?" for k in new) + ", review_note=? WHERE id=?",
              (*new.values(), f"Recovered automatically ({note}) from the official question-paper PDF.", r["id"]))
    wb.audit(c, "AUTO", "recover_question", "question", r["id"], {"method": note, "before": before, "after": new})


def _archive_from_non_papers(wb, pid) -> int:
    """Questions extracted from a file that is now known NOT to be a question paper (e.g. an untitled answer
    table first taken for a paper) are archived - never deleted - so they cannot block the real questions."""
    n = 0
    with wb.connect() as c:
        rows = c.execute("""SELECT q.* FROM questions q JOIN pdf_files f ON f.sha256=q.source_sha256
                            WHERE q.paper_id=? AND f.doc_type!=? AND q.approved=0
                            AND COALESCE(q.human_edited,0)=0""", (pid, gc.QUESTION_PAPER)).fetchall()
        for r in rows:
            _archive(wb, c, r, "source file is not a question paper (re-identified)", None)
            n += 1
    return n


def recover_workspace(wb, pid) -> dict:
    out = Counter()
    out["archived_from_non_papers"] = _archive_from_non_papers(wb, pid)
    key_rep = wb.reconcile_keys(pid, _backup=False)
    with wb.connect() as c:
        p = c.execute("SELECT * FROM papers WHERE id=?", (pid,)).fetchone()
        rows = c.execute("SELECT * FROM questions WHERE paper_id=?", (pid,)).fetchall()
        failing = [r for r in rows if _failing(r)]
        nums = {int(r["qno"]) for r in rows if str(r["qno"]).isdigit()}
        want = set(range(1, max(nums) + 1)) if nums else set()
        want |= {int(x) for x in key_rep.get("key_without_question", []) if str(x).isdigit()}
        missing = sorted(want - nums)
        out["failing_before"] = len(failing)
        out["missing_qnos_before"] = len(missing)
        for d in _qp_docs(c, pid):
            path = wb.uploads / d["stored_name"]
            if not path.exists():
                continue
            sha = d["sha256"]
            reads = {}
            for m in NATIVE_METHODS:
                reads[m], ran = _method_candidates(wb, c, pid, sha, path, m)
                out["methods_run"] += ran
            two_col = set()
            ocr_pages = sorted({r[0] for r in c.execute(
                "SELECT page FROM extraction_flags WHERE sha256=? AND kind='OCR_PAGE' AND page IS NOT NULL", (sha,))})
            if ocr_pages:
                pages, _conf, _still = wb._pages_with_ocr(path, sha, p["subject_code"])
                reads["ocr_first"] = [_slim(q) for q in core.parse_candidates_from_pages(
                    [x for x in pages if x[0] in set(ocr_pages)])]
                reads["ocr_alt"], ran = _method_candidates(wb, c, pid, sha, path, "ocr_alt", ocr_pages,
                                                           p["subject_code"])
                out["methods_run"] += ran
                # two-column scans: full-page readings interleave the columns - read each column on its own
                lang = wb.ocr_profile(p["subject_code"])[0] or wb.ocr_service().lang
                scan_layout.prefetch_structures(wb, c, path, sha, ocr_pages, lang)   # V1.14.2: parallel
                for pg in ocr_pages:
                    two, _lines = scan_layout.page_structure(wb, c, path, sha, pg, lang)
                    if two:
                        two_col.add(pg)
                # V1.14.20: two-language pages that the extraction already read column by column are two-column
                # pages too (their full-page readings interleave the languages and can never agree)
                two_col |= wb.column_read_pages(sha, ocr_pages, lang)
                stacked = wb.stacked_read_pages(sha, ocr_pages, lang)     # V1.14.21
                if two_col:
                    for name, psm in (("ocr_cols6", "6"), ("ocr_cols4", "4")):
                        key = f"{sha}:{name}:{RECOVERY_VERSION}:{','.join(map(str, sorted(two_col)))}"
                        cmd = wb.ocr_service().cmd
                        reads[name] = scan_layout.cached(c, key, lambda: [_slim(q) for q in core.parse_candidates_from_pages(
                            [(pg, core.clean_ocr_text(t), 0) for pg, t in
                             sorted(scan_layout.split_texts(cmd, path, sorted(two_col), lang, psm,
                                                            stacked).items())])])
                    out["two_column_scan_pages"] += len(two_col)
            by = {m: defaultdict(list) for m in reads}
            for m, cands in reads.items():
                for q in cands:
                    if _sane(q):                       # complete AND not glued to a neighbour
                        by[m][q["qno"]].append(q)

            last_q = {}
            for x in sorted((x for x in rows if str(x["qno"]).isdigit()), key=lambda x: int(x["qno"])):
                last_q[x["end_page"] or x["source_page"]] = x["qno"]

            def near(m, qno, lo, hi):
                return [q for q in by[m].get(qno, []) if lo - 1 <= q["source_page"] <= hi + 1]

            if not failing and not missing:
                continue
            for r in [x for x in failing if x["source_sha256"] == sha]:
                lo, hi = r["source_page"] or 1, r["end_page"] or r["source_page"] or 1
                if r["extraction_method"] == "OCR" or r["source_page"] in ocr_pages:
                    methods = ("ocr_cols6", "ocr_cols4") if r["source_page"] in two_col else \
                        ("ocr_first",) + tuple(OCR_ALT_SETTINGS)
                    if r["source_page"] not in two_col and not any(m in by for m in ("ocr_alt2", "ocr_alt3")) \
                            and not _ocr_pair(by, methods, r["qno"], lo, hi, last_q.get(r["source_page"]) == r["qno"],
                                              near):
                        # first two readings disagree: read the remaining pages of trouble with two more settings
                        trouble = sorted({x["source_page"] for x in failing if x["source_sha256"] == sha
                                          and x["source_page"] in ocr_pages} | {r["source_page"]})
                        for m in ("ocr_alt2", "ocr_alt3"):
                            cands, ran = _method_candidates(wb, c, pid, sha, path, m, trouble, p["subject_code"])
                            out["methods_run"] += ran
                            by[m] = defaultdict(list)
                            for q in cands:
                                if _sane(q):
                                    by[m][q["qno"]].append(q)
                    pick = _ocr_pair(by, methods, r["qno"], lo, hi, last_q.get(r["source_page"]) == r["qno"], near)
                    if pick:
                        _apply(wb, c, r, pick, "OCR_CONSENSUS", "two independent OCR readings agree")
                        out["recovered_ocr_consensus"] += 1
                    else:
                        out["unrecovered"] += 1
                    continue
                natives = [(m, q) for m in NATIVE_METHODS for q in near(m, r["qno"], lo, hi)]
                stem = (r["question"] or "").strip()
                if stem:
                    natives = [(m, q) for m, q in natives if _sim(stem, q["question"]) >= 0.6
                               or _norm(q["question"]).startswith(_norm(stem)[:30])]
                support = [(m, q, sum(_agree(q, q2) for m2, q2 in natives if m2 != m)) for m, q in natives]
                support.sort(key=lambda t: -t[2])
                if support and (stem or support[0][2] >= 1):
                    m, q, _n = support[0]
                    _apply(wb, c, r, q, f"pdf_{m}", f"native text layer re-read ({m})")
                    out["recovered_native"] += 1
                else:
                    out["unrecovered"] += 1
            # question numbers the first read missed completely
            for qno in list(missing):
                s = str(qno)
                natives = [(m, q) for m in NATIVE_METHODS for q in by[m].get(s, [])]
                pick, method = None, None
                if natives:
                    agree = [q for m, q in natives if any(_agree(q, q2) for m2, q2 in natives if m2 != m)]
                    pick, method = (agree or [natives[0][1]])[0], "pdf_text_recovered"
                elif ocr_pages:
                    if not any(m in by for m in ("ocr_alt2", "ocr_alt3")):
                        for m in ("ocr_alt2", "ocr_alt3"):     # numbers no reading found yet: two more settings
                            cands, ran = _method_candidates(wb, c, pid, sha, path, m, ocr_pages, p["subject_code"])
                            out["methods_run"] += ran
                            by[m] = defaultdict(list)
                            for q in cands:
                                if _sane(q):
                                    by[m][q["qno"]].append(q)
                    pool = [(m, q) for m in ("ocr_cols6", "ocr_cols4") if m in by for q in by[m].get(s, [])] + \
                        [(m, q) for m in ("ocr_first",) + tuple(OCR_ALT_SETTINGS) if m in by
                         for q in by[m].get(s, []) if q["source_page"] not in two_col]
                    for i, (m1, x) in enumerate(pool):
                        for m2, y in pool[i + 1:]:
                            if m1 != m2 and abs(x["source_page"] - y["source_page"]) <= 1 and \
                                    (m1.startswith("ocr_cols") == m2.startswith("ocr_cols")):
                                v = _agree_ocr(x, y, False)
                                if v:
                                    pick, method = v, "OCR_CONSENSUS"
                                    break
                        if pick:
                            break
                if not pick:
                    continue
                qid = core._stable_id(pid, sha, pick["source_page"], s, pick["question"][:40])
                if c.execute("SELECT 1 FROM questions WHERE id=?", (qid,)).fetchone():
                    continue
                c.execute("""INSERT INTO questions(id,paper_id,qno,question,option_a,option_b,option_c,option_d,
                             source_file,source_page,confidence,review_flag,review_note,approved,paper_type,
                             exam_session,subject_code,source_sha256,answer_status,ocr_flag,created_at,
                             extraction_method,end_page,incomplete,verification_status,recovery_method)
                             VALUES(?,?,?,?,?,?,?,?,?,?,0.8,1,?,0,?,?,?,?,'MISSING',0,?,?,?,0,'REVIEW_REQUIRED',?)""",
                          (qid, pid, s, pick["question"], pick["option_a"], pick["option_b"], pick["option_c"],
                           pick["option_d"], d["original_name"], pick["source_page"],
                           "Recovered automatically: question number missed by the first read.",
                           p["paper_type"], p["exam_session"], p["subject_code"], sha, core.now(), method,
                           pick.get("end_page"), "missing question number re-read"))
                wb.audit(c, "AUTO", "recover_missing_question", "question", qid, {"qno": s, "method": method})
                missing.remove(qno)
                out["missing_qnos_recovered"] += 1
        out["missing_qnos_after"] = len(missing)
    out["duplicates"] = resolve_duplicates(wb, pid)
    wb.reconcile_keys(pid, _backup=False)            # retry the official key match on the repaired set
    return dict(out)


def _archive(wb, c, row, reason, kept):
    c.execute("INSERT OR REPLACE INTO question_archive(id,question_id,paper_id,row_json,archived_at,reason,"
              "kept_question_id) VALUES(?,?,?,?,?,?,?)",
              (str(uuid.uuid4()), row["id"], row["paper_id"], json.dumps(dict(row), ensure_ascii=False, default=str),
               core.now(), reason, kept))
    c.execute("DELETE FROM questions WHERE id=?", (row["id"],))
    wb.audit(c, "AUTO", "archive_duplicate_question", "question", row["id"], {"reason": reason, "kept": kept})


def resolve_duplicates(wb, pid) -> dict:
    out = Counter()
    with wb.connect() as c:
        rows = c.execute("SELECT * FROM questions WHERE paper_id=?", (pid,)).fetchall()
        # V1.14.19: GSET questions are numbered from 1; a record numbered 0 is a misread list line ("c." -> "0.")
        for r in [r for r in rows if str(r["qno"]).strip() in ("0", "00") and not r["approved"]
                  and not r["human_edited"]]:
            _archive(wb, c, r, "numbered 0: a misread list line, not a GSET question number", None)
            out["archived_number_zero"] += 1
        rows = c.execute("SELECT * FROM questions WHERE paper_id=?", (pid,)).fetchall()
        groups = defaultdict(list)
        pending = []
        for r in rows:
            groups[str(r["qno"]).lstrip("0") or "0"].append(r)
        for qno, g in groups.items():
            if len(g) < 2:
                continue
            locked = [r for r in g if r["approved"] or r["human_edited"]]
            # 1) identical copies (re-extraction / repeated pages): keep one
            keep = (locked or sorted(g, key=lambda r: (-_complete(dict(r)), r["created_at"] or "", r["id"])))[0]
            same = [r for r in g if r["id"] != keep["id"] and not (r["approved"] or r["human_edited"])
                    and _sim(_row_text(r), _row_text(keep)) >= 0.97]
            # 2) an incomplete fragment of the kept complete question
            frag = [r for r in g if r["id"] != keep["id"] and r not in same and not (r["approved"] or r["human_edited"])
                    and _complete(dict(keep)) and not _complete(dict(r))
                    and _sim(r["question"], keep["question"]) >= 0.8]
            for r in same + frag:
                _archive(wb, c, r, "identical duplicate" if r in same else "incomplete fragment of the same question",
                         keep["id"])
                out["archived"] += 1
            rest = [r for r in g if r not in same and r not in frag]
            if len(rest) == 2 and not any(r["approved"] or r["human_edited"] for r in rest):
                a, b = rest
                sa, sb = _script(_row_text(a)), _script(_row_text(b))
                if {sa, sb} == {"lat", "guj"} and abs((a["source_page"] or 0) - (b["source_page"] or 0)) <= 1:
                    eng, guj = (a, b) if sa == "lat" else (b, a)
                    merged = {"question": f"{eng['question']}\n{guj['question']}".strip()}
                    for k in "abcd":
                        e, gj = (eng["option_" + k] or "").strip(), (guj["option_" + k] or "").strip()
                        merged["option_" + k] = e if _norm(e) == _norm(gj) or not gj else (f"{e} / {gj}" if e else "")
                    merged["incomplete"] = 0 if _complete(merged) else 1
                    c.execute("UPDATE questions SET question=?, option_a=?, option_b=?, option_c=?, option_d=?, "
                              "incomplete=?, recovery_method='bilingual merge' WHERE id=?",
                              (merged["question"], merged["option_a"], merged["option_b"], merged["option_c"],
                               merged["option_d"], merged["incomplete"], eng["id"]))
                    wb.audit(c, "AUTO", "merge_bilingual_question", "question", eng["id"],
                             {"merged_from": guj["id"], "qno": qno})
                    _archive(wb, c, guj, "Gujarati half merged into the English record", eng["id"])
                    out["bilingual_merged"] += 1
                    continue
            if len(rest) > 1:
                pending.append((qno, rest))
        # V1.14.1: a number that occurs more than once where only ONE record sits in the paper's question
        # sequence (between the pages of the nearest uniquely numbered questions before and after it): the
        # others are numbered lines elsewhere (statement lists, instruction lines) - archived, never deleted.
        unique = {}
        for r in c.execute("SELECT qno, source_page, end_page FROM questions WHERE paper_id=?", (pid,)).fetchall():
            if str(r["qno"]).isdigit():
                unique.setdefault(int(r["qno"]), []).append(r)
        unique = {n: v[0] for n, v in unique.items() if len(v) == 1}
        for qno, rest in pending:
            keep, why = _in_sequence(qno, rest, unique)
            if keep is None:
                out["unresolved_groups"] += 1
                continue
            for r in rest:
                if r["id"] != keep["id"]:
                    _archive(wb, c, r, why, keep["id"])
                    out["archived_out_of_sequence"] += 1
    return dict(out)


def _in_sequence(qno, rest, unique):
    """(record to keep, archive reason) or (None, None). Strict: same script, no locked record, exactly one
    record inside the page window of its unique neighbours - or, inside the window, exactly one complete
    record and only incomplete others."""
    if not str(qno).isdigit() or any(r["approved"] or r["human_edited"] for r in rest):
        return None, None
    if len({_script(_row_text(r)) for r in rest}) > 1:       # bilingual halves are not out-of-sequence copies
        # V1.14.19: ... unless exactly one record already holds BOTH languages completely and passes every
        # check (a column-wise reading); the others are fragments of an interleaved full-page reading
        whole = [r for r in rest if _sane(dict(r)) and bilingual_complete(dict(r))]
        if len(whole) == 1:
            return whole[0], "fragment of an interleaved two-language reading; the complete two-language record is kept"
        return None, None
    n = int(qno)
    lower = [k for k in unique if k < n]
    upper = [k for k in unique if k > n]
    if not lower and not upper:
        return None, None
    lo = (unique[max(lower)]["end_page"] or unique[max(lower)]["source_page"] or 0) if lower else 0
    hi = (unique[min(upper)]["source_page"] or 10 ** 6) if upper else 10 ** 6
    inside = [r for r in rest if r["source_page"] is not None and lo <= r["source_page"] <= hi]
    if len(inside) > 1:
        full = [r for r in inside if _complete(dict(r))]
        inside = full if len(full) == 1 else inside
    if len(inside) != 1:
        return None, None
    span = (f"Q{max(lower)}" if lower else "start") + "-" + (f"Q{min(upper)}" if upper else "end")
    return inside[0], (f"numbered line outside the question sequence (questions {span} are on pages "
                       f"{lo or 1}-{hi if hi < 10 ** 6 else 'end'}) or incomplete copy of the number")


def step_recover_and_resolve(wb, code):
    if not wb.autonomous:
        return _off("recover_and_resolve")
    wb.backup("before_autonomous_recovery")
    tot = Counter()
    for w in _workspaces(wb, code):
        r = recover_workspace(wb, w["id"])
        for k, v in r.items():
            if isinstance(v, dict):
                for k2, v2 in v.items():
                    tot[f"duplicates_{k2}"] += v2
            else:
                tot[k] += v
    tot["blockers"] = []
    return dict(tot)


# ----------------------------------------------------------------------------- syllabus
_NUM_HEAD = re.compile(r"^\s*(?:unit\s*)?(\d{1,2}|[IVX]{1,5})\s*[.):\-\u2013]\s*(.*)$", re.I)
_BARE_NUM = re.compile(r"^\s*(?:unit\s*)?(\d{1,2}|[IVX]{1,5})\s*[.):\-\u2013]?\s*$", re.I)


def _heading_text(t: str) -> str:
    t = re.sub(r"\s+", " ", t).strip().rstrip(":").strip()
    if not (4 <= len(t) <= 80) or not t[0].isalpha() or t.endswith((".", ",", ";")):
        return ""
    return t


def _title_words(t: str) -> set:
    return {w for w in re.findall(r"[a-z]{4,}", t.lower())}


def parse_numbered_units(pages) -> list:
    """V1.14.11: units headed '1. MOLECULES AND ...' or '4. Cell communication ...', also with the number on its
    own line ('1.' then the title on the next line, as PDF text extraction often gives it).

    Every subject: a heading is a short numbered line; the units are the longest run numbered 1, 2, 3 ... n in
    document order. A syllabus that first lists the unit names (contents) and then repeats them as section
    headings gives two such runs: the one with the text under its headings is used, and its names are the
    printed ones. Sub-lists numbered 1, 2 ... inside a unit form short runs of their own and are not units."""
    lines = []  # (page, text)
    for p, t, _i in pages:
        raw = [ln.strip() for ln in (t or "").splitlines()]
        raw = [x for x in raw if x]
        i = 0
        while i < len(raw):
            m = _BARE_NUM.match(raw[i])
            if m and i + 1 < len(raw) and not _NUM_HEAD.match(raw[i + 1]) and _heading_text(raw[i + 1]):
                lines.append((p, f"{m.group(1)}. {raw[i + 1]}"))
                i += 2
                continue
            lines.append((p, raw[i]))
            i += 1
    cands = []  # (line index, number, title)
    for k, (_p, s) in enumerate(lines):
        m = _NUM_HEAD.match(s)
        if not m:
            continue
        n = _unit_number(m.group(1))
        title = _heading_text(m.group(2))
        if n and title:
            cands.append((k, n, title))
    # every way of continuing a run is kept (a sub-list "1. 2." inside unit 2 must not swallow unit 3), at most
    # MAX_CHAINS runs; the best run is chosen below
    chains = []
    for c in cands:
        if c[1] == 1:
            chains.append([c])
            continue
        grown = [ch + [c] for ch in chains if ch[-1][1] == c[1] - 1]
        chains.extend(grown[:max(0, 5000 - len(chains))])
    if not chains:
        return []

    def body(ch):
        ends = [x[0] for x in ch[1:]] + [len(lines)]
        return [lines[a[0] + 1:e] for a, e in zip(ch, ends)]

    def score(ch):
        # a heading whose text holds the run's own headings again (the contents list above the sections)
        # is not a section
        own = [_title_words(x[2]) for x in ch]
        inside = 0
        for (k, _n, _t), e in zip(ch, [x[0] for x in ch[1:]] + [len(lines)]):
            for c in cands:
                if k < c[0] < e and any(len(_title_words(c[2]) & w) >= max(1, len(w) // 2) for w in own if w):
                    inside += 1
        return (len(ch), sum(len(" ".join(t for _p, t in b)) > 40 for b in body(ch)), -inside)

    best = max(chains, key=score)
    if len(best) < 2:
        return []
    out = []
    for (k, n, title), b in zip(best, body(best)):
        name = title.title() if sum(ch.isupper() for ch in title) >= 0.6 * sum(ch.isalpha() for ch in title) \
            else title
        out.append({"unit_no": str(n), "unit_name": name, "description": "\n".join(t for _p, t in b),
                    "page": lines[k][0]})
    return out


def _retry_syllabus_units(wb, c, code, replaced: Optional[set] = None) -> int:
    """Reads the units of syllabus PDFs that have none yet. V1.14.11: also reads again a syllabus whose
    automatically read units are not trustworthy (an older reader missed headings); the new units replace them
    only when they are trustworthy. Units a person edited are never replaced. Subject codes whose units were
    replaced are added to `replaced`."""
    added = 0
    for f in c.execute("SELECT * FROM pdf_files WHERE doc_type=? AND (? IS NULL OR subject_code=?)",
                       (gc.SYLLABUS, code, code)).fetchall():
        old = [dict(r) for r in c.execute("SELECT * FROM syllabus_units WHERE source_sha256=?", (f["sha256"],))]
        if old and (any(u["status"] != "AUTO_EXTRACTED" for u in old) or syllabus_units_trustworthy(old)[0]):
            continue
        path = wb.uploads / f["stored_name"]
        if not path.exists():
            continue
        try:
            pages, _conf, _still = wb._pages_with_ocr(path, f["sha256"], f["subject_code"])
        except Exception:
            continue
        units = core.parse_syllabus_units(pages) or parse_numbered_units(pages)
        if old:
            new_ok = syllabus_units_trustworthy(units)[0]
            same = [(u["unit_no"], u["unit_name"]) for u in units] == [(u["unit_no"], u["unit_name"]) for u in old]
            if not new_ok or same:
                continue
            c.execute("DELETE FROM syllabus_units WHERE source_sha256=?", (f["sha256"],))
            wb.audit(c, "AUTO", "syllabus_units_reread", "pdf_file", f["sha256"],
                     {"old_units": [u["unit_name"] for u in old], "new_units": [u["unit_name"] for u in units]})
            if replaced is not None:
                replaced.add(f["subject_code"])
        for i, u in enumerate(units):
            c.execute("""INSERT OR IGNORE INTO syllabus_units(id,paper_id,unit_name,description,subject_code,
                         source_sha256,source_page,unit_no,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                      (f"{f['sha256'][:16]}-u{i + 1}", None, u["unit_name"], u["description"], f["subject_code"],
                       f["sha256"], u["page"], u["unit_no"], "AUTO_EXTRACTED", core.now()))
            added += 1
        if units:
            wb.audit(c, "AUTO", "extract_syllabus_units_retry", "pdf_file", f["sha256"], {"units": len(units)})
    return added


_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50}


def _unit_number(v) -> Optional[int]:
    t = str(v or "").strip().upper().rstrip(".")
    if t.isdigit():
        return int(t)
    if t and all(ch in _ROMAN for ch in t):
        n = 0
        for i, ch in enumerate(t):
            val = _ROMAN[ch]
            n += -val if i + 1 < len(t) and _ROMAN[t[i + 1]] > val else val
        return n
    return None


MIN_SYLLABUS_UNITS = 5
MAX_UNIT_TEXT_RATIO = 4.0


def syllabus_units_trustworthy(units: list) -> tuple:
    """V1.14.10: (ok, reason). Questions are mapped automatically only to a syllabus whose units were read
    completely: at least 5 units, numbered 1..n without gaps, and no unit holding far more text than the others
    (a sign that the headings of the following units were missed and their text ran into it).
    Life Sciences, run 560658a5: only 3 headings read, so CRISPR and AIDS drugs landed in 'Ecological Principles'."""
    if len(units) < MIN_SYLLABUS_UNITS:
        return False, f"only {len(units)} syllabus unit(s) read (< {MIN_SYLLABUS_UNITS})"
    nums = sorted(n for n in (_unit_number(u.get("unit_no")) for u in units) if n is not None)
    if len(nums) != len(units) or nums != list(range(1, len(units) + 1)):
        return False, f"syllabus unit numbers are not 1..{len(units)} without gaps ({nums})"
    sizes = sorted(len(u.get("description") or "") for u in units)
    median = sizes[len(sizes) // 2]
    if median and sizes[-1] > MAX_UNIT_TEXT_RATIO * median:
        return False, "one syllabus unit holds far more text than the others (headings of other units missed)"
    return True, ""


def _withdraw_auto_mappings(wb, c, sc, why) -> int:
    """Automatic mappings of subject sc are taken back; human mappings are never touched."""
    n = 0
    for r in c.execute("""SELECT q.id, q.syllabus_unit FROM questions q JOIN papers p ON p.id=q.paper_id
                          WHERE p.subject_code=? AND q.syllabus_unit_source='AUTO_MAPPED'""", (sc,)).fetchall():
        c.execute("UPDATE questions SET syllabus_unit=NULL, syllabus_unit_source=NULL, "
                  "syllabus_status='PROVISIONAL' WHERE id=?", (r["id"],))
        wb.audit(c, "AUTO", "syllabus_mapping_withdrawn", "question", r["id"],
                 {"unit": r["syllabus_unit"], "reason": why})
        n += 1
    return n


def _withdraw_stale_auto_mappings(wb, c, code) -> int:
    import syllabus_mapper
    n = 0
    codes = [code] if code else [r[0] for r in c.execute(
        "SELECT DISTINCT subject_code FROM papers WHERE subject_code IS NOT NULL")]
    for sc in codes:
        rows = c.execute("""SELECT q.* FROM questions q JOIN papers p ON p.id=q.paper_id
                            WHERE p.subject_code=? AND q.syllabus_unit_source='AUTO_MAPPED'""", (sc,)).fetchall()
        if not rows:
            continue
        units = [dict(r) for r in c.execute(
            """SELECT u.id, u.unit_name, u.description, u.unit_no FROM syllabus_units u LEFT JOIN papers p
               ON p.id=u.paper_id WHERE COALESCE(u.subject_code, p.subject_code)=?""", (sc,))]
        idx = syllabus_mapper.SyllabusIndex(units)
        for q in rows:
            text = " ".join(q[k] or "" for k in ("question", "option_a", "option_b", "option_c", "option_d"))
            sg = idx.suggest(text)
            if sg["status"] == "PROVISIONAL" and (sg.get("best") or {}).get("unit_name") == q["syllabus_unit"]:
                continue
            c.execute("UPDATE questions SET syllabus_unit=NULL, syllabus_unit_source=NULL, "
                      "syllabus_status='PROVISIONAL' WHERE id=?", (q["id"],))
            wb.audit(c, "AUTO", "syllabus_mapping_withdrawn", "question", q["id"],
                     {"unit": q["syllabus_unit"], "reason": "current mapping rules no longer give this unit",
                      "now": sg["status"]})
            n += 1
    return n


def step_auto_map_syllabus(wb, code):
    if not wb.autonomous:
        return _off("auto_map_syllabus")
    replaced, withdrawn = set(), 0
    with wb.connect() as c:
        units_added = _retry_syllabus_units(wb, c, code, replaced)
        # mappings made from the replaced units are taken back and made again from the new units
        for sc in replaced:
            withdrawn += _withdraw_auto_mappings(wb, c, sc, "syllabus units read again")
    with wb.connect() as c:
        # V1.14.12: earlier automatic mappings that the current rules would not make again (stricter margin,
        # other units) are taken back; map_syllabus then gives those questions fresh suggestions
        stale = _withdraw_stale_auto_mappings(wb, c, code)
        withdrawn += stale
    if units_added or stale:
        wb.map_syllabus(code)
    mapped, untrusted = 0, {}
    with wb.connect() as c:
        codes = [code] if code else [r[0] for r in c.execute(
            "SELECT DISTINCT subject_code FROM papers WHERE subject_code IS NOT NULL")]
        for sc in codes:
            units = [dict(r) for r in c.execute(
                """SELECT u.unit_no, u.unit_name, u.description FROM syllabus_units u LEFT JOIN papers p
                   ON p.id=u.paper_id WHERE COALESCE(u.subject_code, p.subject_code)=?""", (sc,))]
            ok, why = syllabus_units_trustworthy(units)
            if not ok:
                untrusted[sc] = why
                withdrawn += _withdraw_auto_mappings(wb, c, sc, why)
                continue
            rows = c.execute("""SELECT q.id, q.syllabus_suggestion, q.syllabus_suggestion_unit_id,
                                q.syllabus_confidence FROM questions q JOIN papers p ON p.id=q.paper_id
                                WHERE q.syllabus_status='PROVISIONAL' AND COALESCE(q.syllabus_unit,'')=''
                                AND COALESCE(q.syllabus_suggestion,'')!='' AND p.subject_code=?""", (sc,)).fetchall()
            for r in rows:
                c.execute("UPDATE questions SET syllabus_unit=?, syllabus_unit_source='AUTO_MAPPED', "
                          "syllabus_status='AUTO_MAPPED' WHERE id=?", (r["syllabus_suggestion"], r["id"]))
                wb.audit(c, "AUTO", "map_syllabus_unit", "question", r["id"],
                         {"unit": r["syllabus_suggestion"], "unit_id": r["syllabus_suggestion_unit_id"],
                          "confidence": r["syllabus_confidence"]})
                mapped += 1
        left = c.execute("""SELECT COUNT(*) FROM questions q JOIN papers p ON p.id=q.paper_id
                            WHERE COALESCE(q.syllabus_unit,'')='' AND p.merged_into IS NULL
                            AND COALESCE(p.archived,0)=0""" + (" AND p.subject_code=?" if code else ""),
                         (code,) if code else ()).fetchone()[0]
    return {"syllabus_units_added_by_retry": units_added, "auto_mapped": mapped,
            "auto_mapping_withdrawn": withdrawn, "syllabus_not_trusted": untrusted,
            "not_mappable_from_official_syllabus": left, "blockers": []}


# ----------------------------------------------------------------------------- auto approval
def _paper_context(c, pid):
    rows = c.execute("SELECT qno, answer_status FROM questions WHERE paper_id=?", (pid,)).fetchall()
    nums = {int(r["qno"]) for r in rows if str(r["qno"]).isdigit()}
    keyed_nums = {int(r["qno"]) for r in rows if str(r["qno"]).isdigit()
                  and r["answer_status"] in core.OFFICIAL_KEY_STATUSES}
    # V1.13.1: the paper's real range is set by the official key. OCR junk numbers beyond it (Q83, Q380 in a
    # 50-question paper) and duplicate records must not lower the coverage nor fake a missing neighbour.
    real_max = max(keyed_nums) if keyed_nums else (max(nums) if nums else 0)
    in_range = {n for n in nums if 1 <= n <= real_max}
    coverage = len(keyed_nums & in_range) / len(in_range) if in_range else 0.0
    # cached independent native re-reads of this paper's question PDF(s) (from recover_and_resolve)
    reads = None
    shas = [d["sha256"] for d in _qp_docs(c, pid)]
    for sha in shas:
        for m in NATIVE_METHODS:
            row = c.execute("SELECT result_json FROM recovery_attempts WHERE key=?",
                            (f"{sha}:{m}:{RECOVERY_VERSION}",)).fetchone()
            if row:
                reads = reads if reads is not None else defaultdict(list)
                for q in json.loads(row[0] or "[]"):
                    if _sane(q):
                        reads[q["qno"]].append(q)
    return {"nums": nums, "max": real_max, "reads": reads, "coverage": coverage}


def auto_validation_reasons(wb, r, source_ok, dup, medium, pctx) -> list:
    """Why a record may NOT be approved automatically. [] = passes authoritative validation."""
    why = list(wb.clean_question_reasons(r, source_ok, dup, medium))
    if r["auto_approval_blocked"]:
        why.append("a human withdrew approval of this record")
    if r["answer_status"] != "OFFICIAL_KEY":
        why.append(f"answer status {r['answer_status']} (needs official FINAL key answer)")
    meth = r["extraction_method"] or ""
    if not (meth.startswith("pdf_") or meth == "OCR_CONSENSUS"):
        why.append(f"text source '{meth or 'unknown'}' is not the native text layer or an OCR consensus")
    q = (r["question"] or "").strip()
    if len(q) < 8 or len(q.split()) < 2:
        why.append("question text too short to be a complete question")
    opts = [(r["option_" + k] or "").strip() for k in "abcd"]
    if len({_norm(o) for o in opts if o}) < len([o for o in opts if o]):
        why.append("two options are identical (extraction doubt)")
    if any(len(o) > MAX_OPTION_LEN for o in opts):
        why.append("an option is unusually long (text of the next question may be merged)")
    if _CORRUPT.search(_row_text(r)):
        why.append("corrupted / unmapped characters in the text")
    why += sanity_problems(dict(r))
    if pctx.get("reads") is not None and meth == "pdf_text" and str(r["qno"]).isdigit():
        alts = [x for x in pctx["reads"].get(str(r["qno"]), [])
                if abs((x["source_page"] or 0) - (r["source_page"] or 0)) <= 1]
        if alts and not any(_agree(dict(r), x, 0.85, 0.80) for x in alts):
            why.append("an independent re-read of the PDF gives different text for this question")
    keys = r.keys() if hasattr(r, "keys") else r
    figs = json.loads(r["figures"] or "[]") if "figures" in keys and r["figures"] else []
    scanned_snapshot = meth == "OCR_CONSENSUS" and "question_image" in keys and r["question_image"]
    if meth == "OCR_CONSENSUS":
        if not scanned_snapshot:
            why.append("scanned question without a snapshot of the printed question")
        if medium and "English" == medium and re.search(r"[\u0900-\u097F\u0A80-\u0AFF]", _row_text(r)):
            why.append("OCR text contains letters of another script (misread symbol or formula)")
        if "math_level" in keys and r["math_level"] == "complex" and not scanned_snapshot:
            why.append("OCR could not read the notation and no snapshot exists")
    if _FIGURE.search(q) and not figs and not scanned_snapshot:   # a scan's snapshot contains its figure
        why.append("question refers to a figure/diagram that could not be located and cropped from the page")
    if "math_level" in keys and r["math_level"] == "complex" and not r["question_image"]:
        why.append("built-up formula without a question snapshot image")
    if str(r["qno"]).isdigit():
        n = int(r["qno"])
        if (n > 1 and n - 1 not in pctx["nums"]) or (n < pctx["max"] and n + 1 not in pctx["nums"]):
            why.append("a neighbouring question number is missing (question boundary uncertain)")
    if pctx["coverage"] < MIN_KEY_COVERAGE:
        why.append(f"official key matched only {pctx['coverage']:.0%} of this paper's questions "
                   f"(< {MIN_KEY_COVERAGE:.0%}: paper/key mismatch suspected)")
    return list(dict.fromkeys(why))


def step_auto_approve(wb, code):
    if not wb.autonomous:
        return _off("auto_approve")
    wb.backup("before_auto_approval")
    approved, held, reasons = 0, 0, Counter()
    with wb.connect() as c:
        rows = c.execute("""SELECT q.*, p.subject_code AS ws_code, p.exam_session AS ws_session,
                              p.paper_type AS ws_paper, p.pairing_status AS ws_pairing
                            FROM questions q JOIN papers p ON p.id=q.paper_id
                            WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0 AND q.approved=0""" +
                         (" AND p.subject_code=?" if code else ""), (code,) if code else ()).fetchall()
        allq = c.execute("SELECT paper_id, qno FROM questions").fetchall()
        dup = Counter((x["paper_id"], str(x["qno"]).lstrip("0")) for x in allq)
        gctx, pctx = {}, {}
        for r in rows:
            if r["ws_code"] not in gctx:
                gctx[r["ws_code"]] = wb._gate_context(c, r["ws_code"])
            if r["paper_id"] not in pctx:
                pctx[r["paper_id"]] = _paper_context(c, r["paper_id"])
            ok_src, medium = gctx[r["ws_code"]]
            why = auto_validation_reasons(wb, r, r["source_sha256"] in ok_src,
                                          dup[(r["paper_id"], str(r["qno"]).lstrip("0"))] > 1, medium,
                                          pctx[r["paper_id"]])
            if why:
                held += 1
                reasons.update(why)
                c.execute("UPDATE questions SET auto_validation_reasons=? WHERE id=?",
                          (json.dumps([x for x in why if x != "not approved by human reviewer"]), r["id"]))
                continue
            c.execute("""UPDATE questions SET approved=1, review_flag=0, answer_status='OFFICIAL_APPROVED',
                         approval_source='AUTO_VALIDATED', approved_at=?, review_note=? WHERE id=?""",
                      (core.now(), "Auto-approved: passed authoritative validation (official question paper, "
                                   "official FINAL key, complete record).", r["id"]))
            wb.audit(c, "AUTO", "auto_approve", "question", r["id"],
                     {"qno": r["qno"], "session": r["ws_session"], "paper": r["ws_paper"],
                      "answer": r["official_answer"], "text_source": r["extraction_method"],
                      "validator": AUTO_VERSION})
            approved += 1
        withdrawn = _recheck_auto_approved(wb, c, code, dup, gctx, pctx)
    return {"auto_approved": approved, "not_auto_approved": held, "auto_approval_withdrawn": withdrawn,
            "exception_reasons": dict(reasons.most_common()), "blockers": []}


def _recheck_auto_approved(wb, c, code, dup, gctx, pctx) -> int:
    """V1.14.3: records approved automatically by an EARLIER version are checked again with the current
    validation; one that fails now (e.g. a new check for options that refer to list items missing from the
    question text) loses its automatic approval and becomes an exception again. Human approvals and human
    edits are never touched. Every withdrawal is in the audit log."""
    rows = c.execute("""SELECT q.*, p.subject_code AS ws_code, p.exam_session AS ws_session,
                          p.paper_type AS ws_paper, p.pairing_status AS ws_pairing
                        FROM questions q JOIN papers p ON p.id=q.paper_id
                        WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0 AND q.approved=1
                        AND q.approval_source='AUTO_VALIDATED' AND COALESCE(q.human_edited,0)=0""" +
                     (" AND p.subject_code=?" if code else ""), (code,) if code else ()).fetchall()
    n = 0
    for r in rows:
        if r["ws_code"] not in gctx:
            gctx[r["ws_code"]] = wb._gate_context(c, r["ws_code"])
        if r["paper_id"] not in pctx:
            pctx[r["paper_id"]] = _paper_context(c, r["paper_id"])
        ok_src, medium = gctx[r["ws_code"]]
        x = dict(r)
        x.update(answer_status="OFFICIAL_KEY", approved=0, review_flag=1)   # judged as before its approval
        why = [w for w in auto_validation_reasons(wb, x, r["source_sha256"] in ok_src,
                                                  dup[(r["paper_id"], str(r["qno"]).lstrip("0"))] > 1, medium,
                                                  pctx[r["paper_id"]])
               if w not in ("not approved by human reviewer", "review flag set")]
        if not why:
            continue
        c.execute("""UPDATE questions SET approved=0, review_flag=1, answer_status='OFFICIAL_KEY', approval_source=NULL,
                     approved_at=NULL, auto_validation_reasons=?, review_note=? WHERE id=?""",
                  (json.dumps(why), "Automatic approval withdrawn by a stricter check: " + "; ".join(why), r["id"]))
        wb.audit(c, "AUTO", "auto_approval_withdrawn", "question", r["id"],
                 {"qno": r["qno"], "reasons": why, "validator": AUTO_VERSION})
        n += 1
    return n


# ----------------------------------------------------------------------------- integrity + report
def step_integrity_check(wb, code, steps):
    problems = []
    with wb.connect() as c:
        ic = c.execute("PRAGMA integrity_check").fetchone()[0]
        if ic != "ok":
            problems.append(f"SQLite integrity_check: {ic}")
        orphans = c.execute("SELECT COUNT(*) FROM questions WHERE paper_id NOT IN (SELECT id FROM papers)").fetchone()[0]
        if orphans:
            problems.append(f"{orphans} question(s) without a workspace")
        archived = c.execute("SELECT COUNT(*) FROM question_archive").fetchone()[0]
        live = c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        bad_ver = c.execute("""SELECT COUNT(*) FROM questions WHERE verification_status='VERIFIED' AND
                               (approved=0 OR answer_status NOT IN ('OFFICIAL_KEY','OFFICIAL_APPROVED'))""").fetchone()[0]
        if bad_ver:
            problems.append(f"{bad_ver} VERIFIED record(s) without approval or official key answer")
        archived_ids = {r[0] for r in c.execute("SELECT question_id FROM question_archive")}
        lost = 0
        for r in c.execute("SELECT DISTINCT entity_id FROM audit_log WHERE action='auto_approve'"):
            if r[0] not in archived_ids and not c.execute("SELECT 1 FROM questions WHERE id=?", (r[0],)).fetchone():
                lost += 1
        if lost:
            problems.append(f"{lost} audited question(s) missing from both questions and archive")
        manual_lost = c.execute("""SELECT COUNT(*) FROM pdf_files WHERE classification_source='manual'
                                   AND COALESCE(manual_override,0)=0""").fetchone()[0]
        if manual_lost:
            problems.append(f"{manual_lost} manual file correction(s) lost their override")
    return {"sqlite_integrity": ic, "questions": live, "archived_questions": archived,
            "problems": problems, "blockers": [f"integrity: {p}" for p in problems]}


_ESSAY = re.compile(r"\b(?:discuss|explain|describe|comment|differentiate|elaborate|write\s+(?:a\s+)?(?:short\s+)?notes?|"
                    r"in\s+\d+\s+words|justify|illustrate|give\s+an\s+account)\b", re.I)


def descriptive_papers(c, code=None) -> dict:
    """V1.14.3: {paper_id: (file, records)} of old descriptive (essay) papers - e.g. Paper-III before 2012:
    'answer in 500 words', no options. Strict: at most 1 in 10 records with four options (essay sub-parts
    "(a) (b)" can look like options), at least 5 records, at least half
    of them read like essay instructions, and no record was verified."""
    out = {}
    rows = c.execute("""SELECT q.paper_id, q.source_file, q.question, q.option_a, q.option_b, q.option_c, q.option_d,
                               q.verification_status FROM questions q JOIN papers p ON p.id=q.paper_id
                        WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0""" +
                     (" AND p.subject_code=?" if code else ""), (code,) if code else ()).fetchall()
    by = defaultdict(list)
    for r in rows:
        by[r["paper_id"]].append(r)
    for pid, g in by.items():
        full = sum(1 for r in g if all((r["option_" + k] or "").strip() for k in "abcd"))
        if len(g) >= 5 and full <= 0.1 * len(g) \
                and not any(r["verification_status"] == "VERIFIED" for r in g) \
                and sum(1 for r in g if _ESSAY.search(r["question"] or "")) >= 0.5 * len(g):
            out[pid] = (g[0]["source_file"], len(g))
    return out


def exceptions(wb, code) -> dict:
    """Everything the system could NOT resolve from authoritative sources, with reasons."""
    out = {"files": [], "questions": []}
    with wb.connect() as c:
        disk = wb._disk_files()
        for f in c.execute("SELECT * FROM pdf_files WHERE status!=? AND COALESCE(manual_override,0)=0", (gc.OK,)):
            if f["sha256"] in disk and (not code or f["subject_code"] in (code, None)):
                out["files"].append({"file": f["original_name"], "doc_type": f["doc_type"],
                                     "reason": f["review_reason"]})
        descriptive = descriptive_papers(c, code)
        for pid, (fname, n) in descriptive.items():
            out["files"].append({"file": fname, "doc_type": "DESCRIPTIVE_PAPER",
                                 "reason": f"descriptive (essay) paper - no multiple-choice options, no MCQ answer key; "
                                           f"not usable for the app ({n} numbered essay questions not counted as "
                                           "question exceptions)"})
        for r in c.execute("""SELECT q.id, q.qno, q.source_file, q.source_page, q.verification_reasons,
                                q.auto_validation_reasons, q.paper_id,
                                p.exam_session, p.paper_type FROM questions q JOIN papers p ON p.id=q.paper_id
                              WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0
                              AND COALESCE(q.verification_status,'')!='VERIFIED'""" +
                           (" AND p.subject_code=?" if code else ""), (code,) if code else ()):
            if r["paper_id"] in descriptive:
                continue
            out["questions"].append({"id": r["id"], "session": r["exam_session"], "paper": r["paper_type"],
                                     "qno": r["qno"], "source": f"{r['source_file']} p.{r['source_page']}",
                                     "reasons": [x for x in json.loads(r["auto_validation_reasons"] or "[]")
                                                 or json.loads(r["verification_reasons"] or "[]")
                                                 if x not in ("not approved by human reviewer", "review flag set")]
                                     or ["not approved (review mode)"]})
    return out


def summary(wb, code, steps) -> dict:
    g = lambda s: (steps.get(s) or {}).get("result") or {}
    with wb.connect() as c:
        where = " AND p.subject_code=?" if code else ""
        args = (code,) if code else ()
        cnt = lambda extra: c.execute("SELECT COUNT(*) FROM questions q JOIN papers p ON p.id=q.paper_id WHERE "
                                      "p.merged_into IS NULL AND COALESCE(p.archived,0)=0" + where + extra,
                                      args).fetchone()[0]
        res = {"mode": "AUTONOMOUS" if wb.autonomous else "REVIEW",
               "questions_total": cnt(""), "verified": cnt(" AND q.verification_status='VERIFIED'"),
               "auto_approved": cnt(" AND q.approval_source='AUTO_VALIDATED'"),
               "human_approved": cnt(" AND q.approved=1 AND COALESCE(q.approval_source,'HUMAN') LIKE 'HUMAN%'"),
               "recovered": cnt(" AND COALESCE(q.recovery_method,'')!=''"),
               "verified_from_ocr": cnt(" AND q.verification_status='VERIFIED' AND q.extraction_method LIKE 'OCR%'"),
               "syllabus_auto_mapped": cnt(" AND q.syllabus_unit_source='AUTO_MAPPED'"),
               "syllabus_unmapped": cnt(" AND COALESCE(q.syllabus_unit,'')=''"),
               "syllabus_not_trusted": g("auto_map_syllabus").get("syllabus_not_trusted") or {},
               "archived_duplicates": c.execute("SELECT COUNT(*) FROM question_archive").fetchone()[0],
               "audit_entries": c.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]}
    ex = exceptions(wb, code)
    res["exceptions"] = {"files": len(ex["files"]), "questions": len(ex["questions"]),
                         "question_reasons": dict(Counter(x for q in ex["questions"] for x in q["reasons"][:1])
                                                  .most_common())}
    with wb.connect() as c:
        res["classification_auto_resolved"] = c.execute(
            "SELECT COUNT(*) FROM pdf_files WHERE override_source='AUTO_RESOLVED'").fetchone()[0]
    res["integrity"] = {k: g("integrity_check").get(k) for k in ("sqlite_integrity", "problems")}
    wb.write_export(f"exceptions_{code or 'ALL'}.json", ex)
    return res


def write_markdown_report(wb, code, res) -> str:
    rep = res["report"]
    a = rep.get("autonomous", {})
    q = rep["questions"]
    lines = [f"# GSET autonomous processing report - subject {code or 'ALL'}", "",
             f"Status: **{res['status']}**  ·  run {res['run_id'][:8]}  ·  mode {a.get('mode')}", "",
             "| Item | Count |", "|---|---:|",
             f"| PDFs (unique) | {rep['pdfs'].get('unique')} |",
             f"| PDFs auto-classified | {rep['pdfs'].get('auto_classified')} |",
             f"| Classification auto-resolved from content | {a.get('classification_auto_resolved')} |",
             f"| Questions extracted | {q['questions_extracted']} |",
             f"| Questions recovered automatically | {a.get('recovered')} |",
             f"| Duplicate records archived/merged | {a.get('archived_duplicates')} |",
             f"| Official-key matched | {q['official_key_matched']} |",
             f"| Auto-approved (authoritative validation) | {a.get('auto_approved')} |",
             f"| Human-approved | {a.get('human_approved')} |",
             f"| **VERIFIED and exported** | **{a.get('verified')}** |",
             f"| of which read by OCR (scanned / legacy-font pages) | {a.get('verified_from_ocr')} |",
             f"| Syllabus auto-mapped | {a.get('syllabus_auto_mapped')} |",
             f"| Exceptions: files | {a.get('exceptions', {}).get('files')} |",
             f"| Exceptions: questions | {a.get('exceptions', {}).get('questions')} |", "",
             "## Why the remaining questions were not verified", ""]
    for r, n in (a.get("exceptions", {}).get("question_reasons") or {}).items():
        lines.append(f"* {n} - {r}")
    for sc, why in (a.get("syllabus_not_trusted") or {}).items():
        lines.append(f"* Syllabus of subject {sc} NOT used for automatic mapping: {why} - questions stay unmapped")
    lines += ["", "## Pipeline steps", ""]
    for s, v in res["steps"].items():
        lines.append(f"* {s}: {v.get('status')} ({v.get('seconds')} s)")
    for b in rep.get("blockers", []):
        lines.append(f"* BLOCKER [{b['step']}]: {b['blocker']}")
    lines += ["", f"Integrity: {a.get('integrity')}", "",
              f"Full exception list: exceptions_{code or 'ALL'}.json · verified exports: gset_*_verified.json"]
    text = "\n".join(lines) + "\n"
    (wb.exports / f"autonomous_report_{code or 'ALL'}.md").write_text(text, encoding="utf-8")
    return text
