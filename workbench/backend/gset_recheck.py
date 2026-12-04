"""
Read-only GSET re-check. Never writes to the database or the PDF folder.

Usage (Windows, from G:\\GSET\\app for app\\backend with the venv active):
    python gset_recheck.py --pdfs data\\uploads --db data\\workbench.sqlite3 --out recheck_report

Writes recheck_report.json and recheck_report.csv to the current folder.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gset_classifier import inventory, sqlite_summary  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdfs", required=True, help="folder holding the stored/uploaded PDFs")
    ap.add_argument("--db", help="SQLite database file (opened read-only)")
    ap.add_argument("--out", default="recheck_report", help="output file prefix")
    ap.add_argument("--no-content", action="store_true", help="skip reading PDF text")
    a = ap.parse_args(argv)

    if not os.path.isdir(a.pdfs):
        print(f"PDF folder not found: {a.pdfs}", file=sys.stderr)
        return 2
    inv = inventory(a.pdfs, use_content=not a.no_content)
    report = {
        "counts": inv["counts"],
        "pairings": [p.__dict__ for p in inv["pairings"]],
        "same_metadata_different_content": inv["same_metadata_different_content"],
        "files": [{"sha256": f["sha256"], "path": f["path"], "copies": f["copies"], **f["info"].to_dict()}
                  for f in inv["files"]],
    }
    if a.db:
        report["database"] = sqlite_summary(a.db) if os.path.isfile(a.db) else f"not found: {a.db}"

    with open(a.out + ".json", "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False, default=list)
    with open(a.out + ".csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["filename", "session", "paper", "subject", "doc_type", "status", "reasons",
                    "duplicate_copies", "sha256"])
        for f in report["files"]:
            w.writerow([f["original_filename"], f["session"], f["paper_label"], f["subject_code"],
                        f["doc_type"], f["status"], " | ".join(f["reasons"]),
                        len(f["copies"]) - 1, f["sha256"]])

    print("GSET re-check (read-only)")
    for k, v in inv["counts"].items():
        print(f"  {k:32s} {v}")
    review = [f for f in report["files"] if f["status"] != "OK"]
    if review:
        print("\nReview required:")
        for f in review:
            print(f"  {f['original_filename']}: {' | '.join(f['reasons']) or 'unclassified'}")
    print(f"\nWrote {a.out}.json and {a.out}.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
