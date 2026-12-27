# Automated tests

Commit `7e4f7185`, [run 52085661798](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52085661798): analysis without issues, 21 of 21 app tests passed, 10 of 10 validators passed, debug APK built. All other checks on the commit passed too.

| Area | Checked by |
| --- | --- |
| 31 banks, 29,086 questions, unique IDs, registry counts, no Paper-III | question_banks_test, validate_all_banks |
| Key match for Mathematics, Physics, Chemistry; other subjects against the official site | validate_all_banks, verify_official_sources |
| Empty text or options, missing answers, invalid JSON, figure paths, unit references, Gujarati script, scanning noise | validate_all_banks |
| Paper-I: 20 papers, 1,070 questions | question_banks_test, validate_all_banks |
| Right, wrong and unscored answers; result; saved totals | quiz_flow_test |
| Worked answer never scored; no double scoring; no negative marking | quiz_flow_test |
| Mock test: skip, Previous, Next, submit | quiz_flow_test |
| Language button, English notice, passages, figures | quiz_flow_test |
| 31 subjects shown, 5 hidden, search, no match | subject_hub_test |
| Formulas | math_aware_text_test |

Negative marking is not configured in the app, so wrong answers cost nothing.

Not covered: a real phone, restart of the app, cloud sync, speed on slow phones.
