"""V1.14.5: a question paper's OCR cover and its answer key's own text disagree about Paper-II / III
(Sept 2018: sept1804.pdf exported as Paper-III, its key 'sept1804 (1).pdf' says Paper-II) => exception."""
import json

import autonomous as auto
import gset_classifier as gc


def _f(name, dtype, paper=None, sources=None, sha="x"):
    return {"original_name": name, "doc_type": dtype, "paper_type": paper, "exam_session": "SEP2018",
            "subject_code": "LIFE04", "review_reason": "", "key_kind": "FINAL", "sha256": sha,
            "status": "REVIEW", "manual_override": 0,
            "evidence_json": json.dumps({"sources": sources or {}})}


def _resolve(f, by_name, meta=None):
    ev = json.loads(f["evidence_json"])
    return auto._resolve_paper_or_key(f, ev, ev["sources"], by_name, set(), meta or {})


def test_ocr_cover_against_key_text_is_an_exception():
    paper = _f("sept1804.pdf", gc.QUESTION_PAPER, sources={"paper": {"OCR": "Paper-III"}}, sha="p")
    key = _f("sept1804 (1).pdf", gc.ANSWER_KEY, sources={"paper": {"pdf_text": "Paper-II"}}, sha="k")
    by = {"sept1804.pdf": paper, "sept1804 (1).pdf": key}
    out = _resolve(paper, by)
    assert out[4] and "answer key states Paper-II" in out[4]
    assert out[1] is None


def test_cover_and_key_agree_is_decided():
    paper = _f("sept1804.pdf", gc.QUESTION_PAPER, sources={"paper": {"OCR": "Paper-II"}}, sha="p")
    key = _f("sept1804 (1).pdf", gc.ANSWER_KEY, sources={"paper": {"pdf_text": "Paper-II"}}, sha="k")
    out = _resolve(paper, {"sept1804.pdf": paper, "sept1804 (1).pdf": key})
    assert out[4] is None and out[1] == "Paper-II"


def test_key_does_not_inherit_a_conflicting_paper_from_its_question_paper():
    paper = _f("sept1804.pdf", gc.QUESTION_PAPER, paper="Paper-III", sha="p")
    key = _f("sept1804 (1).pdf", gc.ANSWER_KEY, sources={"paper": {"pdf_text": "Paper-II"}}, sha="k")
    by = {"sept1804.pdf": paper, "sept1804 (1).pdf": key}
    out = _resolve(key, by, meta={"p": paper})
    assert out[4] and "key's own text says Paper-II" in out[4]


def test_key_inherits_when_its_text_is_silent():
    paper = _f("sept1804.pdf", gc.QUESTION_PAPER, paper="Paper-II", sha="p")
    key = _f("sept1804 (1).pdf", gc.ANSWER_KEY, sha="k")
    out = _resolve(key, {"sept1804.pdf": paper, "sept1804 (1).pdf": key}, meta={"p": paper})
    assert out[4] is None and out[1] == "Paper-II"


def _insert(c, f, status, override):
    c.execute("""INSERT INTO pdf_files(sha256, original_name, doc_type, paper_type, exam_session, subject_code, status,
                 manual_override, override_source, evidence_json) VALUES(?,?,?,?,?,?,?,?,?,?)""",
              (f["sha256"], f["original_name"], f["doc_type"], f["paper_type"], "September 2018", "04", status,
               1 if override else 0, override, f["evidence_json"]))


def test_earlier_automatic_decision_is_withdrawn_but_human_decision_is_kept(tmp_path):
    import workbench_core as core
    wb = core.Workbench(tmp_path, use_ocr=False, autonomous=True)
    wb.migrate()
    paper = _f("sept1804.pdf", gc.QUESTION_PAPER, paper="Paper-III", sources={"paper": {"OCR": "Paper-III"}}, sha="p")
    key = _f("sept1804 (1).pdf", gc.ANSWER_KEY, paper="Paper-II", sources={"paper": {"pdf_text": "Paper-II"}}, sha="k")
    other = _f("oct1004.pdf", gc.QUESTION_PAPER, paper="Paper-III", sources={"paper": {"OCR": "Paper-III"}}, sha="q")
    okey = _f("oct1004 (1).pdf", gc.ANSWER_KEY, paper="Paper-II", sources={"paper": {"pdf_text": "Paper-II"}}, sha="r")
    with wb.connect() as c:
        _insert(c, paper, gc.OK, "AUTO_RESOLVED")
        _insert(c, key, gc.OK, "AUTO_RESOLVED")
        _insert(c, other, gc.OK, "MANUAL")          # a human decided: never touched
        _insert(c, okey, gc.OK, "AUTO_RESOLVED")
    out = auto._recheck_auto_resolved(wb, "04")
    assert [o["file"] for o in out] == ["sept1804.pdf"]
    with wb.connect() as c:
        rows = {r["original_name"]: dict(r) for r in c.execute("SELECT * FROM pdf_files")}
        audit = c.execute("SELECT COUNT(*) FROM audit_log WHERE action='auto_classification_withdrawn'").fetchone()[0]
    assert rows["sept1804.pdf"]["status"] == gc.REVIEW and rows["sept1804.pdf"]["paper_type"] is None
    assert rows["sept1804 (1).pdf"]["status"] == gc.OK
    assert rows["oct1004.pdf"]["status"] == gc.OK and rows["oct1004.pdf"]["paper_type"] == "Paper-III"
    assert audit == 1
