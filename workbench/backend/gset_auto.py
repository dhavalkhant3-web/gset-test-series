"""
GSET Workbench - one click, every subject (V1.14.15).

  official PDFs folder  ->  process (classify, read, official keys, checks, syllabus mapping)
                        ->  app files (text only, real figures, Paper-II + Paper-III, syllabus units)
                        ->  app data check (nothing reaches the app while a problem is listed)
                        ->  written into the app repository (backup next to it, not inside)

The two folders are asked once and remembered in auto_settings.json. Afterwards: put new official PDFs
(question paper, its final key "(1)", the subject syllabus) into the PDF folder and run AUTO_GSET.bat again.
Uncertain questions never reach the app; they stay in data/exports/exceptions_ALL.json.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETTINGS = HERE / "auto_settings.json"
DATA = HERE / "data"
OUT = HERE / "app_export"


def _ask(prompt: str) -> str:
    try:
        return input(prompt).strip().strip('"')
    except EOFError:
        return ""


def repo_problem(repo: Path) -> str:
    if not (repo / "pubspec.yaml").exists():
        return f"pubspec.yaml not found in {repo}"
    if repo.name.startswith(("_workbench_backup", "gset_app_backups")) or "gset_app_backups" in repo.parts:
        return f"{repo} is a backup folder, not the app"
    if not (repo / "assets" / "subjects" / "subjects.json").exists():
        return f"{repo} has no assets/subjects/subjects.json"
    return ""


def settings(argv) -> dict:
    s = json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}
    if "--change-folders" in argv:
        s = {}
    while not s.get("pdfs") or not Path(s["pdfs"]).is_dir():
        s["pdfs"] = _ask("Folder with the official PDFs (papers + keys + syllabus): ")
        if not s["pdfs"]:
            raise SystemExit("No PDF folder given.")
    while not s.get("repo") or repo_problem(Path(s["repo"])):
        if s.get("repo"):
            print("  " + repo_problem(Path(s["repo"])))
        s["repo"] = _ask("Folder of the app repository (the one with pubspec.yaml, e.g. G:\\GSET\\gset-test-series): ")
        if not s["repo"]:
            raise SystemExit("No app folder given.")
    SETTINGS.write_text(json.dumps(s, indent=1), encoding="utf-8")
    return s


def git_behind(repo: Path) -> int | None:
    """Commits the local app copy is behind GitHub (None when git is not available)."""
    if not shutil.which("git") or not (repo / ".git").exists():
        return None
    try:
        subprocess.run(["git", "-C", str(repo), "fetch", "-q"], timeout=120, check=False,
                       capture_output=True)
        r = subprocess.run(["git", "-C", str(repo), "rev-list", "--count", "HEAD..@{u}"], capture_output=True,
                           text=True, timeout=60)
        return int(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip().isdigit() else None
    except Exception:
        return None


def summary_numbers() -> dict:
    rep = DATA / "exports" / "autonomous_report_ALL.md"
    out = {}
    if rep.exists():
        t = rep.read_text(encoding="utf-8")
        for key, label in (("verified", "VERIFIED and exported"), ("mapped", "Syllabus auto-mapped"),
                           ("exc_q", "Exceptions: questions"), ("exc_f", "Exceptions: files")):
            m = re.search(re.escape(label) + r"\**\s*\|\s*\**(\d+)", t)
            if m:
                out[key] = int(m.group(1))
    return out


def folder_subjects(pdf_folder) -> list:
    """Subject codes of the PDFs in the given folder, as the workbench classified them."""
    import sqlite3
    names = {p.name for p in Path(pdf_folder).rglob("*.pdf")} | {p.name for p in Path(pdf_folder).rglob("*.PDF")}
    if not names:
        return []
    try:
        con = sqlite3.connect(str(DATA / "workbench.sqlite3"))
        rows = con.execute("SELECT original_name, subject_code FROM pdf_files WHERE subject_code IS NOT NULL").fetchall()
        con.close()
    except Exception:
        return []
    return sorted({str(code).zfill(2) for name, code in rows if name in names and code})


def ensure_ocr_models() -> None:
    """V1.14.20: the better (free) Tesseract models, downloaded once; offline -> standard models."""
    try:
        import gset_get_ocr_models
        gset_get_ocr_models.ensure(quiet=False)
    except Exception as e:
        print(f"  better OCR models not installed ({type(e).__name__}); standard models in use")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    s = settings(argv)
    repo = Path(s["repo"]).resolve()
    behind = git_behind(repo)
    if behind:
        print(f"\nSTOP: the app copy in {repo} is {behind} commit(s) behind GitHub.")
        print("Open GitHub Desktop, press 'Pull origin', then run AUTO_GSET.bat again.")
        return 3
    py = sys.executable
    ensure_ocr_models()
    print("\n[1/3] Processing the official PDFs ...")
    r = subprocess.run([py, str(HERE / "gset_run.py"), "--data", str(DATA), "--pdfs", s["pdfs"], "--subject", "ALL",
                        "--allow-production-data"])
    if r.returncode not in (0,):
        print("Processing stopped with an error; nothing was written into the app.")
        return r.returncode or 1
    print("\n[2/3] App files + app data check + writing into the app ...")
    import gset_export_app as ex
    # V1.14.20: only the subjects of the PDF folder given now are written into the app (a run on Political
    # Science must not rewrite Life Sciences)
    codes = folder_subjects(s["pdfs"])
    print("  subjects of this folder: " + (", ".join(codes) if codes else "none found"))
    if not codes:
        print("No subject identified in this folder; nothing was written into the app.")
        return 1
    rc = ex.main(["--data", str(DATA), "--out", str(OUT), "--repo", str(repo), "--apply", "--refresh",
                  "--subjects", ",".join(codes)])
    n = summary_numbers()
    print("\n[3/3] Result")
    print(f"  Verified questions (official key checked): {n.get('verified', '?')}")
    print(f"  Mapped to a syllabus unit:                 {n.get('mapped', '?')}")
    print(f"  Questions left out (uncertain):            {n.get('exc_q', '?')}  -> data\\exports\\exceptions_ALL.json")
    print(f"  Files not used:                            {n.get('exc_f', '?')}")
    if rc == 0:
        print(f"\nDONE. The app folder {repo} is updated.")
        print("Open GitHub Desktop: check the changes, then Commit and Push.")
    else:
        print("\nThe app was NOT changed: see app_export\\APP_DATA_PROBLEMS.txt")
    return rc


if __name__ == "__main__":
    sys.exit(main())
