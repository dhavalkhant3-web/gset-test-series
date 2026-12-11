# GSET Workbench v1.14.7 — check an outside transcription against the official keys

The user received a Life Sciences Paper-II transcription (files_23.zip, 700 questions, all "single pass pending
review", syllabus mapping not done). Compared with the 488 questions both sources share in the app: 0 answer
differences, but the transcription's text is cleaner. For example, the app's OCR text of Nov 2022 Q44 is cut
off, and the options of Nov 2025 Q50 are garbled.

New: `check_transcription.bat` (`gset_check_transcription.py`). It works for **every subject and both papers**:
subject and paper are read from each record (`subject_code`, `paper_type`, or a `paper_id` such as `LIFE04-P2-…`
or `…-P3-…`), or are given with `--subject` / `--paper`. It does not change `data\`. A transcribed
question is accepted only if:
* the official key, read by this workbench (`Workbench.official_key_answers`, read-only), gives exactly one
  answer for that question number, and it is the same answer as in the transcription;
* the question is not flagged in the transcription, and it has a question text and four non-empty options;
* the workbench read a question with the same number from the official paper, and at least 50 % of that
  question's words appear in the transcribed text.

Everything else goes to `transcription_exceptions.json` with the reason. The accepted records
(`transcription_accepted.json`, app format) are merged into the app on the app branch only after the user's OK.

Tests: tests/test_v1147_transcription_check.py.

App (branch `claude/life-sciences-app-fix`): every subject that has Paper-III papers in papers.json and questions in
questions_paper_iii_archive.json gets Paper-II / Paper-III sections, like History. The Hindi archive is not listed in
papers.json and was kept out on purpose, so it stays hidden.
