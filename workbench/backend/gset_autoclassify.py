"""
Read-only bulk classification report for a folder of GSET PDFs (V1.8).

    python gset_autoclassify.py --pdfs data\\uploads --out classification_report
    python gset_autoclassify.py --pdfs data\\uploads --db data\\workbench.sqlite3 --out classification_report

Writes ONLY into --out (CSV + JSON). PDFs are opened read-only; the database, if
given, is opened with SQLite mode=ro and is used to show what an "Apply" re-check
would change. Duplicates (same SHA-256) are reported, never deleted.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

import auto_classifier as ac
import gset_classifier as gc
import workbench_core as core

FIELDS = ["filename", "status", "detected_document_type", "detected_subject", "detected_subject_code",
          "detected_paper", "detected_session", "confidence_score", "classification_method", "text_source",
          "key_kind", "conflicts", "reasons", "evidence_text", "suggestion", "sha256", "copies", "path"]


def run(pdfs: str, out: str, db: str | None = None, use_ocr: bool = True) -> dict:
    src = Path(pdfs).resolve()
    dst = Path(out).resolve()
    if dst == src or src in dst.parents:
        raise SystemExit("--out must not be inside the PDF folder")
    files = sorted(p for p in src.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf")
    by_sha = defaultdict(list)
    for p in files:
        by_sha[gc.sha256_file(str(p))].append(p)
    rows = []
    for sha, paths in sorted(by_sha.items()):
        rep = sorted(paths, key=lambda p: (gc._DUP_SUFFIX.search(p.stem) is not None, len(p.name), p.name))[0]
        name = core.original_from_stored(rep.name)
        r = ac.classify_pdf(rep, name, use_ocr=use_ocr)
        d = r.to_dict()
        d.update(sha256=sha, copies=len(paths), path=str(rep),
                 conflicts=json.dumps(r.conflicts, ensure_ascii=False), reasons=" | ".join(r.reasons))
        rows.append(d)
    current = {}
    if db and Path(db).exists():
        import sqlite3
        con = sqlite3.connect(Path(db).resolve().as_uri() + "?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        try:
            if con.execute("SELECT 1 FROM sqlite_master WHERE name='pdf_files'").fetchone():
                current = {x["sha256"]: dict(x) for x in con.execute("SELECT * FROM pdf_files")}
        finally:
            con.close()
    changes = []
    for d in rows:
        ex = current.get(d["sha256"])
        if not ex:
            continue
        prop = {"doc_type": d["detected_document_type"], "paper_type": None if d["detected_paper"] == ac.UNKNOWN
                else d["detected_paper"], "exam_session": d["detected_session"],
                "subject_code": d["detected_subject_code"], "status": d["status"]}
        if ex.get("manual_override"):
            continue
        diff = {k: [ex.get(k), v] for k, v in prop.items() if ex.get(k) != v}
        if diff:
            changes.append({"filename": d["filename"], "sha256": d["sha256"], "current_vs_proposed": diff})
    counts = {
        "pdf_files_on_disk": len(files), "unique_files": len(rows), "duplicate_copies": len(files) - len(rows),
        "auto_classified": sum(d["status"] == gc.OK for d in rows),
        "review_required": sum(d["status"] != gc.OK for d in rows),
        "with_conflicts": sum(d["conflicts"] != "[]" for d in rows),
        "by_document_type": _count(rows, "detected_document_type"), "by_paper": _count(rows, "detected_paper"),
        "by_session": _count(rows, "detected_session"), "by_method": _count(rows, "classification_method"),
        "by_text_source": _count(rows, "text_source"),
        "auto_by_type_and_paper": _count([d for d in rows if d["status"] == gc.OK], "detected_document_type",
                                         "detected_paper"),
        "ocr": {**ac.ocr_available(), "enabled": use_ocr},
        "db_rows_that_would_change": len(changes) if current else None,
    }
    dst.mkdir(parents=True, exist_ok=True)
    with open(dst / "classification.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    report = {"source_folder": str(src), "writes": f"only {dst}", "counts": counts, "would_change": changes,
              "files": rows}
    (dst / "classification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str),
                                             encoding="utf-8")
    return report


def _count(rows, *keys):
    out = defaultdict(int)
    for d in rows:
        out[" | ".join(str(d.get(k) or "-") for k in keys)] += 1
    return dict(sorted(out.items()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdfs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--db")
    ap.add_argument("--no-ocr", action="store_true")
    a = ap.parse_args(argv)
    rep = run(a.pdfs, a.out, a.db, use_ocr=not a.no_ocr)
    print(json.dumps(rep["counts"], indent=2))
    print(f"\nReport: {Path(a.out).resolve() / 'classification.csv'} and classification.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
