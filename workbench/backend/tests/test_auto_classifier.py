"""V1.8 automatic classification: filename + PDF text + OCR, evidence, confidence,
conflicts, answer-key safety, dry run, migration and data safety."""
import json
import os
import sqlite3

import pytest

import auto_classifier as ac
import gset_classifier as gc
import workbench_core as core
from conftest import make_pdf, snapshot


def qp_text(session="DECEMBER 2002", paper="III", subject="LIFE SCIENCE", n=10, extra=()):
    lines = [f"GUJARAT STATE ELIGIBILITY TEST {session}", subject, f"PAPER-{paper}", "Question Booklet",
             "Roll No ________", *extra]
    for q in range(1, n + 1):
        lines += [f"{q}. Which statement about the cell membrane is correct in case {q}?",
                  "(A) first option", "(B) second option", "(C) third option", "(D) fourth option"]
    return "\n".join(lines)


def key_text(session="DECEMBER 2002", paper="III", title="FINAL ANSWER KEY", subject="LIFE SCIENCE", n=50):
    return "\n".join([f"GUJARAT STATE ELIGIBILITY TEST {session}", f"{subject} PAPER-{paper}", title] +
                     [f"{i} {'ABCD'[i % 4]}" for i in range(1, n + 1)])


# ------------------------------------------------------------------ 1. filename rules
@pytest.mark.parametrize("name,session,paper", [
    ("dec02p304.pdf", "December 2002", "Paper-III"),
    ("dec02p204.pdf", "December 2002", "Paper-II"),
    ("aug17p304.pdf", "August 2017", "Paper-III"),
])
def test_filename_examples(name, session, paper):
    r = ac.classify_text(name, None)
    assert (r.detected_session, r.detected_paper, r.detected_subject_code) == (session, paper, "04")
    assert r.classification_method == ac.METHOD_FILENAME
    assert r.status == gc.REVIEW            # filename alone never auto-classifies
    assert r.confidence_score < ac.AUTO_THRESHOLD


def test_aug1704_paper_unknown_from_filename():
    r = ac.classify_text("aug1704.pdf", None)
    assert r.detected_paper is None and r.to_dict()["detected_paper"] == "UNKNOWN"
    assert r.detected_session == "August 2017" and r.detected_subject_code == "04"
    assert r.status == gc.REVIEW


def test_trailing_04_is_subject_not_paper_and_copy_suffix_is_not_evidence():
    r = ac.classify_text("dec02p204 (1).pdf", None)
    assert r.detected_paper == "Paper-II" and r.detected_subject_code == "04"
    assert r.detected_document_type != gc.ANSWER_KEY          # "(1)" is not an answer-key marker
    assert any("'(1)' ignored" in x for x in r.reasons)
    r = ac.classify_text("dec0204 (1).pdf", None)
    assert r.detected_paper is None                            # never Paper-I from "(1)", never Paper-IV from 04


@pytest.mark.parametrize("name", ["dec2004.pdf", "dec02p3041.pdf", "lifescience.pdf",
                                  "dec02p204 dec02p304.pdf", "scan_0007.pdf"])
def test_ambiguous_filenames_never_guess_paper(name):
    r = ac.classify_text(name, None)
    assert r.detected_paper is None and r.status == gc.REVIEW


# ------------------------------------------------------------------ 2. content agreement
def test_agreeing_evidence_auto_classifies_with_evidence():
    r = ac.classify_text("dec02p304.pdf", qp_text())
    assert r.status == gc.OK and r.auto_classified
    assert r.detected_document_type == gc.QUESTION_PAPER and r.detected_paper == "Paper-III"
    assert r.detected_session == "December 2002" and r.detected_subject_code == "04"
    assert r.detected_subject == "Life Sciences"
    assert r.classification_method == ac.METHOD_COMBINED and r.confidence_score >= ac.AUTO_THRESHOLD
    assert "PAPER-III" in r.evidence_text and "question booklet" in r.evidence_text.lower()
    ev = json.loads(r.evidence_json())
    assert ev["sources"]["paper"] == {"filename": "Paper-III", "pdf_text": "Paper-III"}


def test_content_only_paper_is_suggestion_not_assignment():
    r = ac.classify_text("aug1704.pdf", qp_text(session="AUGUST 2017"))
    assert r.detected_paper is None and r.status == gc.REVIEW
    assert "Paper-III" in r.suggestion and r.detected_session == "August 2017"


def test_paper_not_in_content_stays_review():
    t = qp_text().replace("PAPER-III\n", "")
    r = ac.classify_text("dec02p304.pdf", t)
    assert r.detected_paper == "Paper-III" and r.status == gc.REVIEW
    assert any("filename only" in x for x in r.reasons)


def test_syllabus_from_content():
    r = ac.classify_text("04 syllabus.pdf", "GSET LIFE SCIENCE (04) SYLLABUS\nUnit 1 Molecules\nUnit 2 Cells")
    assert r.detected_document_type == gc.SYLLABUS and r.status == gc.OK and r.detected_paper is None


# ------------------------------------------------------------------ 3. conflicts
def test_paper_conflict_goes_to_review_and_keeps_both_values():
    r = ac.classify_text("dec02p304.pdf", qp_text(paper="II"))
    assert r.status == gc.REVIEW and r.detected_paper is None
    assert r.conflicts == [{"attribute": "paper", "filename": "Paper-III", "pdf_text": "Paper-II"}]
    assert r.confidence_score < 0.5 and "CONFLICTS" in r.evidence_text


def test_session_conflict():
    r = ac.classify_text("aug17p304.pdf", qp_text(session="DECEMBER 2002"))
    assert r.status == gc.REVIEW and r.detected_session is None
    assert r.conflicts[0]["attribute"] == "session"


def test_subject_conflict():
    r = ac.classify_text("dec02p304.pdf", qp_text(subject="CHEMICAL SCIENCES"))
    assert r.status == gc.REVIEW and r.detected_subject_code is None
    assert r.conflicts[0] == {"attribute": "subject_code", "filename": "04", "pdf_text": "03"}


def test_year_only_content_conflict():
    t = qp_text().replace("GUJARAT STATE ELIGIBILITY TEST DECEMBER 2002", "GSET 2004")
    r = ac.classify_text("dec02p304.pdf", t)
    assert r.status == gc.REVIEW and any(c["attribute"] == "session" for c in r.conflicts)


def test_language_words_in_instructions_are_not_subjects():
    t = qp_text(extra=["Instructions are printed in English and Gujarati on the back page of this booklet"])
    r = ac.classify_text("dec02p304.pdf", t)
    assert r.status == gc.OK and r.detected_subject_code == "04"


# ------------------------------------------------------------------ 4. answer keys
def test_answer_key_identified_from_own_content():
    r = ac.classify_text("dec02p304 (1).pdf", key_text())
    assert r.detected_document_type == gc.ANSWER_KEY and r.key_kind == ac.KEY_FINAL and r.status == gc.OK


def test_question_paper_mentioning_answer_key_is_not_a_key():
    t = qp_text(extra=["The provisional answer key will be published on the website after the exam."])
    r = ac.classify_text("dec02p304.pdf", t)
    assert r.detected_document_type == gc.QUESTION_PAPER


def test_question_paper_with_answers_marked_is_not_a_key():
    t = qp_text() + "\n" + "\n".join(f"Ans: {'ABCD'[i % 4]}" for i in range(10))
    r = ac.classify_text("dec02p304.pdf", t)
    assert r.detected_document_type == gc.QUESTION_PAPER


def test_key_title_on_question_paper_structure_is_review():
    t = "ANSWER KEY\n" + qp_text()
    r = ac.classify_text("dec02p304.pdf", t)
    assert r.detected_document_type == gc.UNIDENTIFIED and r.status == gc.REVIEW


def test_answer_table_without_title_is_not_a_key():
    t = "GSET DECEMBER 2002 LIFE SCIENCE PAPER-III\n" + "\n".join(f"{i} {'ABCD'[i % 4]}" for i in range(1, 60))
    r = ac.classify_text("dec02p304.pdf", t)
    assert r.detected_document_type != gc.ANSWER_KEY and r.status == gc.REVIEW


def test_filename_key_marker_without_content_confirmation_is_review():
    r = ac.classify_text("dec02p204_key.pdf", None)
    assert r.detected_document_type == gc.ANSWER_KEY and r.status == gc.REVIEW
    r = ac.classify_text("dec02p204_key.pdf", qp_text(paper="II"))
    assert r.status == gc.REVIEW and r.conflicts[0]["attribute"] == "document_type"


def test_provisional_key_is_review():
    r = ac.classify_text("dec02p304 (1).pdf", key_text(title="PROVISIONAL ANSWER KEY"))
    assert r.detected_document_type == gc.ANSWER_KEY and r.key_kind == ac.KEY_PROVISIONAL
    assert r.status == gc.REVIEW


def test_key_mentioning_both_papers_is_review():
    t = key_text() + "\nPAPER-II answers follow on the next page"
    r = ac.classify_text("dec02p304 (1).pdf", t.replace("LIFE SCIENCE PAPER-III", "LIFE SCIENCE PAPER-III PAPER-II"))
    assert r.status == gc.REVIEW and r.detected_paper is None


# ------------------------------------------------------------------ 5. OCR
def _fake_ocr(text, conf):
    calls = []

    def fn(path):
        calls.append(path)
        return {"available": True, "pages": [text], "mean_confidence": conf, "error": None}
    fn.calls = calls
    return fn


def test_scanned_pdf_uses_ocr_when_text_layer_empty(tmp_path):
    p = tmp_path / "dec02p304.pdf"
    make_pdf(p, [[]])
    ocr = _fake_ocr(qp_text(), 91.0)
    r = ac.classify_pdf(p, use_ocr=True, ocr_fn=ocr)
    assert ocr.calls and r.text_source == "OCR"
    assert r.classification_method == ac.METHOD_COMBINED and r.status == gc.OK
    assert r.detected_paper == "Paper-III" and "OCR (mean confidence 91.0)" in r.evidence_text


def test_ocr_not_called_when_text_layer_is_good(tmp_path):
    p = tmp_path / "dec02p304.pdf"
    make_pdf(p, [qp_text().splitlines()])
    ocr = _fake_ocr("", 0)
    r = ac.classify_pdf(p, ocr_fn=ocr)
    assert not ocr.calls and r.text_source == "pdf_text" and r.status == gc.OK


def test_low_confidence_ocr_keeps_paper_unknown(tmp_path):
    p = tmp_path / "aug1704.pdf"
    make_pdf(p, [[]])
    r = ac.classify_pdf(p, ocr_fn=_fake_ocr(qp_text(session="AUGUST 2017"), 41.0))
    assert r.text_source == "OCR" and r.detected_paper is None and r.status == gc.REVIEW
    assert any("OCR confidence 41.0" in x for x in r.reasons)
    assert r.suggestion is None          # uncertain OCR does not even produce a suggestion


def test_low_confidence_ocr_does_not_confirm_filename_paper(tmp_path):
    p = tmp_path / "dec02p304.pdf"
    make_pdf(p, [[]])
    r = ac.classify_pdf(p, ocr_fn=_fake_ocr(qp_text(), 50.0))
    assert r.status == gc.REVIEW and r.detected_paper == "Paper-III"     # filename value, unconfirmed


def test_ocr_misread_roman_numerals_are_normalised(tmp_path):
    p = tmp_path / "dec02p304.pdf"
    make_pdf(p, [[]])
    r = ac.classify_pdf(p, ocr_fn=_fake_ocr(qp_text().replace("PAPER-III", "PAPER-Ill"), 88.0))
    assert r.detected_paper == "Paper-III" and r.status == gc.OK


def test_ocr_unavailable_goes_to_review(tmp_path):
    p = tmp_path / "dec02p304.pdf"
    make_pdf(p, [[]])
    r = ac.classify_pdf(p, ocr_fn=lambda _p: {"available": False, "pages": [], "mean_confidence": None,
                                              "error": "Tesseract not installed"})
    assert r.status == gc.REVIEW and r.text_source == "none"
    assert any("OCR unavailable" in x for x in r.reasons)


def _image_only_pdf(path, lines):
    fitz = pytest.importorskip("fitz")
    if not hasattr(fitz, "Matrix"):
        pytest.skip("real PyMuPDF required")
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


@pytest.mark.skipif(not ac.ocr_available()["available"], reason="Tesseract OCR is not installed")
def test_real_tesseract_on_image_only_pdf(tmp_path):
    p = tmp_path / "dec02p304.pdf"
    _image_only_pdf(p, qp_text(n=4).splitlines())
    assert not "".join(ac.read_text_pages(p)).strip()            # really no text layer
    r = ac.classify_pdf(p)
    assert r.text_source == "OCR" and r.ocr["mean_confidence"] >= ac.OCR_MIN_CONFIDENCE
    assert r.detected_paper == "Paper-III" and r.detected_session == "December 2002"
    assert r.detected_document_type == gc.QUESTION_PAPER


# ------------------------------------------------------------------ 6. workbench integration
def _wb(tmp_path, **kw):
    return core.Workbench(tmp_path / "data", ocr_fn=kw.pop("ocr_fn", lambda _p: {
        "available": False, "pages": [], "mean_confidence": None, "error": "disabled in test"}), **kw)


def _mk(folder, files):
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        make_pdf(folder / name, [text.splitlines()] if text else [[]])
    return folder


def test_ingest_stores_evidence_and_routes_conflicts_to_review(tmp_path):
    src = _mk(tmp_path / "src", {"dec02p304.pdf": qp_text(), "dec02p304 (1).pdf": key_text(),
                                 "dec02p204.pdf": qp_text(paper="III"),          # conflict
                                 "aug1704.pdf": qp_text(session="AUGUST 2017")})
    w = _wb(tmp_path)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    with w.connect() as c:
        rows = {r["original_name"]: dict(r) for r in c.execute("SELECT * FROM pdf_files")}
    ok = rows["dec02p304.pdf"]
    assert ok["status"] == gc.OK and ok["auto_classified"] == 1 and ok["confidence_score"] >= 0.85
    assert ok["classification_method"] == "combined" and "PAPER-III" in ok["evidence_text"]
    assert ok["detected_subject"] == "Life Sciences" and ok["detected_paper"] == "Paper-III"
    bad = rows["dec02p204.pdf"]
    assert bad["status"] == gc.REVIEW and bad["paper_type"] is None and bad["conflict_count"] == 1
    assert json.loads(bad["evidence_json"])["conflicts"][0]["attribute"] == "paper"
    unk = rows["aug1704.pdf"]
    assert unk["paper_type"] is None and unk["detected_paper"] == "UNKNOWN"
    ws = {(x["exam_session"], x["paper_type"]): x for x in w.list_workspaces("04")}
    assert ws[("December 2002", "Paper-III")]["pairing_status"] == gc.OK
    assert ("December 2002", "Paper-II") not in ws        # conflicting file is NOT put in a Paper-II workspace
    docs = {d["original_name"]: d for d in w.list_documents(subject="04")}
    holding = [x for x in w.list_workspaces("04") if x["exam_session"] == "Needs review"][0]
    assert docs["dec02p204.pdf"]["paper_id"] == holding["id"] and docs["dec02p204.pdf"]["paper_type"] is None
    d = w.dashboard("04")
    item = [x for x in d["review_items"] if x["filename"] == "dec02p204.pdf"][0]
    assert item["conflicts"] and item["confidence_score"] < 0.5 and item["classification_method"] == "combined"
    assert d["classification"]["counts"]["auto_classified"] == 2
    assert "December 2002" in d["classification"]["filters"]["sessions"]


def test_classification_files_filters(tmp_path):
    src = _mk(tmp_path / "src", {"dec02p304.pdf": qp_text(), "dec02p304 (1).pdf": key_text(),
                                 "dec04p204.pdf": qp_text(session="DECEMBER 2004", paper="II")})
    w = _wb(tmp_path)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    assert len(w.classification_files(paper_type="Paper-III")["files"]) == 2
    assert len(w.classification_files(doc_type=gc.ANSWER_KEY)["files"]) == 1
    assert len(w.classification_files(session="December 2004")["files"]) == 1
    assert len(w.classification_files(subject="04", status=gc.OK)["files"]) == 3
    assert len(w.classification_files(method="combined")["files"]) == 3
    assert w.classification_files(subject="05")["files"] == []


def test_unspecified_key_does_not_make_workspace_verifiable(tmp_path):
    src = _mk(tmp_path / "src", {"dec02p304.pdf": qp_text(), "dec02p304 (1).pdf": key_text(title="ANSWER KEY")})
    w = _wb(tmp_path)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    p = [x for x in w.list_workspaces("04") if x["paper_type"] == "Paper-III"][0]
    assert p["pairing_status"] == gc.REVIEW and "FINAL" in p["pairing_reason"]
    w.extract(p["id"])
    with w.connect() as c:                                      # simulate a human approving every question
        c.execute("UPDATE questions SET approved=1, official_answer='A' WHERE paper_id=?", (p["id"],))
    doc = w.export_paper("04", "Paper-III")
    assert doc["summary"]["verified"] == 0
    assert not [x for x in w.dashboard("04")["workspaces"] if x["export_ready"]]


def test_dry_run_writes_nothing(tmp_path):
    src = _mk(tmp_path / "src", {"dec02p304.pdf": qp_text(), "dec02p204.pdf": qp_text(paper="III")})
    w = _wb(tmp_path)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    # pretend the DB was classified by the old version: dry run must report, not fix
    with w.connect() as c:
        c.execute("UPDATE pdf_files SET paper_type='Paper-II', status='OK' WHERE original_name='dec02p204.pdf'")
    before = snapshot(str(tmp_path / "data"))
    r = w.classify_all(dry_run=True)
    assert snapshot(str(tmp_path / "data")) == before          # DB, uploads and backups byte-identical
    assert r["dry_run"] and r["counts"]["unique_files"] == 2 and r["counts"]["with_conflicts"] == 1
    ch = [x for x in r["would_change"] if x["filename"] == "dec02p204.pdf"][0]["changes"]
    assert ch["paper_type"] == {"current": "Paper-II", "proposed": None}
    assert ch["status"]["proposed"] == gc.REVIEW


def test_dry_run_on_empty_or_missing_db(tmp_path):
    w = _wb(tmp_path)
    (tmp_path / "data" / "uploads").mkdir(parents=True, exist_ok=True)
    make_pdf(tmp_path / "data" / "uploads" / "dec02p304.pdf", [qp_text().splitlines()])
    r = w.classify_all(dry_run=True)
    assert not w.db.exists() and r["counts"]["auto_classified"] == 1


def test_apply_backs_up_and_keeps_manual_corrections(tmp_path):
    src = _mk(tmp_path / "src", {"dec02p304.pdf": qp_text(), "aug1704.pdf": qp_text(session="AUGUST 2017")})
    w = _wb(tmp_path)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    with w.connect() as c:
        sha = c.execute("SELECT sha256 FROM pdf_files WHERE original_name='aug1704.pdf'").fetchone()[0]
    w.correct_file(sha, gc.QUESTION_PAPER, "04", "August 2017", "Paper-III", note="cover page checked")
    uploads_before = snapshot(str(w.uploads))
    r = w.classify_all(dry_run=False)
    assert r["backup"] and (w.backups / r["backup"]).exists()
    assert snapshot(str(w.uploads)) == uploads_before            # PDFs untouched
    with w.connect() as c:
        row = c.execute("SELECT * FROM pdf_files WHERE sha256=?", (sha,)).fetchone()
        assert row["manual_override"] == 1 and row["paper_type"] == "Paper-III"
        assert c.execute("SELECT COUNT(*) FROM recheck_runs WHERE trigger='recheck_all_pdfs'").fetchone()[0] == 1
    assert r["counts"]["manual_overrides_kept"] == 1
    r2 = w.classify_all(dry_run=False)                           # idempotent
    assert r2["db_changes"] == 0


def test_questions_are_never_auto_approved(tmp_path):
    src = _mk(tmp_path / "src", {"dec02p304.pdf": qp_text(), "dec02p304 (1).pdf": key_text(n=10)})
    w = _wb(tmp_path)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    p = [x for x in w.list_workspaces("04") if x["paper_type"] == "Paper-III"][0]
    w.extract(p["id"])
    w.classify_all(dry_run=False)
    with w.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 10
        assert c.execute("SELECT COUNT(*) FROM questions WHERE approved=1").fetchone()[0] == 0


def test_migration_v2_to_v3_is_additive_with_backup(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    db = data / "workbench.sqlite3"
    c = sqlite3.connect(db)
    c.executescript(core.BASE_SCHEMA)
    for t, cols in core.ADDED_COLUMNS.items():
        for n, typ in cols:
            c.execute(f'ALTER TABLE "{t}" ADD COLUMN {n} {typ}')
    c.executescript(core.NEW_TABLES)
    c.execute("INSERT INTO pdf_files(sha256,original_name,doc_type,status,manual_override) "
              "VALUES('abc','x.pdf','QUESTION_PAPER','OK',1)")
    c.execute("INSERT INTO questions(id,paper_id,qno,question,approved) VALUES('q1','p1','1','user text',1)")
    c.execute("PRAGMA user_version=2")
    c.commit()
    c.close()
    w = core.Workbench(data)
    m = w.migrate()
    assert m["migrated"] and m["backup"] and (data / "backups" / m["backup"]).exists()
    assert "pdf_files.confidence_score" in m["added_columns"] and w.schema_version() == core.CORE_SCHEMA_VERSION
    with w.connect() as c:
        assert dict(c.execute("SELECT manual_override, doc_type FROM pdf_files").fetchone()) == \
            {"manual_override": 1, "doc_type": "QUESTION_PAPER"}
        assert c.execute("SELECT question, approved FROM questions").fetchone()[:] == ("user text", 1)
    b = sqlite3.connect(data / "backups" / m["backup"])
    assert b.execute("PRAGMA user_version").fetchone()[0] == 2     # backup is the untouched v2 DB
    b.close()


# ------------------------------------------------------------------ 7. CLI
def test_cli_report_is_read_only(tmp_path):
    import gset_autoclassify as cli
    src = _mk(tmp_path / "pdfs", {"dec02p304.pdf": qp_text(), "dec02p304 (1).pdf": key_text(),
                                  "dec02p204.pdf": qp_text(paper="III"), "aug1704.pdf": None})
    (src / "dec02p304 - Copy.pdf").write_bytes((src / "dec02p304.pdf").read_bytes())
    before = snapshot(str(src))
    rep = cli.run(str(src), str(tmp_path / "out"), use_ocr=False)
    assert snapshot(str(src)) == before
    c = rep["counts"]
    assert c["pdf_files_on_disk"] == 5 and c["unique_files"] == 4 and c["duplicate_copies"] == 1
    assert c["auto_classified"] == 2 and c["review_required"] == 2 and c["with_conflicts"] == 1
    assert (tmp_path / "out" / "classification.csv").read_text(encoding="utf-8-sig").startswith("filename,status")
    with pytest.raises(SystemExit):
        cli.run(str(src), str(src / "report"))
