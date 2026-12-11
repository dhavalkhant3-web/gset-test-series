# GSET Workbench v1.14.10 — automatic syllabus mapping only from a completely read syllabus

Run 560658a5 (v1.14.9) gave 1020 verified questions. Every answer was checked: 834 Paper-II against the
transcription, the zip and the keys read by eye, and 186 Paper-III against the official keys. 0 wrong.

The syllabus mapping was wrong. Only 3 units were used: Ecological Principles 286, Developmental Biology 129 and
Inheritance Biology 22. CRISPR, AZT and penicillin questions landed in "Ecological Principles", and kidney and
urine questions landed in "Developmental Biology". The cause: only 3 of the 13 unit headings of the Life
Sciences syllabus were read. The text of the other units ran into those 3, so their words pulled questions in.

New rule, for every subject (`autonomous.syllabus_units_trustworthy`). A syllabus is used for automatic mapping
only when all of these hold:
* at least 5 units were read;
* the units are numbered 1..n without gaps (Roman numerals accepted);
* no unit holds more than 4 times the median text length of the units.

Otherwise:
* no question is mapped automatically;
* earlier automatic mappings of that subject are withdrawn (audit `syllabus_mapping_withdrawn`);
* the report says why.

Human mappings are never touched.

Still open: read the Life Sciences syllabus headings correctly. The official syllabus PDF is needed for that.
Tests: tests/test_v11410_syllabus_trust.py (the Hindi test syllabus now has 5 units).
