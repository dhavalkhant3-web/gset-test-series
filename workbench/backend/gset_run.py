"""
RUN COMPLETE GSET PROCESSING from the command line (same pipeline as the dashboard button).

  python gset_run.py --data <data folder> [--pdfs <source PDF folder>] [--subject 04]

* --data is required and must not be the default production folder (backend\\data) unless
  --allow-production-data is given. Use a copy / test folder.
* --pdfs (optional) imports every *.pdf under that folder into <data>\\uploads first. Source PDFs are
  only read, never moved, changed or deleted; identical files (SHA-256) are stored once.
* Resumes from the first incomplete step; skips completed work; never approves or verifies a question.
* Writes the full report to <data>\\exports\\complete_processing_report.json.

Exit code: 0 = COMPLETED, 2 = INCOMPLETE (blockers listed), 1 = FAILED / refused.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _out(text: str) -> None:
    enc = sys.stdout.encoding or "utf-8"
    sys.stdout.write(text.encode(enc, errors="replace").decode(enc, errors="replace") + "\n")


def _pdfs(folder: Path) -> list:
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="Workbench data folder (database, uploads, backups, exports)")
    ap.add_argument("--pdfs", help="Folder of official PDFs to import first (read-only)")
    ap.add_argument("--subject", default="04", help="Two-digit subject code, or ALL (default 04)")
    ap.add_argument("--subject-name", default=None, help="Subject name (default: from the GSET subject catalog)")
    ap.add_argument("--no-resume", action="store_true", help="Start a new run instead of resuming the last one")
    ap.add_argument("--status", action="store_true", help="Only print the last run status and progress")
    ap.add_argument("--review-mode", action="store_true",
                    help="Strict human-review mode: no automatic recovery, syllabus mapping or approval")
    ap.add_argument("--dry-run", action="store_true",
                    help="Run everything on a temporary COPY of --data; the real folder is not changed")
    ap.add_argument("--allow-production-data", action="store_true",
                    help="Allow --data to be the default backend\\data folder")
    a = ap.parse_args(argv)

    data = Path(a.data).resolve()
    if a.dry_run:
        import shutil
        import tempfile
        tmp = Path(tempfile.mkdtemp(prefix="gset_dryrun_"))
        if data.exists():
            shutil.copytree(data, tmp / "data", ignore=shutil.ignore_patterns("backups"))
        _out(f"DRY RUN: working on a temporary copy {tmp / 'data'}; {data} is not changed")
        try:
            rest = [x for x in (argv if argv is not None else sys.argv[1:]) if x != "--dry-run"]
            rest = [x for x in rest if not x.startswith("--data=")] + \
                (["--data", "x"] if not any(x == "--data" for x in rest) else [])
            i = rest.index("--data")
            rest[i + 1] = str(tmp / "data")
            code = main(rest + ["--allow-production-data"])
            keep = data.parent / f"gset_dryrun_report_{__import__('time').strftime('%Y%m%d_%H%M%S')}"
            src_ex = tmp / "data" / "exports"
            if src_ex.exists():
                keep.mkdir(parents=True, exist_ok=True)
                for f in src_ex.iterdir():
                    if f.suffix in (".md", ".json") and ("report" in f.name or f.name.startswith("exceptions")):
                        shutil.copy2(f, keep / f.name)
                _out(f"DRY RUN finished: nothing in {data} was changed. Reports kept in {keep}")
            return code
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    if data == (HERE / "data").resolve() and not a.allow_production_data:
        _out(f"REFUSED: {data} is the default production data folder. Use a test copy, or pass "
             "--allow-production-data if you really mean it.")
        return 1

    sys.path.insert(0, str(HERE))
    import workbench_core as core
    from subject_catalog import BY_CODE

    code = None if a.subject.upper() == "ALL" else a.subject
    name = a.subject_name or (BY_CODE.get(code, {}).get("name") if code else None)
    wb = core.Workbench(data, autonomous=not a.review_mode)
    _out(f"GSET Workbench {core.APP_VERSION}  data: {data}")
    mig = wb.migrate()
    if mig.get("migrated"):
        _out(f"Database migrated to schema {mig['schema_version']} (backup: {mig.get('backup')})")
    ocr = wb.ocr_status()
    _out(("OCR ready: " + str(ocr["tesseract"]) + f" languages={','.join(ocr['languages']) or '?'}") if ocr["usable"]
         else "OCR NOT usable: " + "; ".join(ocr["problems"]))
    for w in ocr["warnings"]:
        _out("OCR warning: " + w)

    if a.status:
        _out(json.dumps(wb.progress_report(code), ensure_ascii=False, indent=2, default=str))
        return 0

    if a.pdfs:
        src = Path(a.pdfs)
        if not src.is_dir():
            _out(f"REFUSED: PDF folder not found: {src}")
            return 1
        files = _pdfs(src)
        _out(f"Importing {len(files)} PDF(s) from {src} (read-only) ...")
        handles = [(p.name, open(p, "rb")) for p in files]
        try:
            r = wb.ingest(handles, code or "00", name if code else "Unassigned")
        finally:
            for _n, fh in handles:
                fh.close()
        _out(f"  new unique files saved: {r['new_unique_files_saved']}, duplicates skipped: "
             f"{r['duplicate_files_in_operation']}, rejected/skipped: {r['rejected_or_skipped']}")

    try:
        res = wb.run_complete_processing(code, name, resume=not a.no_resume)
    except core.WorkbenchError as e:
        _out(f"FAILED: {e.message}")
        return 1
    rep = res["report"]
    out_file = wb.write_export("complete_processing_report.json", res)
    au = rep.get("autonomous", {})
    if au:
        _out(f"\nMODE {au['mode']}: auto-approved {au['auto_approved']} | recovered {au['recovered']} | "
             f"duplicates archived/merged {au['archived_duplicates']} | syllabus auto-mapped {au['syllabus_auto_mapped']}"
             f" | VERIFIED {au['verified']} of {au['questions_total']}")
        _out(f"Exceptions (could not be resolved from official sources): {au['exceptions']['files']} file(s), "
             f"{au['exceptions']['questions']} question(s)")
        for r, n in list(au["exceptions"]["question_reasons"].items())[:8]:
            _out(f"   {n:>5}  {r}")
        _out(f"Integrity: {au['integrity']}")
        _out(f"Report: {wb.exports / ('autonomous_report_' + (code or 'ALL') + '.md')}")
    q = rep["questions"]
    _out(f"\nSTATUS: {res['status']}   (run {res['run_id'][:8]})")
    for step in core.PIPELINE_STEPS:
        st = res["steps"].get(step, {})
        _out(f"  {step:<20} {st.get('status', '-'):<8} {st.get('seconds', '')}s")
    _out(f"\nQuestions extracted {q['questions_extracted']} | official-key matched {q['official_key_matched']} | "
         f"approved {q['questions_approved_by_human']} | verified {q['questions_verified']}")
    _out(f"Tips generated {q['tips_generated']} | tips requiring review {q['tips_review_required']} | "
         f"tips approved {q['tips_approved']}")
    o = rep.get("ocr", {})
    _out(f"OCR this run: {rep['ocr_this_run']['pages_ocred']} page(s) OCRed, "
         f"{rep['ocr_this_run']['pages_from_cache']} from cache; extraction OCR status: "
         f"{o.get('extraction_ocr_status')}")
    for b in rep["blockers"]:
        _out(f"BLOCKER [{b['step']}]: {b['blocker']}")
    for s in rep.get("progress", []):
        for p in s["papers"]:
            for b in p["blockers"]:
                _out(f"  {s['subject_code']} {p['paper_type']}: {b}")
    _out(f"\nFull report: {out_file}")
    return 0 if res["status"] == "COMPLETED" else 2


if __name__ == "__main__":
    sys.exit(main())
