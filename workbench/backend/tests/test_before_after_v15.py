"""Run the untouched V1.5 app.py on a synthetic 55-PDF Life Science set, then
migrate + re-check the same data folder with V1.6 and compare counts.

The V1.5 code runs in a subprocess. If FastAPI or PyMuPDF are missing, test-only
stand-ins are put on that subprocess's path (they only make the V1.5 module
importable; its functions are called directly, not over HTTP)."""
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import textwrap

import pytest

import workbench_core as core
from conftest import snapshot

HERE = os.path.dirname(os.path.abspath(__file__))

RUNNER = textwrap.dedent(r'''
    import asyncio, json, os, sys
    sys.path.insert(0, os.getcwd())
    for p in sys.argv[3:]:
        sys.path.insert(0, p)
    import app
    src, uploads_n = sys.argv[1], int(sys.argv[2])
    class UF:
        def __init__(self, n): self.filename = n; self.file = open(os.path.join(src, n), "rb")
    names = sorted(os.listdir(src))
    ups = []
    for _ in range(uploads_n):
        r = asyncio.run(app.bulk_upload(subject_code="04", subject_name="Life Science", files=[UF(n) for n in names]))
        ups.append({"pdfs_saved": r["pdfs_saved"], "workspaces_created": len(r["workspaces_created"])})
    rc = app.reclassify_existing(subject_code="04", subject_name="Life Science")
    with app.conn() as c:
        pid = c.execute("SELECT id FROM papers WHERE exam_session='December 2002' AND paper_type='Paper-II' "
                        "ORDER BY created_at LIMIT 1").fetchone()[0]
    e1 = app.extract_all(pid); e2 = app.extract_all(pid)
    with app.conn() as c:
        qid = c.execute("SELECT id FROM questions WHERE paper_id=? AND qno='1' LIMIT 1", (pid,)).fetchone()[0]
    app.update_question(qid, {"official_answer": "C", "approved": 1})
    print(json.dumps({"uploads": ups,
                      "reclassify": {k: rc[k] for k in ("unique_pdfs_reviewed", "year_workspaces", "unresolved_count")},
                      "extract_runs": [e1["draft_questions_created"], e2["draft_questions_created"]],
                      "approved_qid": qid}))
''')


def _stub_paths():
    paths = []
    if importlib.util.find_spec("fastapi") is None:
        paths.append(os.path.join(HERE, "_stubs"))
    if importlib.util.find_spec("fitz") is None:
        paths.append(os.path.join(HERE, "_stubs_fitz"))
    return paths


@pytest.fixture(scope="module")
def v15_run(tmp_path_factory, ls_set):
    src, _ = ls_set
    work = tmp_path_factory.mktemp("v15")
    shutil.copy(os.path.join(HERE, "legacy_v15", "app_v15.py"), work / "app.py")
    (work / "runner.py").write_text(RUNNER, encoding="utf-8")
    out = subprocess.run([sys.executable, "-I", "runner.py", str(src), "5", *_stub_paths()], cwd=work,
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr[-3000:]
    return work, json.loads(out.stdout.strip().splitlines()[-1])


def test_v15_reproduces_inflated_counts(v15_run):
    _work, r = v15_run
    assert [u["pdfs_saved"] for u in r["uploads"]] == [55] * 5          # every re-upload stored again
    assert r["reclassify"]["unique_pdfs_reviewed"] == 275                  # 55 x 5 reported as "unique"
    assert sum(u["workspaces_created"] for u in r["uploads"]) > 27         # workspaces multiplied
    assert r["extract_runs"][0] == r["extract_runs"][1] > 0                # extraction duplicated questions


def test_v16_on_v15_data_before_after(v15_run):
    work, r = v15_run
    data = work / "data"
    w = core.Workbench(data)
    files_before = snapshot(data / "uploads")
    with sqlite3.connect(data / "workbench.sqlite3") as con:
        rows_before = {t: con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0]
                       for t in ("papers", "documents", "questions")}
        approved_before = dict(con.execute("SELECT id, official_answer FROM questions WHERE approved=1").fetchall())
    before = w.stats()
    res = w.recheck("04", "Life Science")
    after = res["after"]
    again = w.recheck("04", "Life Science")
    report = {"v15_simulation": r, "before_v15": before, "after_v16": after,
              "second_recheck_db_changes": again["db_changes"], "backup": res["backup"]}
    target = os.environ.get("GSET_BEFORE_AFTER_REPORT")
    if target:
        with open(target, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)

    assert before["pdf_files_on_disk"] == 275 and before["unique_physical_files_sha256"] == 55
    assert after["unique_physical_files_sha256"] == 55 and after["duplicate_physical_copies"] == 220
    assert after["question_papers"] == 27 and after["answer_keys"] == 26 and after["syllabi"] == 1
    assert after["unidentified"] == 1 and after["review_required_documents"] == 2
    assert after["paper_II_documents"] == 26 and after["paper_III_documents"] == 26
    assert after["workspaces_active"] == 27
    assert again["db_changes"] == 0
    # data safety
    assert snapshot(data / "uploads") == files_before
    with sqlite3.connect(data / "workbench.sqlite3") as con:
        for t, n in rows_before.items():
            assert con.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] == n
        assert dict(con.execute("SELECT id, official_answer FROM questions WHERE approved=1").fetchall()) == approved_before
    assert (data / "backups" / res["backup"]).exists() or any((data / "backups").glob("*before_migration*"))
    # old duplicated questions are kept and reported, not deleted
    assert after["duplicate_question_groups"] > 0
