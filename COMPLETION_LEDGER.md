# Completion ledger

Updated 28 December 2026. Question-level records: `reports/audit/completion_ledger.jsonl`.

COMPLETED: done. VERIFIED: done and checked by a test or a source. PENDING: can continue. BLOCKED: needs something from outside. NEEDS HUMAN REVIEW: a person has to judge.

| Work | Status | Detail |
| --- | --- | --- |
| Integration of 31 subjects, PR #32 included | VERIFIED | 29,086 unique questions on `integration/final-31-subject-release` |
| `pubspec.yaml` and `syllabus_units.json` conflicts | COMPLETED | |
| Physical Sciences (38) and Chemical Sciences (34) wrong answers | VERIFIED | Compared with the official keys |
| Gujarati, Sanskrit, History and English empty or unscored answers | VERIFIED | Compared with the official keys |
| All answers that have an official key | VERIFIED | 28,950 of 28,950 |
| Mathematics without an official key | NEEDS HUMAN REVIEW | 136, not scored; worked answers labelled as not official |
| Law and Physical Education text | BLOCKED | 2,600 need a comparison with the print; official papers needed |
| English text | BLOCKED | 1,050 matched by machine only in part; same need |
| 14 unclear Law questions | NEEDS HUMAN REVIEW | Corrected from the printed page, still flagged |
| Public Administration flags | COMPLETED | 272 cleared on evidence, 28 kept |
| Other review flags | NEEDS HUMAN REVIEW | 955, of which 361 are doubtful official keys |
| Syllabus units | PENDING | 4,750 provisional, 16 without a unit |
| Syllabus units read by Claude | NEEDS HUMAN REVIEW | 1,585 |
| Outside the current syllabus | COMPLETED | 104 marked separately |
| Figures | VERIFIED | Six Chemistry figures and one Psychology figure added; no broken links |
| Gujarati text | BLOCKED | 3,994 missing; official papers needed |
| Five subjects without papers | BLOCKED | Hidden; official papers, keys and syllabus needed |
| App fixes | VERIFIED | Tests passed on commit `7e4f7185` |
| Paper-reading tool | COMPLETED | `tool/paper_to_json.py`; drafts only |
| Paper-I unchanged, Paper-III kept out | VERIFIED | |
| Commit upload, new tests and new APK | BLOCKED | GitHub refuses access until the account email is verified |
| PR #22 daily updates | BLOCKED | Pushed by an outside tool from the owner's account |
| Phone test | NEEDS HUMAN REVIEW | Not done |
| Signed APK and AAB | BLOCKED | Not built. Signing secrets could not be checked |

## Subjects

| Code | Subject | Questions | No open item |
| --- | --- | --- | --- |
| 01 | Mathematical Sciences | 1,436 | 1,300 |
| 02 | Physical Sciences | 1,300 | 1,283 |
| 03 | Chemical Sciences | 1,300 | 1,290 |
| 04 | Life Sciences | 1,300 | 1,224 |
| 05 | Hindi | 1,300 | 432 |
| 06 | Gujarati | 1,300 | 1,177 |
| 07 | Sanskrit | 850 | 832 |
| 08 | History | 1,000 | 858 |
| 09 | Sociology | 1,300 | 1,150 |
| 10 | Economics | 1,300 | 1,175 |
| 11 | Political Science | 1,300 | 1,114 |
| 12 | English | 1,300 | 133 |
| 13 | Education | 1,300 | 1,222 |
| 14 | Psychology | 1,300 | 51 |
| 15 | Library & Information Science | 1,300 | 1,090 |
| 16 | Law | 1,300 | 0 |
| 17 | Commerce | 1,300 | 1,207 |
| 18 | Management | 800 | 0 |
| 20 | Earth Sciences | 600 | 542 |
| 21 | Physical Education | 1,300 | 0 |
| 23 | Home Science | 1,200 | 1,099 |
| 24 | Geography | 700 | 0 |
| 25 | Social Work | 600 | 104 |
| 26 | Environmental Sciences | 300 | 257 |
| 27 | Forensic Science | 300 | 202 |
| 28 | Hindu Studies | 300 | 68 |
| 29 | Indian Knowledge System | 300 | 262 |
| 30 | Music | 300 | 66 |
| 31 | Performing Art - Dance/Drama/Theatre | 300 | 232 |
| 32 | Public Administration | 300 | 272 |
| 33 | Visual Art | 300 | 239 |
