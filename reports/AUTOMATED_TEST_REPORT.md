# Automated tests

Commit `631b60ad`, [run 52291646511](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52291646511): analysis without issues, 21 of 21 app tests passed, 10 of 10 validators passed, debug APK built. All other checks on the commit passed too.

| Area | Checked by |
| --- | --- |
| 33 banks, 31,084 questions, unique IDs, registry counts, no Paper-III | question_banks_test, validate_all_banks |
| Key match for Mathematics, Physics, Chemistry; other subjects against the official site | validate_all_banks, verify_official_sources |
| Empty text or options, missing answers, invalid JSON, figure paths, unit references, Gujarati script, scanning noise, identical options, missing figures | validate_all_banks |
| Paper-I: 20 papers, 1,070 questions | question_banks_test, validate_all_banks |
| Right, wrong and unscored answers; result; saved totals | quiz_flow_test |
| Worked answer never scored; no double scoring; no negative marking | quiz_flow_test |
| Mock test: skip, Previous, Next, submit | quiz_flow_test |
| Language button, English notice, passages, figures | quiz_flow_test |
| 33 subjects shown, 3 hidden, search, no match | subject_hub_test |
| Formulas | math_aware_text_test |

## Geography check, run 52220028853

The failed run belongs to PR #22 (branch `app/import-updated-subject-banks-2026-11-10`, commit `daead1b8`), not to this branch. Its only error is "geography_dec2024: manifest answer-key parity is not verified": the field `answer_key_question_parity_verified` is `false` in the Geography `papers.json` of that branch. The December 2024 answers there match the official key, 100 of 100. On this branch all 700 Geography answers match. Nothing had to be changed here.

Negative marking is not configured in the app, so wrong answers cost nothing.

Not covered: a real phone, restart of the app, cloud sync, speed on slow phones.
