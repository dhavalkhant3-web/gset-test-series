"""V1.11: figures cropped from the official PDF, math notation (super/subscripts, Symbol-font Greek),
complex formulas shown as a question snapshot."""
import json
import os

import pytest

import media_set
import workbench_core as core

pytest.importorskip("fitz")


@pytest.fixture(scope="module")
def media_run(tmp_path_factory):
    d = tmp_path_factory.mktemp("media")
    names = media_set.build(str(d / "src"))
    w = core.Workbench(d / "data", autonomous=True)
    w.ingest([(n, open(d / "src" / n, "rb")) for n in names], "04", "Life Science")
    res = w.run_complete_processing("04", "Life Science")
    with w.connect() as c:
        rows = {r["qno"]: dict(r) for r in c.execute("SELECT * FROM questions")}
    return w, res, rows


def test_superscript_subscript_and_greek(media_run):
    _w, _res, q = media_run
    assert q["1"]["question"].startswith("If x² = 16") and q["1"]["question_latex"].startswith("If x^{2} = 16")
    assert "H₂O" in q["2"]["question"] and "H_{2}O" in q["2"]["question_latex"]
    assert "letter α in" in q["3"]["question"]
    assert all(q[n]["math_level"] == "inline" for n in "123")


def test_figures_are_cropped_and_attached(media_run):
    w, _res, q = media_run
    for n in "45":
        figs = json.loads(q[n]["figures"])
        assert len(figs) == 1 and q[n]["has_figure"] == 1 and q[n]["question_image"]
        for f in figs + [q[n]["question_image"]]:
            p = w.data / "figures" / f
            assert p.exists() and p.stat().st_size > 500
            assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert all(q[n]["figures"] in (None, "[]") for n in "123678")


def test_figure_questions_verified_because_the_figure_is_attached(media_run):
    _w, _res, q = media_run
    assert q["4"]["verification_status"] == "VERIFIED" and q["5"]["verification_status"] == "VERIFIED"


def test_complex_formula_gets_snapshot_and_text_is_not_rewritten(media_run):
    w, _res, q = media_run
    assert q["6"]["math_level"] == "complex" and q["6"]["question_image"]
    assert (w.data / "figures" / q["6"]["question_image"]).exists()
    assert "p q is" in q["6"]["question"]          # original text kept; the image is authoritative


def test_export_carries_media_and_copies_files(media_run):
    w, _res, q = media_run
    doc = json.loads((w.exports / "gset_04_PaperII_verified.json").read_text(encoding="utf-8"))
    assert core.validate_export(doc) == []
    by = {x["question_no"]: x for x in doc["questions"]}
    assert len(by) == 8
    m4 = by["4"]["media"]
    assert m4["figures"][0].startswith("figures/") and (w.exports / m4["figures"][0]).exists()
    assert by["6"]["media"]["math"] == "complex" and (w.exports / by["6"]["media"]["question_image"]).exists()
    assert by["1"]["media"]["question_latex"].startswith("If x^{2}")
    assert "media" not in by["7"]


def test_second_run_reprocesses_nothing(media_run):
    w, _res, _q = media_run
    files = sorted(os.listdir(w.data / "figures"))
    r2 = w.run_complete_processing("04", "Life Science", resume=False)     # full fresh run
    st = r2["steps"]["figures_and_math"]["result"]
    assert st["skipped_unchanged"] == 8 and st["figures_cropped"] == 0
    assert sorted(os.listdir(w.data / "figures")) == files


def test_human_edited_text_is_kept(tmp_path):
    names = media_set.build(str(tmp_path / "src"))
    w = core.Workbench(tmp_path / "data", autonomous=True)
    w.ingest([(n, open(tmp_path / "src" / n, "rb")) for n in names], "04", "Life Science")
    ws = w.list_workspaces("04")[0]
    w.extract(ws["id"])
    with w.connect() as c:
        qid = c.execute("SELECT id FROM questions WHERE qno='1'").fetchone()[0]
    w.update_question(qid, {"question": "If x^2 = 16 (typed by reviewer)"})
    w.run_complete_processing("04", "Life Science")
    with w.connect() as c:
        r = c.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
    assert r["question"] == "If x^2 = 16 (typed by reviewer)"


def test_figure_route(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from test_routes import load_app
    monkeypatch.setenv("GSET_WATCH", "0")
    names = media_set.build(str(tmp_path / "src"))
    a = load_app(tmp_path / "data", "app_media")
    a.wb.ingest([(n, open(tmp_path / "src" / n, "rb")) for n in names], "04", "Life Science")
    a.wb.run_complete_processing("04", "Life Science")
    client = TestClient(a.app)
    f = sorted(os.listdir(tmp_path / "data" / "figures"))[0]
    r = client.get(f"/api/figures/{f}")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert client.get("/api/figures/..%2Fworkbench.sqlite3").status_code in (400, 404)
