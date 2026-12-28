# Expert review guide

One sheet per subject is in `reports/expert_review/`. Fill in only the last two columns: the decision, and the name with a source.

Rules: the official key stays the scored answer unless GSET itself corrects it. Do not choose a unit without the official syllabus. Leave a row empty if unsure.

"Units to sample" were read by Claude and look right. An expert only needs to confirm them; they are listed in `reports/audit/mapping_review.json`, not in the sheets.

| Code | Subject | Rows in sheet | Doubtful official keys | Other flags | Unit to choose | Units to sample |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | Mathematical Sciences | 136 | 0 | 136 | 0 | 0 |
| 02 | Physical Sciences | 17 | 14 | 3 | 0 | 0 |
| 03 | Chemical Sciences | 15 | 4 | 11 | 0 | 0 |
| 04 | Life Sciences | 28 | 7 | 0 | 21 | 0 |
| 05 | Hindi | 14 | 4 | 0 | 10 | 853 |
| 06 | Gujarati | 121 | 3 | 2 | 116 | 0 |
| 07 | Sanskrit | 15 | 14 | 1 | 0 | 0 |
| 08 | History | 40 | 14 | 2 | 24 | 0 |
| 09 | Sociology | 52 | 39 | 13 | 0 | 0 |
| 10 | Economics | 37 | 37 | 0 | 0 | 0 |
| 11 | Political Science | 27 | 14 | 13 | 0 | 0 |
| 12 | English | 34 | 9 | 8 | 17 | 483 |
| 13 | Education | 29 | 29 | 0 | 0 | 0 |
| 14 | Psychology | 37 | 3 | 19 | 15 | 1,226 |
| 15 | Library & Information Science | 29 | 29 | 0 | 0 | 0 |
| 16 | Law | 92 | 47 | 43 | 3 | 1,228 |
| 17 | Commerce | 14 | 8 | 6 | 0 | 0 |
| 18 | Management | 42 | 0 | 3 | 39 | 761 |
| 19 | Computer Science & Applications | 1,296 | 0 | 0 | 1,296 | 2 |
| 20 | Earth Sciences | 3 | 3 | 0 | 0 | 0 |
| 21 | Physical Education | 40 | 8 | 6 | 26 | 1,274 |
| 22 | Philosophy | 35 | 1 | 34 | 0 | 700 |
| 23 | Home Science | 47 | 44 | 3 | 0 | 0 |
| 24 | Geography | 23 | 23 | 0 | 0 | 0 |
| 25 | Social Work | 8 | 3 | 0 | 5 | 0 |
| 26 | Environmental Sciences | 5 | 1 | 1 | 3 | 0 |
| 27 | Forensic Science | 5 | 0 | 0 | 5 | 89 |
| 28 | Hindu Studies | 30 | 0 | 30 | 8 | 0 |
| 29 | Indian Knowledge System | 0 | 0 | 0 | 0 | 0 |
| 30 | Music | 153 | 0 | 153 | 137 | 1 |
| 31 | Performing Art - Dance/Drama/Theatre | 2 | 0 | 0 | 2 | 0 |
| 32 | Public Administration | 28 | 0 | 28 | 0 | 0 |
| 33 | Visual Art | 19 | 14 | 0 | 5 | 0 |
| | **Total** | **2,473** | **372** | **515** | **1,732** | **6,617** |

One row can count in two columns. Created by `tool/build_expert_review.py`.
