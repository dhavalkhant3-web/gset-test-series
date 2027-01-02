#!/usr/bin/env python3
"""Turn one official GSET paper (a PDF on disk) into a draft for review.

  python3 tool/paper_to_json.py PAPER.pdf --subject law --paper LAW-GSET-2022-NOV22-P2 \\
      --url https://gujaratset.ac.in/... [--key key.json] --out drafts/

It never downloads anything and never writes to a question bank. Every record
is a draft with review_flag true, OCR confidence, page and position, the PDF's
SHA-256, a duplicate check, a suggested syllabus unit, and a crop of the print.
If the paper is already in the bank, the differences are listed question by
question, and Gujarati text missing from the bank is offered as a candidate.

Needs poppler-utils, tesseract-ocr with eng (and guj for Gujarati), Pillow.
"""
import argparse, difflib, hashlib, json, math, re, subprocess, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS = ROOT / "assets/subjects"
DPI = 300
LOW = 80  # mean OCR confidence below this goes to manual review first
GUJARATI = re.compile(r"[\u0A80-\u0AFF]")


def ocr(image, lang):
    """Words with position and confidence, in reading order."""
    out = subprocess.run(["tesseract", str(image), "-", "-l", lang, "--psm", "4", "tsv"], capture_output=True, text=True, check=True).stdout
    words = []
    for row in out.splitlines()[1:]:
        c = row.split("\t")
        if len(c) > 11 and c[11].strip():
            words.append({"x": int(c[6]), "y": int(c[7]), "w": int(c[8]), "h": int(c[9]), "conf": float(c[10]), "t": c[11].strip(), "line": tuple(c[2:5])})
    return words


def gutter(image):
    """x of the vertical rule or white gap between two columns, else None."""
    small = image.convert("L").resize((800, round(800 * image.height / image.width)), Image.Resampling.BOX).point(lambda v: 255 if v < 170 else 0)
    height, pixel = small.height, small.load()
    inked = [y for y in range(height) if any(pixel[x, y] for x in range(80, 720, 3))]
    if len(inked) < 40:
        return None

    def longest(x):
        best = run = 0
        for y in range(height):
            run = run + 1 if pixel[x, y] or pixel[x + 1, y] else 0
            best = max(best, run)
        return best

    rule = max(range(330, 520), key=longest)
    if longest(rule) > max(60, 0.3 * len(inked)):
        return round((rule + 1) * image.width / 800)
    ink = [sum(1 for y in inked if pixel[x, y]) for x in range(800)]
    gap = min(range(340, 500), key=lambda x: sum(ink[x - 4:x + 5]))
    if sum(ink[gap - 4:gap + 5]) < 0.02 * 9 * len(inked) and min(sum(ink[80:gap]), sum(ink[gap:720])) > 30 * len(inked) * 0.5:
        return round((gap + 0.5) * image.width / 800)
    return None


def lines(words):
    """Printed lines. A question number read as its own line is joined to the text beside it."""
    grouped = defaultdict(list)
    for w in words:
        grouped[w["line"]].append(w)
    middle = lambda r: sorted(w["y"] + w["h"] / 2 for w in r)[len(r) // 2]
    left, right = (lambda r: min(w["x"] for w in r)), (lambda r: max(w["x"] + w["w"] for w in r))
    size = sorted(w["h"] for w in words)[len(words) // 2] if words else 0
    rows = []
    for r in sorted(grouped.values(), key=middle):
        beside = next((o for o in reversed(rows[-4:]) if abs(middle(o) - middle(r)) < 0.6 * size and (right(o) <= left(r) or right(r) <= left(o))), None)
        if beside is None:
            rows.append(list(r))
        else:
            beside.extend(r)
    return [sorted(r, key=lambda w: w["x"]) for r in rows]


def split_questions(rows, first, last, width, max_gap):
    """Cut a column at printed question numbers: the longest rising run near the left edge."""
    marks = []
    for i, row in enumerate(rows):
        head = re.fullmatch(r"\W{0,2}(\d{1,3})[.,]?\W?", row[0]["t"])
        if head and row[0]["x"] < width * 0.25 and first <= int(head[1]) <= last:
            marks.append((i, int(head[1])))
    best = []  # best[k]: longest run ending at mark k
    for k, (_, n) in enumerate(marks):
        before = [best[j] for j in range(k) if 0 < n - marks[j][1] <= max_gap]
        best.append(max(before, key=len, default=[]) + [k])
    run = max((r for r in best if marks[r[0]][1] - first <= max_gap), key=len, default=[])
    run = [marks[k] for k in run]
    # A digit lost by the reader leaves a bare "." at the edge. Use it only when the count fits exactly.
    bare = [i for i, row in enumerate(rows) if row[0]["t"] in (".", ",") and row[0]["x"] < width * 0.25]
    for (i, n), (j, m) in zip([(-1, first - 1)] + run, list(run)):
        between = [b for b in bare if i < b < j]
        if len(between) == m - n - 1:
            run += zip(between, range(n + 1, m))
    run.sort()
    found = []
    for k, (i, n) in enumerate(run):
        end = run[k + 1][0] if k + 1 < len(run) else len(rows)
        body = [rows[i][1:]] + rows[i + 1:end]
        found.append({"number": n, "rows": [r for r in body if r], "top": min(w["y"] for w in rows[i])})
    return found


def parse(block):
    """Stem and options (A)-(D) of one question."""
    words = [w for row in block["rows"] for w in row]
    text = "\n".join(" ".join(w["t"] for w in row) for row in block["rows"] if row)
    marks, position = [], 0
    for letter, alike in zip("ABCD", ("A4", "B38", "CGe", "DO0")):
        # "(B)" anywhere after the first option, or a damaged label that opens a line
        m = re.compile(rf"(?:(?<=\n)|^)[(\[{{|'‘]{{0,2}}\s?[{alike}]\s?[)\]}}]").search(text, position)
        n = re.compile(rf"[(\[{{]\s?{letter}\s?[)\]}}]").search(text, position) if marks else None
        m = min([x for x in (m, n) if x], key=lambda x: x.start(), default=None)
        if m is None:
            break
        marks.append((m.start(), m.end()))
        position = m.end()
    if len(marks) < 4:
        return text, [], words
    stem = text[:marks[0][0]]
    ends = [m[0] for m in marks[1:]] + [len(text)]
    options = [tidy(re.sub(r"\s+", " ", text[m[1]:e]).strip()) for m, e in zip(marks, ends)]
    return stem.strip(), options, words


def tokens(text):
    return [w for w in re.findall(r"[a-z\u0A80-\u0AFF]{3,}", text.lower())]


def tidy(option):
    """Repair answer codes such as "a-l, b-~2"; ordinary words stay as read."""
    option = option.lstrip(")}] ")
    if re.fullmatch(r"[a-e1-5l](\W{1,3}[a-e1-5l]{1,2}\b[,\s]*)([a-el1-5]{1,2}\W{1,3}[a-e1-5l]{1,2}\b[,\s]*)+", option):
        option = option.replace("l1", "1").replace("l", "1")
        option = re.sub(r"\s*[-~—–]+\s*[-~—–]*", "-", option)
    return option


def plain(text):
    return re.sub(r"[^a-z0-9\u0A80-\u0AFF]+", " ", str(text or "").lower()).strip()


class UnitSuggester:
    """Nearest mapped questions of the same subject; a suggestion, never a decision."""

    def __init__(self, bank):
        sys.path.insert(0, str(Path(__file__).parent))
        from mapping_state import mapping
        self.items = [(Counter(tokens(f"{q.get('question_en')} {q.get('options_en')}")), q.get("unit_id") or q.get("unit_number")) for q in bank if mapping(q) in ("confirmed", "content_reviewed")]
        seen = Counter(t for c, _ in self.items for t in c)
        self.idf = {t: math.log(len(self.items) / n) for t, n in seen.items()}

    def __call__(self, text):
        want, scored = set(tokens(text)), []
        for counts, unit in self.items:
            common = want & counts.keys()
            if common:
                scored.append((sum(self.idf[t] for t in common) / math.sqrt(1 + len(counts)), str(unit)))
        vote = Counter()
        for score, unit in sorted(scored, reverse=True)[:7]:
            vote[unit] += score
        if not vote:
            return None
        unit, score = vote.most_common(1)[0]
        return {"unit": unit, "share_of_votes": round(score / sum(vote.values()), 2), "method": "nearest mapped questions"}


def number_of(q):
    return int(re.search(r"\d+", str(q.get("question_number") or q.get("question_no") or q.get("source_question_number") or re.search(r"(\d+)$", q["id"])[1]))[0])


def compare(draft, stored):
    out = []
    pairs = [("stem", draft["question_en"], stored.get("question_en"))]
    pairs += [(f"option {l}", a, b) for l, a, b in zip("ABCD", draft["options_en"], stored.get("options_en") or [])]
    if not draft["options_en"]:
        out.append({"field": "options", "note": "not separated by the reader"})
    for field, a, b in pairs:
        if field == "stem":  # columns of a matching list may be read in another order
            x, y = Counter(plain(a).split()), Counter(plain(b).split())
            ratio = 2 * sum((x & y).values()) / max(1, sum(x.values()) + sum(y.values()))
        else:
            ratio = difflib.SequenceMatcher(None, plain(a), plain(b)).ratio()
        if ratio < (0.9 if field == "stem" else 0.999):
            out.append({"field": field, "similarity": round(ratio, 3), "print_ocr": a, "bank": b})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--subject", required=True, help="folder name in assets/subjects")
    ap.add_argument("--paper", required=True, help="paper_id used in the bank")
    ap.add_argument("--url", default="", help="official address of the PDF, kept as the source")
    ap.add_argument("--key", type=Path, help='JSON {"1": "A", ...} read from the official final key')
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--last", type=int, default=100)
    ap.add_argument("--max-gap", type=int, default=8, help="unread numbers tolerated in a row")
    ap.add_argument("--start-page", type=int, default=1, help="skip cover pages")
    ap.add_argument("--no-gujarati", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    data = a.pdf.read_bytes()
    if not data.startswith(b"%PDF"):
        sys.exit("not a PDF")
    digest = hashlib.sha256(data).hexdigest()
    bank_file = SUBJECTS / a.subject / "questions.json"
    bank = json.loads(bank_file.read_text(encoding="utf-8")) if bank_file.exists() else []
    stored = {number_of(q): q for q in bank if a.paper in (q.get("paper_id"), q.get("paperId"))}
    others = {}
    for f in SUBJECTS.glob("*/questions.json"):
        for q in json.loads(f.read_text(encoding="utf-8")):
            if a.paper not in (q.get("paper_id"), q.get("paperId")):
                others.setdefault(plain(q.get("question_en"))[:200], q["id"])
    key = {int(k): v for k, v in json.loads(a.key.read_text()).items()} if a.key else {}
    suggest = UnitSuggester(bank) if bank else (lambda text: None)
    (a.out / "crops").mkdir(parents=True, exist_ok=True)
    sides = {"en": {}, "gu": {}}
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", str(DPI), "-gray", "-png", "-f", str(a.start_page), str(a.pdf), f"{tmp}/p"], check=True)
        expected = {"en": a.first, "gu": a.first}
        for page, png in enumerate(sorted(Path(tmp).glob("p-*.png")), a.start_page):
            image = Image.open(png)
            cut = gutter(image)
            parts = [("en", 0, cut or image.width)] + ([("gu", cut, image.width)] if cut and not a.no_gujarati else [])
            for side, x0, x1 in parts:
                part = Path(tmp) / f"{side}.png"
                image.crop((x0 + (6 if x0 else 0), 0, x1 - 6, image.height)).save(part)
                rows = lines(ocr(part, "eng" if side == "en" else "guj+eng"))
                blocks = split_questions(rows, expected[side], a.last, x1 - x0, a.max_gap)
                for k, block in enumerate(blocks):
                    bottom = blocks[k + 1]["top"] - 8 if k + 1 < len(blocks) else round(image.height * 0.95)
                    block.update(page=page, box=[x0, max(0, block["top"] - 12), x1, bottom])
                    sides[side].setdefault(block["number"], block)
                    if side == "en":
                        image.crop((0, block["box"][1], image.width, bottom)).save(a.out / "crops" / f"q{block['number']:03d}.png")
                if blocks:
                    expected[side] = blocks[-1]["number"] + 1
    drafts, differences, reviews = [], [], Counter()
    for n in range(a.first, a.last + 1):
        en = sides["en"].get(n)
        if not en:
            reviews["question number not found"] += 1
            drafts.append({"number": n, "status": "NOT FOUND", "review_flag": True})
            continue
        stem, options, words = parse(en)
        conf = round(sum(w["conf"] for w in words) / max(1, len(words)), 1)
        reasons = [r for r, bad in (("low OCR confidence", conf < LOW), ("options not separated", len(options) != 4), ("empty option", len(options) == 4 and not all(options)), ("no official answer supplied", n not in key),
                                    ("figure words in stem", bool(re.search(r"figure|diagram|graph|shown", stem, re.I)))) if bad]
        d = {"id": f"{a.paper}-Q{n:03d}", "number": n, "paper_id": a.paper, "question_en": stem, "options_en": options, "question_gu": "", "options_gu": [],
             "answer": key.get(n), "review_flag": True, "review_reasons": reasons, "ocr_confidence_en": conf,
             "source": {"url": a.url, "sha256": digest, "page": en["page"], "box": en["box"], "dpi": DPI, "crop": f"crops/q{n:03d}.png"}}
        gu = sides["gu"].get(n)
        if gu:
            gstem, goptions, gwords = parse(gu)
            if GUJARATI.search(gstem):
                d.update(question_gu=gstem, options_gu=goptions, ocr_confidence_gu=round(sum(w["conf"] for w in gwords) / max(1, len(gwords)), 1))
        same = others.get(plain(stem)[:200])
        if same:
            d["possible_duplicate_of"] = same
        d["suggested_unit"] = suggest(f"{stem} {options}")
        if n in stored:
            q = stored[n]
            diff = compare(d, q)
            if key and key.get(n) != q.get("answer"):
                diff.append({"field": "answer", "official_key": key.get(n), "bank": q.get("answer")})
            if diff:
                differences.append({"id": q["id"], "crop": d["source"]["crop"], "ocr_confidence": conf, "differences": diff})
            d["bank_id"] = q["id"]
            d["gujarati_missing_in_bank"] = not str(q.get("question_gu") or "").strip()
        reviews.update(reasons)
        drafts.append(d)
    got = [d for d in drafts if d.get("question_en")]
    summary = {"paper": a.paper, "source_url": a.url, "sha256": digest, "expected": a.last - a.first + 1, "read": len(got), "with_four_options": sum(len(d["options_en"]) == 4 for d in got),
               "with_gujarati": sum(bool(d["question_gu"]) for d in got), "already_in_bank": len(stored), "questions_that_differ_from_bank": len(differences), "review_reasons": dict(reviews),
               "note": "Draft. Nothing here is verified and no bank was changed."}
    for name, value in (("draft.json", drafts), ("differences.json", differences), ("summary.json", summary)):
        (a.out / name).write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
