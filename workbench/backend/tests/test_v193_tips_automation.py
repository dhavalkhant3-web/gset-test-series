"""V1.9.3: question-wise tips, truthful OCR/pipeline status, idempotent extraction, data preservation.

Numbered comments refer to the required test list:
 1 tip generation + storage   2 tip preserved through export/import   3 tip never reveals/sets the answer
 4 missing evidence -> review-required tip   5 no duplicate extraction-flag ids (see also test_extraction_flags)
 6 repeated extraction idempotent   7 pipeline resumes after interruption   8 OCR unavailable -> INCOMPLETE
 9 no false COMPLETED with zero questions   10 existing verified questions and records unchanged
"""
import importlib.util
import json
import os
import sqlite3
import threading

import pytest

import auto_classifier as ac
import ocr_engine
import tip_generator as tg
import workbench_core as core
from conftest import make_pdf, snapshot

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.dirname(HERE)
NO_OCR = (lambda _p: {"available": False, "pages": [], "mean_confidence": None, "error": "off"})
BLANK_OCR = (lambda _p: {"available": True, "pages": [""], "mean_confidence": None, "error": None})
OPTS = {"option_a": "chloroplast stroma", "option_b": "mitochondrial matrix", "option_c": "cytosol",
        "option_d": "nucleolus"}


@pytest.fixture()
def loaded(tmp_path, ls_set):
    src, names = ls_set
    w = core.Workbench(tmp_path / "data", ocr_fn=BLANK_OCR)
    w.ingest([(n, open(src / n, "rb")) for n in names])
    return w


def ws(w, session="December 2002", paper="Paper-II"):
    return [x for x in w.list_workspaces("04") if (x["exam_session"], x["paper_type"]) == (session, paper)][0]


def questions(w, pid=None):
    with w.connect() as c:
        q = "SELECT * FROM questions" + (" WHERE paper_id=?" if pid else "") + " ORDER BY paper_id, CAST(qno AS INT)"
        return [dict(r) for r in c.execute(q, (pid,) if pid else ())]


NON_TIP = lambda r: {k: v for k, v in r.items() if not k.startswith("tip")}


# ------------------------------------------------------------------ 1 generation + storage
def test_every_extracted_question_gets_a_stored_tip(loaded):
    p = ws(loaded)
    r = loaded.extract(p["id"])
    assert r["tips"]["questions_total"] == 10 and r["tips"]["tip_missing"] == 0
    rows = questions(loaded, p["id"])
    assert len(rows) == 10
    for q in rows:
        assert q["tip_status"] in (tg.DRAFT, tg.REVIEW_REQUIRED)
        assert q["tip_input_hash"] and q["tip_generator_version"] == tg.TIP_GENERATOR_VERSION
        assert bool(q["tip_review_required"]) == (q["tip_status"] == tg.REVIEW_REQUIRED)
        if q["tip_status"] == tg.DRAFT:
            assert q["tip"] and not q["tip"].startswith("PRELIMINARY")
    assert sum(q["tip_status"] == tg.DRAFT for q in rows) >= 8


def test_tip_kinds_follow_question_type():
    t = lambda text, **kw: tg.generate_tip(dict(OPTS, question=text, **kw))
    a = t("Assertion (A): Mitochondria contain their own DNA. Reason (R): Mitochondria arose from bacteria.")
    assert a["tip_status"] == tg.DRAFT and "Assertion (A) and the Reason (R) separately" in a["tip"]
    n = t("In a Hardy-Weinberg population the recessive phenotype frequency is 0.09. Calculate the "
          "frequency of carriers.")
    assert "p\u00b2 + 2pq + q\u00b2 = 1" in n["tip"] and "formula_reference" in n["tip_source"]
    m = t("Match List-I (hormone) with List-II (gland) and select the correct code.")
    assert "Match the pairs you are most certain of first" in m["tip"]
    neg = t("Which of the following is NOT a function of the Golgi apparatus in plant cells?")
    assert "exception (NOT / incorrect)" in neg["tip"] and "Golgi apparatus" in neg["tip"]
    k = t("Which enzyme catalyses the carboxylation of ribulose bisphosphate in the Calvin cycle?")
    assert "Calvin cycle" in k["tip"] and "enzyme" in k["tip"]
    s = tg.generate_tip(dict(OPTS, question="Which enzyme fixes carbon dioxide in the Calvin cycle of plants?"),
                        "Unit 4 Plant physiology", syllabus_is_official=True)
    assert "Syllabus area: Unit 4 Plant physiology" in s["tip"]
    p = tg.generate_tip(dict(OPTS, question="Which enzyme fixes carbon dioxide in the Calvin cycle of plants?"),
                        "Unit 4 Plant physiology", syllabus_is_official=False)
    assert "Likely syllabus area (provisional)" in p["tip"]


# ------------------------------------------------------------------ 3 tip never uses or reveals the answer
def test_tip_is_independent_of_the_official_answer():
    base = dict(OPTS, question="The Krebs cycle of aerobic respiration takes place in which part of the cell?",
                incomplete=0)
    tips = {tg.generate_tip(dict(base, official_answer=a, answer_status="OFFICIAL_KEY", approved=1))["tip"]
            for a in ("A", "B", "C", "D", None)}
    assert len(tips) == 1                                      # the answer key has no influence at all
    tip = tips.pop()
    for opt in OPTS.values():
        assert opt.lower() not in tip.lower()                  # never quotes (points at) an option
    assert not any(w in tip.lower() for w in ("answer is", "correct option", "option (b)", "option b "))


def test_tip_never_quotes_an_option_even_if_the_question_does():
    q = dict(OPTS, question="Photosynthesis dark reactions occur in the chloroplast stroma; the light reactions "
                            "occur where?")
    assert "chloroplast stroma" not in tg.generate_tip(q)["tip"].lower()


def test_generating_and_approving_tips_never_touches_answers_approval_or_verification(loaded):
    p = ws(loaded)
    loaded.extract(p["id"])
    before = {q["id"]: NON_TIP(q) for q in questions(loaded)}
    loaded.generate_tips("04", force=True)
    ids = list(before)
    loaded.approve_tips(ids)
    loaded.update_tip(ids[0], "Recall where the citric acid cycle enzymes are located.", approve=True)
    after = {q["id"]: NON_TIP(q) for q in questions(loaded)}
    assert after == before
    assert all(q["approved"] == 0 for q in questions(loaded))   # tip approval is not question approval
    loaded.verify_questions("04")
    assert all(q["verification_status"] != "VERIFIED" for q in questions(loaded))


# ------------------------------------------------------------------ 4 missing evidence -> review required
@pytest.mark.parametrize("q,reason", [
    (dict(OPTS, question=""), "question text is empty"),
    (dict(OPTS, question="Which of"), "too short"),
    (dict(OPTS, question="Which organelle carries out oxidative phosphorylation in animal cells?", option_d=""),
     "incomplete"),
    (dict(OPTS, question="Which organelle carries out oxidative phosphorylation in animal cells?", incomplete=1),
     "incomplete"),
    (dict(OPTS, question="Which organelle carries out oxidative phosphorylation in animal cells?",
          extraction_method="OCR", ocr_confidence=41.0), "OCR"),
    (dict(OPTS, question="Wh\ufffdch org\ufffdnelle c\ufffdrries out ox\ufffddative ph\ufffdsph\ufffdrylation?"),
     "unreadable"),
    (dict(OPTS, question="Identify the stage of cell division shown in the figure given below."), "figure"),
])
def test_missing_evidence_gives_review_required_tip(q, reason):
    t = tg.generate_tip(q)
    assert t["tip_status"] == tg.REVIEW_REQUIRED and t["tip_review_required"] is True
    assert any(reason.lower() in r.lower() for r in t["tip_reasons"]), t["tip_reasons"]
    assert t["tip"] == "" or t["tip"].startswith(tg.PRELIMINARY)


def test_review_required_tip_in_database_and_cannot_be_approved_unedited(loaded):
    p = ws(loaded)
    loaded.extract(p["id"])
    q = questions(loaded, p["id"])[0]
    with loaded.connect() as c:
        c.execute("UPDATE questions SET option_d='', incomplete=1 WHERE id=?", (q["id"],))
    loaded.generate_tips("04")
    row = [x for x in questions(loaded, p["id"]) if x["id"] == q["id"]][0]
    assert row["tip_status"] == tg.REVIEW_REQUIRED and row["tip_review_required"] == 1
    with pytest.raises(core.WorkbenchError) as e:
        loaded.update_tip(q["id"], approve=True)
    assert e.value.status == 400
    res = loaded.approve_tips([q["id"]])
    assert res["approved"] == 0 and res["skipped"]
    loaded.update_tip(q["id"], "Recall which biomolecule this enzyme acts on.", approve=True)
    row = [x for x in questions(loaded, p["id"]) if x["id"] == q["id"]][0]
    assert (row["tip_status"], row["tip_source"], row["tip_review_required"]) == (tg.APPROVED, "manual", 0)
    with pytest.raises(core.WorkbenchError):
        loaded.update_tip(q["id"], "   ", approve=True)


# ------------------------------------------------------------------ human tips are never overwritten
def test_regeneration_keeps_human_tips_and_records_history(loaded):
    p = ws(loaded)
    loaded.extract(p["id"])
    a, b = [q["id"] for q in questions(loaded, p["id"])][:2]
    loaded.update_tip(a, "Human tip A.")
    loaded.update_tip(b, None, approve=True)
    with loaded.connect() as c:
        c.execute("UPDATE questions SET question=question || ' (edited)' WHERE paper_id=?", (p["id"],))
    r = loaded.generate_tips("04", force=True)
    assert r["kept_human_tips"] == 2 and r["regenerated"] == 8
    rows = {q["id"]: q for q in questions(loaded, p["id"])}
    assert rows[a]["tip"] == "Human tip A." and rows[a]["tip_source"] == "manual"
    assert rows[b]["tip_status"] == tg.APPROVED
    with loaded.connect() as c:
        sources = {r[0] for r in c.execute("SELECT source FROM tip_history")}
    assert {"manual edit"} <= sources


# ------------------------------------------------------------------ 2 export / import round trip
def test_tip_fields_preserved_through_export_and_import(loaded, tmp_path):
    p = ws(loaded)
    loaded.extract(p["id"])
    ids = [q["id"] for q in questions(loaded, p["id"])]
    loaded.update_tip(ids[0], "Edited offline-style tip for question one.", approve=True)
    draft = loaded.export_paper("04", "Paper-II", include_review=True)
    assert core.validate_export(draft) == []
    item = [q for q in draft["questions"] if q["question_no"] == "1" and q["exam_session"] == "December 2002"][0]
    assert item["tip"] == "Edited offline-style tip for question one." and item["tip_status"] == tg.APPROVED
    assert item["tip_review_required"] is False and item["tip_source"] == "manual"
    assert all({"tip", "tip_status", "tip_source", "tip_review_required"} <= set(q) for q in draft["questions"])
    ws_doc = loaded.export_workspace_draft(p["id"])
    assert all("tip" in q for q in ws_doc["questions"])
    want = {(q["source"]["sha256"], q["question_no"]): (q["tip"], q["tip_status"], q["tip_source"])
            for q in draft["questions"] if q["tip_status"] != tg.NOT_GENERATED}
    # wipe tips (as in a fresh database), then import the exported JSON
    with loaded.connect() as c:
        c.execute("UPDATE questions SET tip=NULL, tip_status=NULL, tip_source=NULL, tip_review_required=0")
    before = {q["id"]: NON_TIP(q) for q in questions(loaded)}
    r = loaded.import_tips(json.loads(json.dumps(draft)))
    assert r["imported"] == len(want) and r["conflicts"] == [] and r["unmatched"] == []
    got = {(q["source_sha256"], str(int(q["qno"]))): (q["tip"], q["tip_status"], q["tip_source"])
           for q in questions(loaded) if q["tip_status"]}
    assert got == want
    assert {q["id"]: NON_TIP(q) for q in questions(loaded)} == before          # answers etc. untouched
    assert loaded.import_tips(draft)["unchanged"] == len(want)                  # idempotent


def test_import_never_replaces_an_approved_tip(loaded):
    p = ws(loaded)
    loaded.extract(p["id"])
    qid = questions(loaded, p["id"])[0]["id"]
    loaded.update_tip(qid, "Approved human tip.", approve=True)
    doc = loaded.export_paper("04", "Paper-II", include_review=True)
    for q in doc["questions"]:
        q["tip"], q["tip_status"] = "Something else", tg.DRAFT
    r = loaded.import_tips(doc)
    assert len(r["conflicts"]) == 1
    assert [q for q in questions(loaded, p["id"]) if q["id"] == qid][0]["tip"] == "Approved human tip."


def test_verified_export_carries_tip_without_tip_affecting_verification(loaded):
    p = ws(loaded)
    loaded.extract(p["id"])
    for q in questions(loaded, p["id"]):
        loaded.update_question(q["id"], {"approved": 1})
    loaded.verify_questions("04")
    doc = loaded.export_paper("04", "Paper-II")
    assert doc["summary"]["verified"] == 10 and core.validate_export(doc) == []
    assert all(q["tip_status"] in (tg.DRAFT, tg.REVIEW_REQUIRED) for q in doc["questions"])  # tips not approved
    loaded.approve_tips([q["id"] for q in questions(loaded, p["id"])])
    assert loaded.export_paper("04", "Paper-II")["summary"]["verified"] == 10              # nor approval


def test_schema_rejects_bad_tip_fields(loaded):
    p = ws(loaded)
    loaded.extract(p["id"])
    doc = loaded.export_paper("04", "Paper-II", include_review=True)
    doc["questions"][0]["tip_status"] = "MAYBE"
    doc["questions"][1]["tip_review_required"] = "no"
    del doc["questions"][2]["tip"]
    errs = " ".join(core.validate_export(doc))
    assert "tip_status invalid" in errs and "tip_review_required must be a boolean" in errs and "missing 'tip'" in errs


# ------------------------------------------------------------------ 5 + 6 extraction idempotent, no flag collision
def test_repeated_extraction_is_idempotent_for_questions_flags_and_tips(loaded):
    p = ws(loaded)
    r1 = loaded.extract(p["id"])
    snap = questions(loaded, p["id"])
    with loaded.connect() as c:
        flags1 = [dict(r) for r in c.execute("SELECT * FROM extraction_flags ORDER BY id")]
    for _ in range(2):
        r = loaded.extract(p["id"])
        assert r["draft_questions_created"] == 0 and r["flags_added"] == 0
        assert r["tips"].get("generated", 0) == 0 and r["tips"].get("regenerated", 0) == 0
        assert r["tips"]["unchanged"] == 10
    assert questions(loaded, p["id"]) == snap
    with loaded.connect() as c:
        assert [dict(r) for r in c.execute("SELECT * FROM extraction_flags ORDER BY id")] == flags1
    assert r1["draft_questions_created"] == 10


def test_double_click_extract_raises_no_integrity_error(loaded):
    p = ws(loaded)
    errors = []

    def click():
        try:
            loaded.extract(p["id"])
        except Exception as e:      # pragma: no cover - the regression
            errors.append(repr(e))
    ts = [threading.Thread(target=click) for _ in range(3)]
    [t.start() for t in ts]
    [t.join(60) for t in ts]
    assert errors == []
    assert len(questions(loaded, p["id"])) == 10


# ------------------------------------------------------------------ 7 resume after interruption
def test_pipeline_resumes_from_interrupted_tip_step(loaded, monkeypatch):
    def boom(*a):
        raise RuntimeError("power cut")
    monkeypatch.setattr(loaded, "_step_generate_tips", boom)
    with pytest.raises(core.WorkbenchError):
        loaded.run_complete_processing("04", "Life Science")
    st = loaded.pipeline_status()
    assert st["status"] == "FAILED" and st["steps"]["generate_tips"]["status"] == "FAILED"
    assert st["steps"]["map_syllabus"]["status"] == "DONE"
    monkeypatch.undo()
    calls = []
    real = loaded._step_extract_questions
    monkeypatch.setattr(loaded, "_step_extract_questions", lambda *a: calls.append(1) or real(*a))
    r = loaded.run_complete_processing("04", "Life Science")
    assert r["run_id"] == st["id"] and calls == [] and r["status"] == "COMPLETED"
    assert r["steps"]["generate_tips"]["status"] == "DONE"
    q = r["report"]["questions"]
    assert q["questions_extracted"] == 260 and q["tips_generated"] + q["tips_review_required"] >= 260 - 0
    assert r["steps"]["generate_tips"]["result"]["tip_missing"] == 0


def test_complete_run_reports_tips_progress_and_ocr(loaded):
    r = loaded.run_complete_processing("04", "Life Science")
    rep = r["report"]
    assert r["status"] == "COMPLETED"
    assert rep["questions"]["tips_generated"] >= 250 and rep["questions"]["tips_approved"] == 0
    papers = {p["paper_type"]: p for p in rep["progress"][0]["papers"]}
    assert papers["Paper-II"]["questions_extracted"] == 130 and papers["Paper-III"]["questions_extracted"] == 130
    assert papers["Paper-II"]["official_key_matches"] == 130
    assert papers["Paper-II"]["questions_remaining"] == 130
    assert any("awaiting human source verification" in b for b in papers["Paper-II"]["blockers"])
    assert "usable" in rep["ocr"] and rep["ocr"]["extraction_ocr_status"] in ("NOT_NEEDED", "COMPLETE")
    v = json.loads((loaded.exports / "gset_04_PaperII_draft.json").read_text(encoding="utf-8"))
    assert all("tip" in q for q in v["questions"])


# ------------------------------------------------------------------ 8 OCR unavailable -> INCOMPLETE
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
    pix = pg.get_pixmap(matrix=fitz.Matrix(2, 2))
    out = fitz.open()
    out.new_page(width=pg.rect.width, height=pg.rect.height).insert_image(pg.rect, pixmap=pix)
    out.save(str(path))
    out.close()
    src.close()


def test_ocr_missing_english_data_is_reported_and_run_is_incomplete(tmp_path, monkeypatch):
    fake = tmp_path / "tesseract.exe"
    fake.write_text("")
    monkeypatch.setattr(ac, "find_tesseract", lambda: str(fake))
    monkeypatch.setattr(ocr_engine, "tesseract_langs", lambda cmd: ("osd",))
    src = tmp_path / "src"
    src.mkdir()
    _scan(src / "dec02p304.pdf", QP)
    _scan(src / "dec02p304 (1).pdf", KEY)
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    st = w.ocr_status()
    assert st["usable"] is False and st["english"] is False
    assert any("eng.traineddata" in p for p in st["problems"])
    assert w.ocr_service().available is False              # never runs a Tesseract without English data
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    r = w.run_complete_processing("04", "Life Science")
    assert r["status"] == "INCOMPLETE"
    msgs = " ".join(b["blocker"] for b in r["report"]["blockers"])
    assert "eng.traineddata" in msgs
    assert r["report"]["ocr_this_run"]["pages_ocred"] == 0 and r["report"]["questions"]["questions_extracted"] == 0


def test_ocr_status_reports_missing_tesseract(tmp_path, monkeypatch):
    monkeypatch.setattr(ac, "find_tesseract", lambda: None)
    st = core.Workbench(tmp_path / "d").ocr_status()
    assert st["usable"] is False and st["tesseract"] is None
    assert "Program Files" in st["problems"][0] and "winget" in st["problems"][0]


def test_standard_windows_tesseract_path_is_checked(monkeypatch):
    monkeypatch.delenv("GSET_TESSERACT_CMD", raising=False)
    seen = []
    monkeypatch.setattr(ac.shutil, "which", lambda _n: None)
    monkeypatch.setattr(ac.os.path, "isfile", lambda p: seen.append(p) or p.endswith(
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"))
    assert ac.find_tesseract() == r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def test_extraction_pages_without_text_block_when_ocr_cannot_run(tmp_path, monkeypatch):
    monkeypatch.setattr(ac, "find_tesseract", lambda: None)
    src = tmp_path / "src"
    src.mkdir()
    make_pdf(src / "dec02p304.pdf", [QP, [" "]])                # page 2 has no text at all
    make_pdf(src / "dec02p304 (1).pdf", [KEY])
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    r = w.run_complete_processing("04", "Life Science")
    ex = r["steps"]["extract_questions"]
    assert ex["result"]["pages_still_without_text"] == 1 and ex["result"]["ocr_status"] == "UNAVAILABLE"
    assert ex["status"] == "BLOCKED" and r["status"] == "INCOMPLETE"


# ------------------------------------------------------------------ 9 no false COMPLETED with zero questions
def test_confirmed_paper_with_no_parsable_questions_is_incomplete(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    make_pdf(src / "dec02p304.pdf", [QP[:5] + ["Instructions to candidates", "Read every instruction carefully",
                                               "There are no numbered items on this page"]])
    make_pdf(src / "dec02p304 (1).pdf", [KEY])
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    r = w.run_complete_processing("04", "Life Science")
    assert r["status"] != "COMPLETED"
    assert r["report"]["questions"]["questions_extracted"] == 0
    assert r["report"]["questions"]["tips_generated"] == 0
    msgs = " ".join(b["blocker"] for b in r["report"]["blockers"])
    assert "0 questions" in msgs or "no confirmed official question paper" in msgs


def test_empty_database_run_is_never_completed(tmp_path):
    r = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR).run_complete_processing("04", "Life Science")
    assert r["status"] == "INCOMPLETE"
    assert "no PDF files found" in " ".join(b["blocker"] for b in r["report"]["blockers"])


# ------------------------------------------------------------------ 10 existing records preserved
def test_existing_verified_questions_and_records_unchanged(loaded):
    p = ws(loaded)
    loaded.extract(p["id"])
    for q in questions(loaded, p["id"]):
        loaded.update_question(q["id"], {"approved": 1})
    loaded.verify_questions("04")
    assert sum(q["verification_status"] == "VERIFIED" for q in questions(loaded)) == 10
    tables = ("papers", "documents", "pdf_files", "answer_history", "syllabus_units", "extraction_flags")
    with loaded.connect() as c:
        before_tables = {t: sorted(map(tuple, c.execute(f"SELECT * FROM {t}"))) for t in tables}
    before_q = {q["id"]: NON_TIP(q) for q in questions(loaded, p["id"])}
    uploads = snapshot(str(loaded.uploads))
    loaded.generate_tips("04", force=True)
    loaded.extract(p["id"])
    r = loaded.run_complete_processing("04", "Life Science")
    after_q = {q["id"]: q for q in questions(loaded, p["id"])}
    derived = ("syllabus_suggestion", "syllabus_suggestion_unit_id", "syllabus_confidence", "syllabus_method",
               "syllabus_evidence", "syllabus_status",          # provisional suggestions the pipeline may add
               "figures", "has_figure", "math_level", "question_image", "media_version", "media_hash")  # V1.11 media
    keep = lambda r: {k: v for k, v in r.items() if k not in derived}
    for qid, old in before_q.items():
        new = NON_TIP(after_q[qid])
        assert keep(new) == keep(old), qid
        assert new["syllabus_unit"] == old["syllabus_unit"]
        assert after_q[qid]["verification_status"] == "VERIFIED" and after_q[qid]["approved"] == 1
    with loaded.connect() as c:
        for t in ("papers", "documents", "answer_history", "extraction_flags"):
            after = sorted(map(tuple, c.execute(f"SELECT * FROM {t}")))
            assert set(before_tables[t]) <= set(after) or t == "papers", t   # nothing removed/changed
    assert snapshot(str(loaded.uploads)) == uploads
    assert r["report"]["questions"]["questions_verified"] == 10


def test_schema_v4_database_migrates_additively_with_backup(loaded):
    p = ws(loaded)
    loaded.extract(p["id"])
    with loaded.connect() as c:                      # make it look like a V1.9.2 (schema 4) database
        for col in ("tip", "tip_status", "tip_source", "tip_review_required", "tip_reasons", "tip_input_hash",
                    "tip_generator_version", "tip_updated_at", "tip_approved_at"):
            c.execute(f"ALTER TABLE questions DROP COLUMN {col}")
        c.execute("DROP TABLE tip_history")
        c.execute("PRAGMA user_version=4")
        before = [dict(r) for r in c.execute("SELECT * FROM questions ORDER BY id")]
    m = loaded.migrate()
    assert m["migrated"] and m["schema_version"] == core.CORE_SCHEMA_VERSION and m["backup"]
    assert (loaded.backups / m["backup"]).exists()
    assert "questions.tip" in m["added_columns"] and "questions.tip_status" in m["added_columns"]
    with loaded.connect() as c:
        after = [dict(r) for r in c.execute("SELECT * FROM questions ORDER BY id")]
    assert [NON_TIP(a) for a in after] == [NON_TIP(b) for b in before]
    assert all(a["tip"] is None for a in after)
    assert loaded.migrate()["migrated"] is False
    bk = sqlite3.connect(loaded.backups / m["backup"])
    assert bk.execute("PRAGMA user_version").fetchone()[0] == 4
    bk.close()


# ------------------------------------------------------------------ review queue, progress, API, CLI
def test_review_queue_and_progress(loaded):
    p = ws(loaded)
    loaded.extract(p["id"])
    qd = loaded.review_questions("04", "Paper-II")
    assert qd["total"] == 10 and all("tip" in q and "tip_status" in q for q in qd["questions"])
    assert loaded.review_questions("04", "Paper-III")["total"] == 0                # papers kept separate
    assert loaded.review_questions("04", tip_status="APPROVED")["total"] == 0
    pr = loaded.progress_report("04")
    p2 = [x for x in pr["subjects"][0]["papers"] if x["paper_type"] == "Paper-II"][0]
    assert p2["questions_extracted"] == 10 and p2["tips_generated"] >= 8 and p2["unique_pdfs"] > 0
    assert loaded.progress_report("09")["subjects"][0]["papers"][0]["questions_extracted"] == 0   # isolated


@pytest.mark.skipif(importlib.util.find_spec("httpx") is None, reason="httpx not installed")
def test_http_tip_routes(tmp_path, ls_set):
    from fastapi.testclient import TestClient
    from test_routes import load_app
    a = load_app(tmp_path / "data", "app_http_tips")
    client = TestClient(a.app)
    src, names = ls_set
    files = [("files", (n, open(src / n, "rb"), "application/pdf")) for n in names]
    assert client.post("/api/bulk-upload", data={"subject_code": "04", "subject_name": "Life Science"},
                       files=files).status_code == 200
    pid = ws(a.wb)["id"]
    assert client.post(f"/api/papers/{pid}/extract").status_code == 200
    assert client.post(f"/api/papers/{pid}/extract").status_code == 200       # second click: no 500
    qs = client.get("/api/review/questions?subject=04&paper_type=Paper-II").json()["questions"]
    assert len(qs) == 10
    r = client.patch(f"/api/questions/{qs[0]['id']}/tip", json={"tip": "Recall the enzyme's substrate.",
                                                                "approve": True})
    assert r.status_code == 200 and r.json()["tip_status"] == "APPROVED"
    r = client.post("/api/tips/approve", json={"ids": [q["id"] for q in qs[1:4]]})
    assert r.status_code == 200 and r.json()["approved"] + len(r.json()["skipped"]) == 3
    assert client.post("/api/tips/generate", data={"subject_code": "04"}).json()["kept_human_tips"] >= 1
    assert client.get("/api/progress?subject=04").json()["subjects"][0]["subject_code"] == "04"
    assert "usable" in client.get("/api/ocr/status").json()
    doc = client.get("/api/export/04/Paper-II?include_review=true")
    assert client.post("/api/tips/import", json=json.loads(doc.content)).status_code == 200
    q0 = client.get(f"/api/papers/{pid}/questions").json()
    assert all(q["approved"] == 0 for q in q0)


def test_cli_refuses_production_data_folder(capsys):
    spec = importlib.util.spec_from_file_location("gset_run", os.path.join(BACKEND, "gset_run.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main(["--data", os.path.join(BACKEND, "data")]) == 1
    assert "REFUSED" in capsys.readouterr().out


def test_cli_runs_complete_processing_on_a_test_folder(tmp_path, ls_set, capsys, monkeypatch):
    monkeypatch.setattr(ac, "find_tesseract", lambda: None)
    spec = importlib.util.spec_from_file_location("gset_run2", os.path.join(BACKEND, "gset_run.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    src, _ = ls_set
    before = snapshot(str(src))
    code = mod.main(["--data", str(tmp_path / "data"), "--pdfs", str(src), "--subject", "04"])
    out = capsys.readouterr().out
    assert code in (0, 2) and "STATUS:" in out and "Tips generated" in out
    assert snapshot(str(src)) == before                                  # source PDFs only read
    assert (tmp_path / "data" / "exports" / "complete_processing_report.json").exists()
    assert mod.main(["--data", str(tmp_path / "data"), "--status"]) == 0
