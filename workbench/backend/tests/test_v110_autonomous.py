"""V1.10 autonomous mode: every VERIFIED record is checked against the known truth of the messy set;
safety (no invented / glued / corrupted records), human corrections win, idempotent, bounded, dry-run,
inbox watcher."""
import json
import os
import shutil
import sqlite3
import time
from difflib import SequenceMatcher

import pytest

import fontpaths

import autonomous
import messy_set as ms
import workbench_core as core
from conftest import snapshot

pytest.importorskip("fitz")
TESS = fontpaths.tesseract()      # same lookup as the app (also C:\\Program Files)


def truth():
    t = {}
    for n in range(1, 13):
        q, o = ms.TOPICS[n - 1] if n != 5 else ms.FIGURE_Q
        t[("December 2015", "Paper-II", str(n))] = (q, o, (ms.ANS_P2 + " ")[n - 1].strip())
    for k in range(10):
        q, o = ms.TOPICS[k]
        t[("December 2015", "Paper-III", str(k + 1))] = (q[:42], [x[:22] for x in o], ms.ANS_P3[k])
    for k in range(6):
        q, o = ms.TOPICS[k]
        t[("June 2016", "Paper-II", str(k + 1))] = (q, o, ms.ANS_SCAN[k])
        q, o = ms.TOPICS[k + 4]
        t[("December 2016", "Paper-II", str(k + 1))] = (q, o, ms.ANS_LEGACY[k])
    return t


@pytest.fixture(scope="module")
def messy_src(tmp_path_factory):
    d = tmp_path_factory.mktemp("messy_src")
    names = ms.build(str(d))
    return d, names


def _run(tmp_path, messy_src, autonomous_mode=True):
    src, names = messy_src
    w = core.Workbench(tmp_path / "data", autonomous=autonomous_mode)
    w.ingest([(n, open(src / n, "rb")) for n in names], "04", "Life Science")
    res = w.run_complete_processing("04", "Life Science")
    return w, res


def _rows(w):
    with w.connect() as c:
        return [dict(r) for r in c.execute(
            """SELECT q.*, p.exam_session AS s, p.paper_type AS pt FROM questions q JOIN papers p ON p.id=q.paper_id
               WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0""")]


@pytest.fixture(scope="module")
def auto_run(tmp_path_factory, messy_src):
    return _run(tmp_path_factory.mktemp("auto"), messy_src)


# ------------------------------------------------------------------ accuracy against the truth
def test_every_verified_record_matches_the_source_truth(auto_run):
    w, res = auto_run
    t = truth()
    rows = _rows(w)
    verified = [r for r in rows if r["verification_status"] == "VERIFIED"]
    expect_ok = 31 + (1 if TESS else 0) * 0          # see the counts test for the OCR part
    assert len(verified) >= expect_ok - 6
    for r in verified:
        key = (r["s"], r["pt"], r["qno"])
        assert key in t, f"verified record not in the source: {key}"
        q, o, ans = t[key]
        eng = r["question"].split("\n")[0]
        assert SequenceMatcher(None, eng.lower(), q.lower()).ratio() >= 0.95, (key, eng, q)
        for i, k in enumerate("abcd"):
            got = r["option_" + k].split(" / ")[0].strip().lower()
            assert SequenceMatcher(None, got, o[i].lower()).ratio() >= 0.9, (key, k, got, o[i])
        assert r["official_answer"] == ans, (key, r["official_answer"], ans)
        assert r["approval_source"] == "AUTO_VALIDATED" and r["answer_status"] == "OFFICIAL_APPROVED"


def test_counts_and_exceptions(auto_run):
    w, res = auto_run
    a = res["report"]["autonomous"]
    rows = _rows(w)
    left = {(r["s"], r["pt"], r["qno"]) for r in rows if r["verification_status"] != "VERIFIED"}
    must_left = {("December 2015", "Paper-II", "5"),         # figure question
                 ("December 2015", "Paper-II", "12")}        # no answer in the official key
    scanned = {("June 2016", "Paper-II", str(k)) for k in range(1, 7)}
    # text-layer papers: exactly these two exceptions; the scanned paper depends on the installed Tesseract
    # (version / language data), so its questions may be verified or exceptions - never anything else
    assert must_left <= left and left - must_left <= scanned, left
    if not TESS:
        assert scanned <= left
    assert a["exceptions"]["files"] == 0 and a["classification_auto_resolved"] == 2
    assert a["archived_duplicates"] == 2 and a["integrity"]["problems"] == []
    ex = json.loads((w.exports / "exceptions_04.json").read_text(encoding="utf-8"))
    reasons = {q["qno"]: q["reasons"] for q in ex["questions"]}
    assert any("figure" in x for x in reasons["5"])
    assert any("official answer" in x or "MISSING" in x for x in reasons["12"])
    verified = json.loads((w.exports / "gset_04_PaperII_verified.json").read_text(encoding="utf-8"))
    assert all(q["verification_status"] == "VERIFIED" for q in verified["questions"])
    assert (w.exports / "autonomous_report_04.md").exists()


def test_two_column_paper_recovered_by_column_split_not_glued(auto_run):
    w, _ = auto_run
    for r in _rows(w):
        if (r["s"], r["pt"]) == ("December 2015", "Paper-III"):
            assert " 6." not in r["question"] and "(A)" not in r["option_a"], r
            if int(r["qno"]) <= 5:
                assert r["extraction_method"] == "pdf_text_columns"


@pytest.mark.skipif(not TESS, reason="Tesseract OCR is not installed")
def test_scanned_paper_verified_only_by_ocr_consensus(auto_run):
    w, _ = auto_run
    scan = [r for r in _rows(w) if r["s"] == "June 2016"]
    ver = [r for r in scan if r["verification_status"] == "VERIFIED"]
    assert len(scan) == 6 and len(ver) >= 3                      # OCR quality varies between Tesseract builds
    assert all(r["extraction_method"] == "OCR_CONSENSUS" and r["question_image"] for r in ver)


@pytest.mark.skipif(not fontpaths.GUJ, reason="no Gujarati font to build the test PDF")
def test_bilingual_question_is_one_record_with_both_languages(auto_run):
    w, _ = auto_run
    q1 = [r for r in _rows(w) if (r["s"], r["pt"], r["qno"]) == ("December 2015", "Paper-II", "1")]
    assert len(q1) == 1
    assert "ઓ" in q1[0]["question"] or any("઀" <= ch <= "૿" for ch in q1[0]["question"])
    assert q1[0]["option_a"].startswith("DNA ligase /")


def test_duplicates_archived_not_deleted(auto_run):
    w, _ = auto_run
    with w.connect() as c:
        arch = [dict(r) for r in c.execute("SELECT * FROM question_archive")]
    assert len(arch) == 2
    for a in arch:
        row = json.loads(a["row_json"])
        assert row["qno"] in ("11", "12") and a["kept_question_id"]


def test_audit_log_covers_every_automatic_decision(auto_run):
    w, _ = auto_run
    with w.connect() as c:
        acts = dict(c.execute("SELECT action, COUNT(*) FROM audit_log GROUP BY action").fetchall())
        auto = c.execute("SELECT COUNT(*) FROM questions WHERE approval_source='AUTO_VALIDATED'").fetchone()[0]
    assert acts["auto_approve"] == auto
    assert acts["resolve_classification"] == 2 and acts["archive_duplicate_question"] == 2
    assert acts.get("recover_question", 0) >= 5


# ------------------------------------------------------------------ idempotent, bounded
def test_second_run_changes_nothing(tmp_path, messy_src):
    w, r1 = _run(tmp_path, messy_src)
    with w.connect() as c:
        before = (c.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0],
                  c.execute("SELECT COUNT(*) FROM questions").fetchone()[0],
                  c.execute("SELECT COUNT(*) FROM recovery_attempts").fetchone()[0])
        snap = [tuple(r) for r in c.execute("SELECT id, question, option_a, official_answer, approved, "
                                            "verification_status FROM questions ORDER BY id")]
    r2 = w.run_complete_processing("04", "Life Science")
    with w.connect() as c:
        after = (c.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0],
                 c.execute("SELECT COUNT(*) FROM questions").fetchone()[0],
                 c.execute("SELECT COUNT(*) FROM recovery_attempts").fetchone()[0])
        snap2 = [tuple(r) for r in c.execute("SELECT id, question, option_a, official_answer, approved, "
                                             "verification_status FROM questions ORDER BY id")]
    assert before == after and snap == snap2
    assert r2["steps"]["recover_and_resolve"]["result"].get("methods_run", 0) == 0     # cached, never re-run
    assert r2["report"]["autonomous"]["verified"] == r1["report"]["autonomous"]["verified"]


# ------------------------------------------------------------------ human corrections win
def test_human_withdrawn_approval_is_never_redone(tmp_path, messy_src):
    w, _ = _run(tmp_path, messy_src)
    r = [x for x in _rows(w) if x["approval_source"] == "AUTO_VALIDATED"][0]
    w.update_question(r["id"], {"approved": 0, "review_note": "wrong figure"})
    w.run_complete_processing("04", "Life Science")
    x = [y for y in _rows(w) if y["id"] == r["id"]][0]
    assert x["approved"] == 0 and x["auto_approval_blocked"] == 1 and x["verification_status"] != "VERIFIED"


def test_human_edit_is_never_overwritten_by_recovery(tmp_path, messy_src):
    src, names = messy_src
    w = core.Workbench(tmp_path / "data", autonomous=True)
    w.ingest([(n, open(src / n, "rb")) for n in names], "04", "Life Science")
    ws = [p for p in w.list_workspaces("04") if (p["exam_session"], p["paper_type"]) == ("December 2015", "Paper-III")][0]
    w.extract(ws["id"])
    q1 = [r for r in _rows(w) if r["paper_id"] == ws["id"] and r["qno"] == "1"][0]
    assert q1["incomplete"]
    w.update_question(q1["id"], {"question": "HUMAN TEXT", "option_a": "h1"})
    w.run_complete_processing("04", "Life Science")
    x = [r for r in _rows(w) if r["id"] == q1["id"]][0]
    assert x["question"] == "HUMAN TEXT" and x["option_a"] == "h1" and x["human_edited"] == 1
    assert x["approved"] == 0          # still incomplete (options b-d missing): not approved


def test_review_mode_approves_nothing(tmp_path, messy_src):
    w, res = _run(tmp_path, messy_src, autonomous_mode=False)
    assert all(r["approved"] == 0 for r in _rows(w))
    assert res["steps"]["auto_approve"]["result"]["skipped"]


# ------------------------------------------------------------------ sanity checks
@pytest.mark.parametrize("q,bad", [
    ({"question": "Which enzyme joins fragments durin 6. Which immunoglobulin", "option_a": "a", "option_b": "b",
      "option_c": "c", "option_d": "d"}, True),
    ({"question": "Which enzyme?", "option_a": "DNA ligase (A) IgG", "option_b": "b", "option_c": "c",
      "option_d": "d"}, True),
    ({"question": "Which\x00 enzyme?", "option_a": "a", "option_b": "b", "option_c": "c", "option_d": "d"}, True),
    ({"question": "Population growth dN/dt = rN(1 - N/K) is", "option_a": "logistic", "option_b": "b",
      "option_c": "c", "option_d": "d"}, False),
])
def test_sanity_problems(q, bad):
    assert bool(autonomous.sanity_problems(q)) is bad


def test_numbered_syllabus_units():
    pages = [(1, "1. MOLECULES AND THEIR INTERACTION\nAtoms.\n2. CELLULAR ORGANIZATION\nCells.", 0)]
    u = autonomous.parse_numbered_units(pages)
    assert [x["unit_name"] for x in u] == ["Molecules And Their Interaction", "Cellular Organization"]


# ------------------------------------------------------------------ dry run + inbox watcher
def test_cli_dry_run_changes_nothing(tmp_path, messy_src):
    import gset_run
    src, _names = messy_src
    data = tmp_path / "data"
    core.Workbench(data).migrate()
    before = snapshot(str(data))
    code = gset_run.main(["--data", str(data), "--pdfs", str(src), "--subject", "04", "--dry-run"])
    assert code in (0, 2)
    assert snapshot(str(data)) == before


def test_inbox_watcher_imports_and_processes(tmp_path, messy_src, monkeypatch):
    from test_routes import load_app
    src, names = messy_src
    monkeypatch.setenv("GSET_WATCH", "0")             # no background loop in tests; scan by hand
    monkeypatch.setenv("GSET_WATCH_DIR", str(tmp_path / "inbox"))
    a = load_app(tmp_path / "data", "app_watch")
    inbox = tmp_path / "inbox"
    inbox.mkdir(exist_ok=True)
    for n in names:
        shutil.copy(src / n, inbox / n)
    assert a.watch_scan_once()["imported"] == 0       # first sight: wait until the copy is stable
    r = a.watch_scan_once()
    assert r["imported"] == len(names) and r["new_unique_files_saved"] == len(names)
    for _ in range(600):
        s = a.wb.pipeline_status()
        if s.get("status") in ("COMPLETED", "INCOMPLETE", "FAILED") and not s["running"]:
            break
        time.sleep(0.2)
    assert s["report"]["autonomous"]["verified"] >= 26
    assert a.watch_scan_once()["imported"] == 0       # nothing new: nothing imported again
    assert sorted(os.listdir(inbox)) == sorted(names)   # inbox files untouched
