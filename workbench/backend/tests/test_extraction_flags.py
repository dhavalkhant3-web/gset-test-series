"""V1.9.2 regression: extraction_flags id collision.

Clicking "Extract Question Drafts" twice (or two concurrent extractions of the same workspace)
raised `sqlite3.IntegrityError: UNIQUE constraint failed: extraction_flags.id`: _flag() did a
SELECT and then an INSERT, and a second connection could commit the same stable id in between.
_flag() is now an atomic upsert keyed on the stable id of (paper_id, sha256, page, kind).
"""
import sqlite3
import threading

import pytest

import workbench_core as core
from test_workbench_core import seed_v15, ws_by


@pytest.fixture
def wb(tmp_path, ls_set):
    src, _ = ls_set
    data = tmp_path / "data"
    seed_v15(data, src, copies=1)
    w = core.Workbench(data)
    w.recheck()
    return w


@pytest.fixture
def bare(tmp_path):
    w = core.Workbench(tmp_path / "bare")
    w.migrate()
    return w


def flags(w, pid=None):
    with w.connect() as c:
        q, a = "SELECT * FROM extraction_flags", ()
        if pid:
            q, a = q + " WHERE paper_id=?", (pid,)
        return {r["id"]: dict(r) for r in c.execute(q + " ORDER BY id", a)}


def force_figures(w):
    """Make every page report an image so each page yields a FIGURE_ON_PAGE flag."""
    orig = w._pages_with_ocr

    def patched(path, sha, subject_code=None):
        pages, conf, still = orig(path, sha, subject_code)
        return [(n, t, 2) for n, t, _i in pages], conf, still
    w._pages_with_ocr = patched
    return orig


# ---------------------------------------------------------------- _flag() unit behaviour
def test_repeated_identical_flag_is_one_row(bare):
    with bare.connect() as c:
        assert [bare._flag(c, "P", "S", 1, "FIGURE_ON_PAGE", "2 image(s)") for _ in range(3)] == [1, 0, 0]
    f = flags(bare)
    assert len(f) == 1
    (row,) = f.values()
    assert row["id"] == core._stable_id("P", "S", 1, "FIGURE_ON_PAGE")
    assert (row["paper_id"], row["sha256"], row["page"], row["kind"], row["detail"]) == \
        ("P", "S", 1, "FIGURE_ON_PAGE", "2 image(s)")


def test_same_flag_changed_detail_updates_in_place_and_keeps_created_at(bare):
    with bare.connect() as c:
        assert bare._flag(c, "P", "S", 4, "OCR_PAGE", "confidence 61") == 1
        c.execute("UPDATE extraction_flags SET created_at='2026-01-01T00:00:00'")
        assert bare._flag(c, "P", "S", 4, "OCR_PAGE", "confidence 83") == 0
    (row,) = flags(bare).values()
    assert row["detail"] == "confidence 83"
    assert row["created_at"] == "2026-01-01T00:00:00"


def test_different_flags_get_distinct_ids(bare):
    calls = [("P", "S", 1, "OCR_PAGE"), ("P", "S", 1, "FIGURE_ON_PAGE"), ("P", "S", 2, "FIGURE_ON_PAGE"),
             ("P", "S2", 1, "FIGURE_ON_PAGE"), ("P2", "S", 1, "FIGURE_ON_PAGE"),
             ("P", "S", None, "MISSING_QNO"), ("P", "S", None, "NO_QUESTIONS_FOUND")]
    with bare.connect() as c:
        assert [bare._flag(c, *k, "d") for k in calls] == [1] * len(calls)
    f = flags(bare)
    assert len(f) == len(calls)
    assert {(r["paper_id"], r["sha256"], r["page"], r["kind"]) for r in f.values()} == set(calls)


def test_flag_committed_by_another_connection_between_check_and_insert(bare):
    """Exact interleaving of the reported crash: a second connection commits the same flag
    after this connection has started its write. Must not raise, must not duplicate."""
    other = sqlite3.connect(bare.db)
    mine = sqlite3.connect(bare.db)
    try:
        class Interleave:
            fired = False

            def execute(self, sql, args=()):
                if not self.fired and sql.startswith("INSERT INTO extraction_flags"):
                    self.fired = True
                    bare._flag(other, "P", "S", 3, "OCR_PAGE", "from other click")
                    other.commit()
                return mine.execute(sql, args)
        assert bare._flag(Interleave(), "P", "S", 3, "OCR_PAGE", "from this click") == 0
        mine.commit()
    finally:
        other.close()
        mine.close()
    (row,) = flags(bare).values()
    assert row["detail"] == "from this click"


def test_conflicting_id_for_different_record_is_refused_not_overwritten(bare):
    fid = core._stable_id("P", "S", 1, "OCR_PAGE")
    with bare.connect() as c:
        c.execute("INSERT INTO extraction_flags(id,paper_id,sha256,page,kind,detail,created_at) "
                  "VALUES(?,?,?,?,?,?,?)", (fid, "OTHER", "S", 1, "OCR_PAGE", "evidence", "t0"))
    with pytest.raises(sqlite3.IntegrityError):
        with bare.connect() as c:
            core._upsert_flag(c, fid, "P", "S", 1, "OCR_PAGE", "new")
    assert flags(bare)[fid]["paper_id"] == "OTHER" and flags(bare)[fid]["detail"] == "evidence"


def test_non_primary_key_errors_are_not_swallowed(bare):
    with pytest.raises(sqlite3.Error):
        with bare.connect() as c:
            c.execute("INSERT INTO extraction_flags(id,paper_id,sha256,page,kind,detail,created_at) "
                      "SELECT ?,?,?,?,?,?,? FROM no_such_table", ("x",) * 7)


# ---------------------------------------------------------------- through extract()
def test_one_extraction_writes_several_distinct_flags(wb):
    p = ws_by(wb, "December 2002", "Paper-II")
    force_figures(wb)
    r = wb.extract(p["id"])
    f = flags(wb, p["id"])
    assert r["flags_added"] == len(f) >= 2
    assert len({(x["sha256"], x["page"], x["kind"]) for x in f.values()}) == len(f)
    assert {x["kind"] for x in f.values()} >= {"FIGURE_ON_PAGE"}
    assert len({x["page"] for x in f.values() if x["kind"] == "FIGURE_ON_PAGE"}) >= 2


def test_rerun_extraction_is_idempotent_and_keeps_existing_flags(wb):
    p = ws_by(wb, "December 2002", "Paper-II")
    force_figures(wb)
    wb.extract(p["id"])
    # an older flag from a previous run / manual audit must survive untouched
    with wb.connect() as c:
        c.execute("INSERT INTO extraction_flags(id,paper_id,sha256,page,kind,detail,created_at) "
                  "VALUES('legacy-flag',?,'legacy-sha',9,'MANUAL_NOTE','reviewer evidence','2025-01-01')",
                  (p["id"],))
    before = flags(wb)
    r2 = wb.extract(p["id"])
    assert r2["flags_added"] == 0 and r2["draft_questions_created"] == 0
    assert flags(wb) == before
    r3 = wb.extract(p["id"])
    assert r3["flags_added"] == 0 and flags(wb) == before
    with wb.connect() as c:
        assert all(r[0] == 0 for r in c.execute("SELECT approved FROM questions WHERE paper_id=?", (p["id"],)))


def _run_two(target):
    errors, reports = [], []

    def run():
        try:
            reports.append(target())
        except Exception as exc:     # pragma: no cover - the regression
            errors.append(repr(exc))
    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    return errors, reports


def test_concurrent_flag_writes_do_not_collide(wb):
    """Both extraction bodies read the PDF before either writes a flag (the reported race), with the
    per-workspace lock bypassed so the flag upsert itself is what is tested."""
    p = ws_by(wb, "December 2002", "Paper-II")
    force_figures(wb)
    forced = wb._pages_with_ocr
    gate = threading.Barrier(2, timeout=30)

    def gated(path, sha, subject_code=None):
        out = forced(path, sha, subject_code)
        gate.wait()
        return out
    wb._pages_with_ocr = gated
    errors, reports = _run_two(lambda: wb._extract_locked(p["id"]))
    assert errors == []
    assert len(reports) == 2
    f = flags(wb, p["id"])
    assert sum(r["flags_added"] for r in reports) == len(f)
    with wb.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM questions WHERE paper_id=?", (p["id"],)).fetchone()[0] == 10


def test_concurrent_double_click_extraction_is_serialised(wb):
    """Two clicks on Extract: the second waits for the first, then adds nothing."""
    p = ws_by(wb, "December 2002", "Paper-II")
    force_figures(wb)
    errors, reports = _run_two(lambda: wb.extract(p["id"]))
    assert errors == []
    assert sorted(r["draft_questions_created"] for r in reports) == [0, 10]
    assert sorted(r["flags_added"] for r in reports)[0] == 0
    with wb.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM questions WHERE paper_id=?", (p["id"],)).fetchone()[0] == 10
        assert c.execute("SELECT COUNT(*) FROM (SELECT paper_id, qno FROM questions GROUP BY paper_id, qno "
                         "HAVING COUNT(*) > 1)").fetchone()[0] == 0
