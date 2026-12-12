"""
GSET Workbench V1.11 - figures and mathematical notation.

For every question whose source page has a text layer:
* Question region: from the question-number line to the next question in the same column (two-column
  pages handled), continuing on the next page when the question does.
* FIGURES: embedded images and vector drawings inside that region are cropped from the official PDF
  (200 dpi PNG, `data/figures/`) and attached to the question. Page borders, rules and underlines are
  ignored. Nothing is redrawn or invented - the crop IS the official figure.
* MATH: the text is rebuilt span by span from font size and baseline, so superscripts / subscripts survive:
  plain text gets Unicode (x², H₂O, 10⁻³) and a LaTeX version is stored (x^{2}, H_{2}O) for the app's
  math renderer. Symbol-font letters are mapped to Greek (a -> α ...). Built-up formulas (fraction bars,
  integrals, roots) are marked "complex" and a snapshot image of the whole question is attached so the
  app can show it exactly as printed.
* Bounded and idempotent: each question is processed once per MEDIA_VERSION and content hash.
* Human-edited text is never changed (figures / snapshot are still attached).
"""
from __future__ import annotations

import hashlib
import json
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Optional

import workbench_core as core

MEDIA_VERSION = "m7"
FIG_DPI = 200
SUP = dict(zip("0123456789+-=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ"))
SUB = dict(zip("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎"))
SUP_BACK = {v: k for k, v in SUP.items()}
SUB_BACK = {v: k for k, v in SUB.items()}
SYMBOL_FONT = {**dict(zip("abgdezhqiklmnxprstufcywDGQLXPSUFYW",
                          "αβγδεζηθικλμνξπρστυφχψωΔΓΘΛΞΠΣΥΦΨΩ")),
               "\xb4": "×", "\xb8": "÷", "\xb1": "±", "\xa3": "≤", "\xb3": "≥", "\xb9": "≠", "\xbb": "≈",
               "\xae": "→", "\xa5": "∞", "\xd6": "√", "\xf2": "∫", "\xe5": "∑", "\xb6": "∂", "\xb0": "°",
               "\xa2": "′", "\xb2": "″", "\xc5": "⊕", "\xc4": "⊗", "\xce": "∈", "\xc7": "∩", "\xc8": "∪"}
MATH_CHARS = set("∫∑√∂∞≤≥≠≈±×÷→∆πθλμσαβγδΩΔΣ") | set(SUP.values()) | set(SUB.values())
COMPLEX_CHARS = set("∫∑√∏")
_QSTART = re.compile(r"^(?:Q(?:uestion)?\.?\s*)?(\d{1,3})\s*[.):]\s+\S")


# ----------------------------------------------------------------------------- span-level text
def _spans(page):
    out = []
    d = page.get_text("dict")
    for b in d.get("blocks", []):
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            for s in ln.get("spans", []):
                t = s.get("text", "")
                if not t.strip():
                    continue
                if "symbol" in (s.get("font") or "").lower():
                    t = "".join(SYMBOL_FONT.get(ch, ch) for ch in t)
                out.append({"t": t, "size": s["size"], "bbox": s["bbox"], "oy": s["origin"][1],
                            "flags": s.get("flags", 0)})
    return out


def _rows(page):
    """Visual rows: main-size spans define rows, smaller spans (super/subscripts) join the row they sit in.
    A row is split where the horizontal gap is large (two-column pages)."""
    spans = sorted(_spans(page), key=lambda s: -s["size"])
    rows = []
    for s in spans:
        cy = (s["bbox"][1] + s["bbox"][3]) / 2
        host = next((r for r in rows if r["y0"] - 0.5 <= cy <= r["y1"] + 0.5
                     and s["size"] <= r["size"] * 1.05), None)
        if host is None:
            rows.append({"y0": s["bbox"][1], "y1": s["bbox"][3], "size": s["size"], "base": s["oy"], "spans": [s]})
        else:
            host["spans"].append(s)
    segs = []
    for r in rows:
        r["spans"].sort(key=lambda s: s["bbox"][0])
        cur = [r["spans"][0]]
        for s in r["spans"][1:]:
            if s["bbox"][0] - cur[-1]["bbox"][2] > 3 * r["size"]:
                segs.append(_seg(r, cur))
                cur = []
            cur.append(s)
        segs.append(_seg(r, cur))
    return sorted(segs, key=lambda g: (round(g["y0"], 0), g["x0"]))


def _seg(row, spans):
    S, base = row["size"], row["base"]
    plain, uni, tex, kinds = [], [], [], set()
    prev = None
    for s in spans:
        gap = (s["bbox"][0] - prev["bbox"][2]) if prev else 0
        kind = "n"
        if s["size"] < 0.85 * S:
            if s["oy"] < base - 0.15 * S or s["flags"] & 1:
                kind = "sup"
            elif s["oy"] > base + 0.08 * S:
                kind = "sub"
        sp = " " if prev and gap > 0.22 * min(S, s["size"]) * 1.0 and kind == "n" else ""
        t = s["t"]
        plain.append(sp + t)
        if kind == "n":
            uni.append(sp + t)
            tex.append(sp + t)
        else:
            core_t = t.strip()
            table = SUP if kind == "sup" else SUB
            uni.append("".join(table[ch] for ch in core_t) if all(ch in table for ch in core_t)
                       else ("^(" if kind == "sup" else "_(") + core_t + ")")
            tex.append(("^{" if kind == "sup" else "_{") + core_t + "}")
            kinds.add(kind)
        prev = s
    return {"y0": min(s["bbox"][1] for s in spans), "y1": max(s["bbox"][3] for s in spans),
            "x0": spans[0]["bbox"][0], "x1": max(s["bbox"][2] for s in spans), "size": S,
            "plain": "".join(plain).strip(), "uni": "".join(uni).strip(), "tex": "".join(tex).strip(),
            "script": bool(kinds)}


def _two_columns(page, segs) -> bool:
    w = page.rect.width
    right = sum(1 for g in segs if g["x0"] > 0.45 * w)
    return len(segs) >= 6 and right >= 0.25 * len(segs) and any(g["x1"] < 0.55 * w for g in segs)


def _col(page, g, two):
    return (1 if g["x0"] > 0.45 * page.rect.width else 0) if two else 0


def _reading_order(page, segs, two):
    return sorted(segs, key=lambda g: (_col(page, g, two), round(g["y0"], 0), g["x0"]))


# ----------------------------------------------------------------------------- figures
def _figure_rects(page):
    import fitz  # type: ignore
    W, H = page.rect.width, page.rect.height
    rects = []
    try:
        for info in page.get_image_info():
            r = fitz.Rect(info["bbox"])
            if r.width * r.height < 0.6 * W * H and r.width > 12 and r.height > 12:
                rects.append(("image", r))
    except Exception:
        pass
    try:
        clusters = page.cluster_drawings() if hasattr(page, "cluster_drawings") else \
            [d["rect"] for d in page.get_drawings()]
    except Exception:
        clusters = []
    for r in clusters:
        r = fitz.Rect(r)
        if r.width > 0.9 * W and r.height > 0.8 * H:     # page border
            continue
        if r.width > 20 and r.height > 20:
            rects.append(("drawing", r))
    return rects


def _fraction_bars(page):
    import fitz  # type: ignore
    out = []
    try:
        for d in page.get_drawings():
            r = fitz.Rect(d["rect"])
            if r.height < 2 and 4 < r.width < 160:
                out.append(fitz.Rect(r.x0, r.y0 - 1, r.x1, r.y1 + 1))   # a line has no height: give it 2 pt
    except Exception:
        pass
    return out


# ----------------------------------------------------------------------------- per page analysis
def analyse_pdf(path) -> dict:
    """{page: {"two": bool, "starts": [(qno, col, y0)], "segs": [...], "figs": [...], "bars": [...]}}"""
    import fitz  # type: ignore
    out = {}
    doc = fitz.open(str(path))
    try:
        for i in range(len(doc)):
            page = doc[i]
            try:
                segs = _rows(page)
                two = _two_columns(page, segs)
                starts = []
                for g in segs:
                    m = _QSTART.match(g["plain"])
                    if m:
                        starts.append((str(int(m.group(1))), _col(page, g, two), g["y0"]))
                out[i + 1] = {"two": two, "segs": segs, "starts": starts, "W": page.rect.width,
                              "H": page.rect.height, "figs": [(k, tuple(r)) for k, r in _figure_rects(page)],
                              "bars": [tuple(r) for r in _fraction_bars(page)],
                              "order": [segs.index(g) for g in _reading_order(page, segs, two)]}
            finally:
                del page
    finally:
        doc.close()
    return out


def _region(info, qno, page_no, continuation=False):
    """Rect (x0, y0, x1, y1) of question qno on this page, or None."""
    W, H, two = info["W"], info["H"], info["two"]
    starts = info["starts"]
    if continuation:
        col = 0
        top = 30.0
        nxt = [s for s in starts if s[1] == col]
        bottom = (min(s[2] for s in nxt) - 2) if nxt else H - 30
        x0, x1 = 0.0, W
    else:
        mine = [s for s in starts if s[0] == qno]
        if not mine:
            return None
        _q, col, top = mine[0]
        top -= 3
        nxt = [s[2] for s in starts if s[1] == col and s[2] > top + 5]
        bottom = (min(nxt) - 2) if nxt else H - 30
        x0, x1 = ((0.0, W * 0.5) if col == 0 else (W * 0.45, W)) if two else (0.0, W)
    return (x0, top, x1, bottom) if bottom > top + 5 else None


def _inside(r, reg, frac=0.5) -> bool:
    ix0, iy0, ix1, iy1 = max(r[0], reg[0]), max(r[1], reg[1]), min(r[2], reg[2]), min(r[3], reg[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return False
    return (ix1 - ix0) * (iy1 - iy0) >= frac * (r[2] - r[0]) * (r[3] - r[1])


def _crop(path, page_no, rect, out_file: Path, pad=4.0):
    import fitz  # type: ignore
    doc = fitz.open(str(path))
    try:
        page = doc[page_no - 1]
        clip = fitz.Rect(rect[0] - pad, rect[1] - pad, rect[2] + pad, rect[3] + pad) & page.rect
        pix = page.get_pixmap(clip=clip, dpi=FIG_DPI)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        pix.save(str(out_file))
        del pix, page
    finally:
        doc.close()


# ----------------------------------------------------------------------------- matching + update
def _flat(s: str) -> str:
    s = "".join(SUP_BACK.get(ch, SUB_BACK.get(ch, ch)) for ch in (s or ""))
    s = re.sub(r"[\^_]\{([^}]*)\}|[\^_]\(([^)]*)\)", lambda m: m.group(1) or m.group(2) or "", s)
    return re.sub(r"[\W_]+", " ", s.lower()).strip()


def _sim(a, b) -> float:
    return SequenceMatcher(None, _flat(a), _flat(b)).ratio()


def _rich_candidates(info, key):
    pages = []
    for pno, inf in sorted(info.items()):
        segs = inf["segs"]
        pages.append((pno, "\n".join(segs[i][key] for i in inf["order"]), 0))
    return core.parse_candidates_from_pages(pages)


def _hash(r) -> str:
    return hashlib.sha256(json.dumps([r["question"], r["option_a"], r["option_b"], r["option_c"], r["option_d"],
                                      r["source_page"], r["end_page"]], ensure_ascii=False).encode()).hexdigest()[:16]


def process_workspace(wb, pid) -> dict:
    stats = {"questions_with_figures": 0, "figures_cropped": 0, "math_inline": 0, "math_complex": 0,
             "snapshots": 0, "text_math_updated": 0, "skipped_unchanged": 0}
    figdir = wb.data / "figures"
    with wb.connect() as c:
        docs = [dict(d) for d in c.execute(
            """SELECT stored_name, sha256 FROM documents WHERE paper_id=? AND kind='question'
               AND COALESCE(active,1)=1""", (pid,))]
        rows = c.execute("SELECT * FROM questions WHERE paper_id=?", (pid,)).fetchall()
    for d in docs:
        path = wb.uploads / d["stored_name"]
        mine = [r for r in rows if r["source_sha256"] == d["sha256"]]
        todo = [r for r in mine if not (r["media_version"] == MEDIA_VERSION and r["media_hash"] == _hash(r))]
        stats["skipped_unchanged"] += len(mine) - len(todo)
        if not todo or not path.exists():
            continue
        try:
            info = analyse_pdf(path)
        except Exception as e:
            with wb.connect() as c:
                wb.audit(c, "AUTO", "media_analysis_failed", "pdf_file", d["sha256"], {"error": str(e)[:200]})
            continue
        uni = {(q["qno"], q["source_page"]): q for q in _rich_candidates(info, "uni")}
        tex = {(q["qno"], q["source_page"]): q for q in _rich_candidates(info, "tex")}
        for r in todo:
            pno, qno = r["source_page"], str(r["qno"])
            inf = info.get(pno)
            if not inf or not inf["segs"] or (r["extraction_method"] or "").upper().startswith("OCR"):
                # scanned page, or a page whose text layer was unusable and was read by OCR (legacy font,
                # broken ligatures): locate the question from OCR line boxes
                snap = _scanned_snapshot(wb, pid, path, d["sha256"], r, figdir)
                upd = {"question_image": snap} if snap else {}
                if ocr_math_suspect(_row_text(r)):
                    upd["math_level"] = "complex"      # OCR cannot read this notation: the snapshot is the record
                if snap:
                    stats["snapshots"] += 1
                    stats["scanned_snapshots"] = stats.get("scanned_snapshots", 0) + 1
                _mark(wb, r, upd)
                continue
            regions = []
            reg = _region(inf, qno, pno)
            if reg:
                regions.append((pno, reg))
            if r["end_page"] and r["end_page"] != pno and info.get(r["end_page"]):
                reg2 = _region(info[r["end_page"]], qno, r["end_page"], continuation=True)
                if reg2:
                    regions.append((r["end_page"], reg2))
            figs, snapshot, bars, text_rect = [], None, 0, None
            for page_no, rg in regions:
                pi = info[page_no]
                for i, (_kind, fr) in enumerate([f for f in pi["figs"] if _inside(f[1], rg)]):
                    name = f"{r['id']}_p{page_no}_f{i + 1}.png"
                    _crop(path, page_no, fr, figdir / name)
                    figs.append(name)
                bars += sum(1 for b in pi["bars"] if _inside(b, rg, 0.9)
                            and not any(_inside(b, f[1], 0.9) for f in pi["figs"]))
                if page_no == pno:
                    inside = [g for g in pi["segs"] if _inside((g["x0"], g["y0"], g["x1"], g["y1"]), rg, 0.6)]
                    if inside:
                        text_rect = (min(g["x0"] for g in inside), min(g["y0"] for g in inside),
                                     max(g["x1"] for g in inside), max(g["y1"] for g in inside))
            cu, ct = uni.get((qno, pno)), tex.get((qno, pno))
            upd = {}
            matched = cu and ct and _sim(cu["question"], r["question"]) >= 0.9 and all(
                _sim(cu["option_" + k], r["option_" + k]) >= 0.85 for k in "abcd")
            all_text = " ".join((cu or {}).get(k) or "" for k in ("question", "option_a", "option_b", "option_c",
                                                                    "option_d")) if matched else _row_text(r)
            has_script = matched and any(ct[k] != cu[k] for k in ("question", "option_a", "option_b", "option_c",
                                                                   "option_d")) and ("^{" in json.dumps(ct)
                                                                                     or "_{" in json.dumps(ct))
            complex_math = bars > 0 or any(ch in COMPLEX_CHARS for ch in all_text)
            math = "complex" if complex_math else ("inline" if has_script or any(ch in MATH_CHARS for ch in all_text)
                                                   else "none")
            changed = matched and any((cu[k] or "") != (r[k] or "") for k in
                                      ("question", "option_a", "option_b", "option_c", "option_d"))
            strict = matched and _sim(cu["question"], r["question"]) >= 0.97 and all(
                _sim(cu["option_" + k], r["option_" + k]) >= 0.97 for k in "abcd")
            if strict and not r["human_edited"] and not r["approved"] and (has_script or changed) \
                    and not complex_math:
                for k in ("question", "option_a", "option_b", "option_c", "option_d"):
                    upd[k] = cu[k]
                if has_script or any(ch in MATH_CHARS for ch in all_text):
                    upd["question_latex"] = ct["question"]
                    upd["options_latex"] = json.dumps({K: ct["option_" + K.lower()] for K in "ABCD"},
                                                      ensure_ascii=False)
                stats["text_math_updated"] += 1
            if (figs or math == "complex") and (text_rect or regions):
                rect = text_rect or regions[0][1]
                fig_rects = [f[1] for f in info[pno]["figs"] if regions and _inside(f[1], regions[0][1])]
                for fr in fig_rects:
                    rect = (min(rect[0], fr[0]), min(rect[1], fr[1]), max(rect[2], fr[2]), max(rect[3], fr[3]))
                snapshot = f"{r['id']}_question.png"
                _crop(path, pno, rect, figdir / snapshot)
                stats["snapshots"] += 1
            upd.update({"figures": json.dumps(figs), "has_figure": 1 if figs else 0, "math_level": math,
                        "question_image": snapshot})
            stats["questions_with_figures"] += bool(figs)
            stats["figures_cropped"] += len(figs)
            stats["math_inline"] += math == "inline"
            stats["math_complex"] += math == "complex"
            _mark(wb, r, upd)
    return stats


_OCR_MATH_SIGNS = re.compile(r"[A-Za-z0-9]\?(?=\s*[=+\-×/]|\s+\d)|\[\d|\d\]|[{}]|(?<=[A-Za-z] )[0O](?= [a-z])")


def ocr_math_suspect(text: str) -> bool:
    """Signs that OCR misread mathematical notation on a scanned page: 'x? = 16', '[1.0' for H2O, a lone
    '0' for α, ... The question snapshot then becomes the authoritative display."""
    return bool(_OCR_MATH_SIGNS.search(text or ""))


def _scanned_snapshot(wb, pid, path, sha, r, figdir) -> Optional[str]:
    """Snapshot of a question on a scanned page (its figure included): from its number to the next
    question in the same column, located with Tesseract line boxes (cached per page)."""
    import scan_layout
    try:
        with wb.connect() as c:
            code = c.execute("SELECT subject_code FROM papers WHERE id=?", (pid,)).fetchone()[0]
            lang = wb.ocr_profile(code)[0]
            two, lines = scan_layout.page_structure(wb, c, path, sha, r["source_page"], lang)
        if not lines or not lines["words"]:
            return None
        lay = lines
        starts = scan_layout.question_starts(lines, two)
        mine = [s for s in starts if s[0] == str(r["qno"])]
        W, H = lay["W"], lay["H"]

        def bottom_of(col, top):
            nxt = [s[2] for s in starts if s[1] == col and s[2] > top + 5]
            if nxt:
                return min(nxt) - 6        # stop above the next question's number line
            body = []                      # last question on the page: stop above the page footer
            for ln in scan_layout._lines(lines):
                text = " ".join(w[4] for w in ln)
                if ln[0][1] <= top or (two and (ln[0][0] >= W * 0.45) != bool(col)):
                    continue
                if core._PTO.search(text) or core._RUNNING.match(text) or re.fullmatch(r"\W*\d{1,3}\W*", text):
                    continue
                body.append(max(w[3] for w in ln))
            return max(body + [top + 20]) + 4

        if two and len(mine) == 2 and {m[1] for m in mine} == {0, 1} and abs(mine[0][2] - mine[1][2]) < 0.25 * H:
            # V1.14.19: bilingual page - the same number once in each column (English beside Gujarati/Hindi):
            # the snapshot shows both columns of this question
            top = min(m[2] for m in mine)
            bottom = max(bottom_of(m[1], m[2]) for m in mine)
            x0, x1 = 0.0, W
        elif len(mine) != 1:
            return None                       # number not found (or found twice otherwise): no guessing
        else:
            _q, col, top = mine[0]
            bottom = bottom_of(col, top)
            x0, x1 = ((0.0, W * 0.5) if col == 0 else (W * 0.45, W)) if two else (0.0, W)
        name = f"{r['id']}_question.png"
        _crop(path, r["source_page"], (x0 + 2, top - 4, x1 - 2, bottom), figdir / name)
        return name
    except Exception:
        return None


def _row_text(r) -> str:
    return " ".join((r[k] or "") for k in ("question", "option_a", "option_b", "option_c", "option_d"))


def _mark(wb, r, upd):
    with wb.connect() as c:
        if upd:
            sets = ", ".join(f"{k}=?" for k in upd)
            c.execute(f"UPDATE questions SET {sets} WHERE id=?", (*upd.values(), r["id"]))
            if any(k in upd for k in ("question", "option_a")) or upd.get("figures") not in (None, "[]"):
                wb.audit(c, "AUTO", "attach_media", "question", r["id"],
                         {k: (r[k] if k in r.keys() else None, v) for k, v in upd.items()})
        cur = c.execute("SELECT * FROM questions WHERE id=?", (r["id"],)).fetchone()
        c.execute("UPDATE questions SET media_version=?, media_hash=? WHERE id=?",
                  (MEDIA_VERSION, _hash(cur), r["id"]))


def step_figures_and_math(wb, code) -> dict:
    tot = {}
    for w in wb.list_workspaces(code):
        if w["paper_type"] not in core.PAPER_TYPES or not core.SESSION_RE.match(w["exam_session"] or ""):
            continue
        for k, v in process_workspace(wb, w["id"]).items():
            tot[k] = tot.get(k, 0) + v
    tot["blockers"] = []
    return tot


def media_for_export(r) -> Optional[dict]:
    figs = json.loads(r.get("figures") or "[]") if r.get("figures") else []
    ocr = (r.get("extraction_method") or "").upper().startswith("OCR")
    if not figs and not r.get("question_image") and not r.get("question_latex") and not ocr:
        return None
    opts = json.loads(r["options_latex"]) if r.get("options_latex") else None
    return {"figures": [f"figures/{f}" for f in figs],
            "question_image": f"figures/{r['question_image']}" if r.get("question_image") else None,
            "question_latex": r.get("question_latex") or None, "options_latex": opts,
            "math": r.get("math_level") or "none",
            # what the app should show: the printed image for complex formulas and for every scanned page
            "display": "image" if r.get("question_image") and (ocr or r.get("math_level") == "complex") else "text",
            # text read from a scanned / legacy-font page by OCR (two agreeing passes); small OCR slips possible
            "text_source": "OCR_CONSENSUS" if ocr else "pdf_text"}
