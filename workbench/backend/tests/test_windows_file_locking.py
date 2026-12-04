"""Regression tests for the Windows temp-file locking bug (WinError 32 in ingest()).

On Windows an open file cannot be deleted. Linux allows it, so this suite EMULATES Windows:
  * every PyMuPDF document opened from a path holds a "handle" on that path until it is closed;
  * a failed fitz.open(path) leaks its handle until the exception (and its traceback) is freed,
    which is what MuPDF does on Windows;
  * deleting / replacing a path with an open handle raises PermissionError [WinError 32].
The old ingest() code fails under this emulation (see test_emulation_reproduces_old_bug);
the fixed code must pass on every path: success, duplicate, malformed, empty, truncated.
"""
import gc
import io
import os
from collections import Counter
from pathlib import Path

import pytest

import workbench_core as core
from conftest import make_pdf

fitz = pytest.importorskip("fitz")
if not hasattr(fitz, "Matrix"):
    pytest.skip("real PyMuPDF required for the Windows lock emulation", allow_module_level=True)

WINERR = "[WinError 32] The process cannot access the file because it is being used by another process"


class WinLock:
    def __init__(self):
        self.open = Counter()          # abs path -> open handles
        self.opened_paths = []         # every path ever opened by PyMuPDF

    def locked(self, path) -> bool:
        gc.collect()                   # only truly unreachable objects release their handle
        return self.open[os.path.abspath(str(path))] > 0


class _Handle:
    def __init__(self, sim, path):
        self.sim, self.path, self.closed = sim, os.path.abspath(str(path)), False
        sim.open[self.path] += 1
        sim.opened_paths.append(self.path)

    def release(self):
        if not self.closed:
            self.closed = True
            self.sim.open[self.path] -= 1

    def __del__(self):
        self.release()


@pytest.fixture()
def winlock(monkeypatch):
    sim = WinLock()
    real_open = fitz.open

    def fake_open(*a, **k):
        path = a[0] if a and isinstance(a[0], (str, os.PathLike)) else k.get("filename")
        if path is None or k.get("stream") is not None:
            return real_open(*a, **k)                       # in-memory: no OS handle
        h = _Handle(sim, path)
        try:
            doc = real_open(*a, **k)
        except Exception as e:
            e.gset_leaked_handle = h                        # handle lives as long as the exception
            raise
        real_close = doc.close

        def close():
            h.release()
            return real_close()
        doc.close = close
        doc._gset_handle = h                                # released only by close() or GC of doc
        return doc

    def guard(fn):
        def wrapped(p, *a, **k):
            if sim.locked(p):
                raise PermissionError(13, WINERR, str(p))
            return fn(p, *a, **k)
        return wrapped

    real_unlink, real_replace, real_remove = Path.unlink, os.replace, os.remove
    monkeypatch.setattr(fitz, "open", fake_open)
    monkeypatch.setattr(Path, "unlink", lambda self, *a, **k: guard(real_unlink)(self, *a, **k))
    monkeypatch.setattr(os, "replace", lambda s, d, *a, **k: guard(lambda p: real_replace(p, d, *a, **k))(s))
    monkeypatch.setattr(os, "remove", guard(real_remove))
    return sim


def _no_temp_left(w):
    return [p.name for p in w.uploads.iterdir() if p.name.startswith(".incoming_")] == []


def _valid_pdf(path, lines=("GSET DECEMBER 2002", "LIFE SCIENCE", "PAPER-II", "Question Booklet", "Roll No")):
    make_pdf(path, [list(lines)])
    return path


# ------------------------------------------------------------------ the emulation is faithful
def test_emulation_reproduces_old_bug(tmp_path, winlock):
    """Old pattern: fitz.open(path) fails, then unlink inside `except ... as e` -> WinError 32."""
    bad = tmp_path / "broken.tmp"
    bad.write_bytes(b"not a pdf")
    with pytest.raises(PermissionError, match="WinError 32"):
        try:
            core.pdf_pages(bad, max_pages=1)
        except Exception as e:          # noqa: F841  (e keeps the traceback alive, as in old ingest())
            bad.unlink(missing_ok=True)
    assert bad.exists() is False or True   # file may or may not remain; the point is the error above


def test_open_document_blocks_delete_until_closed(tmp_path, winlock):
    p = _valid_pdf(tmp_path / "a.pdf")
    doc = fitz.open(str(p))
    with pytest.raises(PermissionError):
        p.unlink()
    doc.close()
    p.unlink()
    assert not p.exists()


# ------------------------------------------------------------------ fixed behaviour
def test_pdf_pages_releases_file_handle(tmp_path, winlock):
    p = _valid_pdf(tmp_path / "a.pdf")
    pages = core.pdf_pages(p)
    assert pages and not winlock.locked(p)
    core.pdf_page_count(p)
    assert not winlock.locked(p)
    p.unlink()                                               # deletable right after processing


def test_pdf_pages_on_bad_file_raises_and_releases_after_handling(tmp_path, winlock):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"%PDF-1.4 truncated")
    with pytest.raises(Exception):
        core.pdf_pages(bad)
    assert not winlock.locked(bad)                           # exception gone -> handle gone


def test_probe_never_opens_a_file_handle(tmp_path, winlock):
    p = _valid_pdf(tmp_path / "a.pdf")
    assert core.probe_pdf_bytes(p.read_bytes()) is None
    assert core.probe_pdf_bytes(b"not a pdf") is not None
    assert core.probe_pdf_bytes(b"") == "empty file"
    assert winlock.opened_paths == []


def test_ingest_success_leaves_no_temp_and_no_handle(tmp_path, winlock):
    src = _valid_pdf(tmp_path / "dec02p204.pdf")
    w = core.Workbench(tmp_path / "data", use_ocr=False)
    r = w.ingest([("dec02p204.pdf", open(src, "rb"))])
    assert r["files"][0]["result"] == "SAVED" and r["new_unique_files_saved"] == 1
    assert _no_temp_left(w)
    assert not any(".incoming_" in p for p in winlock.opened_paths)    # temp file never opened by PyMuPDF
    stored = w.uploads / r["files"][0]["stored"]
    assert stored.read_bytes() == src.read_bytes() and not winlock.locked(stored)


def test_ingest_duplicate_by_sha256_under_windows_rules(tmp_path, winlock):
    src = _valid_pdf(tmp_path / "dec02p204.pdf")
    w = core.Workbench(tmp_path / "data", use_ocr=False)
    w.ingest([("dec02p204.pdf", open(src, "rb"))])
    n_open = len(winlock.opened_paths)
    r = w.ingest([("dec02p204.pdf", open(src, "rb")), ("renamed copy.pdf", io.BytesIO(src.read_bytes()))])
    assert [f["result"] for f in r["files"]] == ["DUPLICATE", "DUPLICATE"]
    assert r["new_unique_files_saved"] == 0 and r["duplicate_files_in_operation"] == 2
    assert _no_temp_left(w)
    assert not any(".incoming_" in p for p in winlock.opened_paths[n_open:])   # duplicates never opened
    assert len([p for p in w.uploads.iterdir() if p.suffix == ".pdf"]) == 1


@pytest.mark.parametrize("payload,why", [(b"not a pdf", "malformed"), (b"", "empty"),
                                         (b"%PDF-1.4\n1 0 obj\n<<", "truncated")])
def test_ingest_rejected_file_is_cleaned_up_under_windows_rules(tmp_path, winlock, payload, why):
    w = core.Workbench(tmp_path / "data", use_ocr=False)
    r = w.ingest([(f"{why}.pdf", io.BytesIO(payload))])
    assert r["files"][0]["result"] == "REJECTED", r["files"][0]
    assert _no_temp_left(w)


def test_the_original_failing_scenario_under_windows_rules(tmp_path, winlock, ls_set):
    """Same steps as test_upload_dedupes_by_sha256, with Windows file-locking rules enforced."""
    src, names = ls_set
    w = core.Workbench(tmp_path / "data", use_ocr=False)
    r1 = w.ingest([(n, open(src / n, "rb")) for n in names])
    assert r1["new_unique_files_saved"] == 55
    r2 = w.ingest([(n, open(src / n, "rb")) for n in names])
    assert r2["duplicate_files_in_operation"] == 55
    bad = tmp_path / "x.pdf"
    bad.write_bytes(b"not a pdf")
    r3 = w.ingest([("renamed copy.pdf", io.BytesIO((src / "dec02p204.pdf").read_bytes())),
                   ("notes.txt", io.BytesIO(b"x")), ("broken.pdf", open(bad, "rb"))])
    assert {f["filename"]: f["result"] for f in r3["files"]} == {
        "renamed copy.pdf": "DUPLICATE", "notes.txt": "SKIPPED", "broken.pdf": "REJECTED"}
    assert _no_temp_left(w) and r3["recheck"]["after"]["pdf_files_on_disk"] == 55


def test_attach_to_workspace_unreadable_pdf_is_cleaned_up(tmp_path, winlock):
    w = core.Workbench(tmp_path / "data", use_ocr=False)
    p = w.create_workspace("04", "Life Science", "December 2002", "Paper-II")
    with pytest.raises(core.WorkbenchError) as e:
        w.attach_to_workspace(p["id"], "question", "dec02p204.pdf", io.BytesIO(b"not a pdf"))
    assert e.value.status == 400 and _no_temp_left(w)


# ------------------------------------------------------------------ cleanup helper
def test_remove_temp_file_retries_transient_lock(tmp_path, monkeypatch):
    f = tmp_path / ".incoming_x.tmp"
    f.write_bytes(b"x")
    real = Path.unlink
    fails = {"n": 2}

    def flaky(self, *a, **k):
        if fails["n"]:
            fails["n"] -= 1
            raise PermissionError(13, WINERR, str(self))
        return real(self, *a, **k)
    monkeypatch.setattr(Path, "unlink", flaky)
    core.remove_temp_file(f, delay=0.001)
    assert not f.exists() and fails["n"] == 0


def test_remove_temp_file_reports_persistent_lock(tmp_path, monkeypatch):
    f = tmp_path / ".incoming_y.tmp"
    f.write_bytes(b"x")
    monkeypatch.setattr(Path, "unlink", lambda self, *a, **k: (_ for _ in ()).throw(
        PermissionError(13, WINERR, str(self))))
    with pytest.raises(core.WorkbenchError) as e:           # not swallowed
        core.remove_temp_file(f, attempts=3, delay=0.001)
    assert "still locked" in e.value.message and f.exists()
