"""Test paper with figures and mathematical notation (December 2017, Life Science Paper-II)."""
import os


def _q(pg, y, n, stem_runs, opts, size=10):
    """stem_runs: list of (text, kind) with kind in n/sup/sub/symb."""
    import fitz
    x = 50
    first = True
    for text, kind in [(f"{n}. ", "n")] + stem_runs:
        if kind == "sup":
            pg.insert_text((x, y - 4), text, fontsize=6.5)
            x += fitz.get_text_length(text, fontsize=6.5)
        elif kind == "sub":
            pg.insert_text((x, y + 2.5), text, fontsize=6.5)
            x += fitz.get_text_length(text, fontsize=6.5)
        elif kind == "symb":
            pg.insert_text((x, y), text, fontsize=size, fontname="symb")
            x += fitz.get_text_length(text, fontname="symb", fontsize=size)
        else:
            pg.insert_text((x, y), text, fontsize=size)
            x += fitz.get_text_length(text, fontsize=size)
        first = False
    y += 15
    return y, opts


def _opts(pg, y, opts):
    for i, o in enumerate(opts):
        pg.insert_text((60, y), f"({'ABCD'[i]}) {o}", fontsize=10)
        y += 14
    return y + 6


def build_media_paper(path):
    import fitz
    doc = fitz.open()
    pg = doc.new_page()
    y = 50
    for ln in ["GUJARAT STATE ELIGIBILITY TEST DECEMBER 2017", "LIFE SCIENCE", "PAPER-II", "Question Booklet",
               "Roll No ________"]:
        pg.insert_text((50, y), ln, fontsize=10)
        y += 14
    y += 8
    y, _ = _q(pg, y, 1, [("If x", "n"), ("2", "sup"), (" = 16 and x is positive, then x equals", "n")], None)
    y = _opts(pg, y, ["4", "8", "16", "2"])
    y, _ = _q(pg, y, 2, [("The molecule written as H", "n"), ("2", "sub"), ("O is commonly called", "n")], None)
    y = _opts(pg, y, ["water", "hydrogen peroxide", "ozone", "methane"])
    y, _ = _q(pg, y, 3, [("The Greek letter ", "n"), ("a", "symb"), (" in alpha helix refers to a protein", "n")], None)
    y = _opts(pg, y, ["secondary structure", "primary structure", "quaternary structure", "lipid layer"])
    # 4: vector-drawn figure below the stem
    y, _ = _q(pg, y, 4, [("The structure shown in the figure below is a", "n")], None)
    pg.draw_circle((150, y + 30), 26, color=(0, 0, 0), width=1.2)
    pg.draw_circle((150, y + 30), 10, color=(0, 0, 0), fill=(0.6, 0.6, 0.6))
    pg.draw_line((176, y + 30), (230, y + 10), color=(0, 0, 0))
    y += 70
    y = _opts(pg, y, ["cell with nucleus", "ribosome", "centromere", "telomere"])
    # 5: embedded raster image
    y, _ = _q(pg, y, 5, [("Identify the organelle in the image given", "n")], None)
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 60, 40), False)
    pix.set_rect(pix.irect, (200, 230, 200))
    pg.insert_image(fitz.Rect(70, y, 160, y + 55), pixmap=pix)
    y += 72
    y = _opts(pg, y, ["chloroplast", "nucleus", "vacuole", "Golgi body"])
    pg2 = doc.new_page()
    y = 60
    # 6: built-up fraction a/b
    pg2.insert_text((50, y), "6. If p = 1 and q = 2, the value of the ratio", fontsize=10)
    pg2.insert_text((295, y - 6), "p", fontsize=10)
    pg2.draw_line((293, y - 3), (303, y - 3), color=(0, 0, 0), width=0.6)
    pg2.insert_text((295, y + 7), "q", fontsize=10)
    pg2.insert_text((310, y), "is", fontsize=10)
    y += 22
    y = _opts(pg2, y, ["0.5", "2", "1", "3"])
    pg2.insert_text((50, y), "7. Which enzyme joins Okazaki fragments during DNA replication?", fontsize=10)
    y = _opts(pg2, y + 15, ["DNA ligase", "Primase", "Helicase", "Topoisomerase"])
    pg2.insert_text((50, y), "8. Insulin is secreted by which cells of the pancreas?", fontsize=10)
    y = _opts(pg2, y + 15, ["beta cells", "alpha cells", "delta cells", "acinar cells"])
    doc.save(str(path))
    doc.close()


ANSWERS = "AAAACABA"


def build(folder):
    import fitz
    os.makedirs(folder, exist_ok=True)
    build_media_paper(os.path.join(folder, "dec17p204.pdf"))
    doc = fitz.open()
    pg = doc.new_page()
    lines = ["GUJARAT STATE ELIGIBILITY TEST DECEMBER 2017", "LIFE SCIENCE PAPER-II", "FINAL ANSWER KEY"] + \
        [f"{i} {a}" for i, a in enumerate(ANSWERS, 1)]
    for i, ln in enumerate(lines):
        pg.insert_text((60, 60 + 14 * i), ln, fontsize=10)
    doc.save(os.path.join(folder, "dec17p204 (1).pdf"))
    doc.close()
    return sorted(os.listdir(folder))
