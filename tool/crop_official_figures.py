#!/usr/bin/env python3
"""Crop single questions, with their figures, from official GSET papers.

The crop is the printed question itself; nothing is redrawn. Look at every crop
before linking it from a question. Needs poppler-utils, tesseract-ocr, Pillow.
"""
import re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from PIL import Image

HOST = "https://gujaratset.ac.in/assets/papers/paperII"
OUT = Path(__file__).resolve().parents[1] / "assets/images"
DPI = 200
# output name: (session, subject code, question number, page or None)
FIGURES = {
    "chemical_aug17_q21": ("aug17", "03", 21, 9),
    "chemical_aug17_q32": ("aug17", "03", 32, 11),
    "chemical_aug17_q33": ("aug17", "03", 33, 12),
    "chemical_aug17_q37": ("aug17", "03", 37, 14),
    "chemical_aug17_q45": ("aug17", "03", 45, 16),
    "chemical_nov25_q38": ("nov25", "03", 38, 12),
    "psychology_oct11_q30": ("oct11", "14", 30, None),
}


def run(*a):
    return subprocess.run(a, capture_output=True, text=True, check=True).stdout


def question_tops(png):
    """Top edge of every printed question number near the left margin."""
    rows = run("tesseract", str(png), "-", "--psm", "4", "tsv").splitlines()[1:]
    width = Image.open(png).width
    found = {}
    for row in rows:
        c = row.split("\t")
        m = re.fullmatch(r"(\d{1,3})[.),]?", c[11].strip()) if len(c) > 11 else None
        if m and int(c[6]) < width * 0.2 and 1 <= int(m[1]) <= 100:
            found.setdefault(int(m[1]), int(c[7]))
    return found


def main():
    done, missing = [], []
    with tempfile.TemporaryDirectory() as tmp:
        cache = {}
        for name, (tag, code, number, page) in FIGURES.items():
            key = tag + code
            if key not in cache:
                pdf = Path(tmp) / f"{key}.pdf"
                for attempt in range(5):
                    try:
                        pdf.write_bytes(urllib.request.urlopen(f"{HOST}/{tag}/{key}.pdf", timeout=120).read())
                        break
                    except OSError as exc:
                        print("retry", key, exc)
                        time.sleep(10 * (attempt + 1))
                subprocess.run(["pdftoppm", "-r", str(DPI), "-png", str(pdf), str(Path(tmp) / key)], check=True)
                pages = sorted(Path(tmp).glob(f"{key}-*.png"))
                cache[key] = [(p, question_tops(p)) for p in pages]
            around = (number - 2, number - 1, number + 1, number + 2)
            hits = [(n, p, tops) for n, (p, tops) in enumerate(cache[key], 1)
                    if n > 2 and (page is None or abs(n - page) <= 1) and (number in tops or number - 1 in tops or number + 1 in tops)]
            hits.sort(key=lambda h: (-(number in h[2]), -sum(k in h[2] for k in around)))
            if not hits:
                missing.append(name)
                print("NOT FOUND", name, [(n, sorted(t)) for n, (_, t) in enumerate(cache[key], 1)])
                continue
            n, png, tops = hits[0]
            image = Image.open(png).convert("RGB")
            if number not in tops:  # number unreadable: keep everything between its neighbours
                tops[number] = tops.get(number - 1, int(image.height * 0.05))
            top = tops[number]
            below = [y for k, y in tops.items() if k > number and y > top]
            bottom = min(below) if below else int(image.height * 0.93)
            crop = image.crop((int(image.width * 0.04), max(0, top - 14), int(image.width * 0.96), bottom - 8))
            crop.save(OUT / f"{name}.png")
            done.append(name)
            print("CROPPED", name, "page", n, crop.size)
    print(len(done), "cropped;", "missing:", missing)
    return 0 if done else 1


if __name__ == "__main__":
    sys.exit(main())
