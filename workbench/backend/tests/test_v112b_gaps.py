"""V1.12 gap fixes: Paper-I, two-column scanned pages, figures on scanned pages (question snapshot),
misread math on scans shown as image, Hindi/Gujarati tips."""
import json
import os
import shutil

import pytest

import fontpaths

import figures_math as fm
import indic_set as ins
import media_set
import messy_set as ms
import tip_generator as tg
import workbench_core as core
from conftest import make_pdf

fitz = pytest.importorskip("fitz")
TESS = fontpaths.tesseract()      # same lookup as the app (also C:\\Program Files)
NEED_OCR = pytest.mark.skipif(not TESS, reason="Tesseract OCR is not installed")


def _run(tmp_path, src, code="04", name="Life Sciences"):
    w = core.Workbench(tmp_path / "data", autonomous=True)
    w.ingest([(n, open(os.path.join(src, n), "rb")) for n in sorted(os.listdir(src))], code, name)
    res = w.run_complete_processing(code, name)
    with w.connect() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM questions ORDER BY CAST(qno AS INT)")]
    return w, res, rows


# ------------------------------------------------------------------ Paper-I
def test_paper_one_is_processed_and_exported(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    T = [("Which of the following is a qualitative research method?", ["Ethnography", "Regression", "ANOVA", "t-test"]),
         ("The full form of ICT is", ["Information and Communication Technology", "Indian Computer Technology",
                                      "Internal Control Tool", "none of these"]),
         ("Teaching aptitude is best measured by", ["observation of teaching", "written test only", "age", "height"])]
    page = ["GUJARAT STATE ELIGIBILITY TEST DECEMBER 2015", "GENERAL PAPER ON TEACHING AND RESEARCH APTITUDE",
            "PAPER-I", "Question Booklet", "Roll No ____"]
    for n, (q, o) in enumerate(T, 1):
        page += [f"{n}. {q}"] + [f"({'ABCD'[i]}) {o[i]}" for i in range(4)]
    make_pdf(src / "dec15p104.pdf", [page])
    make_pdf(src / "dec15p104 (1).pdf", [["GUJARAT STATE ELIGIBILITY TEST DECEMBER 2015", "LIFE SCIENCE PAPER-I",
                                          "FINAL ANSWER KEY", "1 A", "2 A", "3 A"]])
    w, res, rows = _run(tmp_path, str(src))
    assert len(rows) == 3 and all(r["verification_status"] == "VERIFIED" for r in rows)
    doc = json.loads((w.exports / "gset_04_PaperI_verified.json").read_text(encoding="utf-8"))
    assert doc["paper_type"] == "Paper-I" and len(doc["questions"]) == 3 and core.validate_export(doc) == []


def test_paper_two_booklet_mentioning_paper_one_stays_paper_two():
    import auto_classifier as ac
    r = ac.detect_paper(["GSET DECEMBER 2015", "LIFE SCIENCE", "PAPER-II"],
                        "PAPER-II\nInstructions: Paper-I and Paper-II are given in separate booklets", False)
    assert r["paper"] == 2


# ------------------------------------------------------------------ two-column scan
@NEED_OCR
def test_two_column_scanned_paper_read_column_by_column(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    ms.two_column_paper(tmp_path / "t.pdf", "December 2018", "II")
    ins._raster(fitz.open(str(tmp_path / "t.pdf")), src / "dec18p204.pdf")
    ms.key(src / "dec18p204 (1).pdf", "December 2018", "II", list(ms.ANS_P3))
    _w, res, rows = _run(tmp_path, str(src))
    assert res["steps"]["recover_and_resolve"]["result"].get("two_column_scan_pages") == 1
    ver = [r for r in rows if r["verification_status"] == "VERIFIED"]
    assert len(ver) >= 5                                     # Tesseract builds differ; safety below is strict
    for r in ver:                                            # never a record glued across the two columns
        k = int(r["qno"]) - 1
        q, o = ms.TOPICS[k]
        assert r["official_answer"] == ms.ANS_P3[k] and r["question_image"]
        assert r["question"].startswith(q[:30]) and r["option_a"] == o[0][:22]


# ------------------------------------------------------------------ scanned figures + misread math
@NEED_OCR
def test_scanned_questions_get_snapshots_and_math_shown_as_image(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    media_set.build(str(tmp_path / "m"))
    ins._raster(fitz.open(str(tmp_path / "m" / "dec17p204.pdf")), src / "dec17p204.pdf")
    shutil.copy(tmp_path / "m" / "dec17p204 (1).pdf", src / "dec17p204 (1).pdf")
    w, res, rows = _run(tmp_path, str(src))
    ver = [r for r in rows if r["verification_status"] == "VERIFIED"]
    assert ver and all(r["question_image"] for r in ver)              # every verified scan has its image
    doc = json.loads((w.exports / "gset_04_PaperII_verified.json").read_text(encoding="utf-8"))
    assert core.validate_export(doc) == []
    for q in doc["questions"]:
        assert q["media"]["display"] == "image" and q["media"]["text_source"] == "OCR_CONSENSUS"
        assert (w.exports / q["media"]["question_image"]).exists()
    # an English question whose OCR text contains another script's letter is never verified
    for r in rows:
        if any("ऀ" <= ch <= "૿" for ch in r["question"] + r["option_a"]):
            assert r["verification_status"] != "VERIFIED"


@pytest.mark.parametrize("text,bad", [("If x? = 16 and x", True), ("The molecule written as [1.0 is", True),
                                      ("The Greek letter 0 in alpha", True), ("What is 2+2? (A) 4", False),
                                      ("dN/dt = rN(1 - N/K)", False), ("Which enzyme joins fragments?", False)])
def test_ocr_math_suspect(text, bad):
    assert fm.ocr_math_suspect(text) is bad


# ------------------------------------------------------------------ Indic tips
@pytest.mark.parametrize("q,opts,lang_word", [
    ("भारत की राजधानी क्या है?", ["दिल्ली", "मुंबई", "कोलकाता", "चेन्नई"], "मुख्य संकेत"),
    ("निम्नलिखित में से कौन सा कथन सही नहीं है?", ["कथन 1", "कथन 2", "कथन 3", "कथन 4"], "अपवाद"),
    ("सूची-I को सूची-II से सुमेलित कीजिए", ["a-1", "b-2", "c-3", "d-4"], "जोड़ों"),
    ("ગુજરાતનું પાટનગર કયું છે?", ["ગાંધીનગર", "અમદાવાદ", "સુરત", "વડોદરા"], "મુખ્ય સંકેત"),
    ("નીચેનામાંથી કયું વિધાન ખોટું છે?", ["એક", "બે", "ત્રણ", "ચાર"], "અપવાદ"),
    ("रघुवंशम् महाकाव्यस्य रचयिता कः?", ["कालिदासः", "भारविः", "माघः", "श्रीहर्षः"], "रचनाकार"),
])
def test_indic_tips(q, opts, lang_word):
    r = tg.generate_tip({"question": q, "option_a": opts[0], "option_b": opts[1], "option_c": opts[2],
                         "option_d": opts[3], "qno": "1", "official_answer": "A"})
    assert r["tip_status"] == "DRAFT" and lang_word in r["tip"]
    assert not any(o in r["tip"] for o in opts if len(o) > 3)          # never quotes an option
    assert "कीजिए" not in r["tip"]
