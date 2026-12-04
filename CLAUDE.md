# GSET project — instructions for Claude

* Start with `workbench/PROJECT_STATE.md` (state, decisions, pending work, resume steps). Keep it updated.
* Answer the user in Gujarati (Gujarati script), short and step by step; commands in separate code blocks.
* Do not redo completed work: no re-audit of the whole repo, no re-reading of large JSON banks, no re-running
  of real PDFs unless the task needs it. Use `workbench/tools/` scripts for audits and benchmarks.
* Never invent questions, options, answers or syllabus units; uncertain records stay exceptions (see the safety
  decisions in PROJECT_STATE.md section 3).
* Workbench code: `workbench/backend/` (branch `workbench-automation`). App data: `assets/subjects/` (branch `main`).
  Do not push to `main` or merge without the user's explicit OK.
