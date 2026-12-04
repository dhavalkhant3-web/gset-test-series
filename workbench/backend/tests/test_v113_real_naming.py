"""V1.13: the real Life Science folder's naming - dec0204.pdf = Paper-II (no 'p'), dec02p304.pdf = Paper-III,
'<name> (1).pdf' = its answer key, often an answer table without any title."""
import json

import pytest

import gset_classifier as gc
import workbench_core as core
from conftest import make_pdf

N = 20
ANS = "ABCDDCBAABCDDCBAABCD"


def qp(path, session, cover_paper, n=N):
    head = [f"GUJARAT STATE ELIGIBILITY TEST {session.upper()}", "LIFE SCIENCE"]
    if cover_paper:
        head.append(cover_paper)
    head += ["Question Booklet", "Roll No ____"]
    lines = list(head)
    for q in range(1, n + 1):
        lines += [f"{q}. Which statement about enzyme number {q} in {session} is correct?",
                  "(A) first option", "(B) second option", "(C) third option", "(D) fourth option"]
    make_pdf(path, [lines[i:i + 45] for i in range(0, len(lines), 45)])


def key(path, titled):
    lines = ["GSET FINAL ANSWER KEY LIFE SCIENCE"] if titled else []
    lines += [f"{i}   {a}" for i, a in enumerate(ANS[:N], 1)]
    make_pdf(path, [lines])


@pytest.fixture()
def run(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    qp(src / "dec0204.pdf", "December 2002", "PAPER-II")          # no 'p': cover says Paper-II
    key(src / "dec0204 (1).pdf", titled=False)                     # answer table without a title
    qp(src / "dec02p304.pdf", "December 2002", "PAPER-III")
    key(src / "dec02p304 (1).pdf", titled=True)
    qp(src / "aug1704.pdf", "August 2017", None)                   # cover silent; aug17p304 exists
    key(src / "aug1704 (1).pdf", titled=False)
    qp(src / "aug17p304.pdf", "August 2017", "PAPER-III")
    key(src / "sept13p304 (1).pdf", titled=False)                  # untitled Paper-III key
    qp(src / "sept13p304.pdf", "September 2013", "PAPER-III")
    qp(src / "dec1904.pdf", "December 2019", "PAPER-II")           # '1904' = 2019 + subject 04
    key(src / "dec1904 (1).pdf", titled=False)
    qp(src / "jy0404.pdf", "July 2004", "PAPER-I")                 # cover says Paper-I: not decided
    w = core.Workbench(tmp_path / "data", autonomous=True)
    w.ingest([(p.name, open(p, "rb")) for p in sorted(src.iterdir())], "04", "Life Sciences")
    res = w.run_complete_processing("04", "Life Sciences")
    with w.connect() as c:
        files = {r["original_name"]: dict(r) for r in c.execute("SELECT * FROM pdf_files")}
        ws = {(r["exam_session"], r["paper_type"]): (r[2], r[3]) for r in c.execute(
            """SELECT p.exam_session, p.paper_type, COUNT(q.id), SUM(q.verification_status='VERIFIED')
               FROM papers p JOIN questions q ON q.paper_id=p.id WHERE p.merged_into IS NULL GROUP BY p.id""")}
    return w, res, files, ws


def test_dec1904_is_2019_subject_04():
    f = gc.parse_filename("dec1904.pdf")
    assert (f.session, f.subject_code) == ("December 2019", "04")


def test_plain_names_are_paper_two_and_untitled_tables_are_keys(run):
    _w, _res, files, _ws = run
    f = lambda n: (files[n]["doc_type"], files[n]["paper_type"], files[n]["exam_session"], files[n]["status"])
    assert f("dec0204.pdf") == ("QUESTION_PAPER", "Paper-II", "December 2002", "OK")
    assert f("dec0204 (1).pdf") == ("ANSWER_KEY", "Paper-II", "December 2002", "OK")
    assert f("aug1704.pdf") == ("QUESTION_PAPER", "Paper-II", "August 2017", "OK")
    assert f("aug1704 (1).pdf") == ("ANSWER_KEY", "Paper-II", "August 2017", "OK")
    assert f("sept13p304 (1).pdf") == ("ANSWER_KEY", "Paper-III", "September 2013", "OK")
    assert f("dec1904.pdf")[:3] == ("QUESTION_PAPER", "Paper-II", "December 2019")
    assert f("dec1904 (1).pdf")[:2] == ("ANSWER_KEY", "Paper-II")


def test_paper_one_cover_is_not_decided_automatically(run):
    _w, res, files, _ws = run
    assert files["jy0404.pdf"]["status"] == "REVIEW_REQUIRED"
    left = {x["file"]: x["reason"] for x in res["steps"]["auto_resolve_classification"]["result"]["still_review_required"]}
    assert "Paper-I" in left["jy0404.pdf"]


def test_every_paper_two_and_three_is_verified(run):
    _w, _res, _files, ws = run
    for k in [("December 2002", "Paper-II"), ("December 2002", "Paper-III"), ("August 2017", "Paper-II"),
              ("August 2017", "Paper-III"), ("September 2013", "Paper-III"), ("December 2019", "Paper-II")]:
        if k == ("August 2017", "Paper-III"):
            assert ws[k][1] == 0          # its key is missing: nothing verified without the official key
            continue
        assert ws[k] == (N, N), (k, ws.get(k))


# ------------------------------------------------------------------ real GSET OCR text (Aug 2017 / Nov 2025)
REAL_OCR = '''"4 noise line
| 1. Which amino acid is not commonly found in an alpha helix ?
) (A)  Glutanine (B) Arginine {(C) Proline (D) Tryptophan
2. Enzyme not involved in DNA replication :
(A) Helicase (B) Topoisomerase
(C) Reverse transcriptase (0)  Primase
3. DNA strands are anti-parallel because of :
(A) hydrogen 'bonds (8) _ phosphodiester bonds
(C) disulphide bonds (D)  Glycosidic bonds
| 4. Okazaki fragments are formed in : |
(A) Synthesis of the lagging strand of DNA
B) The splicing of m-RNA
(C) The neurons of vertebrates * : .
(D) The oocytes of amphibians |
Life Sci.–III 3 [P.T.O.]
6. Polysaccharide found in the exoskeleton of insects in :
(A) Chitin | (B) Chondrosamine |
7 | (C)  Insalin (D) Hyaluronic acid
7. The 50 S ribosomal subunit is present in :
(4) Eukaryotic cell (B)  Prokaryotic cell
| (C) Viruses (D) Green algae
8. Balbiani rings are found in: | |
| (A) Polysomes
{B) Autosomes
(C) Polytenic chromosomes
©) Sex chromosomes |
Pash We ee 64]'''


def test_real_ocr_text_is_cleaned_and_parsed():
    qs = {q["qno"]: q for q in core.parse_candidates_from_pages([(3, core.clean_ocr_text(REAL_OCR), 0)])}
    want = {"1": ("Glutanine", "Arginine", "Proline", "Tryptophan"),
            "2": ("Helicase", "Topoisomerase", "Reverse transcriptase", "Primase"),
            "3": ("hydrogen 'bonds", "phosphodiester bonds", "disulphide bonds", "Glycosidic bonds"),
            "4": ("Synthesis of the lagging strand of DNA", "The splicing of m-RNA", "The neurons of vertebrates",
                  "The oocytes of amphibians"),
            "6": ("Chitin", "Chondrosamine", "Insalin", "Hyaluronic acid"),
            "7": ("Eukaryotic cell", "Prokaryotic cell", "Viruses", "Green algae"),
            "8": ("Polysomes", "Autosomes", "Polytenic chromosomes", "Sex chromosomes")}
    for n, opts in want.items():
        q = qs[n]
        assert (q["option_a"], q["option_b"], q["option_c"], q["option_d"]) == opts, (n, q)
    assert "P.T.O" not in json.dumps(qs) and "Pash" not in json.dumps(qs)


def test_instruction_page_is_not_read_as_questions():
    page1 = "\n".join(f"{i}. Instruction number {i} for the candidates." for i in range(1, 14))
    page3 = "1. Which amino acid?\n(A) a (B) b\n(C) c (D) d\n2. Which enzyme?\n(A) e (B) f\n(C) g (D) h"
    qs = core.parse_candidates_from_pages([(1, page1, 0), (3, page3, 0)])
    assert [(q["qno"], q["source_page"]) for q in qs] == [("1", 3), ("2", 3)]


def test_answer_key_z_means_not_considered():
    k = core.parse_answer_key([(1, "Q.NO. CORRECT CHOICE || Q.NO. CORRECT CHOICE\n 1   C   ||   39   Z\n 2   D", 0)])
    assert k["39"]["special"] and k["1"]["answers"] == {"C"}


def test_english_subject_ocr_is_english_only(tmp_path):
    import ocr_engine
    assert ocr_engine.lang_arg("tesseract") == "eng"


def test_ocr_junk_numbers_do_not_block_a_good_paper(tmp_path):
    """Real Dec 2002 / Dec 2008 papers: OCR junk records (Q83, Q380 in a 50-question paper) and duplicates
    lowered the 'key coverage' below 90 % and blocked every question of the paper."""
    import autonomous
    src = tmp_path / "src"
    src.mkdir()
    qp(src / "dec0204.pdf", "December 2002", "PAPER-II")
    key(src / "dec0204 (1).pdf", titled=False)
    w = core.Workbench(tmp_path / "data", autonomous=True)
    w.ingest([(p.name, open(p, "rb")) for p in sorted(src.iterdir())], "04", "Life Sciences")
    w.run_complete_processing("04", "Life Sciences")            # resolves dec0204 = Paper-II, extracts
    ws = [x for x in w.list_workspaces("04") if x["exam_session"] == "December 2002"][0]
    with w.connect() as c:
        c.execute("UPDATE questions SET approved=0, approval_source=NULL, verification_status='REVIEW_REQUIRED', "
                  "answer_status='OFFICIAL_KEY' WHERE paper_id=?", (ws["id"],))
        for n in ("83", "380", "84", "85", "86"):          # junk records beyond the paper's range
            c.execute("INSERT INTO questions(id,paper_id,qno,question,approved,answer_status) VALUES(?,?,?,?,0,'MISSING')",
                      (f"junk{n}", ws["id"], n, "noise"))
        ctx = autonomous._paper_context(c, ws["id"])
    assert ctx["coverage"] == 1.0 and ctx["max"] == N
    res = w.run_complete_processing("04", "Life Sciences", resume=False)
    with w.connect() as c:
        ver = c.execute("SELECT COUNT(*) FROM questions WHERE paper_id=? AND verification_status='VERIFIED'",
                        (ws["id"],)).fetchone()[0]
    assert ver == N


# real OCR (psm 4) of the scanned October 2014 Paper-III final key: a scanner line runs through the first column,
# so its question numbers are garbled ("q", "g", "1g", "2q", "3d", "24" for 22-26)
OCT14_KEY_OCR = """i GUJARAT STATE ELIGIBILITY TEST, OCTOBER-2014
| FINAL / CORRECTED KEY FOR PAPER-III SUBJECT: LIFE SCI.
@.NO. CORRECT CHOICE || @Q.NO. CORRECT CHOICE
----- 4-------—-— -— EE
1 A HI} 39 A
a B ht 40 A
4 zZ H} 41 c
4 Zz || 42 B
9 B || 43 D
q A || 44 Cc
1 B || 45 D
q B || 46 D
g D || 47 c
1 B || 48 A
1y c || 49 A
14 Cc || 50 D
1q B || 51 B
14 D | | 52 A
15 B || 53 D
14 B || 54 D
14 A || 55 A
1g B || 56 B
1g C I] 57 c
2a A || 58 B
2) Cc lI 59 D
24 B il 60 D
24 D 11 61 B
24 A || 62 B
24 A 1 63 Cc
2 D 11 64 B
24 A 1 65 D
2q D | 66 D
2q A | 67 A
3d D II 68 B
31 A iI 69 A
34 Cc (I
34 B || 70 D
34 B | | 71 Z
39 A || 72 B
34 D iI 73 A
37 A Il 74 A
3q B | 75 D
~—— 4------ -
Question Numer 3, 4 and 71 are not considered for evaluation, hence " Z " is
used."""
OCT14_TRUTH = "ABZZBABBDBCCBDBBABCACBDAADADADACBBADABAACBDCDDCAADBADDABCBDDBBCBDDABADZBAAD"


def test_scanned_key_table_numbers_come_from_structure():
    tab = core.parse_key_table(core.clean_ocr_text(OCT14_KEY_OCR))
    assert tab is not None and "".join(tab[i] for i in range(1, 76)) == OCT14_TRUTH


def test_key_table_with_wrong_footnote_is_refused():
    bad = OCT14_KEY_OCR.replace("3, 4 and 71", "5, 6 and 71")
    assert core.parse_key_table(core.clean_ocr_text(bad)) is None


def test_old_number_by_number_reading_would_have_been_wrong():
    """Why the structure matters: reading this OCR text number-by-number attaches answers to wrong questions."""
    plain = core.parse_answer_key([(1, core.clean_ocr_text(OCT14_KEY_OCR), 0)])
    wrong = [q for q, e in plain.items() if len(e["answers"]) == 1 and int(q) <= 75
             and next(iter(e["answers"])) != OCT14_TRUTH[int(q) - 1]]
    assert wrong                     # e.g. row 7 "1 B" read as Q1 = B


def test_letters_inside_the_question_are_not_options():
    """Real Dec 2024 Q77: '(D), who ...' and '(A) with normal vision ...' are part of the question."""
    t = ("77. A colour blind man marries a normal woman and together they have a daughter\n"
         "(D), who is not colour blind. The said daughter (D) marries a man\n"
         "(A) with normal vision (without colour blindness). What is the probability of their\n"
         "(D and A) first-born child, a son, becoming colour blind ?\n(A) 50% (B) 25%\n(C) 100% (D) 75%")
    q = core.parse_candidates_from_pages([(1, t, 0)])[0]
    assert q["question"].endswith("becoming colour blind ?") and "(A) with normal vision" in q["question"]
    assert (q["option_a"], q["option_b"], q["option_c"], q["option_d"]) == ("50%", "25%", "100%", "75%")
