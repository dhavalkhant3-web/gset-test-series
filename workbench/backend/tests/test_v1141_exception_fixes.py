"""V1.14.1: fixes for the biggest exception groups of the Life Sciences run (run 175d1052).

1. Numbered statements / List-II items inside a question split it: the real question lost its options
   ("one or more of the four options is missing") and the items became fake questions 1, 2, 3 ...
   ("duplicate question number in this session" -> the real questions 1-6 got status AMBIGUOUS).
2. A scanned key table with one lost row shifted every later answer of the column; two readings then
   agreed only by chance, so the paper's key coverage fell to 36-77 % ("paper/key mismatch suspected").
3. Duplicate numbers outside the question sequence blocked the real question.
Nothing is invented: every test also checks that uncertain parts stay without a value."""
import random

import autonomous as auto
import workbench_core as core


# ------------------------------------------------------------------ 1. statement lists inside a question
PAGE = """1. Which one is a nucleotide?
(A) adenine (B) adenosine (C) ATP (D) ribose
2. Consider the following statements:
1. DNA is double stranded.
2. RNA contains uracil.
3. ATP is a nucleotide.
Which of the above are correct?
(A) 1 and 2 (B) 2 and 3 (C) 1 and 3 (D) 1, 2 and 3
3. Match List-I with List-II
(A) Glycolysis
(B) Krebs cycle
(C) Electron transport
(D) Calvin cycle
1. Cytosol
2. Matrix
3. Inner membrane
4. Stroma
(A) A-1 B-2 C-3 D-4 (B) A-2 B-1 C-3 D-4 (C) A-1 B-3 C-2 D-4 (D) A-4 B-3 C-2 D-1
4. Which pigment absorbs red light?
(A) chlorophyll a (B) carotene (C) xanthophyll (D) anthocyanin"""


def test_statement_list_stays_inside_its_question():
    qs = core.parse_candidates_from_pages([(3, PAGE, 0)])
    assert [q["qno"] for q in qs] == ["1", "2", "3", "4"]           # no fake 1, 2, 3 duplicates
    assert all(not q["incomplete"] for q in qs)
    q2 = qs[1]
    assert "1. DNA is double stranded." in q2["question"] and "3. ATP is a nucleotide." in q2["question"]
    assert (q2["option_a"], q2["option_d"]) == ("1 and 2", "1, 2 and 3")


def test_match_list_one_is_stem_not_options():
    q3 = core.parse_candidates_from_pages([(3, PAGE, 0)])[2]
    assert "(A) Glycolysis" in q3["question"] and "4. Stroma" in q3["question"]
    assert q3["option_a"] == "A-1 B-2 C-3 D-4" and q3["option_d"] == "A-4 B-3 C-2 D-1"


def test_next_question_is_not_swallowed():
    """A numbered line is a list item only after a stem that announces a list; the next real number after
    the options is always a new question; a question without options does not swallow the next one."""
    page = ("7. Name the enzyme that unwinds DNA\n"          # options lost by the scan (no list cue)
            "8. Which organelle makes ATP?\n(A) nucleus (B) mitochondrion (C) ribosome (D) vacuole\n"
            "9. Which bond joins amino acids?\n(A) peptide (B) ionic (C) hydrogen (D) glycosidic")
    qs = core.parse_candidates_from_pages([(5, page, 0)])
    assert [q["qno"] for q in qs] == ["7", "8", "9"]
    assert qs[0]["incomplete"] and not qs[1]["incomplete"]          # the gap stays an exception


def test_instruction_lines_do_not_swallow_question_one():
    page = ("1. Write your roll number on the cover.\n2. Use a blue ball pen only.\n3. Do not fold the sheet.\n"
            "4. Answer all questions:\n"
            "1. Which one is a nucleotide?\n(A) adenine (B) adenosine (C) ATP (D) ribose\n"
            "2. Which bond joins amino acids?\n(A) peptide (B) ionic (C) hydrogen (D) glycosidic")
    qs = core.parse_candidates_from_pages([(1, page, 0)])
    real = [q for q in qs if not q["incomplete"]]
    assert [q["qno"] for q in real] == ["1", "2"]


def test_list_on_next_page_is_not_guessed():
    """Statements continuing on the next page are not taken as list items (no same-page evidence)."""
    qs = core.parse_candidates_from_pages([(4, "12. Consider the following statements:", 0),
                                           (5, "1. Cells divide.\n(A) a (B) b (C) c (D) d", 0)])
    assert [q["qno"] for q in qs] == ["12", "1"]


# ------------------------------------------------------------------ 2. key column with a lost row
_RNG = random.Random(7)
TRUTH = "".join(_RNG.choice("ABCD") for _ in range(50))


def _table(drop=None, unreadable=(), cols=2):
    """GSET final-key table text, 'Q.NO. CORRECT CHOICE' x cols; `drop` = a row of column 1 lost by the scan."""
    per = len(TRUTH) // cols
    colv = [[(q, TRUTH[q - 1]) for q in range(1 + j * per, 1 + (j + 1) * per)] for j in range(cols)]
    if drop:
        colv[0] = [e for e in colv[0] if e[0] != drop]
    lines = ["GSET FINAL ANSWER KEY", " || ".join(["Q.NO. CORRECT CHOICE"] * cols)]
    for i in range(max(len(c) for c in colv)):
        cells = []
        for c in colv:
            if i < len(c):
                q, a = c[i]
                cells.append(f"{'q' if q in unreadable else q} {a}")
        lines.append(" || ".join(cells))
    return "\n".join(lines)


def test_lost_row_never_moves_answers_to_other_numbers():
    tab = core.parse_key_table(_table(drop=8))
    assert tab is not None
    assert all(TRUTH[q - 1] == a for q, a in tab.items()), "an answer was attached to a wrong question"
    assert 8 not in tab
    assert len(tab) >= 45                              # the rest of the table is still used
    assert all(q in tab for q in range(26, 51))        # column 2 starts at its printed number


def test_lost_row_between_unreadable_numbers_leaves_a_gap():
    tab = core.parse_key_table(_table(drop=8, unreadable={6, 7, 9, 10, 11}))
    assert tab is not None
    assert all(TRUTH[q - 1] == a for q, a in tab.items())
    assert 8 not in tab and 9 not in tab and 10 not in tab


def test_isolated_misread_number_does_not_shift_anything():
    text = _table().replace("\n14 ", "\n17 ", 1)       # '14' read as '17'
    tab = core.parse_key_table(text)
    assert tab is not None and "".join(tab[q] for q in range(1, 51)) == TRUTH


# ------------------------------------------------------------------ consensus of several readings
def _shifted(drop):
    """A reading that lost a row and whose numbers were unreadable: structure-only, everything after shifts."""
    t = {q: a for q, a in enumerate(TRUTH, 1)}
    out, k = {}, 1
    for q in range(1, 51):
        if q == drop:
            continue
        out[k] = t[q]
        k += 1
    return out


def test_chance_matches_of_a_shifted_reading_are_not_accepted():
    good = {q: a for q, a in enumerate(TRUTH, 1)}
    got, bad = core.key_table_consensus([good, _shifted(10)])
    assert all(TRUTH[q - 1] == a for q, a in got.items())
    assert all(q < 10 for q in got)                    # after the lost row nothing is trusted
    assert set(range(12, 50)) <= set(bad)


def test_third_reading_resolves_a_disagreement():
    good = {q: a for q, a in enumerate(TRUTH, 1)}
    misread = dict(good)
    misread[20] = "B" if good[20] != "B" else "C"
    got, _bad = core.key_table_consensus([good, misread])
    assert 20 not in got                               # two readings that disagree: no answer
    got, bad = core.key_table_consensus([good, misread, dict(good)])
    assert 20 not in got                               # V1.14.4: two against one is not enough
    got, bad = core.key_table_consensus([good, misread, dict(good), dict(good)])
    assert got[20] == TRUTH[19] and 20 not in bad      # three of four agree, neighbours agree


def test_two_trusted_pairs_with_different_answers_give_nothing():
    a = {q: x for q, x in enumerate(TRUTH, 1)}
    b = dict(a)
    other = "B" if a[30] != "B" else "C"
    c, d = dict(a), dict(a)
    c[30] = d[30] = other
    b[30] = a[30]
    got, bad = core.key_table_consensus([a, b, c, d])
    assert 30 not in got and 30 in bad


# ------------------------------------------------------------------ 3. duplicates outside the sequence
def _row(i, qno, page, opts=True, text="Which statement is correct about cells?"):
    o = ("alpha", "beta", "gamma", "delta") if opts else ("", "", "", "")
    return {"id": f"r{i}", "qno": str(qno), "source_page": page, "end_page": page, "question": text,
            "option_a": o[0], "option_b": o[1], "option_c": o[2], "option_d": o[3], "approved": 0,
            "human_edited": 0}


def test_out_of_sequence_copy_is_archived_and_real_question_kept():
    unique = {7: _row(9, 7, 4), 8: _row(10, 8, 4)}
    real, fake = _row(1, 3, 3), _row(2, 3, 13)
    keep, why = auto._in_sequence("3", [real, fake], unique)
    assert keep is real and "outside the question sequence" in why


def test_two_copies_inside_the_window_stay_an_exception():
    unique = {7: _row(9, 7, 4)}
    keep, _ = auto._in_sequence("3", [_row(1, 3, 3), _row(2, 3, 4)], unique)
    assert keep is None


def test_complete_copy_wins_only_over_incomplete_ones_inside_the_window():
    unique = {7: _row(9, 7, 4)}
    full, part = _row(1, 3, 3), _row(2, 3, 2, opts=False)
    keep, _ = auto._in_sequence("3", [full, part], unique)
    assert keep is full


def test_locked_or_bilingual_groups_are_never_touched():
    unique = {7: _row(9, 7, 4)}
    a, b = _row(1, 3, 3), _row(2, 3, 13)
    b["human_edited"] = 1
    assert auto._in_sequence("3", [a, b], unique) == (None, None)
    g = _row(3, 3, 13, text="કોષ વિશે કયું વિધાન સાચું છે અને કેમ?")
    g.update(option_a="ક", option_b="ખ", option_c="ગ", option_d="ઘ")
    assert auto._in_sequence("3", [_row(1, 3, 3), g], unique) == (None, None)


# ------------------------------------------------------------------ V1.14.2 speed: cache + parallel layout
import sqlite3
import threading

import ocr_engine
import scan_layout


def _db():
    c = sqlite3.connect(":memory:", check_same_thread=False)
    c.execute("CREATE TABLE recovery_attempts(key TEXT PRIMARY KEY, paper_id TEXT, sha256 TEXT, method TEXT, "
              "version TEXT, at TEXT, result_json TEXT)")
    return c


def test_alt_ocr_of_a_page_runs_once_ever(monkeypatch):
    calls = []

    def fake(cmd, path, pages, dpi=300, psm="4", lang=None):
        calls.append(list(pages))
        return {p: {"text": f"page {p}", "conf": 90, "words": 3, "error": None} for p in pages}
    monkeypatch.setattr(ocr_engine, "ocr_pages_alt", fake)
    c = _db()
    a = ocr_engine.ocr_pages_alt_cached(c, "tess", "k.pdf", "sha1", [1, 2], dpi=400, psm="6", lang="eng")
    b = ocr_engine.ocr_pages_alt_cached(c, "tess", "k.pdf", "sha1", [1, 2, 3], dpi=400, psm="6", lang="eng")
    assert calls == [[1, 2], [3]]                      # page 1 and 2 not OCRed again
    assert a[1]["text"] == b[1]["text"] == "page 1" and b[3]["text"] == "page 3"
    ocr_engine.ocr_pages_alt_cached(c, "tess", "k.pdf", "sha1", [1], dpi=300, psm="4", lang="eng")
    assert calls[-1] == [1]                            # another setting is another reading


def test_failed_ocr_is_not_cached(monkeypatch):
    monkeypatch.setattr(ocr_engine, "ocr_pages_alt",
                        lambda *a, **k: {1: {"text": "", "conf": None, "words": 0, "error": "timeout"}})
    c = _db()
    ocr_engine.ocr_pages_alt_cached(c, "tess", "k.pdf", "sha1", [1])
    assert c.execute("SELECT COUNT(*) FROM recovery_attempts").fetchone()[0] == 0


class _Svc:
    available, cmd, lang = True, "tess", "eng"


class _WB:
    def ocr_service(self):
        return _Svc()


def test_parallel_prefetch_gives_the_same_structure(monkeypatch, tmp_path):
    from conftest import make_pdf
    pdf = tmp_path / "scan.pdf"
    make_pdf(pdf, [["page"] for _ in range(6)])
    threads = set()

    def fake_words(cmd, path, page_no, lang, psm="3", clip=None):
        threads.add(threading.get_ident())
        x = 0 if clip is None else clip.x0
        ws = [[x + 10, 20 * i, x + 60, 20 * i + 10, f"{i}." if i % 5 == 0 else "w", f"{int(x)}.1.{i}.1"]
              for i in range(12)]
        if page_no % 2 == 0 and clip is None:        # even pages: two columns with question numbers
            ws += [[400, 20 * i, 450, 20 * i + 10, f"{i + 20}.", f"0.1.{i}.1"] for i in range(12)]
            ws = [[*w[:5], f"0.1.{int(w[1] // 20)}.1"] for w in ws]
        return {"W": 595.0, "H": 842.0, "words": ws}
    monkeypatch.setattr(scan_layout, "words", fake_words)
    serial_db, par_db = _db(), _db()
    serial = [scan_layout.page_structure(_WB(), serial_db, pdf, "s", pg, "eng") for pg in range(1, 7)]
    scan_layout.prefetch_structures(_WB(), par_db, pdf, "s", list(range(1, 7)), "eng")
    n = par_db.execute("SELECT COUNT(*) FROM recovery_attempts").fetchone()[0]
    monkeypatch.setattr(scan_layout, "words", lambda *a, **k: (_ for _ in ()).throw(AssertionError("not cached")))
    parallel = [scan_layout.page_structure(_WB(), par_db, pdf, "s", pg, "eng") for pg in range(1, 7)]
    assert parallel == serial and n >= 6
