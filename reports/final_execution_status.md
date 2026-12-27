# Final execution status

27 December 2026 · branch `integration/final-31-subject-release` · [PR #33](https://github.com/dhavalkhant3-web/gset-test-series/pull/33) (draft) · `main` is unchanged at `5de284a8`.

One branch now holds 31 subjects and 29,086 Paper-II questions, and a combined debug APK builds from it. It is **not ready for release**: the phone test, signing and the review items below are open.

| Phase | Status | Evidence |
| --- | --- | --- |
| Backup and baseline | DONE | Branch started from 44d36876, which contains all of main (5de284a8) |
| Integrate PR #32 | DONE | 2 conflicts resolved keeping both sides; 26,486 + 2,600 = 29,086, no ID lost or repeated |
| Registry and bank reconciliation | DONE | tool/validate_all_banks.py passes for 31 banks |
| Confirmed defects | DONE | See Fixed below |
| Answers against official keys | DONE | 28,950 of 28,950; reports/official_source_check.json |
| Question text against official papers | REVIEW_REQUIRED | 19,868 of 21,600 compared questions matched by machine; 1,732 need a person |
| Syllabus mapping | REVIEW_REQUIRED | 6,335 provisional, 16 pending |
| Review flags | REVIEW_REQUIRED | 1,242 kept; none cleared without evidence |
| Gujarati text of bilingual papers | BLOCKED | Official papers must be readable by eye |
| Five subjects without banks | BLOCKED | No official papers supplied |
| CI and automated tests | DONE | 14 app tests and 10 validators pass |
| Combined debug APK | DONE | https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52069481499 |
| Real phone test | BLOCKED | WAITING FOR OWNER DEVICE TEST |
| Signed APK/AAB | BLOCKED | Needs phone test, your approval and 4 signing secrets |

## Debug APK

| Item | Value |
| --- | --- |
| Commit | `1af296f7b220af3501e3438a317385139c5a1957` |
| Run | [52069481499](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52069481499) |
| Artifact | [17960117679](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52069481499/artifacts/17960117679), 126 MB download, APK 204 MB |
| Version | 1.59.0+59 |
| SHA-256 | `e66117c275d6f78e9c3b5bbea0e9db1fbf90506158708f820de70d35beda06a0` |
| Expires | 2027-01-26 |

Commits after this one change only files in `reports/`.

## Fixed

| Defect | Where | Proof |
| --- | --- | --- |
| Mock tests always scored 0 (Paper-I and Paper-II) | `lib/main.dart` | `test/quiz_flow_test.dart` |
| Previous question's figure stayed after a jump | `lib/main.dart` | `test/quiz_flow_test.dart` |
| Shared passage vanished in Gujarati mode when only English exists | `lib/main.dart` | `test/quiz_flow_test.dart` |
| Mathematics Dec 2003 Q25, Q26, Q28, Q29 had wrong answers; the stored key file had the same errors | `mathematical_sciences/` | `reports/evidence/official_keys/dec0301-1.jpg` |
| 38 Physical and 34 Chemical answers wrong on `main` | Already right in the base branch | `tool/validate_all_banks.py` |
| 103 empty answers on `main` | Already right in the base branch; 2 official Z remain unscored | `test/quiz_flow_test.dart` |
| Repeated rows and Paper-III inside Physical Sciences on `main` | Already right in the base branch | `test/question_banks_test.dart` |
| 7 missing figures (Chemistry 6, Psychology 1) | `assets/images/` | Cropped from official papers and viewed |
| 14 Psychology questions wrongly marked as having a figure | `psychology/questions.json` | They are text tables |
| English text stored in Gujarati fields | Law, Physical Education (2,600) | Now blank, with a notice in the app |
| 69 Law questions without a unit | `law/questions.json` | Labour law, outside the current syllabus |
| Build re-imported Physical Sciences from OCR on every push to `main` | `.github/workflows/build_apk.yml` | Build is read-only |
| Scripts skipped TLS checks; `www.` host has a wrong certificate | `tool/` | Valid host, checks on |
| Indian Knowledge System validator demanded Gujarati in an English paper | `tools/` | Passes |
| Environmental Sciences second pass shown as 231/300 | `subjects.json` | PR #22 ledger lists all 300 |

## Limits

- `source_verified` is the project's own label. Only the answers were checked again for every question.
- The machine text check covers the English text of 25 subjects. Mathematical, Physical and Chemical Sciences, Hindi, Gujarati and Sanskrit were compared by answer only.
- Of the scanned old keys, 20 pages were also read in full by eye.
- Paper-I question data is unchanged. The scoring and figure fixes above also apply to Paper-I.

Per-subject numbers: `subject_verification_matrix.csv`. Open items: `blocked_items_and_required_sources.md`.
