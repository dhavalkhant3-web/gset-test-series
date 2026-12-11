# GSET Workbench v1.14.9 — weak scans with a confirmed key (all subjects)

Run 0b711a62 (v1.14.8, with the syllabus PDF): 932 verified, 586 questions auto-mapped to the syllabus.
Not used at all: `dec2404.pdf` (Dec 2024 Paper-II, 100 questions). Its scan gives OCR confidence 52, below 60,
so its own cover did not count, and the file stayed UNIDENTIFIED.

New rule (any subject): a question paper whose own OCR is too weak is decided only when all of these hold:
* its answer key `<name> (1).pdf` is confirmed and states Paper-II or Paper-III;
* the filename names the same session and subject as that key;
* the filename has no "(n)" suffix.

The 90 % key-coverage gate still checks afterwards that paper and key belong together. Any mismatch stays an
exception.

Tests: tests/test_v1145_paper_conflict.py::test_weak_scan_with_confirmed_key_becomes_its_question_paper.
