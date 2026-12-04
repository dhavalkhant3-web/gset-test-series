import os
import shutil
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gset_classifier as g  # noqa: E402
import gset_recheck  # noqa: E402


# ---------------------------------------------------------------- filenames
@pytest.mark.parametrize("name,month,year,paper,code", [
    ("dec02p204.pdf", 12, 2002, 2, "04"),
    ("dec02p304.pdf", 12, 2002, 3, "04"),
    ("aug17p204.pdf", 8, 2017, 2, "04"),
    ("aug17p304.pdf", 8, 2017, 3, "04"),
    ("DEC02P304.PDF", 12, 2002, 3, "04"),
    ("jan05p104.pdf", 1, 2005, 1, "04"),
    ("feb11p204.pdf", 2, 2011, 2, "04"),
    ("mar09p304.pdf", 3, 2009, 3, "04"),
    ("apr08p204.pdf", 4, 2008, 2, "04"),
    ("sep16p304.pdf", 9, 2016, 3, "04"),
    ("sept16p304.pdf", 9, 2016, 3, "04"),
    ("oct10p204.pdf", 10, 2010, 2, "04"),
    ("nov25p204.pdf", 11, 2025, 2, "04"),
    ("dec 02 p2 04.pdf", 12, 2002, 2, "04"),
    ("dec_02_p3_04.pdf", 12, 2002, 3, "04"),
    ("dec2002p304.pdf", 12, 2002, 3, "04"),
    ("december2019paper204.pdf", 12, 2019, 2, "04"),
    ("dec02p204 (1).pdf", 12, 2002, 2, "04"),
    ("dec02p304(2).pdf", 12, 2002, 3, "04"),
    ("aug17p204 - Copy.pdf", 8, 2017, 2, "04"),
    ("dec02p202.pdf", 12, 2002, 2, "02"),
])
def test_parse_legacy_names(name, month, year, paper, code):
    i = g.parse_filename(name)
    assert (i.month, i.year, i.paper, i.subject_code) == (month, year, paper, code)
    assert i.original_filename == name
    assert i.status == g.OK, i.reasons


def test_304_is_paper3_not_year_or_paper2():
    i = g.parse_filename("dec02p304.pdf")
    assert i.paper == 3 and i.paper_label == "Paper-III"
    assert i.year == 2002 and i.subject_code == "04"
    assert i.session == "December 2002"


def test_204_is_paper2_not_paper3():
    i = g.parse_filename("dec02p204.pdf")
    assert i.paper == 2 and i.paper_label == "Paper-II"


def test_duplicate_suffix_is_not_answer_key():
    for n in ("dec02p204 (1).pdf", "dec02p204(1).pdf", "dec02p204 (2).pdf", "dec02p204 - Copy.pdf"):
        i = g.parse_filename(n)
        assert i.doc_type == g.QUESTION_PAPER, n
        assert i.duplicate_suffix is not None


@pytest.mark.parametrize("name", [
    "dec02p204_key.pdf", "dec02p204key.pdf", "dec02p204 answer key.pdf", "dec02p204-ans.pdf",
    "key_dec02p204.pdf", "ansdec02p204.pdf", "dec02p304 final key.pdf", "dec02p204_key (1).pdf",
])
def test_answer_key_markers(name):
    i = g.parse_filename(name)
    assert i.doc_type == g.ANSWER_KEY, name
    assert i.paper in (2, 3) and i.subject_code == "04"


@pytest.mark.parametrize("name", ["syllabus04.pdf", "04_syllabus.pdf", "Life Science Syllabus 04.pdf",
                                  "syl_04.pdf"])
def test_syllabus(name):
    i = g.parse_filename(name)
    assert i.doc_type == g.SYLLABUS
    assert i.subject_code == "04"
    assert i.paper is None


@pytest.mark.parametrize("name,why", [
    ("dec02p2041.pdf", "ambiguous"),
    ("dec02.pdf", "does not match"),
    ("lifescience.pdf", "does not match"),
    ("p304.pdf", "does not match"),
    ("dec02p404.pdf", "does not match"),
    ("dec02p204aug17p304.pdf", "more than one"),
    ("scan_0001.pdf", "does not match"),
])
def test_ambiguous_never_guessed(name, why):
    i = g.parse_filename(name)
    assert i.status == g.REVIEW
    assert any(why in r for r in i.reasons), i.reasons
    if why != "more than one":
        assert i.paper is None


def test_not_pdf_flagged():
    i = g.parse_filename("dec02p204.docx")
    assert i.status == g.REVIEW


def test_key_and_syllabus_conflict():
    i = g.parse_filename("syllabus key 04.pdf")
    assert i.doc_type == g.UNIDENTIFIED and i.status == g.REVIEW


# ---------------------------------------------------------------- content
def test_content_promotes_bare_name_to_answer_key():
    i = g.classify_with_content("dec02p204 (1).pdf", "GSET December 2002 Life Science Paper II Final Answer Key")
    assert i.doc_type == g.ANSWER_KEY and i.doc_type_source == "content"


def test_content_paper_conflict_flags_review():
    i = g.classify_with_content("dec02p204.pdf", "Life Science PAPER-III Question Booklet")
    assert i.status == g.REVIEW
    assert any("content mentions Paper-III" in r for r in i.reasons)


def test_content_paper_i_mention_not_conflict():
    i = g.classify_with_content("dec02p304.pdf", "Question Booklet PAPER-III. Paper I is common.")
    assert i.status == g.OK, i.reasons


def test_filename_key_but_content_question_paper_flags():
    i = g.classify_with_content("dec02p204_key.pdf", "Question Booklet Paper II Roll No")
    assert i.status == g.REVIEW


def test_no_text_bare_name_needs_review():
    i = g.classify_with_content("dec02p204.pdf", None)
    assert i.status == g.REVIEW


# ---------------------------------------------------------------- pairing
def _ok(name, text):
    return g.classify_with_content(name, text)


QP2 = "Question Booklet Paper II"
QP3 = "Question Booklet Paper III"
AK2 = "Final Answer Key Paper II"
AK3 = "Final Answer Key Paper III"


def test_pairing_exact():
    infos = [_ok("dec02p204.pdf", QP2), _ok("dec02p204_key.pdf", AK2),
             _ok("dec02p304.pdf", QP3), _ok("dec02p304_key.pdf", AK3)]
    ps = g.pair_documents(infos)
    assert len(ps) == 2 and all(p.status == g.OK for p in ps)
    p2 = [p for p in ps if p.paper_label == "Paper-II"][0]
    assert p2.question_papers == ["dec02p204.pdf"] and p2.answer_keys == ["dec02p204_key.pdf"]


def test_never_pair_paper2_key_with_paper3():
    ps = g.pair_documents([_ok("dec02p304.pdf", QP3), _ok("dec02p204_key.pdf", AK2)])
    assert all(p.status == g.REVIEW for p in ps)
    assert all(not (p.question_papers and p.answer_keys) for p in ps)


def test_never_pair_across_sessions():
    ps = g.pair_documents([_ok("dec02p204.pdf", QP2), _ok("aug17p204_key.pdf", AK2)])
    assert len(ps) == 2 and all(p.status == g.REVIEW for p in ps)


def test_two_keys_one_paper_is_review():
    ps = g.pair_documents([_ok("dec02p204.pdf", QP2), _ok("dec02p204_key.pdf", AK2),
                           _ok("dec02p204 ans.pdf", AK2)])
    assert ps[0].status == g.REVIEW and "2 answer keys" in ps[0].reason


def test_flagged_member_blocks_pair():
    ps = g.pair_documents([g.classify_with_content("dec02p204.pdf", None), _ok("dec02p204_key.pdf", AK2)])
    assert ps[0].status == g.REVIEW


# ---------------------------------------------------------------- inventory
def _pdf(path, text):
    """One-line test PDF via the shared helper (PyMuPDF; reportlab is not required)."""
    from conftest import make_pdf
    make_pdf(str(path), [[text]])


@pytest.fixture
def store(tmp_path):
    d = tmp_path / "uploads"
    d.mkdir()
    _pdf(d / "dec02p204.pdf", "GSET Question Booklet Life Science Paper II")
    _pdf(d / "dec02p304.pdf", "GSET Question Booklet Life Science Paper III")
    _pdf(d / "dec02p204 (1).pdf", "GSET Final Answer Key Life Science Paper II")
    _pdf(d / "dec02p304_key.pdf", "GSET Final Answer Key Life Science Paper III")
    _pdf(d / "syllabus04.pdf", "Life Science Syllabus Unit 1 Molecules")
    shutil.copy(d / "dec02p204.pdf", d / "dec02p204 (2).pdf")    # true duplicate
    sub = d / "batch2"
    sub.mkdir()
    shutil.copy(d / "dec02p304.pdf", sub / "dec02p304.pdf")      # same file, other folder
    _pdf(d / "mystery.pdf", "unreadable scan")
    return d


def _snapshot(folder):
    out = {}
    for root, _d, names in os.walk(folder):
        for n in names:
            p = os.path.join(root, n)
            out[p] = (os.path.getsize(p), g.sha256_file(p))
    return out


def test_inventory_counts(store):
    inv = g.inventory(str(store))
    c = inv["counts"]
    assert c["pdf_files_on_disk"] == 8
    assert c["unique_physical_files_sha256"] == 6
    assert c["duplicate_files"] == 2
    assert c["question_papers"] == 2
    assert c["answer_keys"] == 2
    assert c["syllabi"] == 1
    assert c["unidentified"] == 1
    assert c["paper_II_documents"] == 2 and c["paper_III_documents"] == 2
    assert c["session_paper_workspaces"] == 2
    assert c["pairs_ok"] == 2 and c["pairs_review"] == 0
    assert c["review_required_documents"] == 1


def test_duplicate_representative_prefers_clean_name(store):
    inv = g.inventory(str(store))
    names = {os.path.basename(f["path"]) for f in inv["files"]}
    assert "dec02p204.pdf" in names and "dec02p204 (2).pdf" not in names


def test_recheck_is_idempotent_and_read_only(store):
    before = _snapshot(store)
    a = g.inventory(str(store))["counts"]
    for _ in range(3):
        b = g.inventory(str(store))["counts"]
        assert a == b
    assert _snapshot(store) == before


def test_same_metadata_different_content(store):
    _pdf(store / "dec02p204 copy b.pdf", "GSET Question Booklet Life Science Paper II reprint")
    os.rename(store / "dec02p204 copy b.pdf", store / "dec02p204 (3).pdf")
    inv = g.inventory(str(store))
    assert inv["same_metadata_different_content"]
    assert inv["counts"]["pairs_review"] >= 1


def test_cli_and_sqlite_read_only(store, tmp_path, monkeypatch):
    db = tmp_path / "gset.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, filename TEXT, sha256 TEXT)")
    con.executemany("INSERT INTO documents (filename, sha256) VALUES (?,?)",
                    [("a.pdf", "x"), ("a.pdf", "x"), ("b.pdf", "y")])
    con.commit()
    con.close()
    db_before = g.sha256_file(str(db))
    monkeypatch.chdir(tmp_path)
    rc = gset_recheck.main(["--pdfs", str(store), "--db", str(db), "--out", "rep"])
    assert rc == 0
    assert (tmp_path / "rep.json").exists() and (tmp_path / "rep.csv").exists()
    s = g.sqlite_summary(str(db))
    assert s["documents"]["rows"] == 3
    assert s["documents"]["duplicate_values_in_sha256"] == 1
    assert g.sha256_file(str(db)) == db_before
    with pytest.raises(sqlite3.OperationalError):
        uri = db.resolve().as_uri() + "?mode=ro"
        sqlite3.connect(uri, uri=True).execute("DELETE FROM documents")


# ---------------------------------------------------------------- V1.6 legacy additions
@pytest.mark.parametrize("name,month,year,code", [
    ("dec0204.pdf", 12, 2002, "04"),
    ("jy0604.pdf", 7, 2006, "04"),
    ("sept1604.pdf", 9, 2016, "04"),
    ("dec200204.pdf", 12, 2002, "04"),
    ("dec 2002 04.pdf", 12, 2002, "04"),
])
def test_legacy_names_without_paper_are_never_guessed(name, month, year, code):
    i = g.parse_filename(name)
    assert (i.month, i.year, i.subject_code) == (month, year, code)
    assert i.paper is None and i.status == g.REVIEW
    assert any("no paper number" in r for r in i.reasons)


def test_dec2004_is_ambiguous():
    i = g.parse_filename("dec2004.pdf")
    assert i.year is None and i.paper is None and i.status == g.REVIEW
    assert any("ambiguous" in r for r in i.reasons)


def test_month_must_start_a_token():
    assert g.parse_filename("indec02p204.pdf").status == g.REVIEW
    assert g.parse_filename("ls_dec02p204.pdf").paper == 2


def test_jy_month_with_paper():
    i = g.parse_filename("jy06p304.pdf")
    assert (i.month, i.year, i.paper) == (7, 2006, 3)


def test_content_suggestion_for_missing_paper():
    i = g.classify_with_content("dec0204.pdf", "GSET Question Booklet LIFE SCIENCE PAPER-III")
    assert i.paper is None and i.status == g.REVIEW
    assert i.suggestion and "Paper-III" in i.suggestion
    assert i.doc_type == g.QUESTION_PAPER


def test_combined_key_for_both_papers_flagged():
    i = g.classify_with_content("dec02p204_key.pdf", "Final Answer Key Paper-II ... Paper-III")
    assert i.status == g.REVIEW
