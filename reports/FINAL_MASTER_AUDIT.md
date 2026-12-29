# Final master audit

28 December 2026 · branch `integration/final-31-subject-release` · [PR #33](https://github.com/dhavalkhant3-web/gset-test-series/pull/33), draft · `main` unchanged at `5de284a8`

**Not ready for public release.** The app builds and its tests pass. The phone test, the signed build and the content checks below are still open.

## Counts

| Item | Count |
| --- | --- |
| Subjects with questions | 31 |
| Paper-II questions | 31,084 |
| Answers that match the official key | 28,950 |
| No official key exists (not scored) | 136 |
| Not scored in total | 217 |
| Review flags | 931 |
| Questions with no open item at all | 21,001 |
| Marked as proofread against the printed paper | 29,072 |
| Syllabus unit confirmed | 22,631 |
| Syllabus unit read by Claude, waiting for an expert | 7,895 |
| Syllabus unit provisional | 420 |
| Syllabus unit missing | 34 |
| Outside the current syllabus | 104 |
| Gujarati text missing | 0 |
| Paper-I questions (unchanged) | 1,070 |

## Changed in this round

- Mathematics: 136 questions without an official key are no longer scored. 130 worked answers are shown separately as "not official".
- The three subjects without papers are hidden. Their registry entries stay.
- Answering a question, jumping back and pressing Next allowed the same question to be scored twice. Fixed.
- A quick double tap on Submit could count twice. Fixed.
- Questions without an official answer no longer lower the accuracy shown in the app.
- Law, Physical Education and Management: 163 text corrections in 113 questions on 27 December, almost all scanning noise such as "None of these eee". No answer was changed.
- 14 unclear Law questions were compared with the printed paper; 10 were corrected and all stay flagged.
- 272 Public Administration flags were cleared on evidence (`audit/public_administration_flag_review.json`); 28 stay.
- 1,050 English, 1,300 Law and 1,300 Physical Education questions were compared with the official papers page by page. 10 English, 87 Law and 17 Physical Education questions were corrected without changing an answer, and the poem missing from five questions of September 2018 was added.
- 154 more flags were cleared with a recorded reason (`audit/flags_cleared.json`).
- Chemistry: 557 questions were compared with the printed page (319 with stored crops, the rest with five whole papers sent on 29 December). 101 were corrected, some with a wrong option. Two figures were moved to the right question and two wrong figures were removed (`audit/chemistry_crop_check.json`).
- 17 new flags: 9 questions that two official keys answer differently, and 8 that need a printed page.
- Syllabus units: 7,895 questions read in short form, 123 moved to a better unit.
- Tests: 21 app tests (14 before). The bank validator now also checks unscored Mathematics, unit references, Gujarati script, scanning noise and Paper-I.

## Records

- `audit/completion_ledger.jsonl`: one line for each question with an open item or a text correction
- `audit/completion_summary.json`: totals by subject
- `audit/mapping_review.json`, `audit/text_corrections.json`, `audit/text_match_classes.json`, `audit/gujarati_missing_sources.json`
- `official_source_check.json`: comparison with official papers and keys

## Open pull requests

None was closed or merged.

| Class | Pull requests | Reason |
| --- | --- | --- |
| Required | #33 | This branch |
| Required, already inside #33 | #32 | Law and Physical Education banks |
| Superseded | #29, #26, #24, #23, #20, #19, #18, #22 | The branch already holds equal or newer data. #22 also has a wrong answer: Social Work December 2024 Q31 is B there, the official key is A |
| Evidence only | #30, #28, #27, #21 | Audit notes, no app data needed |
| Stale | #17, #15, #14, #11, #10, #8, #7, #4, #3, #2 | Older work on a base that has moved on. #17 describes a no-regression policy worth reading |
| Conflicted, do not merge | #12 | Would remove 199,086 lines |

Also in conflict with `main`: #22, #19, #18, #15, #11, #10, #4, #3, #2.

Daily updates of #22: they are pushed from your own GitHub account by a tool outside this repository. No scheduled workflow in the repository makes them, so they must be stopped in that tool.
