"""V1.9.4: one-step upload + processing, inline options, row-wise / multi-series answer keys,
batch approval of clean questions."""
import time

import pytest

import workbench_core as core
from conftest import make_pdf, qp_pages
from test_routes import load_app

NO_OCR = (lambda _p: {"available": False, "pages": [], "mean_confidence": None, "error": "off"})


# ------------------------------------------------------------------ inline options
@pytest.mark.parametrize("line,expected", [
    ("(A) sugar (B) energy (C) lipid (D) protein", ["(A) sugar", "(B) energy", "(C) lipid", "(D) protein"]),
    ("12. Which is ATP? (1) a (2) b (3) c (4) d", ["12. Which is ATP?", "(1) a", "(2) b", "(3) c", "(4) d"]),
    ("A) x B) y C) z D) w", ["A) x", "B) y", "C) z", "D) w"]),
    ("(A) 10 (B) 20", ["(A) 10", "(B) 20"]),
    ("Match (A) with (B) below", ["Match (A) with (B) below"]),          # stem never split
    ("1. Vitamin (A) deficiency causes", ["1. Vitamin (A) deficiency causes"]),
])
def test_split_inline_options(line, expected):
    assert core.split_inline_options(line) == expected


def test_inline_options_are_extracted_complete():
    pages = [(1, "1. What is ATP?\n(A) sugar (B) energy currency\n(C) lipid (D) protein\n"
                 "2. Which? (A) one (B) two (C) three (D) four", 0)]
    q1, q2 = core.parse_candidates_from_pages(pages)
    assert (q1["option_a"], q1["option_b"], q1["option_c"], q1["option_d"]) == ("sugar", "energy currency",
                                                                                 "lipid", "protein")
    assert q2["question"] == "Which?" and q2["option_d"] == "four" and not q2["incomplete"]


# ------------------------------------------------------------------ answer keys
ANS = "CABDDCBAAC"


def _table_key(path, multi=False):
    import fitz
    doc = fitz.open()
    pg = doc.new_page()
    for y, t in ((60, "GUJARAT STATE ELIGIBILITY TEST DECEMBER 2013"), (74, "LIFE SCIENCE PAPER-II"),
                 (88, "FINAL ANSWER KEY")):
        pg.insert_text((60, y), t, fontsize=10)
    if multi:
        pg.insert_text((60, 110), "Q.No", fontsize=10)
        for j, s in enumerate("ABCD"):
            pg.insert_text((120 + 40 * j, 110), f"Series {s}" if j == 0 else s, fontsize=10)
    for i in range(10):                                  # stored column by column
        pg.insert_text((60, 130 + 16 * i), str(i + 1), fontsize=10)
    for i in range(10):
        pg.insert_text((120, 130 + 16 * i), ANS[i], fontsize=10)
    if multi:
        for j in range(1, 4):
            for i in range(10):
                pg.insert_text((120 + 40 * j, 130 + 16 * i), "ABCD"[(i + j) % 4], fontsize=10)
    doc.save(str(path))
    doc.close()


def _workspace_with_key(tmp_path, multi, series):
    pytest.importorskip("fitz")
    src = tmp_path / "src"
    src.mkdir()
    pages = qp_pages("December 2013", 2)
    if series:
        pages[0].insert(4, f"Booklet Series : {series}")
    make_pdf(src / "dec13p204.pdf", pages)
    _table_key(src / "dec13p204 (1).pdf", multi)
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    w.ingest([(p.name, open(p, "rb")) for p in sorted(src.iterdir())])
    ws = [x for x in w.list_workspaces("04") if x["exam_session"] == "December 2013"][0]
    w.extract(ws["id"])
    rep = w.reconcile_keys(ws["id"])
    with w.connect() as c:
        rows = sorted(c.execute("SELECT * FROM questions WHERE paper_id=?", (ws["id"],)).fetchall(),
                      key=lambda q: int(q["qno"]))
    return rep, "".join(q["official_answer"] or "-" for q in rows), [q["answer_status"] for q in rows]


def test_column_major_key_table_is_read_row_by_row(tmp_path):
    rep, got, _st = _workspace_with_key(tmp_path, multi=False, series=None)
    assert rep["status"] == "OK" and rep["key_read_mode"] == "row_by_row" and got == ANS


def test_multi_series_key_uses_the_papers_series(tmp_path):
    rep, got, _st = _workspace_with_key(tmp_path, multi=True, series="B")
    assert rep["key_series_used"] == "B" and got == "".join("ABCD"[(i + 1) % 4] for i in range(10))


def test_multi_series_key_without_paper_series_fails_closed(tmp_path):
    rep, got, st = _workspace_with_key(tmp_path, multi=True, series=None)
    assert got == "-" * 10 and set(st) == {"AMBIGUOUS"} and "booklet series" in rep["key_series_problem"]


def test_single_series_key_rows_are_not_mistaken_for_series():
    pages = [(1, "FINAL ANSWER KEY\n" + "\n".join(f"{i} C {i + 25} A {i + 50} B" for i in range(1, 11)), 0)]
    assert core.key_series_layout(pages) is None


def test_detect_paper_series():
    assert core.detect_paper_series("Booklet Series : B") == "B"
    assert core.detect_paper_series("GUJARAT STATE ELIGIBILITY TEST D 2013") is None


# ------------------------------------------------------------------ batch approval
@pytest.fixture()
def processed(tmp_path, ls_set):
    src, names = ls_set
    w = core.Workbench(tmp_path / "data", ocr_fn=NO_OCR)
    w.ingest([(n, open(src / n, "rb")) for n in names])
    w.run_complete_processing("04", "Life Science")
    return w


def test_approve_clean_questions_only_clean_ones(processed):
    w = processed
    ws = [x for x in w.list_workspaces("04") if (x["exam_session"], x["paper_type"]) ==
          ("December 2013", "Paper-II")][0]
    with w.connect() as c:
        bad = c.execute("SELECT id FROM questions WHERE paper_id=? AND qno='3'", (ws["id"],)).fetchone()[0]
        c.execute("UPDATE questions SET option_d='', incomplete=1 WHERE id=?", (bad,))
    dry = w.approve_clean_questions(pid=ws["id"], dry_run=True)
    with w.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM questions WHERE approved=1").fetchone()[0] == 0
    assert dry["approved"] == 9 and dry["skipped"] == 1
    r = w.approve_clean_questions(pid=ws["id"])
    assert r["approved"] == 9 and r["skipped_items"][0]["qno"] == "3"
    assert "extraction marked incomplete" in r["skipped_items"][0]["reasons"]
    with w.connect() as c:
        st = {q["qno"]: (q["approved"], q["answer_status"], q["verification_status"]) for q in
              c.execute("SELECT * FROM questions WHERE paper_id=?", (ws["id"],))}
    assert st["1"] == (1, "OFFICIAL_APPROVED", "VERIFIED") and st["3"][0] == 0
    doc = w.export_paper("04", "Paper-II")
    assert doc["summary"]["verified"] == 9
    again = w.approve_clean_questions(pid=ws["id"])
    assert again["approved"] == 0 and again["already_approved"] == 9


def test_approve_clean_needs_a_scope(processed):
    with pytest.raises(core.WorkbenchError):
        processed.approve_clean_questions()


# ------------------------------------------------------------------ one-step HTTP upload
def test_http_upload_and_process(tmp_path, ls_set):
    from fastapi.testclient import TestClient
    a = load_app(tmp_path / "data", "app_http_onestep")
    client = TestClient(a.app)
    src, names = ls_set
    files = [("files", (n, open(src / n, "rb"), "application/pdf")) for n in names]
    r = client.post("/api/process/upload", data={"subject_code": "04"}, files=files)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["new_unique_files_saved"] == 55 and d["processing_started"]
    for _ in range(300):
        s = client.get("/api/pipeline/status").json()
        if s.get("status") in ("COMPLETED", "INCOMPLETE", "FAILED") and not s["running"]:
            break
        time.sleep(0.2)
    assert s["status"] == "COMPLETED", s
    assert s["report"]["questions"]["questions_extracted"] == 260
    assert s["report"]["questions"]["official_key_matched"] == 260
    ws = [p for p in client.get("/api/papers?subject=04").json()
          if (p["exam_session"], p["paper_type"]) == ("December 2013", "Paper-III")][0]
    r = client.post("/api/questions/approve-clean", json={"workspace_id": ws["id"]}).json()
    assert r["approved"] + r["already_approved"] == 10       # V1.10 server: already auto-approved
    assert client.get("/api/export/04/Paper-III").json()["summary"]["verified"] == 130   # all auto-verified
