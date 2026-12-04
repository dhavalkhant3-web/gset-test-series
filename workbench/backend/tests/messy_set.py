"""A deliberately messy, realistic GSET Life Science set used to test autonomous mode.

dec15p204.pdf      Paper-II: inline options, a figure question, a bilingual (English + Gujarati) Q1,
                   the last page printed twice (identical duplicates)
dec15p204 (1).pdf  final key, one answer (Q12) missing
dec15p304.pdf      Paper-III in two columns, written line by line across both columns (plain text read
                   interleaves the columns -> questions 1-5 lose their options)
dec15p304 (1).pdf  final key
jun16p204.pdf      Paper-II, SCANNED (image only) -> OCR
jun16p204 (1).pdf  final key
dec1604.pdf        legacy name without paper number; the cover says PAPER-II
dec16p204 (1).pdf  final key for it
04 syllabus.pdf    official syllabus with numbered upper-case unit headings (no word "Unit")
"""
import os
import re

from fontpaths import GUJ as GUJ_FONT     # Noto on Linux, Nirmala UI / Shruti on Windows

TOPICS = [
    ("Which enzyme joins Okazaki fragments during DNA replication?", ["DNA ligase", "Primase", "Helicase", "Topoisomerase"]),
    ("The Calvin cycle in photosynthesis takes place in the", ["stroma of the chloroplast", "thylakoid lumen", "mitochondrial matrix", "cytosol"]),
    ("Which hormone is secreted by the beta cells of the pancreas?", ["Insulin", "Glucagon", "Somatostatin", "Gastrin"]),
    ("Restriction endonucleases recognise", ["palindromic DNA sequences", "RNA hairpins", "protein domains", "lipid rafts"]),
    ("Hardy-Weinberg equilibrium assumes", ["random mating", "strong selection", "small population", "high mutation"]),
    ("Which immunoglobulin crosses the human placenta?", ["IgG", "IgM", "IgA", "IgE"]),
    ("The site of protein synthesis in the cell is the", ["ribosome", "lysosome", "peroxisome", "centriole"]),
    ("Krebs cycle enzymes are located in the", ["mitochondrial matrix", "outer membrane", "nucleus", "Golgi body"]),
    ("Which vector is used for Agrobacterium mediated plant transformation?", ["Ti plasmid", "pBR322", "lambda phage", "YAC"]),
    ("Nitrogen fixation in legume root nodules is carried out by", ["Rhizobium", "Nitrosomonas", "Azotobacter", "Nitrobacter"]),
    ("Which amino acid has an imino group in its ring?", ["Proline", "Glycine", "Alanine", "Serine"]),
    ("Population growth described by dN/dt = rN(1 - N/K) is", ["logistic growth", "exponential growth", "linear growth", "no growth"]),
]
FIGURE_Q = ("The structure shown in the figure below is a", ["nucleosome", "ribosome", "centromere", "telomere"])


def _pdf(path, pages, font_guj=False):
    """Mixed English/Gujarati lines are written run by run, each run in a font that has its glyphs."""
    import fitz
    font_guj = font_guj and bool(GUJ_FONT)
    gfont = fitz.Font(fontfile=GUJ_FONT) if font_guj else None
    doc = fitz.open()
    for lines in pages:
        pg = doc.new_page()
        y = 60
        for ln in lines:
            x = 50
            for run in _RUNS.findall(ln):
                if gfont and _GUJ_CH.match(run):
                    pg.insert_text((x, y), run, fontsize=10, fontname="guj", fontfile=GUJ_FONT)
                    x += gfont.text_length(run, fontsize=10)
                else:
                    pg.insert_text((x, y), run, fontsize=10, fontname="helv")
                    x += fitz.get_text_length(run, fontname="helv", fontsize=10)
            y += 14
    doc.save(str(path))
    doc.close()


_GUJ_CH = re.compile("[\u0A80-\u0AFF]")
_RUNS = re.compile("[\u0A80-\u0AFF]+(?:\\s+[\u0A80-\u0AFF]+)*|[^\u0A80-\u0AFF]+")


def _head(session, roman):
    return [f"GUJARAT STATE ELIGIBILITY TEST {session.upper()}", "LIFE SCIENCE", f"PAPER-{roman}",
            "Question Booklet", "Roll No ________"]


def paper2_dec15(path):
    p1 = _head("December 2015", "II")
    q, opts = TOPICS[0]
    p1 += [f"1. {q}", "(A) DNA ligase (B) Primase (C) Helicase (D) Topoisomerase",
           "1. DNA પ્રતિકૃતિ દરમિયાન ઓકાઝાકી ટુકડાઓ કયો ઉત્સેચક જોડે છે?",
           "(A) DNA લાઇગેઝ (B) પ્રાઇમેઝ (C) હેલિકેઝ (D) ટોપોઆઇસોમરેઝ"]
    for n in range(2, 8):
        q, o = TOPICS[n - 1] if n != 5 else FIGURE_Q
        p1 += [f"{n}. {q}"] + [f"({'ABCD'[i]}) {o[i]}" for i in range(4)]
    p2 = []
    for n in range(8, 11):
        q, o = TOPICS[n - 1]
        p2 += [f"{n}. {q}"] + [f"({'ABCD'[i]}) {o[i]}" for i in range(4)]
    p3 = []
    for n in (11, 12):
        q, o = TOPICS[n - 1]
        p3 += [f"{n}. {q}", f"(A) {o[0]} (B) {o[1]}", f"(C) {o[2]} (D) {o[3]}"]
    _pdf(path, [p1, p2, p3, list(p3)], font_guj=True)          # last page printed twice


def two_column_paper(path, session, roman, n=10):
    import fitz
    doc = fitz.open()
    pg = doc.new_page()
    y = 50
    for ln in _head(session, roman):
        pg.insert_text((50, y), ln, fontsize=10)
        y += 14
    left, right = [], []
    for k in range(n):
        q, o = TOPICS[k]
        lines = [f"{k + 1}. {q[:42]}"] + [f"({'ABCD'[i]}) {o[i][:22]}" for i in range(4)]
        (left if k < n // 2 else right).extend(lines)
    y0 = y + 10
    for i in range(max(len(left), len(right))):            # written row by row across both columns
        if i < len(left):
            pg.insert_text((40, y0 + 13 * i), left[i], fontsize=8)
        if i < len(right):
            pg.insert_text((320, y0 + 13 * i), right[i], fontsize=8)
    doc.save(str(path))
    doc.close()


def scanned_paper(path, session, roman, n=6):
    import fitz
    src = fitz.open()
    pg = src.new_page()
    y = 60
    for ln in _head(session, roman):
        pg.insert_text((50, y), ln, fontsize=12)
        y += 18
    for k in range(n):
        q, o = TOPICS[k]
        for ln in [f"{k + 1}. {q}"] + [f"({'ABCD'[i]}) {o[i]}" for i in range(4)]:
            pg.insert_text((50, y), ln, fontsize=11)
            y += 17
    pix = pg.get_pixmap(matrix=fitz.Matrix(3, 3))
    out = fitz.open()
    p2 = out.new_page(width=pg.rect.width, height=pg.rect.height)
    p2.insert_image(p2.rect, stream=pix.tobytes("png"))
    out.save(str(path))
    out.close()
    src.close()


def key(path, session, roman, answers):
    lines = [f"GUJARAT STATE ELIGIBILITY TEST {session.upper()}", f"LIFE SCIENCE PAPER-{roman}", "FINAL ANSWER KEY"]
    lines += [f"{i} {a}" if a else f"{i}" for i, a in enumerate(answers, 1)]
    _pdf(path, [lines])


def legacy_paper(path):
    pages = [_head("December 2016", "II")]
    for k in range(6):
        q, o = TOPICS[k + 4]
        pages[0] += [f"{k + 1}. {q}"] + [f"({'ABCD'[i]}) {o[i]}" for i in range(4)]
    _pdf(path, pages)


def syllabus(path):
    _pdf(path, [["GSET LIFE SCIENCE (04) SYLLABUS",
                 "1. MOLECULES AND THEIR INTERACTION RELEVANT TO BIOLOGY",
                 "Structure of atoms, amino acids proline glycine, enzyme kinetics, DNA ligase.",
                 "2. CELLULAR ORGANIZATION",
                 "Ribosome, lysosome, mitochondrial matrix, chloroplast stroma, organelles.",
                 "3. FUNDAMENTAL PROCESSES",
                 "DNA replication, Okazaki fragments, helicase, primase, protein synthesis.",
                 "4. APPLIED BIOLOGY",
                 "Restriction endonucleases, Ti plasmid vector, Agrobacterium transformation, transgenic plants.",
                 "5. ECOLOGY AND POPULATION GROWTH",
                 "Logistic growth, exponential growth, carrying capacity, Hardy-Weinberg equilibrium, random mating."]])


ANS_P2 = "ACADABDBAAA"          # 11 answers; Q12 missing in the key
ANS_P3 = "ABCDABCDAB"
ANS_SCAN = "ABADCA"
ANS_LEGACY = "CBDABA"


def build(folder) -> list:
    os.makedirs(folder, exist_ok=True)
    j = lambda n: os.path.join(folder, n)
    paper2_dec15(j("dec15p204.pdf"))
    key(j("dec15p204 (1).pdf"), "December 2015", "II", list(ANS_P2) + [""])
    two_column_paper(j("dec15p304.pdf"), "December 2015", "III")
    key(j("dec15p304 (1).pdf"), "December 2015", "III", list(ANS_P3))
    scanned_paper(j("jun16p204.pdf"), "June 2016", "II")
    key(j("jun16p204 (1).pdf"), "June 2016", "II", list(ANS_SCAN))
    legacy_paper(j("dec1604.pdf"))
    key(j("dec16p204 (1).pdf"), "December 2016", "II", list(ANS_LEGACY))
    syllabus(j("04 syllabus.pdf"))
    return sorted(os.listdir(folder))
