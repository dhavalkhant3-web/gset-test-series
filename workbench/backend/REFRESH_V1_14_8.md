# GSET Workbench v1.14.8 — improvements reach the app (all subjects)

The user's goal: give only the official PDFs, and get everything (questions, answers, review, syllabus mapping)
done automatically, for every subject. An outside transcription is not needed.

What was missing: `export_to_app.bat` never wrote again a session that was already in the app. Better text,
syllabus units, or withdrawn answers therefore never reached the app for those sessions.

New: `gset_export_app.py --refresh`, which `export_to_app.bat` now always uses.
* A session that this workbench exported earlier (papers.json `source` = "GSET Workbench automatic processing …")
  is written again from the current verified data.
* A session from anywhere else is never touched.
* A workbench session is replaced only when the new export contains it again. It is never deleted, and nothing
  is duplicated.
* Replaced files are backed up first, as before.

Syllabus mapping: the workbench maps questions automatically (provisional) as soon as the subject's official
syllabus PDF is in the PDF folder. Without the syllabus PDF, questions stay "unmapped". Nothing is guessed.

Tests: tests/test_v114_app_export.py::test_refresh_rewrites_only_workbench_sessions.
