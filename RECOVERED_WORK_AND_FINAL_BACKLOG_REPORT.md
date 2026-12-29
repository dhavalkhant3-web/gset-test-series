# Recovered work and final backlog

Date: 29 December 2026. Branch `integration/final-31-subject-release`, draft PR #33. `main` was not changed. The audit was finished before any question was edited (commit `b01940ac`). The numbers below include the work done since.

**Done since the audit:** Gujarati text of 4,750 questions in 64 papers, copied from the recovered pages and, for Geography and six Physical Education papers, from the PDFs you sent: physical_education_jan02, physical_education_dec02, physical_education_dec03, physical_education_jy04, physical_education_jy06, physical_education_dec08, physical_education_oct10, physical_education_oct11, physical_education_sept13, physical_education_oct14, physical_education_sept16, physical_education_aug17, physical_education_sept18, geography_aug2017, geography_sep2016, geography_sep2018, geography_dec2021, geography_nov2022, geography_dec2024, geography_nov2025, geography_nov2023, physical_education_nov25, physical_education_dec24, physical_education_nov23, physical_education_nov22, physical_education_dec21, physical_education_dec19, law_dec02, law_dec03, law_jy04, law_jy06, law_dec08, law_oct10, law_oct11, law_sept13, law_oct14, law_sept16, law_aug17, law_sept18, law_dec19, law_dec21, law_nov22, law_nov23, law_dec24, law_nov25, history_dec03, history_dec08, history_aug17, history_jul06, history_dec02, history_jan02, history_jul04, history_dec19, history_dec21, history_nov22, history_nov23, history_dec24, history_nov25, history_sep16, social_work_dec2019, social_work_dec2021, social_work_nov2022, social_work_nov2023, social_work_dec2024.

**Spelling exactly as printed (29 December):** the Gujarati of Geography (700), Physical Education (1,300) and Law (1,300) was compared with the pages word by word. Earlier copying had tidied some spellings, such as રાજ્ય for the printed રાજય. They are back to the print. The list is in `reports/audit/gujarati_exact_spelling.json`.

## Main results

- The app data holds 31,084 questions in 33 subjects. 28,950 answers match the official final keys and none differs.
- No subject is COMPLETE under your rule. 33 are PARTIAL and 3 are BLOCKED because they have no papers. (Earlier versions of this report said 26 PARTIAL; that count was wrong, it was 31.)
- **New on 28 December, supplied by the owner:** Computer Science & Applications (1,298 questions, 19 papers), Philosophy (700 questions, 8 papers). They are in the app data. Their answers and text were not checked again against the official PDFs.
- No finished question work was lost. Nothing on the 45 other branches is missing from the app data, apart from translations that must not count as official.
- **Recovered:** page images of all 38 Law and Physical Education papers. 2,550 missing Gujarati texts could be copied from them; 0 are left. An earlier PDF list asked you for these papers by mistake.
- **New gap:** the 14 History papers are printed in English and Gujarati, but earlier reports treated History as English only. Its 1,000 Gujarati texts were missing; all were copied on 29 December from the 14 papers you sent. The true total was 4,844, not 3,844. Now 0.
- **PDFs still needed: 14**, not 57, plus all papers of the 3 blocked subjects.

## 1. Work successfully recovered

| What | Where it was | Use |
| --- | --- | --- |
| 928 page images covering all 2,600 Law and Physical Education questions, both languages | Work space, from the page check of 28 December | Gujarati copied; 0 left |
| Page image of Law December 2019 Q62 | Same place | Settles the doubt: the paper itself prints options A and D alike |
| Machine readings of the official papers and keys | Check runs of 27 December | Showed that History is bilingual |

The images are not in the repository. The list with a checksum for each image, and the page of each question, is in `reports/audit/recovered_page_images.json`.

Searched: every file and all 46 branches, the full commit history, stored build files, work folders and your uploads. There is no Paper-II PDF in any of them. The PDFs in the repository all belong to Paper-I.

One stored build file could not be opened from here: machine-read page data of Chemical Sciences December 2021 (`chemical-dec21-ocr-300dpi`, 14 MB, in GitHub Actions). It may contain pages of that paper, which the owner has since sent.

## 2. Work already integrated

- All 31,084 questions, 426 papers and the answers.
- Law Gujarati, all 1,300 questions from the saved pages, and all 600 of Social Work.
- Corrections from the page check of English, Law and Physical Education, and 101 Chemical Sciences corrections.
- 445 figures and page crops. Every file they name exists.

## 3. Completed but not integrated

| Item | Where | Decision |
| --- | --- | --- |
| Visual Art, Gujarati for 300 questions | PR #12 (12 of them also in PR #22) | Leave out. The file calls it a translation by an assistant, and the official papers are in English |
| Physical Sciences 95 and Mathematics 6 Gujarati texts | Older branches | Leave out. They have no official Gujarati source |
| Different syllabus units: Geography 6 papers, Social Work 5, Environmental Sciences 6, Forensic Science 5 | PR #22 | A subject expert decides |
| Different answers for 109 scored questions, nearly all in Mathematics, Physics and Chemistry | Older branches | Leave out. The answers in the app match the official keys |
| History Paper-III | Older branch | Leave out. It is not Paper-II |

## 4. Work genuinely pending

| Work | Questions | What it needs |
| --- | --- | --- |
| Compare Chemical Sciences text with the print | 743 | 14 PDFs, whole papers |
| Look at the page where the machine could not match the text | 1,242 | The page, by eye |
| Review flags | 931 | Mostly a subject expert |
| Syllabus units read by Claude | 7,895 | Expert confirms |
| Syllabus units doubtful or not set | 1,732 | Someone reads each question against the unit list; an expert decides the doubtful ones |
| Mathematics questions without an official key | 136 | An official key, if one exists |
| Phone test, signing, approval to merge | - | You |

## 5. PDFs already available

- Law: all 19 papers, as page images.
- Physical Education: all 19 papers with their final keys, received on 29 December. All 1,300 answers were compared again and match.
- English: page images of most papers. That check is finished.
- History: all 14 papers, received on 29 December.
- Chemical Sciences: July 2006, October 2011, August 2017, December 2021 and November 2023 with their keys, and Gujarati December 2003, received on 29 December.
- Hindu Studies November 2023 with its final key, received on 29 December. It is printed in English and Sanskrit only; no question has Gujarati. All 100 answers and texts were compared.
- Social Work: all 6 papers with their final keys, received on 29 December. All 600 answers were compared again and match.
- Geography: all 8 papers with their final keys, received on 28 December. All 700 answers were compared again and match.
- Paper-I: the PDFs in the repository.

Please do not send any of these.

## 6. PDFs genuinely missing

14 question papers. The exact file names are in `reports/PDFs_PENDING.md`.

| Order | Subject | Files | For |
| --- | --- | --- | --- |
| 1 | Chemical Sciences | 14 | All texts of the 14 papers that were not compared yet |

For Indian Culture (34), Yoga (35), Statistics (36): every Paper-II question paper, its final key and the syllabus.

## 7. Status and percentages by subject

"Fully verified" counts a question only if the answer matches the key, the text and options are confirmed, the Gujarati is present where the paper prints it, the syllabus unit is confirmed and no flag is open.

| Code | Subject | Questions | Answers match key | English text | Options | Gujarati | Figures present | Unit confirmed | Flags | PDFs missing | Fully verified | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | Mathematical Sciences | 1,436 | 1,300 | 1,436* | 1,436* | not printed | - | 1,436 | 136 | 0 | 90.5% | PARTIAL |
| 02 | Physical Sciences | 1,300 | 1,300 | 1,300* | 1,300* | not printed | 40 of 40 | 1,300 | 17 | 0 | 98.7% | PARTIAL |
| 03 | Chemical Sciences | 1,300 | 1,300 | 557 | 557 | not printed | 303 of 303 | 1,300 | 8 | 14 | 42.7% | PARTIAL |
| 04 | Life Sciences | 1,300 | 1,300 | 1,292 | 1,252 | not printed | - | 1,279 | 7 | 0 | 94.2% | PARTIAL |
| 05 | Hindi | 1,300 | 1,300 | 1,300* | 1,300* | not printed | - | 437 | 4 | 0 | 33.3% | PARTIAL |
| 06 | Gujarati | 1,300 | 1,300 | 1,300* | 1,300* | 1,300 of 1,300 | 40 of 40 | 1,184 | 5 | 0 | 90.7% | PARTIAL |
| 07 | Sanskrit | 850 | 850 | 850* | 850* | not printed | - | 850 | 15 | 0 | 98.2% | PARTIAL |
| 08 | History | 1,000 | 1,000 | 1,000 | 1,000 | 998 of 1,000 | - | 951 | 18 | 0 | 93.5% | PARTIAL |
| 09 | Sociology | 1,300 | 1,300 | 1,205 | 1,203 | 1,288 of 1,300 | 3 of 3 | 1,300 | 52 | 0 | 88.8% | PARTIAL |
| 10 | Economics | 1,300 | 1,300 | 1,234 | 1,216 | 1,300 of 1,300 | - | 1,300 | 37 | 0 | 90.8% | PARTIAL |
| 11 | Political Science | 1,300 | 1,300 | 1,152 | 1,145 | 1,297 of 1,300 | - | 1,300 | 27 | 0 | 86.2% | PARTIAL |
| 12 | English | 1,300 | 1,300 | 1,293 | 1,287 | not printed | - | 800 | 17 | 0 | 59.4% | PARTIAL |
| 13 | Education | 1,300 | 1,300 | 1,257 | 1,252 | 1,300 of 1,300 | - | 1,300 | 29 | 0 | 94.2% | PARTIAL |
| 14 | Psychology | 1,300 | 1,300 | 1,233 | 1,221 | 1,281 of 1,300 | 1 of 1 | 59 | 22 | 0 | 3.9% | PARTIAL |
| 15 | Library & Information Science | 1,300 | 1,300 | 1,129 | 1,116 | 1,300 of 1,300 | - | 1,300 | 29 | 0 | 83.9% | PARTIAL |
| 16 | Law | 1,300 | 1,300 | 1,300 | 1,300 | 1,293 of 1,300 | - | 0 | 95 | 0 | 0.0% | PARTIAL |
| 17 | Commerce | 1,300 | 1,300 | 1,239 | 1,231 | 1,295 of 1,300 | - | 1,294 | 14 | 0 | 93.3% | PARTIAL |
| 18 | Management | 800 | 800 | 777 | 758 | 50 of 50 | - | 0 | 3 | 0 | 0.0% | PARTIAL |
| 19 | Computer Science & Applications | 1,298 | 0 | 0 | 0 | not printed | 27 of 27 | 0 | 0 | 0 | 0.0% | PARTIAL |
| 20 | Earth Sciences | 600 | 600 | 575 | 546 | not printed | - | 600 | 3 | 0 | 90.5% | PARTIAL |
| 21 | Physical Education | 1,300 | 1,300 | 1,300 | 1,300 | 1,278 of 1,300 | - | 0 | 30 | 0 | 0.0% | PARTIAL |
| 22 | Philosophy | 700 | 0 | 0 | 0 | 668 of 700 | - | 0 | 35 | 0 | 0.0% | PARTIAL |
| 23 | Home Science | 1,200 | 1,200 | 1,151 | 1,146 | 1,199 of 1,200 | 1 of 1 | 1,200 | 47 | 0 | 91.8% | PARTIAL |
| 24 | Geography | 700 | 700 | 700 | 700 | 683 of 700 | - | 700 | 40 | 0 | 94.3% | PARTIAL |
| 25 | Social Work | 600 | 600 | 600 | 600 | 592 of 600 | - | 595 | 14 | 0 | 96.8% | PARTIAL |
| 26 | Environmental Sciences | 300 | 300 | 298 | 260 | not printed | - | 297 | 2 | 0 | 85.7% | PARTIAL |
| 27 | Forensic Science | 300 | 300 | 295 | 290 | not printed | - | 206 | 0 | 0 | 67.3% | PARTIAL |
| 28 | Hindu Studies | 300 | 300 | 288 | 269 | 82 of 100 | - | 292 | 30 | 0 | 80.0% | PARTIAL |
| 29 | Indian Knowledge System | 300 | 300 | 283 | 262 | not printed | - | 300 | 0 | 0 | 87.3% | PARTIAL |
| 30 | Music | 300 | 300 | 230 | 229 | 278 of 300 | - | 162 | 153 | 0 | 41.7% | PARTIAL |
| 31 | Performing Art - Dance/Drama/Theatre | 300 | 300 | 238 | 237 | 300 of 300 | - | 294 | 0 | 0 | 77.3% | PARTIAL |
| 32 | Public Administration | 300 | 300 | 290 | 288 | not printed | - | 300 | 28 | 0 | 90.7% | PARTIAL |
| 33 | Visual Art | 300 | 300 | 243 | 236 | not printed | 30 of 30 | 295 | 14 | 0 | 79.7% | PARTIAL |
| 34 | Indian Culture | 0 | - | - | - | - | - | - | - | All | 0% | BLOCKED |
| 35 | Yoga | 0 | - | - | - | - | - | - | - | All | 0% | BLOCKED |
| 36 | Statistics | 0 | - | - | - | - | - | - | - | All | 0% | BLOCKED |
|  | **Total** | 31,084 | 28,950 | 27,345 | 27,087 | 0 missing | 445 of 445 | 22,631 | 931 | 14 | 65.2% | 33 PARTIAL, 3 BLOCKED |

\* The files record these texts as checked against the paper, but the later machine check covered only the answers. For Hindi, Gujarati and Sanskrit the text column means the question in that language.

- Computer Science & Applications and Philosophy: the owner's files state that every answer matches the official final key. 0 is shown until that is checked here.
- Chemical Sciences: only the 557 questions compared with the printed page count as confirmed.
- The 136 questions without a matching answer are Mathematics questions that have no official key.
- "Figures present" means that the picture file exists. Whether each picture is the right one was checked for Chemical Sciences only.
- "Not printed" was measured on the papers of Life Sciences, English, Management (8 of 9), Earth Sciences, Environmental Sciences, Forensic Science, Indian Knowledge System, Public Administration and Visual Art. For Mathematics, Physical Sciences and Chemical Sciences it rests on the listed medium, English.
- Indian Knowledge System was called complete in earlier reports. It has no flag, but the machine could not match 38 of its texts, so it is PARTIAL here.

### Pending by subject

- **Mathematical Sciences (01):** 136 questions without a key.
- **Physical Sciences (02):** 14 doubtful keys; 3 print or scan problems.
- **Chemical Sciences (03):** compare 743 texts with the print; 4 doubtful keys; 4 Gujarati wordings to settle.
- **Life Sciences (04):** look at 48 unmatched texts on the page; 7 doubtful keys; 21 units doubtful or not set.
- **Hindi (05):** 4 doubtful keys; expert confirms 853 units; 10 units doubtful or not set.
- **Gujarati (06):** 3 doubtful keys; 2 print or scan problems; 116 units doubtful or not set.
- **Sanskrit (07):** 14 doubtful keys; 1 other notes.
- **History (08):** 14 doubtful keys; 2 Gujarati wordings to settle; 2 other notes; 24 units doubtful or not set; 25 outside the syllabus, keep or not.
- **Sociology (09):** look at 97 unmatched texts on the page; 39 doubtful keys; 12 Gujarati wordings to settle; 1 dropped questions with a note.
- **Economics (10):** look at 84 unmatched texts on the page; 37 doubtful keys.
- **Political Science (11):** look at 155 unmatched texts on the page; 14 doubtful keys; 3 Gujarati wordings to settle; 2 print or scan problems; 8 dated answers.
- **English (12):** look at 13 unmatched texts on the page; 9 doubtful keys; 8 print or scan problems; expert confirms 483 units; 17 units doubtful or not set.
- **Education (13):** look at 48 unmatched texts on the page; 29 doubtful keys.
- **Psychology (14):** look at 79 unmatched texts on the page; 3 doubtful keys; 19 Gujarati wordings to settle; expert confirms 1,226 units; 15 units doubtful or not set.
- **Library & Information Science (15):** look at 184 unmatched texts on the page; 29 doubtful keys.
- **Law (16):** 47 doubtful keys; 7 Gujarati wordings to settle; 14 print or scan problems; 27 other notes; expert confirms 1,228 units; 3 units doubtful or not set; 69 outside the syllabus, keep or not.
- **Commerce (17):** look at 69 unmatched texts on the page; 8 doubtful keys; 5 Gujarati wordings to settle; 1 other notes; 6 outside the syllabus, keep or not.
- **Management (18):** look at 42 unmatched texts on the page; 1 print or scan problems; 2 dated answers; expert confirms 761 units; 39 units doubtful or not set.
- **Computer Science & Applications (19):** compare 1,298 answers and texts with the official keys and papers (the owner's file says this was done); expert confirms 1,280 units; 18 units doubtful or not set.
- **Earth Sciences (20):** look at 54 unmatched texts on the page; 3 doubtful keys.
- **Physical Education (21):** 8 doubtful keys; 22 Gujarati wordings to settle; expert confirms 1,274 units; 26 units doubtful or not set.
- **Philosophy (22):** compare 700 answers and texts with the official keys and papers (the owner's file says this was done); 1 doubtful keys; 32 Gujarati wordings to settle; 2 print or scan problems; expert confirms 700 units.
- **Home Science (23):** look at 54 unmatched texts on the page; 44 doubtful keys; 1 Gujarati wordings to settle; 1 other notes; 1 dropped questions with a note.
- **Geography (24):** 23 doubtful keys; 17 Gujarati wordings to settle.
- **Social Work (25):** 6 doubtful keys; 8 Gujarati wordings to settle; 5 units doubtful or not set.
- **Environmental Sciences (26):** look at 40 unmatched texts on the page; 1 doubtful keys; 1 other notes; 3 units doubtful or not set.
- **Forensic Science (27):** look at 10 unmatched texts on the page; expert confirms 89 units; 5 units doubtful or not set.
- **Hindu Studies (28):** look at 31 unmatched texts on the page; 9 second content reviews; 18 Gujarati wordings to settle; 3 print or scan problems; 8 units doubtful or not set.
- **Indian Knowledge System (29):** look at 38 unmatched texts on the page.
- **Music (30):** look at 71 unmatched texts on the page; 126 second content reviews; 22 Gujarati wordings to settle; 5 print or scan problems; expert confirms 1 units; 137 units doubtful or not set.
- **Performing Art - Dance/Drama/Theatre (31):** look at 63 unmatched texts on the page; 2 units doubtful or not set; 4 outside the syllabus, keep or not.
- **Public Administration (32):** look at 12 unmatched texts on the page; 28 second content reviews.
- **Visual Art (33):** look at 50 unmatched texts on the page; 14 questions not marked as compared; 14 doubtful keys; 5 units doubtful or not set.

## 8. Next steps, in order

1. **Law Gujarati: done on 29 December.** All 1,300 questions, spelled as printed.
2. **When the PDFs arrive:** the 14 Chemical Sciences papers, November 2025 and December 2024 first.
3. **Unmatched texts, 1,242.** Needs the pages. English, Law and Physical Education are already done.
4. **Expert sheets** in `reports/expert_review/`: put the returned answers into the app.
5. **At the end:** all checks, one test APK, your phone test, signing, then your approval to merge.

Rebuild this file with `python3 tool/build_recovery_report.py`.
