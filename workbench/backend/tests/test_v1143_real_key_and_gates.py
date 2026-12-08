"""V1.14.3: lessons from the real Life Sciences files (Sept 2013 Paper-III key, Oct 2010 Paper-III,
Nov 2022 / Nov 2023 export check against the independent transcription)."""
import json
import os
import sqlite3

import autonomous as auto
import workbench_core as core

HERE = os.path.dirname(os.path.abspath(__file__))
# Sept 2013 Paper-III final key, read by eye from the scan (a scanner line runs through column 1)
SEPT13_P3 = "CBDDCCABBCDBDDCDDDADCABBADCAAACDBCBAAB" + "DACDBBCDCAADAABCABADCDDACCBABAADBDACB"


def _readings():
    raw = json.load(open(os.path.join(HERE, "data_sept13p3_key_ocr.json"), encoding="utf-8"))
    return {k: core.parse_key_table(core.clean_ocr_text(v)) for k, v in raw.items()}


def test_real_scanned_key_no_reading_gives_a_wrong_answer():
    """Four real Tesseract readings of the Sept 2013 key: rows lost, '34' read for 32-36, 'D-' / 'Cc:' answers.
    v1.14.1 attached answers to wrong numbers here (30-35, 16, 72, 73); now every reading is right or silent."""
    for name, tab in _readings().items():
        assert tab is not None, name
        wrong = {q: a for q, a in tab.items() if q > 75 or SEPT13_P3[q - 1] != a}
        assert not wrong, (name, wrong)


def test_real_scanned_key_consensus_covers_the_paper():
    got, _bad = core.key_table_consensus([t for t in _readings().values() if t])
    assert all(SEPT13_P3[q - 1] == a for q, a in got.items())
    assert len(got) >= 68                          # >= 90 % of 75: the paper is no longer blocked


def test_answer_with_scan_speck_is_read():
    text = "Q.NO. CORRECT CHOICE || Q.NO. CORRECT CHOICE\n" + "\n".join(
        f"{i} {'D-' if i % 3 else 'B·'} || {i + 10} C:" for i in range(1, 11))
    tab = core.parse_key_table(text)
    assert tab and tab[1] == "D" and tab[3] == "B" and tab[11] == "C"


def test_short_row_goes_to_the_column_its_number_continues():
    rows = [f"{i} A || {i + 10} B" for i in range(1, 11)]
    rows[5] = "6 ?? || 16 C"                        # column-1 answer unreadable: only '16 C' is left
    tab = core.parse_key_table("Q.NO. CORRECT CHOICE || Q.NO. CORRECT CHOICE\n" + "\n".join(rows))
    assert tab is not None and tab.get(16) == "C" and tab.get(6) != "C"


# ------------------------------------------------------------------ gate: options refer to missing list items
def test_sequence_options_without_the_list_are_blocked():
    q = {"question": "Egg cell formation.", "option_a": "2, 1, 5, 3, 4, 6", "option_b": "2, 1, 3, 6, 4, 5",
         "option_c": "1, 3, 5, 4, 6, 2", "option_d": "5, 4, 3, 6, 2, 1"}
    assert any("list items that are not in the question" in x for x in auto.sanity_problems(q))


def test_match_options_without_columns_are_blocked_and_with_columns_pass():
    opts = {"option_a": "A-1, B-3, C-4, D-2", "option_b": "A-2, B-3, C-4, D-1", "option_c": "A-1, B-4, C-3, D-2",
            "option_d": "A-2, B-4, C-3, D-1"}
    bare = dict(opts, question="Choose the correct match sets from the below two columns.")
    full = dict(opts, question="Choose the correct match sets from the below two columns. A) -35 element "
                               "B) rho factor C) sigma factor D) -10 element 1) Pribnow box 2) Consensus "
                               "3) Termination 4) Initiation")
    assert any("list items" in x for x in auto.sanity_problems(bare))
    assert auto.sanity_problems(full) == []


def test_statement_list_is_not_two_questions():
    q = {"question": "Consider the following statements: 1. DNA is double stranded. 2. RNA has uracil. "
                     "3. ATP is a nucleotide. Which are correct?",
         "option_a": "1 and 2", "option_b": "2 and 3", "option_c": "1 and 3", "option_d": "1, 2 and 3"}
    assert auto.sanity_problems(q) == []
    glued = dict(q, question="Which enzyme unwinds DNA? 17. Which organelle makes ATP?")
    assert any("another question number" in x for x in auto.sanity_problems(glued))


# ------------------------------------------------------------------ descriptive (essay) papers
def _db(rows):
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE papers(id, merged_into, archived, subject_code)")
    c.execute("CREATE TABLE questions(paper_id, source_file, question, option_a, option_b, option_c, option_d, "
              "verification_status)")
    c.execute("INSERT INTO papers VALUES('p', NULL, 0, '04')")
    for r in rows:
        c.execute("INSERT INTO questions VALUES('p', 'oct10p304.pdf', ?, ?, ?, ?, ?, 'REVIEW_REQUIRED')", r)
    return c


def test_essay_paper_is_reported_as_descriptive():
    rows = [(f"Discuss topic {i} in 50 words.", "", "", "", "") for i in range(8)] + \
           [("Define cloning vehicle.", "", "", "", "")]
    assert auto.descriptive_papers(_db(rows), "04") == {"p": ("oct10p304.pdf", 9)}


def test_mcq_paper_is_never_descriptive():
    rows = [(f"Explain why enzyme {i} works?", "a", "b", "c", "d") for i in range(8)] + \
           [("Discuss the following:", "", "", "", "")]
    assert auto.descriptive_papers(_db(rows), "04") == {}


# ------------------------------------------------------------------ V1.14.4: shared errors of two readings
import re


def _damaged_variants(text):
    lines = core.clean_ocr_text(text).split("\n")
    for i in range(len(lines)):
        yield lines[:i] + lines[i + 1:]                                      # one row lost
        L = lines[:i] + lines[i + 1:]
        yield L[:i] + [re.sub(r"^\s*\S+", "3q", x, count=1) for x in L[i:i + 6]] + L[i + 6:]   # + numbers garbled


def test_two_readings_with_the_same_lost_row_never_give_a_wrong_answer():
    """Run 23748e40 exported Sept 2013 P-III Q31 and Oct 2014 P-III Q34/Q36 wrong: two readings on the user's PC
    lost the same row. Every row of every real reading is removed in TWO readings at once (with the numbers
    after it unreadable); the other real readings are added: consensus must never give a wrong answer."""
    raw = json.load(open(os.path.join(HERE, "data_sept13p3_key_ocr.json"), encoding="utf-8"))
    good = {k: core.parse_key_table(core.clean_ocr_text(v)) for k, v in raw.items()}
    n = 0
    for k, v in raw.items():
        for lines in _damaged_variants(v):
            t = core.parse_key_table("\n".join(lines))
            if not t:
                continue
            got, _ = core.key_table_consensus([t, dict(t)] + [o for kk, o in good.items() if kk != k and o])
            assert all(q <= 75 and SEPT13_P3[q - 1] == a for q, a in got.items()), (k, lines[:3])
            n += 1
    assert n > 200


def test_two_against_one_is_not_enough():
    a = {q: SEPT13_P3[q - 1] for q in range(1, 76)}
    wrong = dict(a)
    wrong[31] = "D"
    got, bad = core.key_table_consensus([wrong, dict(wrong), a])
    assert 31 not in got and 31 in bad
    got, _ = core.key_table_consensus([a, dict(a), dict(a), wrong])
    assert got[31] == "C"
