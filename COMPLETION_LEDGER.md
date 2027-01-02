# Completion ledger

Updated 29 December 2026. Question-level records: `reports/audit/completion_ledger.jsonl`.

COMPLETED: done. VERIFIED: done and checked by a test or a source. PENDING: can continue. BLOCKED: needs something from outside. NEEDS HUMAN REVIEW: a person has to judge.

| Work | Status | Detail |
| --- | --- | --- |
| Integration of 33 subjects, PR #32 included | VERIFIED | 31,084 unique questions on `integration/final-31-subject-release` |
| `pubspec.yaml` and `syllabus_units.json` conflicts | COMPLETED | |
| Physical Sciences (38) and Chemical Sciences (34) wrong answers | VERIFIED | Compared with the official keys |
| Gujarati, Sanskrit, History and English empty or unscored answers | VERIFIED | Compared with the official keys |
| All answers that have an official key | VERIFIED | 30,948 of 30,948 |
| Mathematics without an official key | NEEDS HUMAN REVIEW | 136 investigated, not scored. `reports/MATHEMATICS_136_INVESTIGATION.md` |
| English text | VERIFIED | All 1,050 open questions compared with the official papers; record in `reports/audit/print_verification.json` |
| Law text | VERIFIED | All 1,300 questions (19 papers) compared with the official papers; 87 corrected, no answer changed. Printed Gujarati added for all 19 papers |
| Physical Education text | VERIFIED | All 1,300 questions (19 papers) compared with the official papers; 17 corrected, no answer changed |
| Chemistry text | COMPLETED | All 1,300 questions compared with the printed page, 242 corrected |
| Computer Science and Philosophy against the official papers and keys | COMPLETED | 1,998 answers agree; Gujarati spelling of 47 Philosophy questions set to the print |
| Visual Art, 14 questions | NEEDS HUMAN REVIEW | Text compared; official key in doubt |
| 14 unclear Law questions | NEEDS HUMAN REVIEW | Corrected from the printed page, still flagged |
| Public Administration flags | COMPLETED | 272 cleared on evidence, 28 kept |
| Second flag review | COMPLETED | 154 more cleared, with the reason for each in `reports/audit/flags_cleared.json` |
| Other review flags | NEEDS HUMAN REVIEW | 818 besides the 28 above, of which 370 are doubtful official keys |
| Syllabus units | NEEDS HUMAN REVIEW | 420 doubtful, 16 without a unit |
| Syllabus units read by Claude | NEEDS HUMAN REVIEW | 7,895; an expert has to confirm |
| Expert-review sheets | COMPLETED | 1,136 questions in `reports/expert_review/`, guide in `reports/EXPERT_REVIEW_GUIDE.md` |
| Outside the current syllabus | COMPLETED | 104 marked separately |
| Figures | VERIFIED | Fourteen Chemistry figures and one Psychology figure added; no broken links |
| Gujarati text | COMPLETED | None missing. Hindu Studies November 2023 is printed in English and Sanskrit only. A native reader should still sample the text |
| Three subjects without papers | BLOCKED | Hidden; official papers, keys and syllabus needed |
| App fixes | VERIFIED | 21 of 21 tests passed on commit `631b60ad` |
| Paper-reading tool | COMPLETED | `tool/paper_to_json.py`; drafts only |
| Paper-I unchanged, Paper-III kept out | VERIFIED | |
| Commit upload, new tests and new APK | VERIFIED | Debug APK 1.102.0 from [run 53296010595](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/53296010595) |
| Geography check, run 52220028853 | NEEDS HUMAN REVIEW | Belongs to PR #22, not to this branch. One bookkeeping field is unset there; see `reports/AUTOMATED_TEST_REPORT.md` |
| PR #22 daily updates | BLOCKED | Pushed by an outside tool from the owner's account |
| Phone test | NEEDS HUMAN REVIEW | Not done |
| Signed APK and AAB | BLOCKED | Not built. Signing secrets could not be checked |

## Subjects

| Code | Subject | Questions | No open item |
| --- | --- | --- | --- |
| 01 | Mathematical Sciences | 1,436 | 1,300 |
| 02 | Physical Sciences | 1,300 | 1,283 |
| 03 | Chemical Sciences | 1,300 | 1,292 |
| 04 | Life Sciences | 1,300 | 1,225 |
| 05 | Hindi | 1,300 | 433 |
| 06 | Gujarati | 1,300 | 1,179 |
| 07 | Sanskrit | 850 | 835 |
| 08 | History | 1,000 | 935 |
| 09 | Sociology | 1,300 | 1,154 |
| 10 | Economics | 1,300 | 1,180 |
| 11 | Political Science | 1,300 | 1,120 |
| 12 | English | 1,300 | 772 |
| 13 | Education | 1,300 | 1,224 |
| 14 | Psychology | 1,300 | 51 |
| 15 | Library & Information Science | 1,300 | 1,091 |
| 16 | Law | 1,300 | 0 |
| 17 | Commerce | 1,300 | 1,213 |
| 18 | Management | 800 | 0 |
| 20 | Earth Sciences | 600 | 543 |
| 21 | Physical Education | 1,300 | 0 |
| 23 | Home Science | 1,200 | 1,101 |
| 24 | Geography | 700 | 660 |
| 25 | Social Work | 600 | 581 |
| 26 | Environmental Sciences | 300 | 257 |
| 27 | Forensic Science | 300 | 202 |
| 28 | Hindu Studies | 300 | 240 |
| 29 | Indian Knowledge System | 300 | 262 |
| 30 | Music | 300 | 125 |
| 31 | Performing Art - Dance/Drama/Theatre | 300 | 232 |
| 32 | Public Administration | 300 | 272 |
| 33 | Visual Art | 300 | 239 |
