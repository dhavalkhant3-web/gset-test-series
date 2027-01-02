#!/usr/bin/env python3
"""Save the printed text of the 14 Law questions flagged "Scan text unclear".

Downloads seven public GSET Law papers, nothing else, and keeps only the parts
of the pages with these questions plus a manifest. It never edits a bank.
"""
import hashlib, json, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from PIL import Image

HOST = "https://gujaratset.ac.in/assets/papers/paperII/"
OUT = Path(__file__).resolve().parents[1] / "reports/evidence/law_unclear"
# session: {question number: words printed in it}
WANTED = {
    "jy04": {42: "minds beat found enemy talks liable furtherance encouragement"},
    "sept18": {10: "empowered impose compulsory services purposes prohibits forced labour"},
    "dec21": {1: "Jurisprudence notion synthesis systematic arrangement endeavours ascertain"},
    "nov22": {
        9: "changing society Cardozo Friedman Hart Julius Stone growth",
        12: "Minerva Mudghal Shreya Singhal Coelho converted Christian",
        16: "chronologically Golak Sajjan Keshavanand Shankari pronouncement",
        17: "Interim Veethiswaran Bodhisattwa Basu Polluter Vellor",
        34: "Doli Incapax Dementia Ignorantia necessitas lunacy",
        62: "Consideration custody Welfare Wishes parents children",
        71: "crackers Diwali Silence castle toxic fumes Vehicular Thilakan",
    },
    "nov23": {89: "Technology blocking intermediary violation privacy Computer liability"},
    "dec24": {84: "inserted Trade Marks Madrid Protocol registration Amendment"},
    "nov25": {48: "Umar Javed Coal monopolies Alphabet Android dominance", 52: "agent competent minor principal consideration agency"},
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def download(url, path):
    opener = urllib.request.build_opener(NoRedirect)
    for attempt in range(4):
        try:
            data = opener.open(url, timeout=120).read()
            if not data.startswith(b"%PDF"):
                raise OSError("not a PDF")
            path.write_bytes(data)
            return data
        except OSError as exc:
            print("retry", url, exc)
            time.sleep(8 * (attempt + 1))
    return None


def words(png):
    out = subprocess.run(["tesseract", str(png), "-", "--psm", "4", "tsv"], capture_output=True, text=True, check=True).stdout
    rows = [r.split("\t") for r in out.splitlines()[1:]]
    return [(int(r[6]), int(r[7]), r[11].strip()) for r in rows if len(r) > 11 and r[11].strip()]


def number_tops(page, n, width):
    return sorted(y for x, y, t in page if re.fullmatch(rf"\W{{0,2}}{n}\W{{0,2}}", t) and (x < width * 0.2 or width * 0.42 < x < width * 0.58))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest, failed = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for tag, questions in WANTED.items():
            url = f"{HOST}{tag}/{tag}16.pdf"
            pdf = Path(tmp) / f"{tag}16.pdf"
            data = download(url, pdf)
            if data is None:
                failed.append(url)
                print("DOWNLOAD FAILED", url)
                continue
            entry = {"url": url, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "images": []}
            manifest.append(entry)
            print("DOWNLOADED", url, len(data))
            subprocess.run(["pdftoppm", "-r", "170", "-gray", "-png", str(pdf), str(Path(tmp) / tag)], check=True)
            pngs = sorted(Path(tmp).glob(f"{tag}-*.png"))
            pages = [words(p) for p in pngs]
            for n, phrase in questions.items():
                keys = {w.lower() for w in phrase.split()}
                hits = [[y for x, y, t in p if re.sub(r"\W", "", t).lower() in keys] for p in pages]
                seen = [len({re.sub(r"\W", "", t).lower() for _, _, t in p} & keys) for p in pages]
                best = max(range(len(pages)), key=lambda i: seen[i])
                if seen[best] < 3:
                    print("NOT FOUND", tag, n, seen)
                    continue
                image = Image.open(pngs[best])
                w, h = image.size
                ys = sorted(hits[best])
                first = ys[len(ys) // 4]
                above = [y for y in number_tops(pages[best], n, w) if y <= first + 60]
                top = above[-1] if above else max(0, ys[0] - 120)
                below = [y for y in number_tops(pages[best], n + 1, w) if y > top + 40]
                parts = [(best, top, below[0] if below else int(h * 0.95))]
                if not below and best + 1 < len(pages):
                    nxt = [y for y in number_tops(pages[best + 1], n + 1, w) if y > h * 0.1]
                    if nxt:
                        parts.append((best + 1, int(h * 0.03), nxt[0]))
                for k, (i, a, b) in enumerate(parts):
                    name = f"law_{tag}_q{n}{'_part2' if k else ''}.png"
                    Image.open(pngs[i]).crop((0, max(0, a - 16), w, b)).save(OUT / name)
                    entry["images"].append({"file": name, "question": n, "pdf_page": i + 1})
                    print("SAVED", name, "page", i + 1, "words", seen[best], "of", len(keys))
    (OUT / "manifest.json").write_text(json.dumps({"downloaded": manifest, "failed": failed}, indent=1) + "\n")
    return 1 if failed and not manifest else 0


if __name__ == "__main__":
    sys.exit(main())
