# GSET Workbench V1.14.4 — scanned keys: no wrong answer even when two readings make the same mistake

## Found in run 23748e40 (v1.14.3, 1021 exported)
`tools/compare_export.py`: Paper-II 748 exported, 0 wrong answers vs the transcription; the 5 records with
incomplete text are no longer exported. But Paper-III, checked against keys read by eye:
* Sept 2013 P-III **Q31 exported D, key says C**;
* Oct 2014 P-III **Q34 exported A (key B), Q36 exported A (key D)**.
Cause: on the user's PC (other Tesseract build) two readings of the scanned key lost the SAME row and could not
read the printed numbers after it, so both shifted the following answers the same way and "agreed".

## Fixes
1. **Bracketed answers** (`parse_key_table`): an answer is used only between two printed numbers that were read
   and whose row count fits; rows before a column's first / after its last readable number only when the next
   column's first readable number continues the count exactly.
2. **Stricter consensus** (`key_table_consensus`): if any reading gives another answer, at least three readings
   must agree and outnumber the others two to one (2 against 1 is no longer enough). Scanned keys always get
   four readings (300 dpi psm 6 / psm 4, 400 dpi psm 4 / psm 6; cached, so only the first run pays).
3. **Stale automatic answers removed** (`_drop_unsupported_key_answer`): an answer that came automatically from
   the key file but that the current reading no longer gives loses its automatic approval and is cleared
   (answer_history + audit log). Human-approved / human-edited answers never touched. So the wrong Q31/Q34/Q36
   of the existing `data` folder are corrected or withdrawn on the next run.

## Proof
* Property test with the 4 real readings of the Sept 2013 key: every row of every reading removed in TWO
  readings at once (also with the numbers after it unreadable) - 321 variants, consensus never wrong
  (on average 70 of 75 answers still found). Real readings: 71 of 75, 0 wrong.
* Pipeline on sept13p304 + key with a planted wrong approved answer: withdrawn and replaced by the key's answer.
* 365 tests passed, 0 skipped (Linux).
