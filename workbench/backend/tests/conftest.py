import hashlib
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.dirname(HERE)
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

MONTH = {"dec": "December", "jan": "January", "sep": "September", "aug": "August", "jy": "July"}

# 13 sessions -> 52 papers/keys + syllabus + 2 problem files = 55 PDFs
SESSIONS = ["dec02", "dec04", "dec06", "dec08", "jan11", "dec11", "dec12", "dec13", "dec14",
            "sep16", "aug17", "sep18", "dec19"]


def make_pdf(path, pages):
    """pages: list of list-of-lines. Uses PyMuPDF if installed, else reportlab."""
    try:
        import fitz  # type: ignore
        if getattr(fitz, "__name__", "") == "fitz" and hasattr(fitz, "Document") or hasattr(fitz, "open"):
            doc = fitz.open()
            if not hasattr(doc, "new_page"):
                raise ImportError
            for lines in pages:
                pg = doc.new_page()
                y = 72
                for ln in lines:
                    pg.insert_text((60, y), ln, fontsize=10)
                    y += 14
            doc.save(str(path))
            doc.close()
            return
    except ImportError:
        pass
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(path))
    for lines in pages:
        y = 780
        for ln in lines:
            c.drawString(60, y, ln)
            y -= 14
        c.showPage()
    c.save()


def session_name(code):
    mon = "".join(ch for ch in code if ch.isalpha())
    yy = int("".join(ch for ch in code if ch.isdigit()))
    return f"{MONTH[mon]} {2000 + yy}"


def qp_pages(session, paper, n=10):
    roman = {2: "II", 3: "III"}[paper]
    head = [f"GUJARAT STATE ELIGIBILITY TEST {session.upper()}", "LIFE SCIENCE", f"PAPER-{roman}",
            "Question Booklet", "Roll No ________"]
    pages, cur = [], list(head)
    for q in range(1, n + 1):
        cur += [f"{q}. ({roman}) Q{q} of {session}: which statement about Ca² ions at 5 µm is correct?",
                "(A) first option", "(B) second option ± 2", "(C) third option", "(D) fourth option"]
        if q == n // 2:
            pages.append(cur)
            cur = []
    pages.append(cur)
    return pages


def key_pages(session, paper, answers):
    roman = {2: "II", 3: "III"}[paper]
    lines = [f"GUJARAT STATE ELIGIBILITY TEST {session.upper()}", f"LIFE SCIENCE PAPER-{roman}", "FINAL ANSWER KEY"]
    lines += [f"{i} {a}" for i, a in enumerate(answers, 1)]
    return [lines]


def answers_for(code, paper, n=10):
    seed = int(hashlib.sha256(f"{code}{paper}".encode()).hexdigest(), 16)
    return ["ABCD"[(seed >> (2 * i)) & 3] for i in range(n)]


def build_life_science_set(folder):
    """Synthetic stand-in for the user's 55-PDF Life Science set (names follow the
    legacy convention: answer keys carry a '(1)' suffix)."""
    os.makedirs(folder, exist_ok=True)
    names = []
    for s in SESSIONS:
        sess = session_name(s)
        for paper in (2, 3):
            n = f"{s}p{paper}04.pdf"
            make_pdf(os.path.join(folder, n), qp_pages(sess, paper))
            k = f"{s}p{paper}04 (1).pdf"
            make_pdf(os.path.join(folder, k), key_pages(sess, paper, answers_for(s, paper)))
            names += [n, k]
    make_pdf(os.path.join(folder, "04 syllabus.pdf"),
             [["GSET LIFE SCIENCE (04) SYLLABUS", "Unit 1 Molecules and their Interaction Relevant to Biology",
               "Structure of atoms, molecules and chemical bonds.", "Unit 2 Cellular Organization",
               "Membrane structure and function.", "Unit 3 Fundamental Processes", "DNA replication, repair."]])
    make_pdf(os.path.join(folder, "dec0204.pdf"), qp_pages("December 2002", 3, n=4))   # legacy name, no paper token
    make_pdf(os.path.join(folder, "scan_0007.pdf"), [[]])                              # scanned page, no text
    names += ["04 syllabus.pdf", "dec0204.pdf", "scan_0007.pdf"]
    return names


def snapshot(folder):
    out = {}
    for root, _d, files in os.walk(folder):
        for f in files:
            p = os.path.join(root, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, folder)] = hashlib.sha256(fh.read()).hexdigest()
    return out


@pytest.fixture(scope="session")
def ls_set(tmp_path_factory):
    d = tmp_path_factory.mktemp("lifescience_src")
    names = build_life_science_set(str(d))
    return d, names
