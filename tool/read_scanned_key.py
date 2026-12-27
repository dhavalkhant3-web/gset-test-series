#!/usr/bin/env python3
"""Read a scanned GSET answer key letter by letter.

The old keys are typed tables: question numbers in one column, one capital
letter per row in another. Each letter is cut out by position and recognised on
its own, which avoids the row mix-ups of whole-page OCR. If the table does not
have exactly the expected number of rows, nothing is returned.
"""
import collections, subprocess, sys, tempfile
from pathlib import Path

import cv2
import numpy as np


def ocr_letters(cells):
    """Recognise many single letters at once: one letter per line, spaced widely."""
    tiles = []
    for c in cells:
        h, w = c.shape
        s = 48 / h
        g = cv2.resize(c, (max(1, int(w * s)), 48), interpolation=cv2.INTER_CUBIC)
        tile = np.full((96, 160), 255, np.uint8)
        x = (160 - g.shape[1]) // 2
        tile[24:72, x:x + g.shape[1]] = g
        tiles.append(tile)
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, t in enumerate(tiles):
            f = Path(tmp) / f"{i}.png"
            cv2.imwrite(str(f), t)
        listing = Path(tmp) / "list.txt"
        listing.write_text("\n".join(str(Path(tmp) / f"{i}.png") for i in range(len(tiles))))
        text = subprocess.run(["tesseract", str(listing), "-", "--psm", "10", "-c", "tessedit_char_whitelist=ABCDXZ"],
                              capture_output=True, text=True).stdout
        out = [p.strip()[:1] for p in text.split("\f")][:len(tiles)]
    return out + [""] * (len(tiles) - len(out))


def glyph(cell):
    """The letter itself, trimmed and scaled, for comparing letters on the same page."""
    ink = cell < 150
    ys, xs = np.where(ink)
    if len(ys) < 20:
        return None
    box = cell[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    g = 255 - cv2.resize(box, (32, 40), interpolation=cv2.INTER_AREA).astype(np.float32)
    g = cv2.GaussianBlur(g, (3, 3), 0)
    g -= g.mean()
    return g / (np.linalg.norm(g) + 1e-6)


def recognise(cells):
    """OCR several versions of each letter, then settle the rest from letters already read on this page."""
    versions = [cells,
                [cv2.threshold(c, 150, 255, cv2.THRESH_BINARY)[1] for c in cells],
                [cv2.GaussianBlur(c, (5, 5), 0) for c in cells],
                [cv2.erode(c, np.ones((3, 3), np.uint8)) for c in cells]]
    reads = [ocr_letters(v) for v in versions]
    votes = [[r[i] for r in reads if r[i]] for i in range(len(cells))]
    sure = [v[0] if v and len(set(v)) == 1 else "" for v in votes]
    if sum(bool(s) for s in sure) < len(cells) * 0.3:
        return sure
    glyphs = [glyph(c) for c in cells]
    out = []
    for i, g in enumerate(glyphs):
        if g is None:
            out.append("")
            continue
        score = collections.defaultdict(list)
        for j, s in enumerate(sure):
            if s and j != i and glyphs[j] is not None:
                score[s].append(float((g * glyphs[j]).sum()))
        ranked = sorted(((float(np.mean(sorted(v)[-3:])), s) for s, v in score.items()), reverse=True)
        if not ranked:
            out.append("")
        elif sure[i]:
            # OCR and the look-alike test must not contradict each other.
            out.append(sure[i] if ranked[0][1] == sure[i] or len(score.get(sure[i], [])) == 0 else "")
        else:
            clear = ranked[0][0] > 0.75 and (len(ranked) == 1 or ranked[0][0] - ranked[1][0] > 0.05)
            out.append(ranked[0][1] if clear and len(ranked) >= 3 else "")
    return out


def columns(gray):
    """Vertical runs of single characters, as lists of boxes sorted from top to bottom."""
    height, width = gray.shape
    k = width / 2480  # sizes below are for 300 dpi A4
    ink = (gray < 150).astype(np.uint8)
    n, _, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    boxes = [tuple(int(v) for v in s[:4]) for s in stats[1:] if 16 * k <= s[3] <= 60 * k and 10 * k <= s[2] <= 60 * k and s[4] > 60 * k * k]
    boxes = [b for b in boxes if height * 0.12 < b[1] < height * 0.95]
    boxes.sort(key=lambda b: b[0] + b[2] / 2)
    groups = []
    for b in boxes:
        c = b[0] + b[2] / 2
        if groups and c - groups[-1][-1][0] - groups[-1][-1][2] / 2 < 7 * k:
            groups[-1].append(b)
        else:
            groups.append([b])
    return [sorted(g, key=lambda b: b[1]) for g in groups if len(g) >= 20], k


def regular(col, rows):
    """Follow evenly spaced rows down the column.

    Returns one box per row (a missing letter gets a predicted box), or None
    unless the run is exactly `rows` long: first and last row must be printed,
    with nothing printed one row above or below.
    """
    if len(col) < rows * 0.85:
        return None
    mid = [b[1] + b[3] / 2 for b in col]
    pitch = float(np.median(np.diff(mid)))
    if pitch <= 0:
        return None

    def near(y):
        i = min(range(len(mid)), key=lambda j: abs(mid[j] - y))
        return i if abs(mid[i] - y) < 0.3 * pitch else None

    typical = (int(np.median([b[2] for b in col])), int(np.median([b[3] for b in col])))
    best = None
    for start in range(len(col)):
        if near(mid[start] - pitch) is not None:
            continue
        run, y, x, hits, step = [col[start]], mid[start], col[start][0], 1, pitch
        for _ in range(rows - 1):
            y += step
            i = near(y)
            if i is None:
                run.append((x, int(y - typical[1] / 2), *typical))
            else:
                step = 0.8 * step + 0.2 * (mid[i] - (y - step)) if hits > 3 else step
                y, x = mid[i], col[i][0]
                run.append(col[i])
                hits += 1
        if near(y) is None or near(y + step) is not None or hits < rows * 0.85:
            continue
        if best is None or hits > best[0]:
            best = (hits, run)
    return best[1] if best else None


def read(gray, expected=50):
    cols, k = columns(gray)
    for per_column, count in ((expected, 1), (expected // 2, 2)):
        found = []
        for col in cols:
            run = regular(col, per_column)
            if not run:
                continue
            pad = max(1, int(3 * k))
            letters = recognise([gray[max(0, y - pad):y + h + pad, max(0, x - pad):x + w + pad] for x, y, w, h in run])
            # A column of digits is rejected by the letter whitelist.
            good = sum(a in "ABCD" and a != "" for a in letters)
            spread = len(collections.Counter(a for a in letters if a))
            found.append((good, spread, run[0][0], letters))
        found = [f for f in found if f[0] >= per_column * 0.85 and f[1] >= 4]
        # Answers stand to the right of their question numbers.
        found.sort(key=lambda f: f[2])
        if count == 1 and found:
            return found[-1][3]
        if count == 2 and len(found) >= 2:
            return found[-2][3] + found[-1][3] if len(found) == 2 else None
    return None


if __name__ == "__main__":
    for name in sys.argv[1:]:
        print(name, "".join(a or "?" for a in read(cv2.imread(name, 0)) or []))
