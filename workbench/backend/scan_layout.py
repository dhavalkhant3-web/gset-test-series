"""
GSET Workbench V1.12 - layout of SCANNED pages (no text layer), from Tesseract word boxes.

* is_two_column: words form two blocks with an empty gutter in the middle (almost no line crosses it).
* column_text: OCR of the left and right half separately (reading order: left column, then right column),
  so a two-column scan is not read line-by-line across both columns.
* question_starts: where each question number sits (in PDF points), used to cut a snapshot of a scanned
  question - including its figure - from the page image.
Every result is cached in `recovery_attempts` (one Tesseract run per page and purpose, ever).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from typing import Optional

import ocr_engine

DPI = 300
LAYOUT_VERSION = "l4"
_QNO = re.compile(r"^(?:Q\.?)?([0-9०-९૦-૯]{1,3})[.):।]$|^(?:Q\.?)?([0-9०-९૦-૯]{1,3})[.):।]\S")
_DIG = str.maketrans("०१२३४५६७८९૦૧૨૩૪૫૬૭૮૯", "01234567890123456789")


def _render(path, page_no, clip=None) -> tuple:
    import fitz  # type: ignore
    doc = fitz.open(str(path))
    try:
        page = doc[page_no - 1]
        pix = page.get_pixmap(dpi=DPI, clip=clip)
        pix.set_dpi(DPI, DPI)
        fd, png = tempfile.mkstemp(suffix=".png", prefix="gset_lay_")
        os.close(fd)
        pix.save(png)
        size = (page.rect.width, page.rect.height)
        del pix, page
    finally:
        doc.close()
    return png, size


def words(cmd, path, page_no, lang, psm="3", clip=None) -> dict:
    """{"W", "H" (points), "words": [[x0, y0, x1, y1, text, line_key], ...]} - coordinates in PDF points
    (of the whole page, also when only a clip of it is OCRed)."""
    png, (W, H) = _render(path, page_no, clip)
    ox, oy = (clip.x0, clip.y0) if clip is not None else (0.0, 0.0)
    try:
        env = dict(os.environ, OMP_THREAD_LIMIT="1")
        p = subprocess.run([cmd, png, "stdout", "-l", lang, "--psm", psm, "tsv"], capture_output=True, text=True,
                           timeout=300, encoding="utf-8", errors="replace", env=env)
    finally:
        os.unlink(png)
    k = 72.0 / DPI
    out = []
    for row in p.stdout.splitlines()[1:]:
        c = row.split("\t")
        if len(c) < 12 or not c[11].strip():
            continue
        try:
            x, y, w, h = (int(c[6]), int(c[7]), int(c[8]), int(c[9]))
        except ValueError:
            continue
        out.append([ox + x * k, oy + y * k, ox + (x + w) * k, oy + (y + h) * k, c[11],
                    f"{int(ox)}.{c[2]}.{c[3]}.{c[4]}"])
    return {"W": W, "H": H, "words": out}


def _lines(lay) -> list:
    lines = {}
    for w in lay["words"]:
        lines.setdefault(w[5], []).append(w)
    return [sorted(v, key=lambda w: w[0]) for v in lines.values()]


def is_two_column(lay) -> bool:
    W = lay["W"]
    mid = W / 2
    lines = _lines(lay)
    if len(lines) < 8:
        return False
    crossing = sum(1 for ln in lines if ln[0][0] < mid - 8 and ln[-1][2] > mid + 8)
    left = sum(1 for w in lay["words"] if w[2] <= mid + 4)
    right = sum(1 for w in lay["words"] if w[0] >= mid - 4)
    n = len(lay["words"])
    return crossing <= 0.1 * len(lines) and left >= 0.25 * n and right >= 0.25 * n


def column_text(cmd, path, page_no, lang, psm) -> str:
    """Left half then right half, each OCRed on its own."""
    import fitz  # type: ignore
    doc = fitz.open(str(path))
    try:
        r = doc[page_no - 1].rect
    finally:
        doc.close()
    parts = []
    for clip in (fitz.Rect(0, 0, r.width / 2, r.height), fitz.Rect(r.width / 2, 0, r.width, r.height)):
        png, _ = _render(path, page_no, clip)
        try:
            text = ocr_engine._run_tesseract(cmd, png, lang, psm)["text"]
            # V1.14.19: bilingual scans (English column + Gujarati/Hindi column): an Indic+English model reads
            # English letters as Indic digits ("(B)" -> "(૩)"). A column that is plainly Latin is read once more
            # with English alone; the Indic column keeps the combined model.
            if "+" in lang and "eng" in lang.split("+") and latin_column(text):
                text = ocr_engine._run_tesseract(cmd, png, "eng", psm)["text"]
            elif "+" in lang and _english_only():
                text = ""       # V1.14.22: the Indic column is read by the reviewer from the page, not by OCR
            elif "+" in lang:
                if ocr_engine.best_available(lang):          # V1.14.20: Indic column with the best models
                    best = ocr_engine.run_best(cmd, png, lang, psm)["text"]
                    text = best if best.strip() else text
                text = repair_option_markers(text)
            parts.append(text)
        finally:
            os.unlink(png)
    if len(parts) == 2 and "+" in lang and not _english_only():
        lat = [i for i in (0, 1) if latin_column(parts[i])]
        if len(lat) == 1:
            i = lat[0]
            parts[1 - i] = align_indic_column(parts[i], parts[1 - i])
    return "\n".join(parts)


_QLINE = re.compile(r"^\s*([0-9૦-૯]{1,3})\s*[.)]\s+\S")
_LABEL_START = re.compile(r"^\s*\(?((?:[a-h]|i{1,3}|iv|vi{0,3}|ix|x))[.)]\s+\S", re.I)
_IND_LABEL = re.compile(r"^(\s*\(?)([^\s.()]{1,3})([.)])(\s+\S)")


def _blocks(text: str) -> dict:
    """{question number: [lines]} of one column, numbers taken in sequence (a list line '9.' inside question
    6 is not question 9)."""
    out, cur, nxt = {}, None, None
    for ln in (text or "").splitlines():
        m = _QLINE.match(ln)
        if m:
            n = int(m.group(1).translate(_DIG))
            if cur is None or n == nxt or (n > (nxt or 0) and n <= (nxt or 0) + 2):
                cur, nxt = n, n + 1
                out[cur] = [ln]
                continue
        if cur is not None:
            out[cur].append(ln)
    return out


def align_indic_column(eng_text: str, ind_text: str) -> str:
    """V1.14.20: the list labels (a. b. c. d. / i. ii. iii.) of the Indic column are printed exactly as in the
    English column; OCR misreads them there ('a.' -> 'થ.', 'b.' -> '9.', 'c.' -> '૦.'). Within the same
    question number, when both columns have the same count of labelled lines, the Indic labels are replaced
    by the English ones, in order. Otherwise nothing is changed."""
    eng = _blocks(eng_text)
    out, cur, nxt = [], None, None
    lines = (ind_text or "").splitlines()
    groups, order = {}, []
    for ln in lines:
        m = _QLINE.match(ln)
        n = int(m.group(1).translate(_DIG)) if m else None
        if m and (cur is None or n == nxt):
            cur, nxt = n, n + 1
            order.append(("q", cur, ln))
            groups[cur] = []
            continue
        if cur is not None and _IND_LABEL.match(ln):
            groups[cur].append(len(order))
        order.append(("l", cur, ln))
    for qn, idx in groups.items():
        labels = [_LABEL_START.match(x).group(1) for x in eng.get(qn, [])[1:] if _LABEL_START.match(x)]
        if len(labels) >= 2 and len(labels) == len(idx):
            for lab, i in zip(labels, idx):
                kind, q, ln = order[i]
                order[i] = (kind, q, _IND_LABEL.sub(lambda m: f"{m.group(1)}{lab}{m.group(3)}{m.group(4)}", ln, count=1))
    return "\n".join(x[2] for x in order)


def latin_column(text: str) -> bool:
    """A column whose letters are mostly Latin (an English column of a bilingual page)."""
    lat = len(re.findall(r"[A-Za-z]", text or ""))
    ind = len(re.findall(r"[\u0900-\u097F\u0A80-\u0AFF]", text or ""))
    return lat >= 40 and lat > 4 * ind


def question_starts(lay, two: bool) -> list:
    """[(qno, column, y_top_points)] for lines that begin with a question number."""
    W = lay["W"]
    out = []
    for ln in _lines(lay):
        # skip scan noise in front of the number ("|", "'", "." from the binding edge)
        ln = [w for i, w in enumerate(ln) if any(ch.isalnum() for ch in w[4]) or i > 0 and
              any(any(ch.isalnum() for ch in x[4]) for x in ln[:i])]
        if not ln:
            continue
        m = _QNO.match(ln[0][4].lstrip("|'‘’\".,:;`~*•"))
        if not m:
            continue
        col = (1 if ln[0][0] >= W * 0.45 else 0) if two else 0
        out.append((str(int((m.group(1) or m.group(2)).translate(_DIG))), col, min(w[1] for w in ln)))
    return sorted(out, key=lambda t: (t[1], t[2]))


def cached(c, key, compute):
    row = c.execute("SELECT result_json FROM recovery_attempts WHERE key=?", (key,)).fetchone()
    if row:
        return json.loads(row[0])
    val = compute()
    c.execute("INSERT OR REPLACE INTO recovery_attempts(key,paper_id,sha256,method,version,at,result_json) "
              "VALUES(?,?,?,?,?,datetime('now'),?)", (key, None, key.split(":")[0], key.split(":")[1],
                                                       LAYOUT_VERSION, json.dumps(val, ensure_ascii=False)))
    return val


def page_layout(wb, c, path, sha, page_no, lang) -> Optional[dict]:
    """Automatic page segmentation (psm 3): finds the column structure."""
    svc = wb.ocr_service()
    if not svc.available:
        return None
    lang = lang or svc.lang
    return cached(c, f"{sha}:layout:{page_no}:{lang}:{LAYOUT_VERSION}",
                  lambda: words(svc.cmd, path, page_no, lang))


def line_layout(wb, c, path, sha, page_no, lang, two: bool) -> Optional[dict]:
    """Line boxes read as uniform text blocks (psm 6), per column on two-column pages. Measured on real GSET
    scans: automatic segmentation splits bold question numbers away from their lines; psm 6 keeps them."""
    import fitz  # type: ignore
    svc = wb.ocr_service()
    if not svc.available:
        return None
    lang = lang or svc.lang

    def compute():
        doc = fitz.open(str(path))
        try:
            r = doc[page_no - 1].rect
        finally:
            doc.close()
        clips = [fitz.Rect(0, 0, r.width / 2, r.height), fitz.Rect(r.width / 2, 0, r.width, r.height)] if two \
            else [None]
        out = None
        for clip in clips:
            part = words(svc.cmd, path, page_no, lang, "6", clip)
            out = part if out is None else dict(out, words=out["words"] + part["words"])
        return out
    return cached(c, f"{sha}:lines:{page_no}:{lang}:{int(two)}:{LAYOUT_VERSION}", compute)


def is_two_column_lines(lay) -> bool:
    """Two columns, judged from uniform-block (psm 6) line boxes: lines that have words on both halves keep a
    clear gap in the middle, and almost no line runs across the middle. (A single-column page with options
    printed two per line still has its question lines running across the middle.)"""
    W = lay["W"]
    mid = W / 2
    lines = [ln for ln in _lines(lay) if len(ln) >= 2]
    if len(lines) < 8:
        return False
    both = [ln for ln in lines if any(w[2] < mid for w in ln) and any(w[0] > mid for w in ln)]
    crossing = [ln for ln in lines if any(w[0] < mid - 4 and w[2] > mid + 4 for w in ln)]
    gap = [ln for ln in both if ln not in crossing]
    # a real second column begins with question numbers ("6.", "7."); options printed two per line on a
    # single-column page begin with "(B)" / "(D)" there instead
    right_q = sum(1 for ln in gap if (lambda r: r and _QNO.match(r[0][4].lstrip("|'‘’\".,:;`~*•")))(
        sorted([w for w in ln if w[0] > mid], key=lambda w: w[0])))
    return len(both) >= 8 and len(gap) >= 0.85 * len(both) and len(crossing) <= 0.15 * len(lines) and right_q >= 2


def page_structure(wb, c, path, sha, page_no, lang):
    """(two_column, line_layout) of a scanned page with ONE uniform-block OCR run (psm 6), shared by recovery
    and the figures step; a second, per-column run only for real two-column pages. Cached per page."""
    full = line_layout(wb, c, path, sha, page_no, lang, False)
    if not full or not full["words"]:
        return False, full
    two = is_two_column_lines(full)
    return two, (line_layout(wb, c, path, sha, page_no, lang, True) if two else full)


def _workers() -> int:
    return ocr_engine.default_workers()


def prefetch_structures(wb, c, path, sha, pages, lang) -> None:
    """V1.14.2: compute the page_structure OCR runs of many scanned pages IN PARALLEL (they used to run one
    page after another); results go to the same cache, so page_structure afterwards only reads the cache.
    Threads only run Tesseract; every database write happens here, in the calling thread."""
    from concurrent.futures import ThreadPoolExecutor
    import fitz  # type: ignore
    svc = wb.ocr_service()
    if not svc.available or not pages:
        return
    lang = lang or svc.lang
    key = lambda pg, two: f"{sha}:lines:{pg}:{lang}:{int(two)}:{LAYOUT_VERSION}"
    have = lambda k: c.execute("SELECT 1 FROM recovery_attempts WHERE key=?", (k,)).fetchone() is not None
    doc = fitz.open(str(path))
    try:
        rects = {pg: doc[pg - 1].rect for pg in pages if 1 <= pg <= len(doc)}
    finally:
        doc.close()

    def run(pg, two):
        r = rects[pg]
        clips = [fitz.Rect(0, 0, r.width / 2, r.height), fitz.Rect(r.width / 2, 0, r.width, r.height)] if two \
            else [None]
        out = None
        for clip in clips:
            part = words(svc.cmd, path, pg, lang, "6", clip)
            out = part if out is None else dict(out, words=out["words"] + part["words"])
        return out

    def store(k, val):
        c.execute("INSERT OR REPLACE INTO recovery_attempts(key,paper_id,sha256,method,version,at,result_json) "
                  "VALUES(?,?,?,?,?,datetime('now'),?)", (k, None, sha, "lines", LAYOUT_VERSION,
                                                           json.dumps(val, ensure_ascii=False)))
    todo = [pg for pg in rects if not have(key(pg, False))]
    with ThreadPoolExecutor(max_workers=_workers()) as ex:
        for pg, val in zip(todo, ex.map(lambda pg: run(pg, False), todo)):
            store(key(pg, False), val)
        two = []
        for pg in rects:
            row = c.execute("SELECT result_json FROM recovery_attempts WHERE key=?", (key(pg, False),)).fetchone()
            full = json.loads(row[0]) if row else None
            if full and full["words"] and is_two_column_lines(full) and not have(key(pg, True)):
                two.append(pg)
        for pg, val in zip(two, ex.map(lambda pg: run(pg, True), two)):
            store(key(pg, True), val)


def column_texts(cmd, path, pages, lang, psm) -> dict:
    """V1.14.2: column_text of several pages in parallel: {page: text}."""
    from concurrent.futures import ThreadPoolExecutor
    pages = list(pages)
    with ThreadPoolExecutor(max_workers=_workers()) as ex:
        return dict(zip(pages, ex.map(lambda pg: column_text(cmd, path, pg, lang, psm), pages)))


# V1.14.19: in the Indic column of a bilingual page the Latin option letters are often read as look-alike
# Indic characters: "(C)" as "(૦)", "(B)" as "(૩)" / "(8)". Such a token is restored ONLY where it is the
# next letter expected after the option before it on the same question (A -> B -> C -> D); anything else
# stays as read (and the record then fails the checks instead of being guessed).
_MARK = re.compile(r"(^|\s)\(\s*([^\s()]{1,2})\s*\)?(?=\s)", re.M)
_LOOKS = {"A": set("65&4"), "B": set("૩38ઝછ"), "C": set("૦0Oo©ઠ"), "D": set("ડ)»ઝ2")}
_QSTART = re.compile(r"^\s*[0-9૦-૯]{1,3}\s*[.)]\s", re.M)


def repair_option_markers(text: str) -> str:
    out, last = [], None
    for line in (text or "").splitlines():
        if _QSTART.match(line):
            last = None

        def fix(m):
            nonlocal last
            tok = m.group(2)
            closed = m.group(0).rstrip().endswith(")")
            if tok in ("A", "B", "C", "D"):
                if not closed:
                    return m.group(0)
                last = tok
                return m.group(0)
            want = {None: "A", "A": "B", "B": "C", "C": "D"}.get(last)
            if want and len(tok) == 1 and tok in _LOOKS[want]:
                last = want
                return f"{m.group(1)}({want})"
            return m.group(0)
        out.append(_MARK.sub(fix, line))
    return "\n".join(out)


# V1.14.21: stacked two-language page (English question, then the same question in Gujarati below it, in one
# column). Suggested by the user: read English first, then Gujarati. The page is read twice - once with the
# English model, once with the Indic model (best models when installed) - and each line is taken from the
# reading of its own language, placed by its position on the page. Nothing is merged or invented: every line
# is one model's reading of that printed line.
def _tsv_lines(stdout: str) -> list:
    lines = {}
    for row in stdout.splitlines()[1:]:
        c = row.split("\t")
        if len(c) < 12 or not c[11].strip():
            continue
        try:
            x, y, w, h = int(c[6]), int(c[7]), int(c[8]), int(c[9])
        except ValueError:
            continue
        try:
            conf = float(c[10])
        except ValueError:
            conf = -1
        k = (c[2], c[3], c[4])
        e = lines.setdefault(k, {"x0": x, "y0": y, "y1": y + h, "words": [], "confs": []})
        e["x0"], e["y0"], e["y1"] = min(e["x0"], x), min(e["y0"], y), max(e["y1"], y + h)
        e["words"].append((x, c[11]))
        if conf >= 0:
            e["confs"].append(conf)
    out = []
    for e in lines.values():
        e["text"] = " ".join(t for _x, t in sorted(e["words"]))
        e["conf"] = sum(e["confs"]) / len(e["confs"]) if e["confs"] else 0.0
        out.append(e)
    return out


def _tess(cmd, png, lang, psm, tessdata=None) -> str:
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    extra = ["--tessdata-dir", tessdata] if tessdata else []
    p = subprocess.run([cmd, png, "stdout", *extra, "-l", lang, "--psm", psm, "tsv"], capture_output=True,
                       text=True, timeout=300, encoding="utf-8", errors="replace", env=env)
    return p.stdout


def stacked_text(cmd, path, page_no, lang, psm="6") -> str:
    """Text of a stacked two-language page: English lines from the English reading, Indic lines from the Indic
    reading, in page order."""
    ind = "+".join(x for x in lang.split("+") if x != "eng") or lang
    png, _size = _render(path, page_no)
    try:
        eng_lines = _tsv_lines(_tess(cmd, png, "eng", psm))
        # V1.14.22: in English-only mode the Indic reading only marks which lines are Indic (fast model)
        best = ocr_engine.BEST_DIR if ocr_engine.best_available(ind) and not _english_only() else None
        ind_lines = _tsv_lines(_tess(cmd, png, ind, psm, best))
    finally:
        os.unlink(png)
    # each printed line is read by both models; the line is taken from the model that is more sure of it
    # (an English model on Gujarati letters, or a Gujarati model on English letters, gives low confidence)
    def overlap(x, y):
        inter = max(0, min(x["y1"], y["y1"]) - max(x["y0"], y["y0"]))
        return inter / max(1, min(x["y1"] - x["y0"], y["y1"] - y["y0"]))
    keep = []
    for e in eng_lines:
        rivals = [g for g in ind_lines if overlap(e, g) > 0.5]
        if not rivals or e["conf"] >= max(g["conf"] for g in rivals):
            keep.append(e)
    for g in ind_lines:
        rivals = [e for e in eng_lines if overlap(e, g) > 0.5]
        if rivals and g["conf"] > max(e["conf"] for e in rivals) and not _english_only():
            keep.append(g)
    return "\n".join(ln["text"] for ln in sorted(keep, key=lambda ln: (ln["y0"], ln["x0"])))


def is_stacked_bilingual(text: str) -> bool:
    """A page with several English lines and several Indic lines, not side by side."""
    lines = [ln for ln in (text or "").splitlines() if len(ln.strip()) >= 8]
    ind = sum(1 for ln in lines if len(re.findall(r"[ऀ-ॿ઀-૿]", ln)) >= 6
              and len(re.findall(r"[A-Za-z]", ln)) < 6)
    lat = sum(1 for ln in lines if len(re.findall(r"[A-Za-z]", ln)) >= 6
              and len(re.findall(r"[ऀ-ॿ઀-૿]", ln)) < 6)
    return ind >= 3 and lat >= 3


def split_texts(cmd, path, pages, lang, psm, stacked=frozenset()) -> dict:
    """V1.14.21: {page: text} - stacked two-language pages read line by line in their own language
    (stacked_text), side-by-side pages column by column (column_text). In parallel."""
    from concurrent.futures import ThreadPoolExecutor
    pages = list(pages)
    fn = lambda pg: stacked_text(cmd, path, pg, lang, psm) if pg in stacked else column_text(cmd, path, pg, lang, psm)
    with ThreadPoolExecutor(max_workers=_workers()) as ex:
        return dict(zip(pages, ex.map(fn, pages)))


def _english_only() -> bool:
    """V1.14.22: two-language pages - only the English text is read by OCR (the second language is read from
    the page by the reviewer)."""
    try:
        import workbench_core
        return bool(workbench_core.SECOND_LANGUAGE_FROM_REVIEW)
    except Exception:
        return False
