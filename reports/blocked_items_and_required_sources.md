# Blocked items and what is needed

Updated 27 December 2026.

## 1. Documents or access

| Item | Questions | What is needed | Status |
| --- | --- | --- | --- |
| Social Work (25) Gujarati text: Dec 2019, Dec 2021, Nov 2022, Nov 2023, and Dec 2024 Q1-Q94 | 494 | Papers `dec1925`, `dec2125`, `nov2225`, `nov2325`, `dec2425` | BLOCKED |
| Geography (24) Gujarati text: all 8 papers, which are printed in both languages | 700 | Papers `sept1624`, `aug1724`, `sept1824`, `dec2124`, `nov2224`, `nov2324`, `dec2424`, `nov2524` | BLOCKED |
| Law (16) Gujarati text: all 19 papers | 1,300 | Papers ending in `16` | BLOCKED |
| Physical Education (21) Gujarati text: all 19 papers | 1,300 | Papers ending in `21` | BLOCKED |
| Hindu Studies (28), Nov 2023 and Dec 2024: is Gujarati printed? | 200 | Papers `nov2328`, `dec2428` | BLOCKED |
| Computer Science (19), Philosophy (22), Indian Culture (34), Yoga (35), Statistics (36) | none yet | Official papers, final keys and syllabus, or a decision to hide these subjects | BLOCKED |

All papers are at `https://gujaratset.ac.in/assets/papers/paperII/<session>/<file>.pdf`. The automated checks can read them, but transcribing Gujarati needs the pages to be read by eye. Either upload the PDFs, or allow the domain `gujaratset.ac.in` for Claude in Settings > Capabilities.

## 2. Expert decisions

| Item | Questions | Decision |
| --- | --- | --- |
| Mathematical Sciences (01): Q51 onward in six papers, 2002-2008 | 136 | No official answer exists. 130 have a worked, unofficial answer that is scored and flagged. Keep scoring, or make them unscored? |
| Review flags | 1,242 | 300 Public Administration, 212 Music, 79 Law; the rest are mostly notes on doubtful official keys |
| Provisional syllabus units | 6,335 | Largest: Physical Education 1,300, Psychology 1,241, Law 1,231, Hindi 863, Management 800, English 500 |
| Pending syllabus units | 16 | Music 14, Performing Arts 2 |
| Outside the current syllabus | 104 | Law 69 (labour law), History 25, Commerce 6, Performing Arts 4. Keep in practice or not? |
| Question text the machine check could not match | 1,732 | Listed in `official_source_check.json`. Most are matching tables and symbols |

## 3. Physical device

WAITING FOR OWNER DEVICE TEST. Use `release_test_checklist.md`.

## 4. Signing

Add these in GitHub: repository Settings > Secrets and variables > Actions > New repository secret. Never send the values in chat.

- `ANDROID_KEYSTORE_BASE64`
- `ANDROID_KEY_ALIAS`
- `ANDROID_KEY_PASSWORD`
- `ANDROID_STORE_PASSWORD`

Whether they already exist could not be checked.
