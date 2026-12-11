"""V1.12: Hindi (05), Gujarati (06), Sanskrit (07) papers - Indic digits / option letters / keys, subject-wise
OCR (hin, san, guj), broken-ligature and legacy-font pages re-read by OCR, script gate. Every VERIFIED record
is compared with the source truth."""
import shutil
from difflib import SequenceMatcher

import pytest

import fontpaths

import auto_classifier as ac
import indic_set as ins
import workbench_core as core

pytest.importorskip("fitz")
TESS = fontpaths.tesseract()      # same lookup as the app (also C:\\Program Files)
LANGS = set(__import__("ocr_engine").tesseract_langs(TESS)) if TESS else set()
NEED_OCR = pytest.mark.skipif(not ({"hin", "san", "eng"} <= LANGS), reason="Tesseract hin/san/eng not installed")


def truth():
    t = {}
    for sess in ("December 2015", "June 2016", "December 2016"):
        for n, (q, o) in enumerate(ins.HINDI, 1):
            t[("05", sess, str(n))] = (q, o, ins.ANS_HI[n - 1])
    for n, (q, o) in enumerate(ins.GUJARATI, 1):
        t[("06", "December 2015", str(n))] = (q, o, ins.ANS_GU[n - 1])
    for n, (q, o) in enumerate(ins.SANSKRIT, 1):
        t[("07", "December 2015", str(n))] = (q, o, ins.ANS_SA[n - 1])
    return t


@pytest.fixture(scope="module")
def indic_run(tmp_path_factory):
    if not (fontpaths.DEVA and fontpaths.GUJ):
        pytest.skip("no Devanagari / Gujarati font to build the test PDFs")
    d = tmp_path_factory.mktemp("indic")
    names = ins.build(str(d / "src"))
    w = core.Workbench(d / "data", autonomous=True)
    w.ingest([(n, open(d / "src" / n, "rb")) for n in names], "00", "Unassigned")
    res = w.run_complete_processing(None, None)
    with w.connect() as c:
        rows = [dict(r) for r in c.execute("""SELECT q.*, p.subject_code AS sc, p.exam_session AS s
                                              FROM questions q JOIN papers p ON p.id=q.paper_id""")]
    return w, res, rows


# ------------------------------------------------------------------ unit level
def test_hindi_numbers_and_ka_kha_options():
    t = "प्रश्न १. भारत की राजधानी क्या है?\n(क) दिल्ली (ख) मुंबई (ग) कोलकाता (घ) चेन्नई\n" \
        "२. संस्कृत का पहला महाकाव्य?\n(अ) रामायण\n(ब) महाभारत\n(स) रघुवंश\n(द) कुमारसंभव"
    q1, q2 = core.parse_candidates_from_pages([(1, t, 0)])
    assert (q1["qno"], q1["option_a"], q1["option_d"]) == ("1", "दिल्ली", "चेन्नई")
    assert (q2["qno"], q2["option_b"], q2["option_d"]) == ("2", "महाभारत", "कुमारसंभव") and not q2["incomplete"]


def test_gujarati_numbers_and_a_ba_ka_da_options():
    t = "૧. ગુજરાતનું પાટનગર કયું છે?\n(અ) ગાંધીનગર (બ) અમદાવાદ (ક) સુરત (ડ) વડોદરા"
    q = core.parse_candidates_from_pages([(1, t, 0)])[0]
    assert (q["qno"], q["option_a"], q["option_c"], q["option_d"]) == ("1", "ગાંધીનગર", "સુરત", "વડોદરા")


def test_question_text_keeps_its_letters():
    t = "१. (क) और (ख) में क्या अंतर है?\n(क) एक\n(ख) दो\n(ग) तीन\n(घ) चार"
    q = core.parse_candidates_from_pages([(1, t, 0)])[0]
    assert q["option_d"] == "चार" and q["question"] == "(क) और (ख) में क्या अंतर है?"


@pytest.mark.parametrize("text,expected", [
    ("१ क\n२ ख\n३ घ\n४ ग", "ABDC"), ("૧ અ\n૨ ક\n૩ ડ\n૪ બ", "ACDB"), ("1 अ\n2 ब\n3 स\n4 द", "ABCD"),
])
def test_indic_answer_keys(text, expected):
    k = core.parse_answer_key([(1, text, 0)])
    assert "".join(next(iter(k[str(i)]["answers"])) for i in range(1, 5)) == expected


def test_indic_syllabus_units_with_unreadable_number():
    """A Windows font without the Devanagari digit glyph: the number does not extract, the units still do."""
    u = core.parse_syllabus_units([(1, "इकाई-\ufffd आदिकाल\nकबीर\nइकाई- आधुनिक कविता\nइकाईयों का विवरण", 0)])
    assert [(x["unit_no"], x["unit_name"]) for x in u] == [("1", "आदिकाल"), ("2", "आधुनिक कविता")]


def test_indic_syllabus_units():
    u = core.parse_syllabus_units([(1, "इकाई-१ वैदिक साहित्य\nवेद\nએકમ ૨ નરસિંહ મહેતા\nકવિ", 0)])
    assert [(x["unit_no"], x["unit_name"]) for x in u] == [("1", "वैदिक साहित्य"), ("2", "નરસિંહ મહેતા")]


def test_classifier_reads_hindi_and_gujarati_headings():
    t = ac.indic_to_english("गुजरात राज्य पात्रता परीक्षा दिसंबर २०१५\nहिन्दी\nप्रश्नपत्र-II\nअंतिम उत्तर कुंजी")
    assert "December" in t and "2015" in t and "Hindi" in t and "paper" in t and "final" in t and "answer key" in t
    assert "September" in ac.indic_to_english("સપ્ટેમ્બર ૨૦૧૬") and "Gujarati" in ac.indic_to_english("ગુજરાતી")


def test_broken_ligature_and_ocr_cleanup():
    assert core.Workbench.BROKEN_INDIC.findall("Ēȱ १. भारत कʏ राजधानी")
    assert not core.Workbench.BROKEN_INDIC.findall("भारत की राजधानी naïve")
    assert core.clean_ocr_text("क्‍या\n(\n)\nनी ~——\n(घ) केशव") == "क्या\n(D) केशव"   # option marker normalised


def test_ocr_ocr_garbled_option_letters():
    t = core.clean_ocr_text("४. कामायनी किस विधा की रचना है?\nch) महाकाव्य\nख) नाटक\n) उपन्यास\nघ) कहानी")
    q = core.parse_candidates_from_pages([(1, t, 0)])[0]
    assert (q["option_a"], q["option_b"], q["option_c"], q["option_d"]) == ("महाकाव्य", "नाटक", "उपन्यास", "कहानी")


def test_script_gate_blocks_legacy_garbage(tmp_path):
    w = core.Workbench(tmp_path / "d")
    r = {"question": "Hkkjr dh jkt/kkuh D;k gS", "option_a": "fnYyh", "option_b": "eqacbZ", "option_c": "x",
         "option_d": "y", "approved": 1, "official_answer": "A", "answer_status": "OFFICIAL_APPROVED", "qno": "1",
         "source_sha256": "s", "ws_paper": "Paper-II", "ws_session": "December 2015", "ws_pairing": "OK"}
    reasons = w.gate_reasons(r, True, False, "Hindi")
    assert any("Hindi text not present" in x for x in reasons)


def test_ocr_png_carries_its_resolution(tmp_path, monkeypatch):
    """Regression: rendered pages must say 300 dpi, else Tesseract assumes 72 dpi and drops lines."""
    import fitz
    import ocr_engine
    p = tmp_path / "a.pdf"
    doc = fitz.open()
    doc.new_page().insert_text((50, 60), "hello", fontsize=11)
    doc.save(str(p))
    doc.close()
    seen = []

    def fake(cmd, png, lang, psm="3"):
        seen.append(fitz.Pixmap(png).xres)
        return {"text": "hello", "conf": 90.0, "words": 1, "error": None}
    monkeypatch.setattr(ocr_engine, "_run_tesseract", fake)
    ocr_engine.OcrService("tesseract").prefetch([(p, "x", [1])])
    ocr_engine.ocr_pages_alt("tesseract", p, [1], lang="eng")
    assert seen == [300, 300]


# ------------------------------------------------------------------ end to end, against the truth
def test_text_layer_hindi_and_gujarati_fully_verified(indic_run):
    _w, _res, rows = indic_run
    t = truth()
    good = [r for r in rows if (r["sc"], r["s"]) in (("05", "December 2015"), ("06", "December 2015"))]
    assert len(good) == 11 and all(r["verification_status"] == "VERIFIED" for r in good)
    for r in good:
        q, o, a = t[(r["sc"], r["s"], r["qno"])]
        assert r["question"] == q and [r["option_" + k] for k in "abcd"] == o and r["official_answer"] == a


@NEED_OCR
def test_every_verified_record_matches_truth(indic_run):
    _w, res, rows = indic_run
    t = truth()
    ver = [r for r in rows if r["verification_status"] == "VERIFIED"]
    assert len(ver) >= 11, len(ver)          # 11 text-layer records always; OCR records depend on Tesseract
    for r in ver:
        q, o, a = t[(r["sc"], r["s"], r["qno"])]
        assert r["official_answer"] == a
        assert SequenceMatcher(None, r["question"], q).ratio() >= 0.9, (r["question"], q)
        for i, k in enumerate("abcd"):
            assert SequenceMatcher(None, r["option_" + k], o[i]).ratio() >= 0.85, (r["option_" + k], o[i])
        if r["sc"] != "06" and r["s"] != "December 2015" or r["sc"] == "07":
            assert r["extraction_method"] == "OCR_CONSENSUS"       # scanned / broken / legacy pages
            assert r["question_image"]                             # shown as printed


@NEED_OCR
def test_broken_and_legacy_hindi_pages_were_reread_by_ocr(indic_run):
    _w, _res, rows = indic_run
    for sess in ("June 2016", "December 2016"):
        rs = [r for r in rows if (r["sc"], r["s"]) == ("05", sess)]
        assert rs and all(any("ऀ" <= ch <= "ॿ" for ch in r["question"]) for r in rs)
        assert not any("Hkkjr" in r["question"] or "ʏ" in r["question"] for r in rs)


@NEED_OCR
def test_sanskrit_scan_classified_and_read(indic_run):
    w, res, rows = indic_run
    rs = [r for r in rows if r["sc"] == "07"]
    assert rs and res["report"]["autonomous"]["exceptions"]["files"] == 0     # classified, extracted
    t = truth()
    for r in rs:
        if r["verification_status"] == "VERIFIED":
            assert r["official_answer"] == t[("07", "December 2015", r["qno"])][2] and r["question_image"]


def test_hindi_syllabus_mapped(indic_run):
    _w, _res, rows = indic_run
    w = _w
    mapped = [r for r in rows if r["sc"] == "05" and r["syllabus_unit_source"] == "AUTO_MAPPED"]
    with w.connect() as c:
        diag = {"syllabus_files": [tuple(x) for x in c.execute(
                    "SELECT original_name, doc_type, subject_code, status, review_reason FROM pdf_files "
                    "WHERE original_name LIKE '%syllabus%'")],
                "units": [tuple(x) for x in c.execute("SELECT subject_code, unit_no, unit_name FROM syllabus_units")],
                "statuses": [tuple(x) for x in c.execute(
                    "SELECT q.syllabus_status, COUNT(*) FROM questions q JOIN papers p ON p.id=q.paper_id "
                    "WHERE p.subject_code='05' GROUP BY 1")],
                "font": fontpaths.DEVA,
                "syllabus_text": [core.pdf_pages(w.uploads / r[0])[0][1][:250] for r in c.execute(
                    "SELECT stored_name FROM pdf_files WHERE doc_type='SYLLABUS'")]}
    assert len(mapped) >= 3, ascii(diag)


def test_export_marks_ocr_text(indic_run):
    import json
    w, _res, _rows = indic_run
    doc = json.loads((w.exports / "gset_07_PaperII_verified.json").read_text(encoding="utf-8")) \
        if (w.exports / "gset_07_PaperII_verified.json").exists() else None
    if doc is None or not doc["questions"]:
        pytest.skip("no OCR records verified here")
    assert core.validate_export(doc) == []
    assert all(q["media"]["text_source"] == "OCR_CONSENSUS" for q in doc["questions"])


@pytest.mark.parametrize("font,legacy", [("Shruti", False), ("Mangal", False), ("NirmalaUI", False),
                                         ("Kokila", False), ("KrutiDev010", True), ("Terafont-Varun", True),
                                         ("LMG-Arun", True), ("DevLys010", True)])
def test_unicode_indic_fonts_are_not_treated_as_legacy(font, legacy):
    """Shruti / Mangal / Nirmala UI are Unicode fonts: their pages must keep the exact text layer."""
    assert bool(core.Workbench.LEGACY_FONTS.search(font)) is legacy


def test_stale_auto_mapping_is_withdrawn_and_redone(indic_run):
    """V1.14.12: an automatic mapping the current rules would not make (here: a wrong unit) is withdrawn."""
    import autonomous as auto
    w, _res, rows = indic_run
    mapped = [r for r in rows if r["sc"] == "05" and r["syllabus_unit_source"] == "AUTO_MAPPED"]
    if not mapped:
        pytest.skip("nothing mapped here")
    qid = mapped[0]["id"]
    with w.connect() as c:
        right = c.execute("SELECT syllabus_unit FROM questions WHERE id=?", (qid,)).fetchone()[0]
        c.execute("UPDATE questions SET syllabus_unit='No such unit' WHERE id=?", (qid,))
    res = auto.step_auto_map_syllabus(w, "05")
    with w.connect() as c:
        now = c.execute("SELECT syllabus_unit, syllabus_unit_source FROM questions WHERE id=?", (qid,)).fetchone()
        aud = c.execute("SELECT COUNT(*) FROM audit_log WHERE action='syllabus_mapping_withdrawn' AND entity_id=?",
                        (qid,)).fetchone()[0]
    assert res["auto_mapping_withdrawn"] >= 1 and aud >= 1
    assert now[0] == right and now[1] == "AUTO_MAPPED"
