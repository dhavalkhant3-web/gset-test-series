"""V1.9.2: scanned answer keys are OCRed for reconciliation, the pipeline never reports COMPLETED
when work was blocked, and the read-only diagnose tool explains why."""
import os

import pytest

import auto_classifier as ac
import gset_classifier as gc
import ocr_engine
import workbench_core as core
from conftest import make_pdf, snapshot

NO_OCR = (lambda _p: {"available": False, "pages": [], "mean_confidence": None, "error": "off"})
QP = ["GSET DECEMBER 2002", "LIFE SCIENCE", "PAPER-III", "Question Booklet", "Roll No"] + \
     [x for q in range(1, 5) for x in (f"{q}. Question {q} about enzyme kinetics and ATP?", "(A) one", "(B) two",
                                       "(C) three", "(D) four")]
KEY = ["GSET DECEMBER 2002", "LIFE SCIENCE PAPER-III", "FINAL ANSWER KEY", "1 A", "2 B", "3 C", "4 D"]


def _scan(path, lines):
    fitz = pytest.importorskip("fitz")
    src = fitz.open()
    pg = src.new_page()
    y = 60
    for ln in lines:
        pg.insert_text((50, y), ln, fontsize=13)
        y += 20
    pix = pg.get_pixmap(matrix=fitz.Matrix(3, 3))
    out = fitz.open()
    out.new_page(width=pg.rect.width, height=pg.rect.height).insert_image(pg.rect, pixmap=pix)
    out.save(str(path))
    out.close()
    src.close()


def _wb_with_text_qp_and_scanned_key(tmp_path, key_text, key_conf, monkeypatch, alt_text=None):
    """Text question paper + image-only key; the key page's OCR comes from a preset cache."""
    src = tmp_path / "src"
    src.mkdir()
    make_pdf(src / "dec02p304.pdf", [QP])
    _scan(src / "dec02p304 (1).pdf", KEY)
    w = core.Workbench(tmp_path / "data")
    svc = ocr_engine.OcrService("fake-tesseract", cache={})
    w._ocr = svc
    key_sha = gc.sha256_file(str(src / "dec02p304 (1).pdf"))
    svc.cache[svc.key(key_sha, 1)] = {"text": key_text, "conf": key_conf, "words": 20, "error": None}
    # V1.13.2: a scanned key needs a second, independent OCR reading that agrees answer by answer
    alt = alt_text if alt_text is not None else key_text
    ocr_engine_alt = lambda cmd, path, pages, **kw: {pg: {"text": alt, "conf": key_conf, "words": 20, "error": None}
                                                   for pg in pages}
    monkeypatch.setattr(ocr_engine, "ocr_pages_alt", ocr_engine_alt)      # undone by pytest after the test
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    return w


def test_scanned_answer_key_is_read_by_ocr_for_reconciliation(tmp_path, monkeypatch):
    w = _wb_with_text_qp_and_scanned_key(tmp_path, "\n".join(KEY), 88.0, monkeypatch)
    p = [x for x in w.list_workspaces("04") if x["paper_type"] == "Paper-III"][0]
    assert p["pairing_status"] == gc.OK
    r = w.extract(p["id"])["answer_key"]
    assert r["imported"] == 4 and r["missing"] == [] and r["key_ocr_pages"] == 1
    with w.connect() as c:
        rows = c.execute("SELECT qno, official_answer, answer_status, review_note, approved FROM questions "
                         "ORDER BY CAST(qno AS INT)").fetchall()
    assert [x[1] for x in rows] == ["A", "B", "C", "D"]
    assert all(x[2] == "OFFICIAL_KEY" and "OCR" in x[3] and x[4] == 0 for x in rows)   # never auto-approved


def test_low_confidence_ocr_key_page_is_not_used(tmp_path, monkeypatch):
    w = _wb_with_text_qp_and_scanned_key(tmp_path, "\n".join(KEY), 35.0, monkeypatch)
    with w.connect() as c:
        key = c.execute("SELECT * FROM pdf_files WHERE original_name='dec02p304 (1).pdf'").fetchone()
    assert key["status"] == gc.REVIEW                         # uncertain OCR key is never auto-classified
    p = [x for x in w.list_workspaces("04") if x["paper_type"] == "Paper-III"][0]
    assert p["pairing_status"] == gc.REVIEW
    # even after a human confirms the document, its low-confidence OCR page is not used for answers
    w.correct_file(key["sha256"], gc.ANSWER_KEY, "04", "December 2002", "Paper-III", note="checked cover")
    w.extract(p["id"])
    r = w.reconcile_keys(p["id"])
    assert r["imported"] == 0 and r["matched"] == 0 and len(r["missing"]) == 4
    assert r["key_ocr_pages_rejected_low_confidence"] == [1]
    with w.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM questions WHERE COALESCE(official_answer,'')!=''").fetchone()[0] == 0


def _scanned_set(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _scan(src / "dec02p304.pdf", QP)
    _scan(src / "dec02p304 (1).pdf", KEY)
    make_pdf(src / "04 syllabus.pdf", [["GSET LIFE SCIENCE (04) SYLLABUS", "Unit 1 Enzyme kinetics and ATP",
                                         "Michaelis Menten", "Unit 2 Ecology", "population niche"]])
    return src


def test_pipeline_is_incomplete_not_completed_when_ocr_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(ac, "find_tesseract", lambda: None)
    src = _scanned_set(tmp_path)
    w = core.Workbench(tmp_path / "data")
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    r = w.run_complete_processing("04", "Life Science")
    assert r["status"] == "INCOMPLETE"
    assert r["steps"]["scan_classify_pair"]["status"] == "BLOCKED"
    assert r["steps"]["extract_questions"]["status"] == "BLOCKED"
    assert r["steps"]["reconcile_keys"]["status"] == "BLOCKED"
    msgs = " ".join(b["blocker"] for b in r["report"]["blockers"])
    assert "no text layer" in msgs and "winget install" in msgs
    assert r["report"]["ocr_this_run"]["pages_ocred"] == 0
    assert r["report"]["questions"]["questions_extracted"] == 0
    assert w.pipeline_status()["status"] == "INCOMPLETE"


def test_incomplete_run_resumes_and_reruns_downstream_steps(tmp_path, monkeypatch):
    src = tmp_path / "src"
    src.mkdir()
    make_pdf(src / "dec02p304.pdf", [QP])
    make_pdf(src / "dec02p304 (1).pdf", [KEY])
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    real = w._step_reconcile_keys
    monkeypatch.setattr(w, "_step_reconcile_keys", lambda *a: {"blockers": ["simulated blocker"]})
    r1 = w.run_complete_processing("04", "Life Science")
    assert r1["status"] == "INCOMPLETE" and r1["steps"]["reconcile_keys"]["status"] == "BLOCKED"
    monkeypatch.setattr(w, "_step_reconcile_keys", real)
    calls = []
    real_extract = w._step_extract_questions
    monkeypatch.setattr(w, "_step_extract_questions", lambda *a: calls.append(1) or real_extract(*a))
    r2 = w.run_complete_processing("04", "Life Science")
    assert r2["run_id"] == r1["run_id"] and calls == []           # DONE steps before the blocker are kept
    assert r2["steps"]["reconcile_keys"]["status"] == "DONE"
    assert r2["steps"]["verify_and_audit"]["status"] == "DONE"     # and every later step re-ran
    assert r2["report"]["questions"]["official_key_matched"] == 4


def test_extraction_blocker_when_no_confirmed_paper(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    make_pdf(src / "dec02p304.pdf", [[x.replace("PAPER-III", "PAPER-II") for x in QP]])    # conflict -> review
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    w.ingest([("dec02p304.pdf", open(src / "dec02p304.pdf", "rb"))])
    r = w.run_complete_processing("04", "Life Science")
    assert r["status"] == "INCOMPLETE"
    assert "no confirmed official question paper" in r["steps"]["extract_questions"]["blockers"][0]
    top = r["steps"]["scan_classify_pair"]["result"]["top_review_reasons"]
    assert any("CONFLICT on paper" in k for k in top)


def test_reconcile_blocker_when_key_unreadable(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    make_pdf(src / "dec02p304.pdf", [QP])
    make_pdf(src / "dec02p304 (1).pdf", [KEY[:3] + ["answers are printed on the reverse page"]])
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    r = w.run_complete_processing("04", "Life Science")
    rk = r["steps"]["reconcile_keys"]
    assert rk["status"] == "BLOCKED" and "0 answers read" in rk["blockers"][0]


@pytest.mark.skipif(not ac.ocr_available()["available"], reason="Tesseract OCR is not installed")
def test_real_ocr_scanned_paper_and_key_end_to_end(tmp_path):
    src = _scanned_set(tmp_path)
    w = core.Workbench(tmp_path / "data")
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    r = w.run_complete_processing("04", "Life Science")
    rep = r["report"]
    assert r["status"] == "COMPLETED", rep["blockers"]
    assert rep["ocr_this_run"]["pages_ocred"] + rep["ocr_this_run"]["pages_from_cache"] >= 2
    assert rep["questions"]["questions_extracted"] == 4 and rep["questions"]["ocr_questions"] == 4
    assert rep["questions"]["official_key_matched"] == 4 and rep["questions"]["questions_verified"] == 0
    r2 = w.run_complete_processing("04", "Life Science")
    assert r2["report"]["ocr_this_run"]["pages_ocred"] == 0
    assert r2["steps"]["extract_questions"]["result"]["draft_questions_created"] == 0


def test_diagnose_tool_is_read_only_and_explains_missing_ocr(tmp_path, monkeypatch):
    import gset_diagnose
    monkeypatch.setattr(ac, "find_tesseract", lambda: None)
    src = _scanned_set(tmp_path)
    before = snapshot(str(src))
    rep = gset_diagnose.run(str(src), str(tmp_path / "out"))
    assert snapshot(str(src)) == before
    s = rep["summary"]
    assert s["unique"] == 3 and s["scanned_no_text_layer"] == 2 and s["with_text_layer"] == 1
    assert "winget install" in rep["diagnosis"][0]
    assert rep["dependencies"]["missing_install_commands"]
    assert any("OCR unavailable" in r["reasons"] for r in rep["files"] if not r["has_text_layer"])
    assert (tmp_path / "out" / "diagnose.csv").exists()
    with pytest.raises(SystemExit):
        gset_diagnose.run(str(src), str(src / "inside"))


def test_scanned_key_answer_used_only_where_both_readings_agree(tmp_path, monkeypatch):
    """Second OCR reading disagrees on Q3: Q3 stays without answer, the others are imported."""
    w = _wb_with_text_qp_and_scanned_key(tmp_path, "\n".join(KEY), 88.0, monkeypatch,
                                         alt_text="\n".join(KEY).replace("3 C", "3 B"))
    p = [x for x in w.list_workspaces("04") if x["paper_type"] == "Paper-III"][0]
    r = w.extract(p["id"])["answer_key"]
    assert r["imported"] == 3 and "3" in r["missing"]
    assert r["key_answers_disagreeing_readings"] == ["3"]
