# Expert review guide

One sheet per subject is in `reports/expert_review/`. Fill in only the last two columns: the decision, and the name with a source.

Rules: the official key stays the scored answer unless GSET itself corrects it. Do not choose a unit without the official syllabus. Leave a row empty if unsure.

"Units to sample" were read by Claude and look right. An expert only needs to confirm them; they are listed in `reports/audit/mapping_review.json`, not in the sheets.

| Code | Subject | Rows in sheet | Doubtful official keys | Other flags | Unit to choose | Units to sample |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | Mathematical Sciences | 212 | 76 | 136 | 0 | 0 |
| 02 | Physical Sciences | 21 | 18 | 3 | 0 | 0 |
| 03 | Chemical Sciences | 8 | 4 | 4 | 0 | 0 |
| 04 | Life Sciences | 30 | 9 | 0 | 21 | 0 |
| 05 | Hindi | 30 | 20 | 0 | 10 | 853 |
| 06 | Gujarati | 133 | 17 | 2 | 116 | 0 |
| 07 | Sanskrit | 19 | 18 | 1 | 0 | 0 |
| 08 | History | 54 | 28 | 4 | 24 | 0 |
| 09 | Sociology | 61 | 48 | 13 | 0 | 0 |
| 10 | Economics | 54 | 54 | 0 | 0 | 0 |
| 11 | Political Science | 27 | 14 | 13 | 0 | 0 |
| 12 | English | 50 | 25 | 8 | 17 | 483 |
| 13 | Education | 39 | 39 | 0 | 0 | 0 |
| 14 | Psychology | 96 | 62 | 19 | 15 | 1,226 |
| 15 | Library & Information Science | 44 | 44 | 0 | 0 | 0 |
| 16 | Law | 123 | 73 | 48 | 3 | 1,228 |
| 17 | Commerce | 37 | 31 | 6 | 0 | 0 |
| 18 | Management | 68 | 26 | 3 | 39 | 761 |
| 19 | Computer Science & Applications | 18 | 0 | 0 | 18 | 1,280 |
| 20 | Earth Sciences | 3 | 3 | 0 | 0 | 0 |
| 21 | Physical Education | 110 | 64 | 22 | 26 | 1,274 |
| 22 | Philosophy | 48 | 14 | 34 | 0 | 700 |
| 23 | Home Science | 57 | 53 | 4 | 0 | 0 |
| 24 | Geography | 54 | 37 | 17 | 0 | 0 |
| 25 | Social Work | 36 | 22 | 9 | 5 | 0 |
| 26 | Environmental Sciences | 14 | 10 | 1 | 3 | 0 |
| 27 | Forensic Science | 14 | 9 | 0 | 5 | 89 |
| 28 | Hindu Studies | 35 | 5 | 30 | 8 | 0 |
| 29 | Indian Knowledge System | 0 | 0 | 0 | 0 | 0 |
| 30 | Music | 153 | 0 | 153 | 137 | 1 |
| 31 | Performing Art - Dance/Drama/Theatre | 2 | 0 | 0 | 2 | 0 |
| 32 | Public Administration | 28 | 0 | 28 | 0 | 0 |
| 33 | Visual Art | 19 | 14 | 0 | 5 | 0 |
| | **Total** | **1,697** | **837** | **558** | **454** | **7,895** |

One row can count in two columns. Created by `tool/build_expert_review.py`.
