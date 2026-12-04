"""V1.9: speed (hash/OCR caches, incremental), extraction accuracy, strict verification gate,
syllabus suggestions and the resumable, idempotent one-click pipeline."""
import json
import os
import shutil
import sqlite3

import pytest

import auto_classifier as ac
import gset_classifier as gc
import ocr_engine
import syllabus_mapper as sm
import workbench_core as core
from conftest import make_pdf, snapshot

NO_OCR = (lambda _p: {"available": False, "pages": [], "mean_confidence": None, "error": "off"})
# behaves like real Tesseract on the deliberately blank scan_0007.pdf: available, finds no text
BLANK_OCR = (lambda _p: {"available": True, "pages": [""], "mean_confidence": None, "error": None})


@pytest.fixture()
def loaded(tmp_path, ls_set):
    src, names = ls_set
    w = core.Workbench(tmp_path / "data", ocr_fn=BLANK_OCR)
    w.ingest([(n, open(src / n, "rb")) for n in names])
    return w


# ------------------------------------------------------------------ caches / incremental
def test_hash_cache_skips_unchanged_files(loaded, monkeypatch):
    calls = []
    real = gc.sha256_file
    monkeypatch.setattr(gc, "sha256_file", lambda p, *a: calls.append(p) or real(p, *a))
    loaded._disk_files()
    assert calls == []                                   # nothing re-hashed
    fresh = core.Workbench(loaded.data, ocr_fn=NO_OCR)    # new process: persisted cache
    fresh._disk_files()
    assert calls == []
    victim = next(loaded.uploads.glob("*dec02p204.pdf"))
    data = victim.read_bytes()
    os.utime(victim, ns=(1, 1))                          # metadata change -> re-hash just that file
    fresh._disk_files()
    assert len(calls) == 1 and victim.read_bytes() == data


def test_incremental_recheck_classifies_nothing_when_unchanged(loaded, monkeypatch):
    seen = []
    real = loaded._classify_many
    monkeypatch.setattr(loaded, "_classify_many", lambda jobs: seen.append(len(jobs)) or real(jobs))
    r = loaded.recheck()
    assert seen == [0] and r["db_changes"] == 0


def test_ocr_service_never_ocrs_a_page_twice(tmp_path, monkeypatch):
    p = tmp_path / "scan.pdf"
    make_pdf(p, [["x"], ["y"]])
    calls = []
    monkeypatch.setattr(ocr_engine, "_run_tesseract",
                        lambda cmd, png, lang, *_a: calls.append(png) or {"text": "TEXT", "conf": 90.0, "words": 1,
                                                                     "error": None})
    svc = ocr_engine.OcrService("fake-tesseract", workers=3)
    svc.prefetch([(p, "abc", [1, 2])])
    svc.prefetch([(p, "abc", [1, 2]), (p, "abc", [2])])
    assert len(calls) == 2 and svc.stats["pages_from_cache"] == 3
    assert svc.result_for("abc", [1, 2])["mean_confidence"] == 90.0


def test_ocr_cache_persists_across_instances(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(ocr_engine, "_run_tesseract",
                        lambda cmd, png, lang, *_a: calls.append(png) or {"text": "", "conf": None, "words": 0,
                                                                     "error": None})
    monkeypatch.setattr(ac, "ocr_available", lambda: {"available": True, "tesseract": "fake", "renderer": "pymupdf"})
    monkeypatch.setattr(ac, "find_tesseract", lambda: "fake")
    src = tmp_path / "src"
    src.mkdir()
    make_pdf(src / "scan_0001.pdf", [[]])
    w = core.Workbench(tmp_path / "data")
    w.ingest([("scan_0001.pdf", open(src / "scan_0001.pdf", "rb"))])
    assert len(calls) == 1
    w2 = core.Workbench(tmp_path / "data")
    w2.classify_all(dry_run=False)                       # forced re-classification of every file
    assert len(calls) == 1                               # page came from ocr_cache
    with w2.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM ocr_cache").fetchone()[0] == 1


def test_classification_reads_only_heading_pages(tmp_path, monkeypatch):
    p = tmp_path / "dec02p304.pdf"
    make_pdf(p, [["GSET DECEMBER 2002", "LIFE SCIENCE", "PAPER-III", "Question Booklet", "Roll No"]] +
             [[f"page {i}"] for i in range(30)])
    pages, count = ac.read_text_head(p)
    assert len(pages) == ac.CLASSIFY_PAGES and count == 31


# ------------------------------------------------------------------ extraction accuracy
def test_question_continuing_on_next_page_keeps_options_and_ignores_headers():
    pages = [(1, "GSET LIFE SCIENCE PAPER-III\n1. What is ATP?\n(A) a sugar\n(B) energy currency\n- 1 -", 0),
             (2, "GSET LIFE SCIENCE PAPER-III\n(C) a lipid\n(D) a protein\n2. Which organelle?\n(A) one\n(B) two\n"
                 "(C) three\n(D) four\nP.T.O.", 0)]
    qs = core.parse_candidates_from_pages(pages)
    q1, q2 = qs
    assert q1["question"] == "What is ATP?" and q1["option_c"] == "a lipid" and q1["option_d"] == "a protein"
    assert q1["source_page"] == 1 and q1["end_page"] == 2 and not q1["incomplete"]
    assert "GSET" not in q1["option_b"] and q2["option_d"] == "four"      # header / footer not glued on


def test_incomplete_question_is_flagged_never_filled():
    qs = core.parse_candidates_from_pages([(1, "7. Name the enzyme\n(A) ligase\n(B) helicase", 0)])
    assert qs[0]["incomplete"] and qs[0]["missing_options"] == ["C", "D"]
    assert qs[0]["option_c"] == "" and qs[0]["option_d"] == ""


def test_extraction_records_method_and_incomplete(loaded):
    p = [w for w in loaded.list_workspaces("04") if (w["exam_session"], w["paper_type"]) ==
         ("December 2002", "Paper-II")][0]
    loaded.extract(p["id"])
    with loaded.connect() as c:
        rows = c.execute("SELECT extraction_method, incomplete, end_page, verification_status FROM questions "
                         "WHERE paper_id=?", (p["id"],)).fetchall()
    assert rows and all(r[0] == "pdf_text" and r[1] == 0 and r[2] and r[3] == "REVIEW_REQUIRED" for r in rows)


def test_extraction_ocrs_pages_without_text(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    qp = ["GSET DECEMBER 2002", "LIFE SCIENCE", "PAPER-III", "Question Booklet", "Roll No"] + \
         [x for q in range(1, 4) for x in (f"{q}. Question {q} about enzymes and kinetics?", "(A) one", "(B) two",
                                           "(C) three", "(D) four")]
    make_pdf(src / "dec02p304.pdf", [qp, []])            # page 2 scanned (no text)
    make_pdf(src / "dec02p304 (1).pdf", [["GSET DECEMBER 2002", "LIFE SCIENCE PAPER-III", "FINAL ANSWER KEY",
                                         "1 A", "2 B", "3 C", "4 D", "5 A", "6 B"]])
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    svc = ocr_engine.OcrService("fake", cache={})
    with w.connect() as c:
        sha = c.execute("SELECT sha256 FROM pdf_files WHERE original_name='dec02p304.pdf'").fetchone()[0]
    svc.cache[svc.key(sha, 2)] = {"text": "4. OCR question about DNA?\n(A) w\n(B) x\n(C) y\n(D) z", "conf": 77.0,
                                  "words": 12, "error": None}
    w._ocr = svc
    p = [x for x in w.list_workspaces("04") if x["paper_type"] == "Paper-III"][0]
    r = w.extract(p["id"])
    assert r["ocr_pages"] == 1 and r["draft_questions_created"] == 4
    with w.connect() as c:
        q4 = c.execute("SELECT * FROM questions WHERE paper_id=? AND qno='4'", (p["id"],)).fetchone()
    assert q4["extraction_method"] == "OCR" and q4["ocr_confidence"] == 77.0 and q4["ocr_flag"] == 1
    assert q4["official_answer"] == "D"                  # key reconciled, but OCR flag blocks verification


# ------------------------------------------------------------------ syllabus suggestions
UNITS = [{"id": "u1", "unit_name": "Molecules and their interaction relevant to biology",
          "description": "enzyme kinetics, Michaelis-Menten, ATP, thermodynamics, protein folding"},
         {"id": "u2", "unit_name": "Inheritance biology", "description": "Mendelian genetics, linkage, pedigree"},
         {"id": "u3", "unit_name": "Ecological principles", "description": "population ecology, biome, niche"},
         {"id": "u4", "unit_name": "Cell communication and cell signaling",
          "description": "hormone receptors, signal transduction, cell cycle"}]


def test_syllabus_distinctive_terms_give_provisional():
    r = sm.SyllabusIndex(UNITS).suggest("Michaelis-Menten enzyme kinetics: which plot gives Km?")
    assert r["status"] == "PROVISIONAL" and r["best"]["unit_id"] == "u1"


def test_syllabus_common_word_is_not_a_mapping():
    r = sm.SyllabusIndex(UNITS).suggest("Which statement about biology is correct?")
    assert r["status"] in ("REVIEW", "NO_MATCH")


def test_syllabus_without_official_units():
    assert sm.SyllabusIndex([]).suggest("enzyme kinetics")["status"] == "NO_SYLLABUS"


def test_map_syllabus_never_writes_official_unit(loaded):
    p = [w for w in loaded.list_workspaces("04") if w["paper_type"] == "Paper-II"][0]
    loaded.extract(p["id"])
    r = loaded.map_syllabus("04")
    assert r["questions_considered"] >= 10
    with loaded.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM questions WHERE COALESCE(syllabus_unit,'')!=''").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM questions WHERE syllabus_status IS NOT NULL").fetchone()[0] >= 10
    assert loaded.map_syllabus("04")["changed"] == 0     # idempotent


# ------------------------------------------------------------------ strict verification gate
def _approved_ws(w):
    p = [x for x in w.list_workspaces("04") if (x["exam_session"], x["paper_type"]) ==
         ("December 2002", "Paper-II")][0]
    w.extract(p["id"])
    with w.connect() as c:
        ids = [r[0] for r in c.execute("SELECT id FROM questions WHERE paper_id=? ORDER BY CAST(qno AS INT)",
                                       (p["id"],))]
    for q in ids:
        w.update_question(q, {"approved": 1})
    return p, ids


def test_gate_verifies_only_fully_confirmed_questions(loaded):
    p, ids = _approved_ws(loaded)
    v = loaded.verify_questions("04")
    assert v["verified"] == 10 and v["review_required"] == 0
    with loaded.connect() as c:
        c.execute("UPDATE questions SET option_c='' WHERE id=?", (ids[0],))
        c.execute("UPDATE questions SET answer_status='MANUAL_ENTRY' WHERE id=?", (ids[1],))
        c.execute("UPDATE questions SET ocr_flag=1 WHERE id=?", (ids[2],))
        c.execute("UPDATE questions SET incomplete=1 WHERE id=?", (ids[3],))
        c.execute("UPDATE questions SET review_flag=1 WHERE id=?", (ids[4],))
        c.execute("UPDATE questions SET source_sha256=NULL WHERE id=?", (ids[5],))
    v = loaded.verify_questions("04")
    assert v["verified"] == 4 and v["review_required"] == 6
    assert v["reasons"]["one or more of the four options is missing"] == 1
    assert any("official final key" in k for k in v["reasons"])
    doc = loaded.export_paper("04", "Paper-II")
    assert doc["summary"]["verified"] == 4


def test_gate_blocks_unpaired_workspace(loaded):
    p, ids = _approved_ws(loaded)
    with loaded.connect() as c:
        c.execute("UPDATE papers SET pairing_status='REVIEW_REQUIRED' WHERE id=?", (p["id"],))
    assert loaded.verify_questions("04")["verified"] == 0


def test_gate_requires_bilingual_text_for_bilingual_subjects(loaded):
    r = {"source_sha256": "x", "approved": 1, "question": "Only English text here", "option_a": "a",
         "option_b": "b", "option_c": "c", "option_d": "d", "incomplete": 0, "ocr_flag": 0, "official_answer": "A",
         "answer_status": "OFFICIAL_APPROVED", "qno": "1", "ws_paper": "Paper-II", "ws_session": "December 2002",
         "ws_pairing": "OK", "review_flag": 0}

    class Row(dict):
        def keys(self):
            return super().keys()
    assert loaded.gate_reasons(Row(r), True, False, "English") == []
    assert "bilingual (Gujarati + English) text not present" in loaded.gate_reasons(Row(r), True, False,
                                                                                    "English & Gujarati")
    r["question"] = "કોષ પટલ Cell membrane"
    assert loaded.gate_reasons(Row(r), True, False, "English & Gujarati") == []


# ------------------------------------------------------------------ one-click pipeline
def test_complete_processing_end_to_end_and_idempotent(loaded):
    r = loaded.run_complete_processing("04", "Life Science")
    assert r["status"] == "COMPLETED" and set(r["steps"]) == set(core.PIPELINE_STEPS)
    rep = r["report"]
    assert rep["pdfs"]["unique"] == 55 and rep["pdfs"]["matched_final_keys"] == 26
    assert rep["questions"]["questions_extracted"] == 260
    assert rep["questions"]["official_key_matched"] == 260
    assert rep["questions"]["questions_verified"] == 0          # nothing human-approved -> nothing verified
    assert rep["questions"]["questions_approved_by_human"] == 0
    assert r["steps"]["app_data_check"]["result"]["problems"] == []
    assert (loaded.exports / "gset_04_PaperII_draft.json").exists()
    v = json.loads((loaded.exports / "gset_04_PaperII_verified.json").read_text(encoding="utf-8"))
    assert v["questions"] == []                                 # drafts never leak into verified data
    with loaded.connect() as c:
        n = c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    r2 = loaded.run_complete_processing("04", "Life Science")
    with loaded.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == n
        assert c.execute("SELECT COUNT(*) FROM (SELECT paper_id,qno FROM questions GROUP BY paper_id,qno "
                         "HAVING COUNT(*)>1)").fetchone()[0] == 0
    assert r2["steps"]["extract_questions"]["result"]["draft_questions_created"] == 0
    assert r2["steps"]["map_syllabus"]["result"]["changed"] == 0


def test_complete_processing_resumes_after_failure(loaded, monkeypatch):
    def boom(*a):
        raise RuntimeError("disk full")
    monkeypatch.setattr(loaded, "_step_map_syllabus", boom)
    with pytest.raises(core.WorkbenchError):
        loaded.run_complete_processing("04", "Life Science")
    st = loaded.pipeline_status()
    assert st["status"] == "FAILED" and st["steps"]["extract_questions"]["status"] == "DONE"
    monkeypatch.undo()
    calls = []
    real = loaded._step_extract_questions
    monkeypatch.setattr(loaded, "_step_extract_questions", lambda *a: calls.append(1) or real(*a))
    r = loaded.run_complete_processing("04", "Life Science")
    assert r["status"] == "COMPLETED" and calls == []           # completed steps were not repeated
    assert r["run_id"] == st["id"]


def test_complete_processing_lock(loaded):
    core._PIPELINE_LOCK.acquire()
    try:
        with pytest.raises(core.WorkbenchError) as e:
            loaded.run_complete_processing()
        assert e.value.status == 409
    finally:
        core._PIPELINE_LOCK.release()


def test_complete_processing_keeps_pdfs_and_backs_up(loaded):
    before = snapshot(str(loaded.uploads))
    r = loaded.run_complete_processing("04", "Life Science")
    assert snapshot(str(loaded.uploads)) == before
    assert r["report"]["backup"] is None or (loaded.backups / r["report"]["backup"]).exists()
    assert any(f.name.endswith("before_complete_processing.sqlite3") for f in loaded.backups.iterdir())


def test_app_project_check_reports_missing_path(loaded, tmp_path):
    r = loaded.run_complete_processing("04", "Life Science", app_dir=str(tmp_path / "no_such_app"))
    app = r["steps"]["app_data_check"]["result"]["app_project"]
    assert app["checked"] is False and app["reason"] == "folder not found"


def test_all_subject_run(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    for code, subj in (("04", "LIFE SCIENCE"), ("03", "CHEMICAL SCIENCES")):
        make_pdf(src / f"dec02p2{code}.pdf", [["GSET DECEMBER 2002", subj, "PAPER-II", "Question Booklet", "Roll No"]
                                              + [x for q in range(1, 4) for x in (f"{q}. Question {q} text here?",
                                                 "(A) a1", "(B) b1", "(C) c1", "(D) d1")]])
        make_pdf(src / f"dec02p2{code} (1).pdf", [["GSET DECEMBER 2002", f"{subj} PAPER-II", "FINAL ANSWER KEY",
                                                   "1 A", "2 B", "3 C"]])
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    for n in sorted(os.listdir(src)):
        shutil.copy(src / n, w.uploads / n)
    r = w.run_complete_processing(None, None)
    assert r["report"]["subject_code"] == "ALL" and r["report"]["questions"]["questions_extracted"] == 6
    codes = {x["subject_code"] for x in w.list_workspaces() if x["paper_type"] == "Paper-II"}
    assert codes == {"03", "04"}
    assert {f["file"] for f in r["steps"]["exports"]["result"]["files"]} >= {"gset_03_PaperII_draft.json",
                                                                            "gset_04_PaperII_draft.json"}


# ------------------------------------------------------------------ dashboard
def test_dashboard_question_counters(loaded):
    loaded.run_complete_processing("04", "Life Science")
    q = loaded.dashboard("04")["questions"]
    assert q["extracted"] == 260 and q["verified"] == 0 and q["pending_review"] == 260
    assert q["missing_answers"] == 0 and q["missing_syllabus_mapping"] == 260
