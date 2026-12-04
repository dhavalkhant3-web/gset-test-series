"""Route-handler tests for app.py.

* test_handler_* call the route functions in app.py directly. With real FastAPI
  installed they run against it; otherwise a test-only stand-in makes app.py
  importable (no HTTP layer is exercised in that case).
* test_http_* use FastAPI's TestClient over real HTTP and are SKIPPED when
  fastapi/httpx are not installed.
"""
import asyncio
import importlib.util
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.dirname(HERE)
REAL_FASTAPI = importlib.util.find_spec("fastapi") is not None
HTTPX = importlib.util.find_spec("httpx") is not None


def load_app(data_dir, name):
    if not REAL_FASTAPI and os.path.join(HERE, "_stubs") not in sys.path:
        sys.path.insert(0, os.path.join(HERE, "_stubs"))
    os.environ["GSET_DATA_DIR"] = str(data_dir)
    spec = importlib.util.spec_from_file_location(name, os.path.join(BACKEND, "app.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class UF:
    def __init__(self, path, name=None):
        self.filename = name or os.path.basename(path)
        self.file = open(path, "rb")


def _json_from(resp):
    with open(resp.path, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------- direct handler tests
@pytest.fixture(scope="module")
def app_direct(tmp_path_factory):
    return load_app(tmp_path_factory.mktemp("routes") / "data", "app_direct")


def test_handler_full_flow(app_direct, ls_set):
    import workbench_core as core
    a = app_direct
    src, names = ls_set
    assert a.health()["version"] == core.APP_VERSION
    r1 = asyncio.run(a.bulk_upload(subject_code="04", subject_name="Life Science",
                                   files=[UF(src / n) for n in names]))
    assert r1["files_received"] == 55 and r1["pdfs_saved"] == 55
    assert r1["counts"]["unique_physical_files_sha256"] == 55 and r1["counts"]["workspaces_active"] == 27
    r2 = asyncio.run(a.bulk_upload(subject_code="04", subject_name="Life Science",
                                   files=[UF(src / n) for n in names]))
    assert r2["pdfs_saved"] == 0 and r2["counts"]["duplicate_files_in_operation"] == 55
    assert r2["counts"]["pdf_files_on_disk"] == 55 and r2["workspaces_created"] == []

    rc = a.reclassify_existing(subject_code="04", subject_name="Life Science")
    assert rc["unique_pdfs_reviewed"] == 55 and rc["year_workspaces"] == 27 and rc["unresolved_count"] == 2
    assert rc["db_changes"] == 0
    assert a.recheck(subject_code="04", subject_name="Life Science")["db_changes"] == 0

    p3 = a.papers(subject="04", session=None, paper_type="Paper-III", include_merged=False)
    assert len(p3) == 13 and all(p["paper_type"] == "Paper-III" for p in p3)
    keys = a.documents(subject="04", session=None, paper_type=None, doc_type="ANSWER_KEY", status=None,
                       include_inactive=False)
    assert len(keys) == 26
    dup = a.create_paper(subject_code="04", subject_name="Life Science", exam_session="December 2002",
                         paper_type="Paper-II")
    assert dup["existing"] is True

    p2 = [p for p in a.papers(subject="04", session="December 2002", paper_type="Paper-II", include_merged=False)][0]
    with pytest.raises(core.WorkbenchError) as e:
        asyncio.run(a.upload_pdf(p2["id"], "question", UF(src / "dec02p304.pdf")))
    assert e.value.status == 409

    ex = a.extract_all(p2["id"])
    assert ex["draft_questions_created"] == 10 and ex["answer_key"]["imported"] == 10
    assert a.extract(p2["id"])["candidates_created"] == 0
    qs = a.get_questions(p2["id"])
    assert len(qs) == 10 and all(q["paper_type"] == "Paper-II" for q in qs)
    a.update_question(qs[0]["id"], {"approved": 1})
    s = a.summary(p2["id"])
    assert s == {"total": 10, "approved": 1, "review_flags": 9, "missing_official_answers": 0,
                 "answer_conflicts": 0, "ocr_flags": 0}

    d = a.review_dashboard(subject="04")
    assert {i["filename"] for i in d["review_items"]} == {"dec0204.pdf", "scan_0007.pdf"}
    scan = [i for i in d["review_items"] if i["filename"] == "scan_0007.pdf"][0]
    with pytest.raises(core.WorkbenchError):
        a.correct_file(scan["sha256"], {"doc_type": "ANSWER_KEY", "subject_code": "04",
                                        "exam_session": "Dec 2002", "paper_type": "Paper-II"})

    v = _json_from(a.export_paper("04", "II", include_review=False))
    assert core.validate_export(v) == [] and v["summary"]["verified"] == 1
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(v, a.export_schema())
    dr = _json_from(a.export_paper("04", "Paper-III", include_review=True))
    jsonschema.validate(dr, a.export_schema())
    assert all(q["paper_type"] == "Paper-III" for q in dr["questions"])
    assert _json_from(a.export_json(p2["id"]))["export_kind"] == "DRAFT_REVIEW_REQUIRED"
    assert len(_json_from(a.export_syllabus("04"))["units"]) == 3
    assert _json_from(a.reconciliation("04"))["workspaces"]
    assert len(_json_from(a.review_report("04"))["document_review_items"]) == 2
    assert "Review Dashboard" in a.review_page()
    assert len(a.units(p2["id"])) == 3


def test_handler_paper_label(app_direct):
    assert app_direct._paper_label("II") == "Paper-II"
    assert app_direct._paper_label("3") == "Paper-III"
    assert app_direct._paper_label("Paper-III") == "Paper-III"
    with pytest.raises(Exception):
        app_direct._paper_label("IV")


# ---------------------------------------------------------------- real HTTP tests
needs_http = pytest.mark.skipif(not (REAL_FASTAPI and HTTPX),
                                reason="fastapi and httpx are not installed in this environment")


@needs_http
def test_http_endpoints(tmp_path, ls_set):
    from fastapi.testclient import TestClient
    a = load_app(tmp_path / "data", "app_http")
    client = TestClient(a.app)
    src, names = ls_set
    assert client.get("/api/health").json()["version"] == a.core.APP_VERSION
    files = [("files", (n, open(src / n, "rb"), "application/pdf")) for n in names]
    r = client.post("/api/bulk-upload", data={"subject_code": "04", "subject_name": "Life Science"}, files=files)
    assert r.status_code == 200, r.text
    assert r.json()["counts"]["unique_physical_files_sha256"] == 55
    r = client.post("/api/bulk/reclassify", data={"subject_code": "04", "subject_name": "Life Science"})
    assert r.status_code == 200 and r.json()["unique_pdfs_reviewed"] == 55 and r.json()["db_changes"] == 0
    r = client.post("/api/recheck", data={"subject_code": "04"})
    assert r.json()["db_changes"] == 0
    ws = client.get("/api/papers", params={"subject": "04", "paper_type": "Paper-II"}).json()
    assert len(ws) == 13
    p2 = [w for w in ws if w["exam_session"] == "December 2002"][0]
    r = client.post(f"/api/papers/{p2['id']}/upload/question",
                    files={"file": ("dec02p304.pdf", open(src / "dec02p304.pdf", "rb"), "application/pdf")})
    assert r.status_code == 409
    r = client.post(f"/api/papers/{p2['id']}/extract-all")
    assert r.status_code == 200 and r.json()["draft_questions_created"] == 10
    q0 = client.get(f"/api/papers/{p2['id']}/questions").json()[0]
    assert client.patch(f"/api/questions/{q0['id']}", json={"approved": 1}).status_code == 200
    other = "D" if q0["official_answer"] != "D" else "A"
    r = client.patch(f"/api/questions/{q0['id']}", json={"official_answer": other})
    assert r.status_code == 409 and "approved" in r.json()["detail"]
    d = client.get("/api/review/dashboard", params={"subject": "04"}).json()
    assert len(d["review_items"]) == 2
    sha = [i for i in d["review_items"] if i["filename"] == "dec0204.pdf"][0]["sha256"]
    r = client.patch(f"/api/review/files/{sha}", json={"doc_type": "QUESTION_PAPER", "subject_code": "04",
                                                       "exam_session": "December 2002", "paper_type": "Paper-III"})
    assert r.status_code == 200
    for url in ("/api/export/04/Paper-II", "/api/export/04/III?include_review=true", "/api/export/04/syllabus/json",
                "/api/reports/04/reconciliation", "/api/reports/04/review", f"/api/papers/{p2['id']}/export",
                "/api/export-schema", "/api/stats", "/api/documents?doc_type=SYLLABUS"):
        assert client.get(url).status_code == 200, url
    assert client.get("/api/export/04/IV").status_code == 400
    assert client.get("/review").status_code == 200
    if os.path.exists(os.path.join(BACKEND, "static", "index.html")):
        assert client.get("/").status_code == 200


def test_all_subject_automation_routes(tmp_path):
    a = load_app(tmp_path / "all_subject_data", "app_all_subjects")
    catalog = a.get_subject_catalog()
    assert catalog["count"] == 36
    overview = a.automation_overview()
    assert overview["total_subjects"] == 36
    assert overview["subjects"][3]["code"] == "04"
    assert "GSET Master Automation" in a.all_subjects_page()
    extraction = a.automation_extract_all_drafts()
    assert extraction["questions_auto_approved"] == 0


@needs_http
def test_http_classification_endpoints(tmp_path, ls_set):
    from fastapi.testclient import TestClient
    import conftest
    a = load_app(tmp_path / "data", "app_http_cls")
    client = TestClient(a.app)
    src, names = ls_set
    files = [("files", (n, open(src / n, "rb"), "application/pdf")) for n in names]
    assert client.post("/api/bulk-upload", data={"subject_code": "04", "subject_name": "Life Science"},
                       files=files).status_code == 200
    before = conftest.snapshot(str(tmp_path / "data"))
    dry = client.post("/api/classification/recheck-all", data={"dry_run": "true"}).json()
    assert dry["dry_run"] is True and dry["counts"]["unique_files"] == 55
    assert dry["would_change"] == []                       # DB already matches the classifier
    assert conftest.snapshot(str(tmp_path / "data")) == before
    applied = client.post("/api/classification/recheck-all", data={"dry_run": "false"}).json()
    assert applied["dry_run"] is False and applied["db_changes"] == 0
    f = client.get("/api/classification/files", params={"paper_type": "Paper-III", "doc_type": "ANSWER_KEY"}).json()
    assert len(f["files"]) == 13 and all(x["status"] == "OK" and x["confidence_score"] >= 0.85 for x in f["files"])
    assert all(x["evidence_text"] for x in f["files"])
    rv = client.get("/api/classification/files", params={"status": "REVIEW_REQUIRED"}).json()
    assert {x["filename"] for x in rv["files"]} == {"dec0204.pdf", "scan_0007.pdf"}
    assert "available" in client.get("/api/classification/ocr-status").json()


@needs_http
def test_http_complete_processing(tmp_path, ls_set):
    from fastapi.testclient import TestClient
    a = load_app(tmp_path / "data", "app_http_pipe")
    client = TestClient(a.app)
    src, names = ls_set
    files = [("files", (n, open(src / n, "rb"), "application/pdf")) for n in names]
    client.post("/api/bulk-upload", data={"subject_code": "04", "subject_name": "Life Science"}, files=files)
    assert client.get("/api/pipeline/status").json()["status"] == "NEVER_RUN"
    r = client.post("/api/pipeline/run", data={"subject_code": "04", "background": "false"}).json()
    assert r["report"]["questions"]["questions_extracted"] == 260
    import auto_classifier as ac
    if ac.ocr_available()["available"]:
        assert r["status"] == "COMPLETED", r["report"]["blockers"]
    else:   # the set contains one blank scan: without Tesseract the run must say so, not claim COMPLETED
        assert r["status"] == "INCOMPLETE"
        assert [b["step"] for b in r["report"]["blockers"]] == ["scan_classify_pair"]
        assert "1 PDF(s) have no text layer" in r["report"]["blockers"][0]["blocker"]
    st = client.get("/api/pipeline/status").json()
    assert st["status"] == r["status"] and st["running"] is False
    # V1.10: the server runs in autonomous mode - clean official records are auto-approved and verified
    assert client.post("/api/verification/run", data={"subject_code": "04"}).json()["verified"] == \
        r["report"]["autonomous"]["verified"] == 260
    assert client.post("/api/syllabus/map", data={"subject_code": "04"}).json()["changed"] == 0
    d = client.get("/api/review/dashboard", params={"subject": "04"}).json()
    assert d["questions"]["extracted"] == 260
