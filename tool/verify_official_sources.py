#!/usr/bin/env python3
"""Compare stored questions and answers with the official GSET PDFs.

Read-only: it never edits a question bank. It downloads the official question
paper and answer key of every loaded Paper-II session from gujaratset.ac.in
(normal TLS certificate validation; the bare host has a valid certificate, the
"www." host does not), then writes one JSON report per subject.

What a result means
  key   text      : answers read from the key PDF's text layer (exact)
        letters   : scanned key read letter by letter; a difference needs a human look
        ocr       : answers read by whole-page OCR; a difference needs a human look
        unreadable: the key could not be read completely
  text  matched   : stem and all four options were found in the paper
        partial   : something differs or OCR could not read it; human look
A machine text match is evidence for a reviewer. It is not a human proofread,
so this tool does not set source_verified.

Usage: python3 tool/verify_official_sources.py CODE [CODE ...] [--out DIR]
Needs: poppler-utils, tesseract-ocr, pip install rapidfuzz opencv-python-headless numpy
"""
from __future__ import annotations
import argparse, concurrent.futures as cf, json, os, re, subprocess, sys, tempfile, time, unicodedata, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS = ROOT / "assets/subjects"
HOST = "https://gujaratset.ac.in/assets"
TAGS = ["jan02", "dec02", "dec03", "jy04", "jy06", "dec08", "oct10", "oct11", "sept13", "dec13", "oct14", "sept16",
        "aug17", "sept18", "dec19", "dec21", "nov22", "nov23", "dec24", "nov25"]
# Symbol-heavy or non-English papers: only the answer key is compared.
KEY_ONLY = {"01", "02", "03", "05", "06", "07"}


def tag_of(paper_id: str):
    months = r"(jan|dec|jul|jy|oct|sept|sep|aug|nov)"
    m = re.search(r"(?:^|[_-])" + months + r"[a-z]*[_-]?(?:20)?(\d\d)", paper_id)
    if m:
        month, year = m[1], m[2]
    else:
        m = re.search(r"20(\d\d)[_-]" + months, paper_id)
        if m:
            month, year = m[2], m[1]
        elif "2017" in paper_id:
            month, year = "aug", "17"
        else:
            return None
    tag = {"jul": "jy", "sep": "sept"}.get(month, month) + year
    return tag if tag in TAGS else None


def load_bank(subject_id: str):
    folder = SUBJECTS / subject_id
    rows = json.loads((folder / "questions.json").read_text(encoding="utf-8"))
    extra = folder / "questions_sep16_p2.json"
    if subject_id == "chemical_sciences" and extra.exists():
        rows += json.loads(extra.read_text(encoding="utf-8"))
    return rows


def number_of(q):
    n = q.get("question_no") or q.get("question_number")
    return int(n) if n else int(re.findall(r"(\d+)$", q["id"])[0])


def download(url: str, dest: Path):
    last = "unknown"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "gset-test-series source check"})
            data = urllib.request.urlopen(req, timeout=90).read()
            if data[:5] != b"%PDF-":
                return "not a PDF"
            dest.write_bytes(data)
            return None
        except urllib.error.HTTPError as exc:
            last = f"HTTP {exc.code}"
            if exc.code == 404:
                return last
        except Exception as exc:  # network errors are retried, then reported
            last = f"{type(exc).__name__}: {exc}"[:160]
        time.sleep(4 * (attempt + 1))
    return last


# One thread per tesseract process; pages are read in parallel instead.
ENV = dict(os.environ, OMP_THREAD_LIMIT="1")


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, errors="replace", env=ENV).stdout


def page_count(pdf: Path):
    m = re.search(r"Pages:\s+(\d+)", run("pdfinfo", str(pdf)))
    return int(m[1]) if m else 0


def ocr(pdf: Path, work: Path, dpi: int, psm: int, lang="eng", first=None, last=None):
    prefix = work / f"{pdf.stem}_{dpi}_{lang}_{first}"
    rng = (["-f", str(first)] if first else []) + (["-l", str(last)] if last else [])
    subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", *rng, str(pdf), str(prefix)], capture_output=True)
    pages = sorted(work.glob(prefix.name + "*.png"))
    with cf.ThreadPoolExecutor(4) as ex:
        texts = list(ex.map(lambda p: run("tesseract", str(p), "-", "-l", lang, "--psm", str(psm)), pages))
    for p in pages:
        p.unlink()
    return texts


def ocr_columns(pdf: Path, work: Path, dpi: int):
    """OCR of the left and right half of each page, for papers printed in two columns."""
    m = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", run("pdfinfo", str(pdf)))
    if not m:
        return []
    width, height = (int(float(v) / 72 * dpi) for v in m.groups())
    texts = []
    for side, x in (("L", 0), ("R", int(width * 0.48))):
        prefix = work / f"{pdf.stem}_{side}"
        subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-x", str(x), "-y", "0", "-W", str(int(width * 0.52)),
                        "-H", str(height), str(pdf), str(prefix)], capture_output=True)
        pages = sorted(work.glob(prefix.name + "*.png"))
        with cf.ThreadPoolExecutor(4) as ex:
            texts.append("\n".join(ex.map(lambda p: run("tesseract", str(p), "-", "-l", "eng", "--psm", "4"), pages)))
        for p in pages:
            p.unlink()
    return texts


def parse_key(text: str, expected: int):
    pairs: dict[int, set] = {}
    for n, a in re.findall(r"(?<![\d.])(\d{1,3})\s*[.):|\-]?\s+\(?([ABCDXZ])\)?(?![A-Za-z])", text):
        if 1 <= int(n) <= 200:
            pairs.setdefault(int(n), set()).add(a)
    clean = {n: next(iter(v)) for n, v in pairs.items() if len(v) == 1}
    complete = all(n in clean for n in range(1, expected + 1))
    return clean, complete


def norm(text) -> str:
    # NFKD splits accented letters, so "Vyākaraṇa" compares equal to "Vyakarana".
    text = unicodedata.normalize("NFKD", str(text or "")).lower()
    return re.sub(r"[^a-z0-9]+", "", text)


def norm_map(raw: str):
    """Normalised text plus, for each character, its position in the raw text."""
    chars, index = [], []
    for i, c in enumerate(raw):
        for d in unicodedata.normalize("NFKD", c).lower():
            if "a" <= d <= "z" or "0" <= d <= "9":
                chars.append(d)
                index.append(i)
    return "".join(chars), index


def compare_text(q, doc: str):
    from rapidfuzz import fuzz
    stem = norm(q.get("question_en"))
    options = [norm(o) for o in (q.get("options_en") or [])]
    if len(stem) < 8 or not doc:
        return {"status": "partial", "stem": None, "options": []}
    probe = stem[:600]
    hit = fuzz.partial_ratio_alignment(probe, doc)
    start = hit.dest_start if hit else 0
    window = doc[start: start + len(stem) * 2 + sum(map(len, options)) * 3 + 500]
    scores = []
    for o in options:
        if not o:
            scores.append(None)            # symbol-only option, cannot be compared
        elif len(o) < 4:
            scores.append(100 if o in window else 0)
        else:
            scores.append(round(fuzz.partial_ratio(o, window)))
    s = round(hit.score) if hit else 0
    good = s >= 92 and all(x is not None and x >= 88 for x in scores)
    if not good and all(options):
        # Second way: the whole printed question, "stem (A) .. (B) .. (C) .. (D) ..", as one piece.
        whole = stem + "".join(letter + o for letter, o in zip("abcd", options))
        if len(whole) >= 40:
            h = fuzz.partial_ratio_alignment(whole, doc)
            piece = doc[h.dest_start - 20 if h and h.dest_start > 20 else 0: (h.dest_end if h else 0) + 40]
            parts = [round(fuzz.partial_ratio(o, piece)) for o in options]
            if h and h.score >= 93 and all(x >= 85 for x in parts):
                return {"status": "matched", "stem": round(h.score), "options": parts, "at": h.dest_start}
    return {"status": "matched" if good else "partial", "stem": s, "options": scores, "at": start}


def excerpt(raw, index, at, method):
    """Short piece of the paper at the best match, so a reviewer can compare it."""
    if at is None or at >= len(index):
        return ""
    return re.sub(r"\s+", " ", raw[index[at]: index[at] + 420])


def read_letters(pdf: Path, work: Path, expected: int):
    """Answers of a scanned key read letter by letter (see read_scanned_key.py)."""
    import cv2
    from read_scanned_key import read
    merged = {}
    for dpi in (300, 400):
        prefix = work / f"{pdf.stem}_letters{dpi}"
        subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-f", "1", "-l", "1", str(pdf), str(prefix)], capture_output=True)
        for page in sorted(work.glob(prefix.name + "*.png")):
            for n, a in enumerate(read(cv2.imread(str(page), 0), expected) or [], 1):
                if a:
                    merged.setdefault(n, set()).add(a)
            page.unlink()
    return {n: next(iter(v)) for n, v in merged.items() if len(v) == 1}


def check(code: str, out: Path, keys_only: bool = False):
    registry = json.loads((SUBJECTS / "subjects.json").read_text(encoding="utf-8"))["subjects"]
    subject = next(s for s in registry if s["code"] == code)
    papers: dict[str, list] = {}
    for q in load_bank(subject["id"]):
        papers.setdefault(q.get("paper_id") or q.get("paperId"), []).append(q)
    report = {"code": code, "subject_id": subject["id"], "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "papers": []}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for pid, rows in sorted(papers.items()):
            tag = tag_of(pid)
            entry = {"paper_id": pid, "questions": len(rows), "tag": tag}
            report["papers"].append(entry)
            if not tag:
                entry["error"] = "session not recognised"
                continue
            stored = {number_of(q): q for q in rows}
            key_url = f"{HOST}/anskey/paperII/{tag}/{tag}{code}.pdf"
            key_pdf = work / f"key_{tag}{code}.pdf"
            entry["key_url"] = key_url
            err = download(key_url, key_pdf)
            if err:
                entry["key"] = {"method": "unavailable", "error": err}
            else:
                expected = 50 if len(rows) < 100 else 100
                text = run("pdftotext", "-layout", str(key_pdf), "-")
                answers, complete = parse_key(text, expected)
                method = "text"
                if not complete:
                    method = "ocr"
                    votes = [parse_key("\n".join(ocr(key_pdf, work, d, p)), expected)[0] for d, p in ((200, 6), (300, 6), (400, 6), (300, 4), (300, 11))]
                    answers = {}
                    for n in range(1, expected + 1):
                        seen = [v[n] for v in votes if n in v]
                        best = max(set(seen), key=seen.count) if seen else None
                        if best and seen.count(best) >= 2 and seen.count(best) >= 0.75 * len(seen):
                            answers[n] = best
                    by_letter = read_letters(key_pdf, work, expected)
                    if by_letter:
                        method = "letters"
                        clash = [n for n, a in by_letter.items() if answers.get(n, a) != a]
                        answers = {**answers, **by_letter}
                        entry["ocr_clash"] = clash
                    if len(answers) < expected * 0.5:
                        method = "unreadable"
                diff, same, missing = [], 0, []
                for n, q in sorted(stored.items()):
                    if n not in answers:
                        missing.append(n)
                    elif (q.get("answer") or "Z") == answers[n]:
                        same += 1
                    else:
                        diff.append({"id": q["id"], "no": n, "stored": q.get("answer"), "official": answers[n]})
                head = re.sub(r"\s+", " ", text)[:240]
                entry["key"] = {"method": method, "same": same, "different": diff, "not_read": missing, "is_final": "FINAL" in text.upper() or None, "head": head}
            if keys_only or code in KEY_ONLY:
                continue
            paper_url = f"{HOST}/papers/paperII/{tag}/{tag}{code}.pdf"
            pdf = work / f"paper_{tag}{code}.pdf"
            entry["paper_url"] = paper_url
            err = download(paper_url, pdf)
            if err:
                entry["text"] = {"method": "unavailable", "error": err}
                continue
            pages = page_count(pdf)
            raw = run("pdftotext", str(pdf), "-")
            method = "text"
            latin = len(re.findall(r"[A-Za-z]", raw))
            if latin < 300 * max(pages, 1):
                method = "ocr"
                raw = "\n".join(ocr(pdf, work, 220, 4))
            doc, index = norm_map(raw)
            details = {q["id"]: compare_text(q, doc) for q in rows}
            sample = "".join(ocr(pdf, work, 200, 3, "eng+guj", min(4, pages), min(6, pages)))
            guj, lat = len(re.findall(r"[\u0A80-\u0AFF]", sample)), len(re.findall(r"[A-Za-z]", sample))
            if guj > 300 or sum(d["status"] == "matched" for d in details.values()) < 0.9 * len(rows):
                for side in ocr_columns(pdf, work, 240):
                    side_doc, side_index = norm_map(side)
                    for q in rows:
                        if details[q["id"]]["status"] != "matched":
                            new = compare_text(q, side_doc)
                            if new["status"] == "matched":
                                details[q["id"]] = new
            entry["text"] = {"method": method, "pages": pages,
                             "matched": sum(d["status"] == "matched" for d in details.values()),
                             "partial": {k: [d["stem"], d["options"], excerpt(raw, index, d.get("at"), method)] for k, d in details.items() if d["status"] != "matched"},
                             "script_sample": {"gujarati_chars": guj, "latin_chars": lat}}
            print(code, pid, "key", entry["key"].get("method"), entry["key"].get("same"), "diff", len(entry["key"].get("different", [])),
                  "| text", method, entry["text"]["matched"], "/", len(rows), "| gu/lat", guj, lat, flush=True)
            print("REPORT", json.dumps({**report, "papers": [entry]}, ensure_ascii=False, separators=(",", ":")), flush=True)
            time.sleep(1)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"official_check_{code}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if keys_only or code in KEY_ONLY:
        for entry in report["papers"]:
            print("REPORT", json.dumps({**report, "papers": [entry]}, ensure_ascii=False, separators=(",", ":")))
    for p in report["papers"]:
        k = p.get("key", {})
        print("KEY", code, p["paper_id"], k.get("method"), "same", k.get("same"), "diff", k.get("different"), "unread", len(k.get("not_read", [])), k.get("error", ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("codes", nargs="+")
    ap.add_argument("--out", default="official_check")
    ap.add_argument("--keys-only", action="store_true", help="compare answers only, not question text")
    a = ap.parse_args()
    for c in a.codes:
        check(c, Path(a.out), a.keys_only)
