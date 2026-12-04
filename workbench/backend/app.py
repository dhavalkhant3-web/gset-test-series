"""
GSET Master Automation Workbench - V1.10 AUTONOMOUS (integrated classifier, SHA-256 dedupe,
idempotent re-check, Paper-II/Paper-III separation, safe key reconciliation,
review dashboard, validated JSON exports).

All logic lives in workbench_core.py; routes here are thin wrappers.
Every V1.5 endpoint and its main response keys are kept so the existing
static/index.html keeps working.
"""
import os
import io
import json
import zipfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse

import workbench_core as core
import automation_quality as quality
from subject_catalog import SUBJECTS, BY_CODE

BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("GSET_DATA_DIR", str(BASE / "data")))
# V1.10: autonomous by default (GSET_AUTONOMOUS=0 switches back to strict human-review mode)
wb = core.Workbench(DATA, autonomous=os.environ.get("GSET_AUTONOMOUS", "1") != "0")
UPLOADS, DB = wb.uploads, wb.db
STARTUP_MIGRATION = wb.migrate()   # additive; backs up the DB first if it already existed

app = FastAPI(title="GSET Master Automation Workbench", version=core.APP_VERSION)


@app.exception_handler(core.WorkbenchError)
async def _wb_error(_req: Request, exc: core.WorkbenchError):
    return JSONResponse(status_code=exc.status, content={"detail": exc.message})


def _paper_label(p: str) -> str:
    p = (p or "").strip()
    m = {"i": "Paper-I", "1": "Paper-I", "ii": "Paper-II", "2": "Paper-II", "iii": "Paper-III", "3": "Paper-III"}
    key = p.lower().replace("paper", "").strip(" -_")
    if p in core.PAPER_TYPES:
        return p
    if key in m:
        return m[key]
    raise HTTPException(400, "paper must be Paper-I, Paper-II, Paper-III (or I/II/III/1/2/3)")


# ------------------------------------------------------------------ pages
@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE / "static/index.html").read_text(encoding="utf-8")


@app.get("/review", response_class=HTMLResponse)
def review_page():
    return (BASE / "static/review.html").read_text(encoding="utf-8")


@app.get("/all-subjects", response_class=HTMLResponse)
def all_subjects_page():
    return (BASE / "static/all_subjects.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health():
    return {"status": "ok", "version": core.APP_VERSION, "database": str(DB),
            "schema_version": wb.schema_version(), "startup_migration": STARTUP_MIGRATION}


# ------------------------------------------------------------------ workspaces
@app.get("/api/papers")
def papers(subject: Optional[str] = None, session: Optional[str] = None, paper_type: Optional[str] = None,
           include_merged: bool = False):
    return wb.list_workspaces(subject, session, paper_type, include_merged)


@app.post("/api/papers")
def create_paper(subject_code: str = Form(...), subject_name: str = Form(...),
                 exam_session: str = Form(""), paper_type: str = Form("Paper-II")):
    return wb.create_workspace(subject_code, subject_name, exam_session, paper_type)


@app.post("/api/papers/{pid}/upload/{kind}")
async def upload_pdf(pid: str, kind: str, file: UploadFile = File(...)):
    return wb.attach_to_workspace(pid, kind, file.filename, file.file)


@app.get("/api/papers/{pid}/documents")
def list_documents(pid: str, include_inactive: bool = False):
    return wb.list_documents(pid=pid, include_inactive=include_inactive)


@app.get("/api/documents")
def documents(subject: Optional[str] = None, session: Optional[str] = None, paper_type: Optional[str] = None,
              doc_type: Optional[str] = None, status: Optional[str] = None, include_inactive: bool = False):
    return wb.list_documents(subject=subject, session=session, paper_type=paper_type, doc_type=doc_type,
                             status=status, include_inactive=include_inactive)


# ------------------------------------------------------------------ bulk upload / re-check
@app.post("/api/bulk-upload")
async def bulk_upload(subject_code: str = Form(...), subject_name: str = Form(...),
                      files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(400, "Select at least one PDF")
    res = wb.ingest([(f.filename, f.file) for f in files], subject_code, subject_name)
    if not res["new_unique_files_saved"] and not res["duplicate_files_in_operation"]:
        raise HTTPException(400, "No readable PDF files were uploaded")
    after = res["recheck"]["after"]
    return {
        "subject_code": subject_code, "subject_name": subject_name,
        # V1.5 keys (now with true meanings)
        "files_received": res["files_uploaded_in_operation"],
        "pdfs_saved": res["new_unique_files_saved"],
        "workspaces_created": res["recheck"]["workspaces_created"],
        "documents": [{"filename": f["filename"], "kind": f.get("kind", "unknown"), "session": f.get("session"),
                       "paper_type": f.get("paper_type"), "result": f["result"], "status": f.get("status"),
                       "reason": f.get("review_reason") or f.get("reason")} for f in res["files"]],
        # V1.6 counts
        "counts": {
            "files_uploaded_in_operation": res["files_uploaded_in_operation"],
            "new_unique_files_saved": res["new_unique_files_saved"],
            "duplicate_files_in_operation": res["duplicate_files_in_operation"],
            "rejected_or_skipped": res["rejected_or_skipped"],
            **after},
        "backup": res["recheck"]["backup"],
        "note": "Duplicates were detected by SHA-256 and not stored again. Paper-II and Paper-III are separate "
                "workspaces. Confirm every question/key pairing before extraction."}


def _recheck_response(subject_code, subject_name):
    r = wb.recheck(subject_code, subject_name, trigger="recheck")
    a = r["after"]
    return {"subject_code": subject_code, "subject_name": subject_name,
            # V1.5 keys, now true values
            "unique_pdfs_reviewed": a["unique_physical_files_sha256"],
            "year_workspaces": a.get("workspaces_active"),
            "unresolved_count": a.get("review_required_documents"),
            "documents": wb.list_documents(subject=None),
            # V1.6
            "before": r["before"], "after": a, "db_changes": r["db_changes"], "backup": r["backup"],
            "workspaces_created": r["workspaces_created"], "pairings": r["pairings"],
            "note": "Re-check is idempotent: running it again changes nothing unless files or corrections changed."}


@app.post("/api/bulk/reclassify")
def reclassify_existing(subject_code: str = Form("04"), subject_name: str = Form("Life Science")):
    return _recheck_response(subject_code, subject_name)


@app.post("/api/recheck")
def recheck(subject_code: str = Form("04"), subject_name: str = Form("Life Science")):
    return _recheck_response(subject_code, subject_name)


# ------------------------------------------------------------------ V1.8 automatic classification
@app.post("/api/classification/recheck-all")
def classification_recheck_all(dry_run: bool = Form(True), subject_code: str = Form("04"),
                               subject_name: str = Form("Life Science")):
    """'Re-check all PDFs'. Default is a DRY RUN: nothing is written and the response lists what
    would change. dry_run=false backs up the DB, re-classifies every file except manual
    corrections, and sends uncertain/conflicting files to Review Required."""
    return wb.classify_all(dry_run=dry_run, subject_code=subject_code, subject_name=subject_name)


@app.get("/api/classification/files")
def classification_files(subject: Optional[str] = None, paper_type: Optional[str] = None,
                         session: Optional[str] = None, doc_type: Optional[str] = None,
                         status: Optional[str] = None, method: Optional[str] = None):
    return wb.classification_files(subject, paper_type, session, doc_type, status, method)


@app.get("/api/classification/ocr-status")
def classification_ocr_status():
    import auto_classifier as ac
    return {**ac.ocr_available(), "enabled": wb.use_ocr, "min_confidence": ac.OCR_MIN_CONFIDENCE,
            "auto_threshold": ac.AUTO_THRESHOLD}


# ------------------------------------------------------------------ V1.9 one-click complete processing
import threading as _threading


@app.post("/api/pipeline/run")
def pipeline_run(subject_code: str = Form("04"), subject_name: str = Form("Life Science"),
                 resume: bool = Form(True), background: bool = Form(True)):
    """RUN COMPLETE GSET PROCESSING. subject_code=ALL processes every subject. Runs in a background
    thread by default so the dashboard stays responsive; poll /api/pipeline/status."""
    code = None if subject_code.upper() == "ALL" else subject_code
    name = None if code is None else subject_name
    if core._PIPELINE_LOCK.locked():
        raise HTTPException(409, "Complete processing is already running")
    if not background:
        return wb.run_complete_processing(code, name, resume)

    def _run():
        try:
            wb.run_complete_processing(code, name, resume)
        except Exception:
            pass   # failure + step are recorded in pipeline_runs; next run resumes

    _threading.Thread(target=_run, daemon=True, name="gset-pipeline").start()
    return {"started": True, "status_url": "/api/pipeline/status"}


def _run_pipeline_when_free(code, name, resume=False, wait_seconds=3600):
    """Background: wait for a running pipeline to finish, then run complete processing (so an upload made
    while processing is running is still processed)."""
    import time as _time
    t0 = _time.monotonic()
    while core._PIPELINE_LOCK.locked() and _time.monotonic() - t0 < wait_seconds:
        _time.sleep(1)
    try:
        wb.run_complete_processing(code, name, resume)
    except Exception:
        pass   # failure + step are recorded in pipeline_runs; next run resumes


@app.post("/api/process/upload")
async def process_upload(files: list[UploadFile] = File(...), subject_code: str = Form("04"),
                         subject_name: str = Form(""), auto_process: bool = Form(True)):
    """V1.9.4 ONE STEP: upload PDFs (question papers, final keys, syllabus - any order, any number) and
    automatically run COMPLETE GSET PROCESSING in the background (classify, pair, extract, OCR, keys,
    syllabus, tips, verification, exports). subject_code=AUTO/ALL routes files by filename/content."""
    if not files:
        raise HTTPException(400, "Select at least one PDF")
    auto = subject_code.strip().upper() in ("", "AUTO", "ALL")
    code = None if auto else subject_code.strip()
    name = (subject_name.strip() or BY_CODE.get(code, {}).get("name") or code) if code else None
    res = wb.ingest([(f.filename, f.file) for f in files], code or "00", name or "Unassigned")
    started = False
    if auto_process and (res["new_unique_files_saved"] or res["duplicate_files_in_operation"]):
        _threading.Thread(target=_run_pipeline_when_free, args=(code, name), daemon=True,
                          name="gset-pipeline-upload").start()
        started = True
    return {"subject_code": code or "ALL", "files_received": res["files_uploaded_in_operation"],
            "new_unique_files_saved": res["new_unique_files_saved"],
            "duplicate_files_in_operation": res["duplicate_files_in_operation"],
            "rejected_or_skipped": res["rejected_or_skipped"],
            "files": [{"filename": f["filename"], "result": f["result"], "doc_type": f.get("doc_type"),
                       "subject_code": f.get("subject_code"), "session": f.get("session"),
                       "paper_type": f.get("paper_type"), "status": f.get("status"),
                       "reason": f.get("review_reason") or f.get("reason")} for f in res["files"]],
            "processing_started": started, "status_url": "/api/pipeline/status"}


# ------------------------------------------------------------------ V1.10 watched inbox folder
import time as _time

WATCH_DIR = Path(os.environ.get("GSET_WATCH_DIR", str(DATA / "inbox")))
WATCH_SECONDS = max(5, int(os.environ.get("GSET_WATCH_SECONDS", "30") or 30))
_WATCH = {"dir": str(WATCH_DIR), "enabled": False, "last_scan": None, "last_import": None, "seen": {}}


def watch_scan_once() -> dict:
    """Import every new, stable PDF found in the inbox folder (read-only; files are never moved or
    deleted) and start complete processing. Identical content is stored once (SHA-256)."""
    WATCH_DIR.mkdir(parents=True, exist_ok=True)
    now_sig = {}
    for pth in WATCH_DIR.rglob("*"):
        if pth.is_file() and pth.suffix.lower() == ".pdf":
            st = pth.stat()
            now_sig[str(pth)] = (st.st_size, st.st_mtime_ns)
    seen = _WATCH["seen"]
    # stable = same size/mtime as the previous scan (copy finished) and not imported in this state
    ready = [pth for pth, sig in now_sig.items() if seen.get(pth) == ("pending", sig)]
    for pth, sig in now_sig.items():
        if seen.get(pth) not in (("pending", sig), ("done", sig)):
            seen[pth] = ("pending", sig)
    _WATCH["last_scan"] = core.now()
    if not ready:
        return {"imported": 0}
    if core._PIPELINE_LOCK.locked():       # PyMuPDF is not thread-safe: import after the running pass
        for pth in ready:
            seen[pth] = ("pending", now_sig[pth])
        return {"imported": 0, "waiting_for_running_pipeline": len(ready)}
    handles = [(Path(pth).name, open(pth, "rb")) for pth in ready]
    try:
        res = wb.ingest(handles, "00", "Unassigned")
    finally:
        for _n, fh in handles:
            fh.close()
    for pth in ready:
        seen[pth] = ("done", now_sig[pth])
    _WATCH["last_import"] = {"at": core.now(), "files": len(ready), "new": res["new_unique_files_saved"]}
    if res["new_unique_files_saved"]:
        _threading.Thread(target=_run_pipeline_when_free, args=(None, None), daemon=True,
                          name="gset-pipeline-watch").start()
    return {"imported": len(ready), "new_unique_files_saved": res["new_unique_files_saved"]}


def _watch_loop():
    while True:
        try:
            watch_scan_once()
        except Exception as e:   # keep watching; last error visible in /api/autonomous/status
            _WATCH["last_error"] = f"{type(e).__name__}: {e}"
        _time.sleep(WATCH_SECONDS)


if wb.autonomous and os.environ.get("GSET_WATCH", "1") != "0":
    _WATCH["enabled"] = True
    _threading.Thread(target=_watch_loop, daemon=True, name="gset-inbox-watch").start()


@app.get("/api/figures/{name}")
def figure_file(name: str):
    """Cropped official figure / question snapshot (PNG)."""
    import re as _re
    if not _re.fullmatch(r"[A-Za-z0-9_\-]+\.png", name):
        raise HTTPException(400, "invalid name")
    path = wb.data / "figures" / name
    if not path.exists():
        raise HTTPException(404, "not found")
    return FileResponse(path, media_type="image/png")


@app.get("/api/autonomous/status")
def autonomous_status():
    return {"autonomous": wb.autonomous, "watch": {k: v for k, v in _WATCH.items() if k != "seen"},
            "pipeline": wb.pipeline_status()}


@app.get("/api/autonomous/exceptions")
def autonomous_exceptions(subject: Optional[str] = None):
    import autonomous
    return autonomous.exceptions(wb, subject)


@app.post("/api/questions/approve-clean")
def approve_clean(payload: dict):
    """Batch approval after the reviewer checked a paper against its source PDF. Only questions with no
    automated problem are approved; the rest are listed with reasons. {"workspace_id"| "ids" | "subject",
    "paper_type", "dry_run"}"""
    return wb.approve_clean_questions(pid=payload.get("workspace_id"), ids=payload.get("ids"),
                                      subject_code=payload.get("subject"), paper_type=payload.get("paper_type"),
                                      dry_run=bool(payload.get("dry_run")))


@app.get("/api/pipeline/status")
def pipeline_status():
    return wb.pipeline_status()


@app.post("/api/syllabus/map")
def syllabus_map(subject_code: str = Form("04")):
    return wb.map_syllabus(subject_code)


@app.post("/api/verification/run")
def verification_run(subject_code: str = Form("04")):
    return wb.verify_questions(subject_code)


# ------------------------------------------------------------------ V1.9.3 tips, progress, OCR status
@app.get("/api/review/questions")
def review_questions(subject: str = "04", paper_type: Optional[str] = None, tip_status: Optional[str] = None,
                     verification: Optional[str] = None, limit: int = 200, offset: int = 0):
    return wb.review_questions(subject, paper_type, tip_status, verification, limit, offset)


@app.patch("/api/questions/{qid}/tip")
def update_tip(qid: str, payload: dict):
    """{"tip": "...", "approve": true|false}. Changes only the tip; never the answer or approval."""
    return wb.update_tip(qid, payload.get("tip"), bool(payload.get("approve")))


@app.post("/api/tips/approve")
def approve_tips(payload: dict):
    return wb.approve_tips(payload.get("ids") or [])


@app.post("/api/tips/generate")
def generate_tips(subject_code: str = Form("04"), force: bool = Form(False)):
    return wb.generate_tips(None if subject_code.upper() == "ALL" else subject_code, force=force)


@app.post("/api/tips/import")
def import_tips(payload: dict):
    return wb.import_tips(payload)


@app.get("/api/progress")
def progress(subject: str = "04"):
    return wb.progress_report(None if subject.upper() == "ALL" else subject)


@app.get("/api/ocr/status")
def ocr_status():
    return wb.ocr_status()


@app.get("/api/stats")
def stats():
    return wb.stats()


# ------------------------------------------------------------------ all-subject automation (36-subject catalog)
@app.get("/api/subjects")
def get_subject_catalog():
    return {"source": "GSET 2026 official information bulletin",
            "subjects": SUBJECTS, "count": len(SUBJECTS)}


@app.get("/api/automation/overview")
def automation_overview():
    """Read-only 36-subject overview; does not mutate existing user data."""
    rows = []
    with wb.connect() as c:
        for item in SUBJECTS:
            code = item["code"]
            workspaces = c.execute("SELECT COUNT(*) FROM papers WHERE subject_code=? AND COALESCE(archived,0)=0 AND merged_into IS NULL", (code,)).fetchone()[0]
            documents_count = c.execute("SELECT COUNT(*) FROM documents WHERE subject_code=? AND COALESCE(active,1)=1", (code,)).fetchone()[0]
            review_count = c.execute("SELECT COUNT(*) FROM documents WHERE subject_code=? AND COALESCE(active,1)=1 AND COALESCE(status,'REVIEW_REQUIRED')!='OK'", (code,)).fetchone()[0]
            questions = c.execute("SELECT COUNT(*) FROM questions WHERE subject_code=?", (code,)).fetchone()[0]
            approved = c.execute("SELECT COUNT(*) FROM questions WHERE subject_code=? AND approved=1 AND COALESCE(review_flag,1)=0", (code,)).fetchone()[0]
            rows.append({**item, "workspaces": workspaces, "documents": documents_count,
                         "review_required": review_count, "questions": questions, "approved_questions": approved})
    return {"total_subjects": len(rows), "subjects": rows, "disk": wb.stats()}


@app.post("/api/automation/recheck-all")
def automation_recheck_all():
    """Reclassify the shared PDF inventory once; explicit subject codes route to all 36 subjects.
    Unidentified files are kept in the Unassigned holding bucket for review."""
    return _recheck_response("00", "Unassigned")


@app.post("/api/automation/bulk-upload")
async def automation_bulk_upload(files: list[UploadFile] = File(...)):
    """Bulk-ingest PDFs for all subjects. Subject codes are parsed from legacy filenames;
    files without reliable subject evidence remain Unassigned/review-required."""
    if not files:
        raise HTTPException(400, "Select at least one PDF")
    res = wb.ingest([(f.filename, f.file) for f in files], "00", "Unassigned")
    after = res["recheck"]["after"]
    return {"mode": "all_subjects", "subjects_supported": len(SUBJECTS),
            "files_received": res["files_uploaded_in_operation"],
            "new_unique_files_saved": res["new_unique_files_saved"],
            "duplicate_files_in_operation": res["duplicate_files_in_operation"],
            "rejected_or_skipped": res["rejected_or_skipped"],
            "counts": after, "backup": res["recheck"]["backup"],
            "files": res["files"],
            "note": "Filename/content evidence routes known subject codes. Uncertain files remain in review; no questions are auto-approved."}


@app.post("/api/automation/extract-all-drafts")
def automation_extract_all_drafts():
    """Extract only into review-required drafts from confirmed Paper-II/III workspaces.
    Never approves questions or exports verified data."""
    candidates = wb.list_workspaces(include_merged=False)
    results = []
    for p in candidates:
        if p.get("paper_type") not in core.PAPER_TYPES:
            continue
        if not p.get("question_pdf"):
            continue
        if not core.SESSION_RE.match(p.get("exam_session") or ""):
            continue
        try:
            r = wb.extract(p["id"])
            results.append({"workspace_id": p["id"], "subject_code": p.get("subject_code"),
                            "session": p.get("exam_session"), "paper_type": p.get("paper_type"),
                            **r})
        except core.WorkbenchError as exc:
            results.append({"workspace_id": p["id"], "subject_code": p.get("subject_code"),
                            "session": p.get("exam_session"), "paper_type": p.get("paper_type"),
                            "error": exc.message})
    return {"workspaces_considered": len(results), "draft_questions_created":
            sum(x.get("draft_questions_created", 0) for x in results),
            "questions_auto_approved": 0, "results": results,
            "note": "Extraction creates review-required drafts only. No question is auto-approved."}


# ------------------------------------------------------------------ extraction & keys
@app.post("/api/papers/{pid}/extract-all")
def extract_all(pid: str):
    return wb.extract(pid)


@app.post("/api/papers/{pid}/extract")
def extract(pid: str):
    r = wb.extract(pid)
    r["candidates_created"] = r["draft_questions_created"]
    return r


@app.post("/api/papers/{pid}/reconcile-key")
def reconcile_key(pid: str):
    return wb.reconcile_keys(pid)


@app.get("/api/papers/{pid}/questions")
def get_questions(pid: str):
    with wb.connect() as c:
        return [dict(x) for x in c.execute(
            "SELECT * FROM questions WHERE paper_id=? ORDER BY CAST(qno AS INTEGER), qno", (pid,))]


@app.patch("/api/questions/{qid}")
def update_question(qid: str, payload: dict):
    return wb.update_question(qid, payload)


@app.post("/api/papers/{pid}/import-key-text")
def import_key(pid: str, payload: dict):
    return wb.import_key_text(pid, payload.get("text", ""))


@app.get("/api/papers/{pid}/summary")
def summary(pid: str):
    with wb.connect() as c:
        g = lambda sql: c.execute(sql, (pid,)).fetchone()[0]
        return {"total": g("SELECT COUNT(*) FROM questions WHERE paper_id=?"),
                "approved": g("SELECT COUNT(*) FROM questions WHERE paper_id=? AND approved=1"),
                "review_flags": g("SELECT COUNT(*) FROM questions WHERE paper_id=? AND review_flag=1"),
                "missing_official_answers": g("SELECT COUNT(*) FROM questions WHERE paper_id=? AND "
                                              "(official_answer IS NULL OR official_answer='')"),
                "answer_conflicts": g("SELECT COUNT(*) FROM questions WHERE paper_id=? AND "
                                      "answer_status IN ('CONFLICT','AMBIGUOUS')"),
                "ocr_flags": g("SELECT COUNT(*) FROM questions WHERE paper_id=? AND ocr_flag=1")}


# ------------------------------------------------------------------ syllabus
@app.post("/api/papers/{pid}/syllabus-units")
def add_unit(pid: str, payload: dict):
    return wb.add_unit(pid, payload.get("unit_name"), payload.get("description", ""))


@app.get("/api/papers/{pid}/syllabus-units")
def units(pid: str):
    return wb.syllabus_units(pid)


# ------------------------------------------------------------------ review
@app.get("/api/review/dashboard")
def review_dashboard(subject: Optional[str] = None):
    return wb.dashboard(subject)


@app.patch("/api/review/files/{sha256}")
def correct_file(sha256: str, payload: dict):
    return wb.correct_file(sha256, payload.get("doc_type"), payload.get("subject_code"),
                           payload.get("exam_session"), payload.get("paper_type"), payload.get("note", ""),
                           bool(payload.get("clear_override")))


# ------------------------------------------------------------------ exports
def _send(name, doc):
    out = wb.write_export(name, doc)
    return FileResponse(out, media_type="application/json", filename=name)


@app.get("/api/papers/{pid}/export")
def export_json(pid: str):
    doc = wb.export_workspace_draft(pid)
    return _send(f"gset_{doc['subject_code']}_{pid[:8]}_draft.json", doc)


@app.get("/api/export/{subject_code}/{paper}")
def export_paper(subject_code: str, paper: str, include_review: bool = False):
    pt = _paper_label(paper)
    doc = wb.export_paper(subject_code, pt, include_review)
    kind = "draft" if include_review else "verified"
    return _send(f"gset_{subject_code}_{pt.replace('-', '')}_{kind}.json", doc)


@app.get("/api/export/{subject_code}/syllabus/json")
def export_syllabus(subject_code: str):
    return _send(f"gset_{subject_code}_syllabus.json", wb.export_syllabus(subject_code))


@app.get("/api/reports/{subject_code}/reconciliation")
def reconciliation(subject_code: str):
    return _send(f"gset_{subject_code}_answer_key_reconciliation.json", wb.reconciliation_report(subject_code))


@app.get("/api/reports/{subject_code}/review")
def review_report(subject_code: str):
    return _send(f"gset_{subject_code}_review_required.json", wb.review_report(subject_code))




@app.get("/api/automation/quality-audit")
def automation_quality_audit():
    """Read-only question quality audit across all 36 subjects."""
    by_code = {x["code"]: x for x in SUBJECTS}
    per_subject = []
    findings_total = 0
    with wb.connect() as c:
        for item in SUBJECTS:
            rows = c.execute("""SELECT q.*, p.subject_code, p.exam_session, p.paper_type
                                FROM questions q JOIN papers p ON p.id=q.paper_id
                                WHERE p.subject_code=? AND COALESCE(p.archived,0)=0
                                  AND p.merged_into IS NULL
                                ORDER BY p.exam_session, CAST(q.qno AS INTEGER)""",
                             (item["code"],)).fetchall()
            report = quality.audit_question_records([dict(r) for r in rows], item.get("medium"))
            per_subject.append({"code": item["code"], "name": item["name"], **report})
            findings_total += report["questions_with_issues"]
    return {"subjects_checked": len(SUBJECTS), "questions_checked": sum(x["questions_checked"] for x in per_subject),
            "questions_with_issues": findings_total, "subjects": per_subject,
            "note": "Read-only audit. No question, answer, approval, or syllabus mapping was changed."}


@app.get("/api/automation/syllabus-suggestions")
def automation_syllabus_suggestions(limit_per_question: int = 3):
    """Return transparent keyword-based syllabus candidates; never auto-map."""
    limit_per_question = max(1, min(int(limit_per_question), 5))
    results = []
    with wb.connect() as c:
        rows = c.execute("""SELECT q.id, q.qno, q.question, q.syllabus_unit, q.paper_id,
                                   p.subject_code, p.exam_session, p.paper_type
                            FROM questions q JOIN papers p ON p.id=q.paper_id
                            WHERE COALESCE(q.syllabus_unit,'')='' AND COALESCE(p.archived,0)=0
                              AND p.merged_into IS NULL
                            ORDER BY p.subject_code, p.exam_session, CAST(q.qno AS INTEGER)""").fetchall()
        units_cache = {}
        for row in rows:
            r = dict(row)
            pid = r["paper_id"]
            if pid not in units_cache:
                units_cache[pid] = [dict(x) for x in c.execute(
                    "SELECT id, unit_name, description FROM syllabus_units WHERE paper_id=? ORDER BY unit_no, unit_name",
                    (pid,)).fetchall()]
            candidates = quality.syllabus_candidates(r.get("question") or "", units_cache[pid], limit_per_question)
            if candidates:
                results.append({k:r[k] for k in ("id","qno","subject_code","exam_session","paper_type")} |
                               {"candidates": candidates, "status": "SUGGESTION_REVIEW_REQUIRED"})
    return {"questions_with_candidates": len(results), "suggestions": results,
            "note": "Keyword overlap only. Suggestions are not authoritative syllabus mappings and were not applied."}


@app.get("/api/automation/export-all-verified")
def automation_export_all_verified():
    """Package verified-only JSON for populated subject/paper combinations."""
    buffer = io.BytesIO()
    manifest = []
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for item in SUBJECTS:
            for paper_type in core.PAPER_TYPES:
                doc = wb.export_paper(item["code"], paper_type, include_review=False)
                if not doc["questions"]:
                    continue
                filename = f"subjects/{item['code']}_{item['name'].replace(' ','_')}_{paper_type.replace('-','')}.json"
                archive.writestr(filename, json.dumps(doc, ensure_ascii=False, indent=2))
                manifest.append({"subject_code": item["code"], "subject_name": item["name"],
                                 "paper_type": paper_type, **doc["summary"]})
        archive.writestr("MANIFEST.json", json.dumps({
            "schema_version": "1.0", "subjects_supported": len(SUBJECTS),
            "files": manifest,
            "note": "Verified-only exports. Empty subject/paper combinations are omitted."
        }, ensure_ascii=False, indent=2))
    from fastapi.responses import StreamingResponse
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/zip",
                             headers={"Content-Disposition": 'attachment; filename="GSET_all_subjects_verified_json.zip"'})


@app.get("/api/export-schema")
def export_schema():
    return core.EXPORT_SCHEMA
