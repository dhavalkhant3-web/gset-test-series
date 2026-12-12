"""
Fast, safe OCR for the GSET Workbench (V1.9).

* PyMuPDF is NOT thread-safe, so every PDF open/render happens serially in the
  calling thread. Only the Tesseract subprocesses run in parallel (bounded
  thread pool; each subprocess is limited to one OpenMP thread so N workers use
  ~N cores instead of N x cores).
* Results are cached per (PDF SHA-256, page, dpi, languages): a page is OCRed at
  most once, even when the classifier version changes or extraction asks for
  the same page later. The cache is persisted by the Workbench in table
  `ocr_cache`.
* Only pages that need OCR are rendered.
* Gujarati: if Tesseract has the `guj` language installed, `eng+guj` is used.
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Iterable, Optional

OCR_DPI = 300
CACHE_VERSION = "v3"
# Page-segmentation modes. Measured on scanned English, Hindi (shaped / legacy) and Sanskrit pages:
# automatic layout (psm 3) loses whole lines when it splits the "(" of every option into its own column;
# psm 6 (uniform block) and psm 4 (single column) read every page completely. The first pass uses 6 and
# the independent cross-check pass uses 4.
PRIMARY_PSM = "6"


def default_workers() -> int:
    env = os.environ.get("GSET_WORKERS")
    if env and env.isdigit() and int(env) > 0:
        return int(env)
    return max(1, min(4, (os.cpu_count() or 2) - 1))


@lru_cache(maxsize=4)
def tesseract_langs(cmd: str) -> tuple:
    try:
        out = subprocess.run([cmd, "--list-langs"], capture_output=True, text=True, timeout=30).stdout
        return tuple(sorted(x.strip() for x in out.splitlines()[1:] if x.strip()))
    except Exception:
        return ()


def lang_arg(cmd: str) -> str:
    """Default OCR language: English only. Measured on real GSET scans: adding Gujarati to an English page
    turns digits and letters into Gujarati glyphs ("1." -> "વ.", "LIFE" -> "પ8", "(C)" -> "(ઉ)").
    Gujarati / Hindi / Sanskrit are added per subject (Workbench.ocr_profile)."""
    return "eng"


def parse_tsv(tsv: str) -> dict:
    """Tesseract TSV -> {"text", "conf" (word-weighted mean), "words"}."""
    lines: dict = {}
    confs = []
    for row in tsv.splitlines()[1:]:
        parts = row.split("\t")
        if len(parts) < 12 or not parts[11].strip():
            continue
        try:
            conf = float(parts[10])
        except ValueError:
            continue
        if conf >= 0:
            confs.append(conf)
        key = (int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4]))
        lines.setdefault(key, []).append(parts[11])
    return {"text": "\n".join(" ".join(w) for _k, w in sorted(lines.items())),
            "conf": round(sum(confs) / len(confs), 1) if confs else None, "words": len(confs)}


# V1.14.20: the more accurate "best" Tesseract models (tessdata_best, free, from the Tesseract project) in the
# folder `tessdata_best` next to this file (filled once by gset_get_ocr_models.py). Used for the Indic column of
# two-language pages, where the standard model makes most mistakes.
BEST_DIR = os.environ.get("GSET_TESSDATA_BEST") or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                "tessdata_best")


def best_available(lang: str) -> bool:
    """All languages of `lang` ("guj+eng") and the tsv config are in the best-model folder."""
    if not os.path.isdir(BEST_DIR):
        return False
    have = all(os.path.isfile(os.path.join(BEST_DIR, f"{x}.traineddata")) for x in lang.split("+") if x)
    return have and os.path.isfile(os.path.join(BEST_DIR, "configs", "tsv"))


def run_best(cmd: str, png: str, lang: str, psm: str = "6") -> dict:
    """OCR with the best models when they are installed, else with the standard ones."""
    return _run_tesseract(cmd, png, lang, psm, tessdata=BEST_DIR if best_available(lang) else None)


def _run_tesseract(cmd: str, png: str, lang: str, psm: str = "3", tessdata: Optional[str] = None) -> dict:
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    extra = ["--tessdata-dir", tessdata] if tessdata else []
    try:
        p = subprocess.run([cmd, png, "stdout", *extra, "-l", lang, "--psm", str(psm), "tsv"], capture_output=True, text=True,
                           timeout=300, encoding="utf-8", errors="replace", env=env)
        return {**parse_tsv(p.stdout), "error": None if p.returncode == 0 else (p.stderr or "")[:200]}
    except Exception as e:  # pragma: no cover - environment failure
        return {"text": "", "conf": None, "words": 0, "error": f"{type(e).__name__}: {e}"}


class OcrService:
    """Batch OCR with a per-page cache. Not shared between processes."""

    def __init__(self, tesseract_cmd: Optional[str], workers: Optional[int] = None, dpi: int = OCR_DPI,
                 cache: Optional[dict] = None):
        self.cmd = tesseract_cmd
        self.workers = workers or default_workers()
        self.dpi = dpi
        self.lang = lang_arg(tesseract_cmd) if tesseract_cmd else "eng"
        self.cache: dict = cache if cache is not None else {}     # (sha, page, dpi, lang) -> entry
        self.new: dict = {}                                         # entries not yet persisted
        self.stats = {"pages_ocred": 0, "pages_from_cache": 0, "seconds": 0.0}
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return bool(self.cmd)

    def key(self, sha: str, page: int, lang: Optional[str] = None) -> tuple:
        # version suffix: pages OCRed before V1.12 (72-dpi metadata, automatic layout mode that lost lines)
        # are not reused from the cache; they are read once more with the fixed settings
        return (sha, int(page), self.dpi, f"{lang or self.lang}|{CACHE_VERSION}")

    def get(self, sha: str, page: int, lang: Optional[str] = None) -> Optional[dict]:
        return self.cache.get(self.key(sha, page, lang))

    def lang_for(self, wanted: tuple) -> str:
        """Tesseract language string from the wanted languages that are installed (eng always first)."""
        have = set(tesseract_langs(self.cmd)) if self.cmd else set()
        got = [x for x in wanted if x in have]
        return "+".join(got) if got else self.lang

    def prefetch(self, requests: Iterable[tuple], lang: Optional[str] = None) -> None:
        """requests: (pdf_path, sha256, [1-based page numbers]). Renders missing pages serially,
        then OCRs them in parallel. Unreadable PDFs are skipped (callers report them)."""
        import time
        if not self.cmd:
            return
        import fitz  # type: ignore
        t0 = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="gset_ocr_") as tmp:
            jobs = []
            for path, sha, pages in requests:
                todo = [p for p in pages if self.key(sha, p, lang) not in self.cache]
                self.stats["pages_from_cache"] += len(pages) - len(todo)
                if not todo:
                    continue
                doc = None
                try:
                    doc = fitz.open(str(path))
                    for p in todo:
                        if 1 <= p <= len(doc):
                            png = os.path.join(tmp, f"{sha[:16]}_{p}.png")
                            pix = doc.load_page(p - 1).get_pixmap(matrix=fitz.Matrix(self.dpi / 72, self.dpi / 72))
                            pix.set_dpi(self.dpi, self.dpi)   # without it Tesseract assumes 72 dpi and drops lines
                            pix.save(png)
                            del pix
                            jobs.append((self.key(sha, p, lang), png))
                except Exception:
                    pass          # unreadable PDF: callers report it
                finally:
                    if doc is not None:
                        doc.close()
            if jobs:
                with ThreadPoolExecutor(max_workers=self.workers) as ex:
                    results = list(ex.map(lambda j: (j[0], _run_tesseract(self.cmd, j[1], j[0][3].split("|")[0],
                                                                           PRIMARY_PSM)), jobs))
                with self._lock:
                    for k, r in results:
                        self.cache[k] = r
                        self.new[k] = r
                self.stats["pages_ocred"] += len(jobs)
        self.stats["seconds"] += time.perf_counter() - t0

    def result_for(self, sha: str, pages: list) -> dict:
        """Classifier-compatible OCR result built from cached pages."""
        if not self.cmd:
            return {"available": False, "pages": [], "mean_confidence": None, "error": "Tesseract not installed"}
        entries = [self.get(sha, p) or {"text": "", "conf": None, "words": 0} for p in pages]
        words = sum(e["words"] or 0 for e in entries)
        mean = round(sum((e["conf"] or 0) * (e["words"] or 0) for e in entries) / words, 1) if words else None
        err = next((e.get("error") for e in entries if e.get("error")), None)
        return {"available": True, "pages": [e["text"] for e in entries], "mean_confidence": mean, "error": err}


def ocr_pages_alt(cmd: str, path, pages: list, dpi: int = 300, psm: str = "4", lang: Optional[str] = None) -> dict:
    """V1.10: a SECOND, independent OCR reading (different resolution and page-segmentation mode) used to
    cross-check the first one. {page: {"text", "conf", "words", "error"}}. Serial render, parallel OCR."""
    import fitz  # type: ignore
    lang = lang or lang_arg(cmd)
    out: dict = {}
    with tempfile.TemporaryDirectory(prefix="gset_ocr2_") as tmp:
        jobs = []
        doc = fitz.open(str(path))
        try:
            for p in pages:
                if 1 <= p <= len(doc):
                    png = os.path.join(tmp, f"p{p}.png")
                    pix = doc.load_page(p - 1).get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72))
                    pix.set_dpi(dpi, dpi)
                    pix.save(png)
                    del pix
                    jobs.append((p, png))
        finally:
            doc.close()
        with ThreadPoolExecutor(max_workers=default_workers()) as ex:
            for p, r in ex.map(lambda j: (j[0], _run_tesseract(cmd, j[1], lang, psm)), jobs):
                out[p] = r
    return out


def ocr_pages_alt_cached(c, cmd: str, path, sha: str, pages: list, dpi: int = 300, psm: str = "4",
                         lang: Optional[str] = None) -> dict:
    """V1.14.2: ocr_pages_alt with the raw Tesseract result of every page stored in the workspace database
    (table recovery_attempts, key '<sha>:rawocr:<dpi>:<psm>:<lang>:<page>'). Independent of parser versions:
    a page is OCRed with one setting once, ever; parser improvements re-parse the stored text. Pages that are
    not cached are OCRed together (in parallel). OCR errors are not cached."""
    import json
    lang = lang or lang_arg(cmd)
    key = lambda p: f"{sha}:rawocr:{dpi}:{psm}:{lang}:{p}"
    out, todo = {}, []
    for p in pages:
        row = c.execute("SELECT result_json FROM recovery_attempts WHERE key=?", (key(p),)).fetchone()
        if row:
            out[p] = json.loads(row[0])
        else:
            todo.append(p)
    if todo:
        for p, r in ocr_pages_alt(cmd, path, todo, dpi=dpi, psm=psm, lang=lang).items():
            out[p] = r
            if not r.get("error"):
                c.execute("INSERT OR REPLACE INTO recovery_attempts(key,paper_id,sha256,method,version,at,result_json) "
                          "VALUES(?,?,?,?,?,datetime('now'),?)",
                          (key(p), None, sha, "rawocr", f"{dpi}/{psm}", json.dumps(r, ensure_ascii=False)))
    return out
