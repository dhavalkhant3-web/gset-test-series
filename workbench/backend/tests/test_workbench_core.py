import json
import os
import shutil
import sqlite3
import uuid

import pytest

import gset_classifier as gc
import workbench_core as core
from conftest import answers_for, key_pages, make_pdf, qp_pages, snapshot


def seed_v15(data, src, copies=2, holding_dupes=0):
    """Recreate what V1.5 leaves behind: every upload stored again under a new uuid
    prefix, one documents row per stored copy, duplicate workspaces."""
    up = data / "uploads"
    up.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(data / "workbench.sqlite3")
    con.executescript(core.BASE_SCHEMA)
    ws = []
    for i in range(copies):
        pid = str(uuid.uuid4())
        ws.append(pid)
        con.execute("INSERT INTO papers(id,subject_code,subject_name,exam_session,paper_type,created_at,status) "
                    "VALUES(?,?,?,?,?,?,?)", (pid, "04", "Life Science", "December 2002", "Paper-II",
                                              f"2026-11-0{i + 1}T00:00:00", "Bulk uploaded"))
    for i in range(holding_dupes):
        con.execute("INSERT INTO papers(id,subject_code,subject_name,exam_session,paper_type,created_at,status) "
                    "VALUES(?,?,?,?,?,?,?)", (str(uuid.uuid4()), "04", "Life Science", "Needs review", "Unassigned",
                                              "2026-11-01T00:00:00", "Needs review"))
    for i in range(copies):
        for n in sorted(os.listdir(src)):
            stored = f"{uuid.uuid4().hex}_{n}"
            shutil.copy(src / n, up / stored)
            con.execute("INSERT INTO documents(id,paper_id,kind,original_name,stored_name,exam_session,uploaded_at) "
                        "VALUES(?,?,?,?,?,?,?)", (str(uuid.uuid4()), ws[i], "question", n, stored, "December 2002",
                                                  f"2026-11-0{i + 1}T00:00:00"))
    con.commit()
    con.close()
    return ws


def table_counts(db):
    con = sqlite3.connect(db)
    try:
        return {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        con.close()


@pytest.fixture
def wb(tmp_path, ls_set):
    src, _ = ls_set
    data = tmp_path / "data"
    seed_v15(data, src, copies=2)
    return core.Workbench(data)


def ws_by(w, session, paper):
    r = [x for x in w.list_workspaces("04") if x["exam_session"] == session and x["paper_type"] == paper]
    assert len(r) == 1, (session, paper, r)
    return r[0]


# ---------------------------------------------------------------- migration & backup
def test_migration_is_additive_backed_up_and_repeatable(wb):
    before = table_counts(wb.db)
    with sqlite3.connect(wb.db) as con:
        old_rows = con.execute("SELECT * FROM documents ORDER BY id").fetchall()
    r = wb.migrate()
    assert r["migrated"] and r["backup"]
    bpath = wb.backups / r["backup"]
    assert bpath.exists()
    with sqlite3.connect(bpath) as con:
        assert con.execute("SELECT * FROM documents ORDER BY id").fetchall() == old_rows
        assert con.execute("PRAGMA user_version").fetchone()[0] == 0
    after = table_counts(wb.db)
    for t, n in before.items():
        assert after[t] == n
    with sqlite3.connect(wb.db) as con:
        cols = {r[1] for r in con.execute("PRAGMA table_info(documents)")}
        assert {"id", "paper_id", "kind", "original_name", "stored_name", "exam_session", "uploaded_at",
                "sha256", "active"} <= cols
    assert wb.migrate()["migrated"] is False
    assert wb.schema_version() == core.CORE_SCHEMA_VERSION


# ---------------------------------------------------------------- re-check
def test_recheck_true_counts_and_idempotent(wb):
    files_before = snapshot(wb.uploads)
    rows_before = table_counts(wb.db)
    r1 = wb.recheck("04", "Life Science")
    a = r1["after"]
    assert a["pdf_files_on_disk"] == 110
    assert a["unique_physical_files_sha256"] == 55
    assert a["duplicate_physical_copies"] == 55
    assert a["document_records"] >= 110                 # nothing deleted
    assert a["question_papers"] == 27                   # 26 + legacy dec0204 (content says booklet)
    assert a["answer_keys"] == 26                       # all '(1)' files proven by content, not by suffix
    assert a["syllabi"] == 1 and a["unidentified"] == 1
    assert a["paper_II_documents"] == 26 and a["paper_III_documents"] == 26
    assert a["review_required_documents"] == 2
    assert a["workspaces_active"] == 27                 # 13 sessions x 2 papers + 1 review holding
    assert sum(p["status"] == gc.OK for p in r1["pairings"]) == 26
    for _ in range(3):
        r = wb.recheck("04", "Life Science")
        assert r["db_changes"] == 0
        assert r["after"] == a
    assert snapshot(wb.uploads) == files_before         # PDFs untouched
    after_rows = table_counts(wb.db)
    for t, n in rows_before.items():
        assert after_rows[t] >= n                        # no rows deleted


def test_duplicate_workspaces_merged_not_deleted(tmp_path, ls_set):
    src, _ = ls_set
    data = tmp_path / "data"
    ws = seed_v15(data, src, copies=3, holding_dupes=2)
    w = core.Workbench(data)
    w.migrate()
    with w.connect() as c:   # user work in the 2nd duplicate workspace
        c.execute("INSERT INTO questions(id,paper_id,qno,question,approved,official_answer) VALUES('q1',?,?,?,1,'B')",
                  (ws[1], "1", "user-entered question"))
    w.recheck()
    with w.connect() as c:
        rows = {r["id"]: dict(r) for r in c.execute("SELECT * FROM papers")}
        q = dict(c.execute("SELECT * FROM questions WHERE id='q1'").fetchone())
    assert len(rows) >= 5
    assert rows[ws[1]]["merged_into"] is None                 # the one holding questions becomes canonical
    assert rows[ws[0]]["merged_into"] == ws[1] and rows[ws[2]]["merged_into"] == ws[1]
    assert q["paper_id"] == ws[1] and q["official_answer"] == "B" and q["approved"] == 1
    assert ws_by(w, "December 2002", "Paper-II")["id"] == ws[1]


# ---------------------------------------------------------------- upload
def test_upload_dedupes_by_sha256(tmp_path, ls_set):
    src, names = ls_set
    w = core.Workbench(tmp_path / "data")
    items = lambda: [(n, open(src / n, "rb")) for n in names]
    r1 = w.ingest(items())
    assert r1["files_uploaded_in_operation"] == 55 and r1["new_unique_files_saved"] == 55
    docs1 = table_counts(w.db)["documents"]
    ws1 = r1["recheck"]["after"]["workspaces_active"]
    r2 = w.ingest(items())
    assert r2["new_unique_files_saved"] == 0 and r2["duplicate_files_in_operation"] == 55
    assert table_counts(w.db)["documents"] == docs1
    assert r2["recheck"]["after"]["workspaces_active"] == ws1 == 27
    assert r2["recheck"]["after"]["pdf_files_on_disk"] == 55
    # same bytes, different name inside one batch -> one stored file
    data = open(src / "dec02p204.pdf", "rb").read()
    import io
    bad = tmp_path / "x.pdf"
    bad.write_bytes(b"not a pdf")
    r3 = w.ingest([("renamed copy.pdf", io.BytesIO(data)), ("notes.txt", io.BytesIO(b"x")),
                   ("broken.pdf", open(bad, "rb"))])
    res = {f["filename"]: f["result"] for f in r3["files"]}
    assert res == {"renamed copy.pdf": "DUPLICATE", "notes.txt": "SKIPPED", "broken.pdf": "REJECTED"}
    assert r3["recheck"]["after"]["pdf_files_on_disk"] == 55


def test_similar_name_different_content_is_separate(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    make_pdf(src / "dec02p204.pdf", qp_pages("December 2002", 2))
    make_pdf(src / "dec02p204 (1).pdf", key_pages("December 2002", 2, answers_for("dec02", 2)))
    make_pdf(src / "dec02p204 (2).pdf", qp_pages("December 2002", 2))  # same text -> may be same bytes
    w = core.Workbench(tmp_path / "data")
    r = w.ingest([(n, open(src / n, "rb")) for n in sorted(os.listdir(src))])
    kinds = sorted((f["filename"], f["result"], f.get("doc_type")) for f in r["files"])
    assert ("dec02p204 (1).pdf", "SAVED", gc.ANSWER_KEY) in kinds
    with w.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM pdf_files WHERE doc_type=?", (gc.ANSWER_KEY,)).fetchone()[0] == 1


# ---------------------------------------------------------------- separation & pairing
def test_paper_ii_and_iii_never_mixed(wb):
    wb.recheck()
    with wb.connect() as c:
        bad = c.execute("""SELECT COUNT(*) FROM documents d JOIN papers p ON p.id=d.paper_id
                           JOIN pdf_files f ON f.sha256=d.sha256
                           WHERE COALESCE(d.active,1)=1 AND d.kind IN ('question','key')
                             AND p.merged_into IS NULL AND p.exam_session!='Needs review'
                             AND (f.paper_type!=p.paper_type OR f.exam_session!=p.exam_session)""").fetchone()[0]
        syl = c.execute("""SELECT p.paper_type, COUNT(*) FROM documents d JOIN papers p ON p.id=d.paper_id
                           WHERE d.kind='syllabus' AND COALESCE(d.active,1)=1 GROUP BY p.paper_type""").fetchall()
    assert bad == 0
    assert dict(syl) == {"Paper-II": 13, "Paper-III": 13}
    for w in wb.list_workspaces("04"):
        if w["exam_session"] != "Needs review":
            assert w["paper_type"] in ("Paper-II", "Paper-III")
            assert w["pairing_status"] == gc.OK


def test_cross_paper_key_never_paired(tmp_path):
    src = tmp_path / "s"
    src.mkdir()
    make_pdf(src / "dec02p304.pdf", qp_pages("December 2002", 3))
    make_pdf(src / "dec02p204 (1).pdf", key_pages("December 2002", 2, answers_for("dec02", 2)))
    make_pdf(src / "aug17p204.pdf", qp_pages("August 2017", 2))
    w = core.Workbench(tmp_path / "data")
    r = w.ingest([(n, open(src / n, "rb")) for n in os.listdir(src)])
    assert all(p["status"] == gc.REVIEW for p in r["recheck"]["pairings"])
    p3 = ws_by(w, "December 2002", "Paper-III")
    assert not [d for d in w.list_documents(pid=p3["id"]) if d["kind"] == "key"]
    rep = w.reconcile_keys(p3["id"])
    assert rep["status"] == "NO_VERIFIED_KEY"


# ---------------------------------------------------------------- extraction & answer keys
def test_extraction_idempotent_keeps_source_and_symbols(wb):
    wb.recheck()
    p = ws_by(wb, "December 2002", "Paper-II")
    r1 = wb.extract(p["id"])
    assert r1["draft_questions_created"] == 10 and r1["skipped_pdfs"] == []
    assert r1["answer_key"]["imported"] == 10 and r1["answer_key"]["status"] == "OK"
    qs = wb.list_workspaces  # noqa
    with wb.connect() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM questions WHERE paper_id=? ORDER BY CAST(qno AS INTEGER)",
                                           (p["id"],))]
    assert [r["official_answer"] for r in rows] == answers_for("dec02", 2)
    assert all(r["paper_type"] == "Paper-II" and r["exam_session"] == "December 2002" and r["subject_code"] == "04"
               for r in rows)
    assert all(r["source_sha256"] and r["source_page"] in (1, 2) for r in rows)
    assert all(r["answer_source_file"] == "dec02p204 (1).pdf" for r in rows)
    assert "Ca²" in rows[0]["question"] and "µm" in rows[0]["question"]
    assert rows[0]["option_b"].endswith("± 2")
    assert all(r["approved"] == 0 for r in rows)
    r2 = wb.extract(p["id"])
    assert r2["draft_questions_created"] == 0 and r2["already_present_skipped"] == 10
    assert r2["answer_key"]["imported"] == 0 and r2["answer_key"]["matched"] == 10
    with wb.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM questions WHERE paper_id=?", (p["id"],)).fetchone()[0] == 10
        assert c.execute("SELECT COUNT(*) FROM answer_history").fetchone()[0] == 10


def test_holding_workspace_cannot_be_extracted(wb):
    wb.recheck()
    h = [x for x in wb.list_workspaces("04") if x["exam_session"] == "Needs review"][0]
    with pytest.raises(core.WorkbenchError) as e:
        wb.extract(h["id"])
    assert e.value.status == 400


def test_approved_answer_never_silently_changed(wb):
    wb.recheck()
    p = ws_by(wb, "December 2002", "Paper-II")
    wb.extract(p["id"])
    with wb.connect() as c:
        q1 = dict(c.execute("SELECT * FROM questions WHERE paper_id=? AND qno='1'", (p["id"],)).fetchone())
    key_ans = q1["official_answer"]
    other = "D" if key_ans != "D" else "A"
    wb.update_question(q1["id"], {"official_answer": other, "change_reason": "test"})
    wb.update_question(q1["id"], {"approved": 1})
    rep = wb.reconcile_keys(p["id"])
    assert rep["conflicts"] == [{"qno": "1", "approved_answer": other, "key_answer": key_ans}]
    with wb.connect() as c:
        q = dict(c.execute("SELECT * FROM questions WHERE id=?", (q1["id"],)).fetchone())
    assert q["official_answer"] == other and q["approved"] == 1 and q["answer_status"] == "CONFLICT"
    with pytest.raises(core.WorkbenchError) as e:
        wb.update_question(q1["id"], {"official_answer": key_ans})
    assert e.value.status == 409
    wb.update_question(q1["id"], {"official_answer": key_ans, "confirm_verified_change": True,
                                  "change_reason": "matches official final key p.1"})
    with wb.connect() as c:
        q = dict(c.execute("SELECT * FROM questions WHERE id=?", (q1["id"],)).fetchone())
        hist = c.execute("SELECT COUNT(*) FROM answer_history WHERE question_id=?", (q1["id"],)).fetchone()[0]
    assert q["official_answer"] == key_ans and q["approved"] == 0
    assert hist == 3


def test_key_parser_fails_closed():
    pages = [(1, "FINAL ANSWER KEY\n1 A\n2 B\n3 C\n3 D\n4 A\n5 B\n6 C\n7 X\n8 D", 0)]
    k = core.parse_answer_key(pages)
    assert k["1"]["answers"] == {"A"}
    assert k["3"]["answers"] == {"C", "D"}
    assert k["7"]["special"] is True
    assert "2002" not in k
    digits = [(1, "1-2\n2-4\n3-1", 0)]
    assert core.parse_answer_key(digits)["2"]["answers"] == {"4"}


def test_key_ambiguity_and_deleted_question(tmp_path):
    src = tmp_path / "s"
    src.mkdir()
    make_pdf(src / "dec02p204.pdf", qp_pages("December 2002", 2))
    make_pdf(src / "dec02p204_key.pdf", [["GSET DECEMBER 2002 LIFE SCIENCE PAPER-II", "FINAL ANSWER KEY",
                                         "1 A", "2 B", "3 C", "3 D", "4 A", "5 B", "6 C", "7 X", "8 D", "9 A", "10 B"]])
    w = core.Workbench(tmp_path / "data")
    w.ingest([(n, open(src / n, "rb")) for n in os.listdir(src)])
    p = ws_by(w, "December 2002", "Paper-II")
    r = w.extract(p["id"])["answer_key"]
    assert [a["qno"] for a in r["ambiguous"]] == ["3"]
    assert r["deleted_or_bonus"] == ["7"]
    assert r["imported"] == 8 and r["status"] == gc.REVIEW
    with w.connect() as c:
        st = dict(c.execute("SELECT qno, answer_status FROM questions WHERE paper_id=?", (p["id"],)).fetchall())
        q3 = c.execute("SELECT official_answer FROM questions WHERE paper_id=? AND qno='3'", (p["id"],)).fetchone()[0]
    assert st["3"] == "AMBIGUOUS" and st["7"] == "DELETED_OR_BONUS" and q3 is None


# ---------------------------------------------------------------- single upload conflicts
def test_single_upload_refuses_wrong_paper(wb, ls_set):
    src, _ = ls_set
    wb.recheck()
    p2 = ws_by(wb, "December 2002", "Paper-II")
    with pytest.raises(core.WorkbenchError) as e:
        wb.attach_to_workspace(p2["id"], "question", "dec02p304.pdf", open(src / "dec02p304.pdf", "rb"))
    assert e.value.status == 409 and "Paper-III" in e.value.message
    with pytest.raises(core.WorkbenchError) as e:
        wb.attach_to_workspace(p2["id"], "key", "aug17p204 (1).pdf", open(src / "aug17p204 (1).pdf", "rb"))
    assert e.value.status == 409 and "August 2017" in e.value.message
    n = snapshot(wb.uploads)
    r = wb.attach_to_workspace(p2["id"], "question", "dec02p204.pdf", open(src / "dec02p204.pdf", "rb"))
    assert r["duplicate_content"] is True and snapshot(wb.uploads) == n


# ---------------------------------------------------------------- manual review
def test_dashboard_and_manual_correction(wb):
    wb.recheck()
    d = wb.dashboard("04")
    names = {i["filename"]: i for i in d["review_items"]}
    assert set(names) == {"dec0204.pdf", "scan_0007.pdf"}
    it = names["dec0204.pdf"]
    for k in ("filename", "detected_session", "detected_paper_type", "detected_document_type", "reason",
              "suggested_correction"):
        assert k in it
    assert it["detected_session"] == "December 2002" and it["detected_paper_type"] is None
    assert "Paper-III" in it["suggested_correction"]
    r = wb.correct_file(it["sha256"], gc.QUESTION_PAPER, "04", "December 2002", "Paper-III", "checked page 1")
    p3 = ws_by(wb, "December 2002", "Paper-III")
    assert p3["pairing_status"] == gc.REVIEW            # now 2 question papers for one key
    assert r["after"]["review_required_documents"] == 1
    assert wb.recheck()["db_changes"] == 0
    with pytest.raises(core.WorkbenchError):
        wb.correct_file(it["sha256"], gc.QUESTION_PAPER, "04", "Dec 02", "Paper-III")
    wb.correct_file(it["sha256"], None, None, None, None, clear_override=True)
    assert ws_by(wb, "December 2002", "Paper-III")["pairing_status"] == gc.OK


# ---------------------------------------------------------------- syllabus
def test_syllabus_units_shared_and_not_duplicated(wb):
    wb.recheck()
    wb.recheck()
    with wb.connect() as c:
        units = [dict(r) for r in c.execute("SELECT * FROM syllabus_units ORDER BY unit_no")]
    assert [u["unit_no"] for u in units] == ["1", "2", "3"]
    assert units[0]["unit_name"] == "Molecules and their Interaction Relevant to Biology"
    assert "chemical bonds" in units[0]["description"]
    assert all(u["paper_id"] is None and u["status"] == "AUTO_EXTRACTED_REVIEW_REQUIRED" for u in units)
    p2 = ws_by(wb, "December 2002", "Paper-II")
    p3 = ws_by(wb, "December 2002", "Paper-III")
    assert len(wb.syllabus_units(p2["id"])) == len(wb.syllabus_units(p3["id"])) == 3


# ---------------------------------------------------------------- exports
def test_exports_validate_and_never_mix(wb):
    jsonschema = pytest.importorskip("jsonschema")
    wb.recheck()
    p2 = ws_by(wb, "December 2002", "Paper-II")
    p3 = ws_by(wb, "December 2002", "Paper-III")
    wb.extract(p2["id"])
    wb.extract(p3["id"])
    with wb.connect() as c:
        ids = [r[0] for r in c.execute("SELECT id FROM questions WHERE paper_id=? AND CAST(qno AS INTEGER)<=3",
                                       (p2["id"],))]
    for q in ids:
        wb.update_question(q, {"approved": 1})
    v2 = wb.export_paper("04", "Paper-II")
    jsonschema.validate(v2, core.EXPORT_SCHEMA)
    assert core.validate_export(v2) == []
    assert v2["summary"]["verified"] == 3 and len(v2["questions"]) == 3
    assert v2["summary"]["excluded"] == 7
    assert all(q["verification_status"] == "VERIFIED" and q["paper_type"] == "Paper-II" for q in v2["questions"])
    d2 = wb.export_paper("04", "Paper-II", include_review=True)
    jsonschema.validate(d2, core.EXPORT_SCHEMA)
    assert d2["summary"]["verified"] == 3 and d2["summary"]["review_required"] == 7
    assert all(q["review_reasons"] for q in d2["questions"] if q["verification_status"] != "VERIFIED")
    v3 = wb.export_paper("04", "Paper-III", include_review=True)
    assert v3["summary"]["verified"] == 0
    assert all(q["paper_type"] == "Paper-III" for q in v3["questions"])
    assert not set(q["id"] for q in v3["questions"]) & set(q["id"] for q in d2["questions"])
    draft = wb.export_workspace_draft(p2["id"])
    jsonschema.validate(draft, core.EXPORT_SCHEMA)
    syl = wb.export_syllabus("04")
    assert len(syl["units"]) == 3 and syl["shared_by"] == ["Paper-II", "Paper-III"]
    rec = wb.reconciliation_report("04")
    row = [w for w in rec["workspaces"] if w["workspace_id"] == p2["id"]][0]
    assert row["answer_status_counts"] == {"OFFICIAL_APPROVED": 3, "OFFICIAL_KEY": 7}
    rev = wb.review_report("04")
    assert len(rev["document_review_items"]) == 2
    out = wb.write_export("x.json", v2)
    assert json.loads(out.read_text(encoding="utf-8"))["paper_type"] == "Paper-II"


def test_validator_rejects_bad_exports():
    good = {"schema_version": "1.0", "generated_at": "x", "subject_code": "04", "subject_name": "LS",
            "paper_type": "Paper-II", "export_kind": "VERIFIED_ONLY",
            "summary": {"exported": 1, "verified": 0, "review_required": 1, "excluded": 0, "excluded_by_reason": {}},
            "questions": [{"id": "a", "subject_code": "04", "paper_type": "Paper-III", "exam_session": "x",
                           "question_no": "1", "question": "q", "options": {"A": "", "B": "", "C": "", "D": ""},
                           "official_answer": None, "answer_source": {"file": None, "page": None, "status": None},
                           "syllabus_unit": None, "source": {"file": None, "sha256": None, "page": None},
                           "verification_status": "REVIEW_REQUIRED", "review_reasons": ["x"]}]}
    errs = core.validate_export(good)
    assert any("non-verified" in e for e in errs)
    assert any("does not match export" in e for e in errs)
    good["questions"][0].update(verification_status="VERIFIED", review_reasons=[], paper_type="Paper-II")
    assert any("official answer" in e for e in core.validate_export(good))


def test_schema_file_matches_code():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs", "export_schema.json")
    with open(path, encoding="utf-8") as fh:
        assert json.load(fh) == core.EXPORT_SCHEMA
