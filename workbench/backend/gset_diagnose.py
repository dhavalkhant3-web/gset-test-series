"""
Read-only diagnosis of a PDF folder for the GSET Workbench (V1.9.2).

    .venv\\Scripts\\python.exe gset_diagnose.py --pdfs "G:\\04 life science" --out diagnose_report

For every unique PDF (SHA-256) it reports: pages, text-layer characters on pages 1-2, images on
page 1, whether it is a scan (no text layer), whether OCR can read it on this PC, and the
classification result with its review reasons. Also checks dependencies (PyMuPDF, Tesseract,
Gujarati OCR data) and prints the exact install command for anything missing.
Writes ONLY into --out. PDFs are opened read-only; no database is touched.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import auto_classifier as ac
import gset_classifier as gc
import ocr_engine

TESSERACT_INSTALL = "winget install -e --id UB-Mannheim.TesseractOCR"
GUJ_DATA = ('curl -L -o "C:\\Program Files\\Tesseract-OCR\\tessdata\\guj.traineddata" '
            "https://github.com/tesseract-ocr/tessdata_best/raw/main/guj.traineddata   (run cmd as Administrator)")


def dependencies() -> dict:
    out = {"python": sys.version.split()[0]}
    try:
        import fitz  # type: ignore
        out["pymupdf"] = getattr(fitz, "VersionBind", "installed") if hasattr(fitz, "Matrix") else "STUB/invalid"
    except ImportError:
        out["pymupdf"] = None
    t = ac.find_tesseract()
    out["tesseract"] = t
    out["tesseract_languages"] = list(ocr_engine.tesseract_langs(t)) if t else []
    missing = []
    if not out["pymupdf"]:
        missing.append(".venv\\Scripts\\python.exe -m pip install pymupdf")
    if not t:
        missing.append(TESSERACT_INSTALL)
    elif "guj" not in out["tesseract_languages"]:
        missing.append(GUJ_DATA)
    out["missing_install_commands"] = missing
    return out


def run(pdfs: str, out: str, ocr: bool = True, ocr_sample: int = 0) -> dict:
    src, dst = Path(pdfs).resolve(), Path(out).resolve()
    if dst == src or src in dst.parents:
        raise SystemExit("--out must not be inside the PDF folder")
    deps = dependencies()
    files = sorted(p for p in src.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf")
    by_sha = defaultdict(list)
    for p in files:
        by_sha[gc.sha256_file(str(p))].append(p)
    ocr_ok = ocr and bool(deps["tesseract"]) and bool(deps["pymupdf"])
    rows, ocr_done = [], 0
    for sha, paths in sorted(by_sha.items(), key=lambda kv: kv[1][0].name):
        rep = sorted(paths, key=lambda p: (gc._DUP_SUFFIX.search(p.stem) is not None, len(p.name), p.name))[0]
        row = {"filename": rep.name, "sha256": sha, "copies": len(paths), "path": str(rep)}
        try:
            pages, count = ac.read_text_head(rep, 2)
            row.update(pages=count, text_chars_p1=ac._alnum(pages[0]) if pages else 0,
                       text_chars_p2=ac._alnum(pages[1]) if len(pages) > 1 else 0,
                       has_text_layer=not ac.heading_needs_ocr(pages))
            try:
                import fitz  # type: ignore
                d = fitz.open(str(rep))
                try:
                    row["images_p1"] = len(d.load_page(0).get_images(full=True)) if len(d) else 0
                finally:
                    d.close()
            except Exception:
                row["images_p1"] = None
        except Exception as e:
            row.update(pages=None, has_text_layer=False, read_error=f"{type(e).__name__}: {e}"[:200])
        use_ocr = ocr and (not ocr_sample or ocr_done < ocr_sample)   # missing Tesseract is reported per file
        if row.get("has_text_layer") is False and use_ocr and ocr_ok:
            ocr_done += 1
        r = ac.classify_pdf(rep, rep.name, use_ocr=use_ocr)
        row.update(status=r.status, document_type=r.detected_document_type, paper=r.detected_paper or "UNKNOWN",
                   session=r.detected_session, subject_code=r.detected_subject_code, confidence=r.confidence_score,
                   method=r.classification_method, text_source=r.text_source,
                   ocr_confidence=(r.ocr or {}).get("mean_confidence"), reasons=" | ".join(r.reasons),
                   evidence=r.evidence_text)
        rows.append(row)
    reasons = Counter(x for r in rows if r["status"] != gc.OK for x in r["reasons"].split(" | ") if x)
    summary = {
        "pdf_files": len(files), "unique": len(rows), "duplicate_copies": len(files) - len(rows),
        "with_text_layer": sum(bool(r.get("has_text_layer")) for r in rows),
        "scanned_no_text_layer": sum(r.get("has_text_layer") is False for r in rows),
        "unreadable": sum("read_error" in r for r in rows),
        "read_by_ocr": sum(r["text_source"] == "OCR" for r in rows),
        "auto_classified": sum(r["status"] == gc.OK for r in rows),
        "review_required": sum(r["status"] != gc.OK for r in rows),
        "by_document_type": dict(Counter(r["document_type"] for r in rows)),
        "by_paper": dict(Counter(r["paper"] for r in rows)),
        "top_review_reasons": dict(reasons.most_common(15)),
    }
    diagnosis = []
    if summary["scanned_no_text_layer"] and not ocr_ok:
        diagnosis.append(f"{summary['scanned_no_text_layer']} of {len(rows)} PDFs are scans without a text layer and "
                         "OCR is not available on this PC -> they cannot be classified or extracted. "
                         f"Install Tesseract: {TESSERACT_INSTALL}")
    if summary["unreadable"]:
        diagnosis.append(f"{summary['unreadable']} PDF(s) could not be opened (damaged or encrypted)")
    if not diagnosis and summary["review_required"]:
        diagnosis.append("PDFs are readable; review reasons above show what evidence is missing or conflicting")
    report = {"dependencies": deps, "summary": summary, "diagnosis": diagnosis, "files": rows}
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "diagnose.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    cols = ["filename", "status", "document_type", "paper", "session", "subject_code", "confidence", "method",
            "text_source", "has_text_layer", "pages", "text_chars_p1", "text_chars_p2", "images_p1",
            "ocr_confidence", "copies", "reasons", "evidence", "read_error", "sha256", "path"]
    with open(dst / "diagnose.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdfs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-ocr", action="store_true")
    ap.add_argument("--ocr-sample", type=int, default=0, help="OCR at most N scanned PDFs (quick check)")
    a = ap.parse_args(argv)
    rep = run(a.pdfs, a.out, ocr=not a.no_ocr, ocr_sample=a.ocr_sample)
    print(json.dumps({"dependencies": rep["dependencies"], "summary": rep["summary"],
                      "diagnosis": rep["diagnosis"]}, ensure_ascii=False, indent=2))
    print(f"\nFull report: {Path(a.out).resolve() / 'diagnose.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
