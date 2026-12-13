"""V1.14.18: match the app's question text with the official question paper page, by eye, for any subject.

The automatic OCR text of a question is shown next to the official page it was read from. A person (or a
reviewer reading the page) records one verdict per question in a plain verdict file:

    <app question id> OK                                   the text matches the page word for word in meaning
    <app question id> FIX|question|option A|B|C|D          the page says this (corrected text)
    <app question id> EXC <note>                           doubtful: figure, unreadable, different question ...
    <app question id> GU|question|A|B|C|D                  V1.14.22: two-language subject - the Gujarati / Hindi
                                                           text exactly as printed on the same page (with OK/FIX)

`build` turns the verdict file into reviewed_text/<subject code>.json:
    {"subject_code": "04", "texts": {"<id>": {"status": "match"|"corrected", "question_en": ..,
                                              "options_en": [4], "page": n, "file": ".."},
                                     "<id>": {"status": "exception", "note": ".."}}}
The text itself is stored for "match" too, so the verdict does not depend on a later OCR run. gset_export_app
uses it: matched / corrected text -> source_verified true ("verified_page_match"); exceptions stay unverified.

Commands:
  python gset_text_review.py sheet --subject-dir <app>/assets/subjects/<id> --pdf-dir <pdfs> --paper <paper_id>
         --out <folder>        page images (page-NN.png) + SHEET.txt with the app text and words that a fresh
                               OCR of the page does not contain (to look at first)
  python gset_text_review.py build --verdicts <file> --subject-dir .. --code 04
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "reviewed_text"


def _records(subject_dir: Path) -> list:
    out = []
    for f in ("questions.json", "questions_paper_iii_archive.json"):
        p = subject_dir / f
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            out += d if isinstance(d, list) else next((v for v in d.values() if isinstance(v, list)), [])
    return [x for x in out if isinstance(x, dict) and isinstance(x.get("id"), str)]


def _words(s: str) -> list:
    return re.findall(r"[a-z]{4,}", (s or "").lower())


def sheet(subject_dir: Path, pdf_dir: Path, paper_id: str, out: Path, dpi: int = 90, only_unverified=True) -> int:
    import fitz
    recs = [x for x in _records(subject_dir) if x.get("paper_id") == paper_id
            and not (only_unverified and x.get("source_verified"))]
    if not recs:
        print("nothing to check for", paper_id)
        return 0
    pdf = pdf_dir / recs[0]["source_pdf"]
    doc = fitz.open(pdf)
    out.mkdir(parents=True, exist_ok=True)
    by_page = defaultdict(list)
    for x in sorted(recs, key=lambda r: int(r["question_no"])):
        by_page[int(x.get("source_pdf_page") or 0)].append(x)
    lines = [f"# {paper_id}  {pdf.name}  ({len(recs)} questions)"]
    for pg in sorted(by_page):
        fresh = set()
        if 1 <= pg <= len(doc):
            pix = doc[pg - 1].get_pixmap(dpi=dpi, colorspace=fitz.csGRAY)
            pix.save(str(out / f"page-{pg:02d}.png"))
            try:   # a second, independent reading at higher resolution, only to point at doubtful words
                import subprocess
                hi = out / f".hi-{pg:02d}.png"
                doc[pg - 1].get_pixmap(dpi=200, colorspace=fitz.csGRAY).save(str(hi))
                r = subprocess.run(["tesseract", str(hi), "-", "--psm", "4"], capture_output=True, text=True,
                                   timeout=120)
                hi.unlink()
                fresh = set(_words(r.stdout))
            except Exception:
                fresh = set()
        lines.append(f"\n## page {pg}")
        for x in by_page[pg]:
            o = x.get("options_en") or []
            txt = x.get("question_en") or ""
            odd = sorted({w for w in _words(txt + " " + " ".join(map(str, o))) if fresh and w not in fresh})
            lines.append(f"{x['id']}  Q{x['question_no']}: {txt}")
            for k, v in zip("ABCD", o):
                lines.append(f"    ({k}) {v}")
            qg, og = x.get("question_gu") or "", x.get("options_gu") or []
            if qg and qg != txt:     # V1.14.22: two-language subject - OCR draft of the second language, to be
                lines.append(f"    GU draft (OCR, read the page): {qg}")    # read from the page, not copied
                lines.append("    GU draft options: " + " | ".join(map(str, og)))
            if odd:
                lines.append(f"    ?? {' '.join(odd)}")
    (out / "SHEET.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(recs)} questions on {len(by_page)} pages -> {out}")
    return len(recs)


def parse_verdicts(text: str) -> dict:
    v = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        rid, _, rest = line.partition(" ")
        rest = rest.strip()
        if rest.startswith("GU|"):
            # V1.14.22: the second language (Gujarati / Hindi) exactly as printed on the official page
            p = rest.split("|")
            if len(p) != 6 or not all(x.strip() for x in p[1:]):
                raise ValueError(f"GU needs question and four options: {line}")
            v.setdefault(rid, {})["gu"] = {"question_gu": p[1].strip(), "options_gu": [x.strip() for x in p[2:]]}
            continue
        prev = v.get(rid, {})
        if rest == "OK":
            v[rid] = {"status": "match"}
        elif rest.startswith("FIX|"):
            p = rest.split("|")
            if len(p) != 6 or not all(s.strip() for s in p[1:]):
                raise ValueError(f"FIX needs question and four options: {line}")
            v[rid] = {"status": "corrected", "question_en": p[1].strip(), "options_en": [s.strip() for s in p[2:]]}
        elif rest.startswith("EXC"):
            v[rid] = {"status": "exception", "note": rest[3:].strip()}
        else:
            raise ValueError(f"unknown verdict: {line}")
        if "gu" in prev:
            v[rid]["gu"] = prev["gu"]
    return v


def build(verdicts: dict, subject_dir: Path, code: str, out_dir: Path = OUT_DIR) -> dict:
    recs = {x["id"]: x for x in _records(subject_dir)}
    f = out_dir / f"{code}.json"
    doc = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"subject_code": code, "texts": {}}
    unknown = []
    for rid, v in verdicts.items():
        x = recs.get(rid)
        if x is None:
            unknown.append(rid)
            continue
        old = doc["texts"].get(rid) or {}
        gu = v.get("gu") or ({"question_gu": old["question_gu"], "options_gu": old["options_gu"]}
                             if old.get("question_gu") else None)
        if "status" not in v:                       # only a GU line: keep the English verdict given before;
            # without one, the English text stays as the automation checked it (V1.14.22 "gu_only")
            v = dict(old) if old else {"status": "gu_only"}
        e = dict({k: val for k, val in v.items() if k != "gu"}, page=x.get("source_pdf_page"), file=x.get("source_pdf") or "")
        if v["status"] == "match":
            e.update(question_en=x.get("question_en") or "", options_en=list(x.get("options_en") or []))
        if gu and e["status"] != "exception":
            e.update(gu)
        doc["texts"][rid] = e
    if unknown:
        raise ValueError(f"ids not in the app data: {unknown[:5]}")
    out_dir.mkdir(exist_ok=True)
    f.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return doc


def reviewed_text(code: str, base: Path = OUT_DIR) -> dict:
    """{id: entry} with only usable entries: match/corrected with a question and four options, or exception."""
    f = base / f"{code}.json"
    if not f.exists():
        return {}
    out = {}
    for rid, e in (json.loads(f.read_text(encoding="utf-8")).get("texts") or {}).items():
        if e.get("status") == "exception":
            out[rid] = e
        elif e.get("status") in ("match", "corrected") and str(e.get("question_en") or "").strip() \
                and len(e.get("options_en") or []) == 4 and all(str(o).strip() for o in e["options_en"]):
            out[rid] = e
        elif e.get("status") == "gu_only" and str(e.get("question_gu") or "").strip():
            out[rid] = e
    return out


def gu_lines(readings: str, id_prefix: str) -> list:
    """V1.14.22: page readings of the second language, one per line 'SESSION|qno|question|A|B|C|D'
    (SESSION like NOV2025 or SEP2013-P3), into verdict lines '<id> GU|question|A|B|C|D'."""
    out = []
    for raw in readings.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        p = line.split("|")
        if len(p) != 7 or not p[1].strip().isdigit() or not all(x.strip() for x in p[2:]):
            raise ValueError(f"reading needs SESSION|qno|question|A|B|C|D: {line[:80]}")
        out.append(f"{id_prefix}-{p[0].strip()}-Q{int(p[1]):03d} GU|" + "|".join(x.strip() for x in p[2:]))
    return out


def with_readings(page_text: dict, code: str, tag: str, base: Path = OUT_DIR) -> dict:
    """V1.14.23: reviewed_text/<code>_gu_readings.txt (second language read from the official page, one line
    'SESSION|qno|question|A|B|C|D') is used by the export directly - no extra build step. The record id is
    GSET-<tag>-<SESSION>-Q###. A question with a reviewed English verdict keeps it and gets the second language;
    an 'exception' verdict is never changed; any other question gets a 'gu_only' entry (English stays as the
    automation checked it)."""
    f = base / f"{code}_gu_readings.txt"
    if not f.exists():
        return page_text
    out = dict(page_text)
    for line in gu_lines(f.read_text(encoding="utf-8"), f"GSET-{tag}"):
        rid, rest = line.split(" GU|", 1)
        p = rest.split("|")
        gu = {"question_gu": p[0], "options_gu": p[1:5]}
        old = out.get(rid)
        if old and old.get("status") == "exception":
            continue
        if old and old.get("status") in ("match", "corrected"):
            if not str(old.get("question_gu") or "").strip():
                out[rid] = dict(old, **gu)
            continue
        out[rid] = dict(old or {}, status="gu_only", **gu)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet")
    s.add_argument("--subject-dir", required=True)
    s.add_argument("--pdf-dir", required=True)
    s.add_argument("--paper", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--all", action="store_true", help="also questions already source_verified")
    b = sub.add_parser("build")
    b.add_argument("--verdicts", required=True)
    b.add_argument("--subject-dir", required=True)
    b.add_argument("--code", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "sheet":
        sheet(Path(a.subject_dir), Path(a.pdf_dir), a.paper, Path(a.out), only_unverified=not a.all)
    else:
        d = build(parse_verdicts(Path(a.verdicts).read_text(encoding="utf-8")), Path(a.subject_dir), a.code)
        n = defaultdict(int)
        for e in d["texts"].values():
            n[e["status"]] += 1
        print(dict(n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
