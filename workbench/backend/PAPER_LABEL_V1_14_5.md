# GSET Workbench v1.14.5 — Paper-II / Paper-III label safety

## Found
Run 3a93421a exported 35 questions as **SEP2018 Paper-III**. They come from `sept1804.pdf`, which is
**Paper-II**: its cover, its page 3 and its key `sept1804 (1).pdf` ("FINAL ANSWER KEY FOR PAPER-II") all say so.
All 35 answers match that key. Only the label was wrong.

Cause: the filename has no paper number, and on the user's PC the cover was read by OCR as Paper-III. That one
reading was accepted, and the key's own text, which says Paper-II, was never compared with it.

## Fixed
* A question paper whose cover reading disagrees with what its answer key's own text says → **exception**
  ("not decided automatically"). If they agree, it is decided as before.
* An answer key whose own text disagrees with the paper of its question paper no longer takes over that paper.
  It becomes an exception.
* An earlier **automatic** decision with such a conflict is withdrawn at the start of the classification step:
  the file goes back to review, its questions are no longer exported, and the change is recorded in the audit log
  as `auto_classification_withdrawn`. Human decisions are never touched.

## For the user
After processing, `sept1804.pdf` will be listed as an exception. Mark it as **Paper-II** in the UI, or leave it as
an exception. Nothing is guessed.

## Keys read by eye (2026-12-08)
* oct1004 key (Paper-II, 50): `CABDABCDBACDBACDBCDABCDADBCABDACABBCDBACCADBCACDBC` → OCT2010 P-II, 35 exported, 0 wrong.
* sept1804 key (Paper-II, 100): `CADCCDDABACACDDABBCDDCDDB DDBACDABDDDABABACCBABABBD BBBDDDCCAABCBDCBCAAABCCAC
  CCDACDBAABCDCDBCBDDACDCDB` → 35 exported, 0 wrong answers (wrong label, fixed above).

Tests: tests/test_v1145_paper_conflict.py.
