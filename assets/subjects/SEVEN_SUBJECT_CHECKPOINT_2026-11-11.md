# GSET Paper-II — Seven-subject checkpoint (2026-11-17, refreshed)

Repository: https://github.com/dhavalkhant3-web/gset-test-series
Branch: `app/import-updated-subject-banks-2026-11-10`
Pull request: https://github.com/dhavalkhant3-web/gset-test-series/pull/22
Status: Open; NOT MERGED. Do not modify unrelated subjects, Paper-I UI, Mathematical Sciences Code 01, or Code 28.

## Historical counts snapshot — 2026-11-16 (superseded by dated per-file audits below)

| Code | Subject | Active | Review-only present in JSON | Staged / not integrated | Not yet transcribed |
|---|---|---:|---:|---:|---:|
| 06 | Gujarati | 356 | 44 | 0 | 0 |
| 07 | Sanskrit | 192 | 108 | 550 | 0 |
| 08 | History | 50 | 0 | 0 | 0 |
| 24 | Geography | 198 | 2 | 0 | 500 |
| 25 | Social Work | 0 | 0 | 0 | 600 |
| 26 | Environmental Sciences | 300 | 0 | 0 | 0 |
| 27 | Forensic Science | 292 | 8 | 0 | 0 |
| **Total** | | **1,388** | **162** | **550** | **1,100** |

Expected question records across these seven subjects: 3,200. Canonical JSON now contains 1,214 active + 336 review-only = 1,550 records. A further 550 Sanskrit staging questions are not yet integrated, while 500 Geography and 600 Social Work questions remain untranscribed. These categories sum to 3,200. Review-only records are not counted as active app questions. Sanskrit's review queue contains 108 records; its 550 staging records remain outside both canonical JSON files.

**Latest live audit notes:** Gujarati 296 active / 104 review-only after promoting 94 records that already passed source, official-final-key, and official-syllabus checks; the remaining review queue has 56 source-unverified and 33 final-key-unverified records. History 50 active; Q46 and Q48 remain syllabus-mapping holds. Geography 198 active / 2 review-only; five other papers (500 questions) remain untranscribed. Social Work has 600 key-only staged entries and no question text. Environmental Sciences now has 187 active / 113 review-only after verified December 2024 Q1–Q7, Q9–Q19, Q21–Q27, Q34–Q79 and Q80–Q88 source batches. Forensic Science has 291 active / 9 review-only; all 300 answer-key entries are recorded, and its November 2025 source questions Q47 and Q59 remain review-only for syllabus placement.



**Count integrity note (17 November 2026):** The table above is retained as a historical snapshot. Current canonical files and several older checkpoint/manifest counters disagree (notably Sanskrit staging, Geography review records, and earlier Social Work counts). Do not use the old aggregate row as a live total; use the dated per-file updates below until a full seven-subject reconciliation is completed.

## Latest completed source work

### History Code 08 — September 2016
- All 50 questions visually checked against official PDF: https://gujaratset.ac.in/assets/papers/paperII/sept16/sept1608.pdf
- All 50 answer letters compared with official final/corrected key: https://gujaratset.ac.in/assets/anskey/paperII/sept16/sept1608.pdf
- 50 active, 0 source-review-pending; 48 syllabus mappings verified and 2 mappings pending (Q46, Q48).
- Q48's earlier answer conflict was corrected after the official final key was rechecked: Q48 = D, matching option D (Adam Smith). The prior A/conflict note is superseded.
- Syllabus mapping from official https://gujaratset.ac.in/assets/syllabus/08.pdf: 48 verified, 0 provisional, 2 pending (Q46 and Q48).

### Geography Code 24
- September 2016: 50/50 visually checked and official final-key matched; 50 active. Official syllabus mapping re-audit: 49 verified, 1 provisional (Q37). Q8 and Q26 verified as Unit X (transport networks).
- August 2017: 50/50 visually checked and official final-key matched; 50 active. Official syllabus mapping re-audit: 47 verified, 3 provisional (Q10, Q21, Q44). Q45 verified as Unit IV (environment/forest cover).
- Official sources: September 2016 question paper https://gujaratset.ac.in/assets/papers/paperII/sept16/sept1624.pdf and key https://gujaratset.ac.in/assets/anskey/paperII/sept16/sept1624.pdf; August 2017 question paper https://gujaratset.ac.in/assets/papers/paperII/aug17/aug1724.pdf and final key https://gujaratset.ac.in/assets/anskey/paperII/aug17/aug1724.pdf.
- Official Code 24 syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf
- Remaining Geography: November 2025 Q1–Q100 source-visual checked; seven records (Q8, Q10, Q23, Q26, Q51, Q62, Q68) remain review-only for mapping/key resolution. Five additional listed papers (500 questions) remain untranscribed.

- November 2025: Q1–Q10 visually checked against official printed pages 3–5. All ten English stems and four options match; Q8's two-column matching table was also checked. Final-key letters D, B, D, B, A, D, B, A, B, C match 10/10. Q1–Q7 and Q9 are active; Q9 maps explicitly to Unit VII (Geography of Federalism). Q8 and Q10 are source-verified but remain review-only pending syllabus-placement confirmation. Q38–Q100 remain source-visual pending. Official paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; final key: https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf.

### Other subjects
- Gujarati: live JSON contains 97 active / 303 review-only (400 total); 97 active records are source-verified and all 400 question-level syllabus mappings are recorded as verified.
- Sanskrit: live canonical JSON contains 153 active / 4 review-only present; 693 distinct staged records remain outside the canonical JSON and are not counted as present.
- Environmental Sciences: 87 active / 213 review-only; official syllabus mapping pending.
- Forensic Science: 213 active / 87 review-only; all 300 official final-key entries match. November 2023 is 100/100 source-verified; December 2024 is 100/100 source-verified with seven mapping holds; November 2025 is 20/100 source-verified (Q4–Q21), with 80 still awaiting source review. Official syllabus mapping: 127 verified, 172 provisional, 1 pending (November 2025 Q47 forensic-engineering scope).
- Social Work: 600 answer-key entries staged across six papers; no question text transcribed and no active questions.

## CI / merge safety
- PR #22 remains open and unmerged.
- Public Administration bank validation has been passing; it is not a combined Android build.
- Hindu Studies Code 28 Validation and Debug APK workflow still fails due to unrelated existing Code 28 metadata mismatches (actual provisional/pending mappings differ from metadata, paper-level mapping counts stale, registry source_verified/status mismatch). Do not alter Code 28 without authorization.
- Do not claim a new combined Debug APK PASS. No PR merge authorized.
- Keep all unverified records review-only. Official final keys are authoritative; if key conflicts with source question, preserve the key and flag for expert review.

## Next work
1. Geography: November 2025 Q1–Q100 source-visual verification is complete; five records remain review-only (Q8, Q10, Q23, Q26, Q62); Q51 and Q68 are mapped to Units VIII and V respectively. Five additional papers (500 questions) remain untranscribed.
2. Continue Gujarati and Sanskrit source verification and official syllabus mappings.
3. History: review only the two pending syllabus placements (Q46 and Q48); question text and final-key checks are complete.
4. Social Work: transcribe 600 questions from official question-paper PDFs; do not convert answer keys into fake question records.
5. Forensic Science: continue November 2025 source-page review from Q22 onward (80/100 remain). December 2024 has seven source-verified syllabus holds (Q20–Q22, Q25–Q26, Q33, Q59). Environmental Sciences: 87/300 questions are source-visual verified; obtain/review the official Code 26 syllabus before mapping.
6. Re-run subject validators and combined Debug APK only after the unrelated Code 28 CI blocker is resolved under explicit authorization.


## 2026-11-13 — Live seven-subject count reconciliation and Geography Q1–Q7 source batch
- Reconciled active and review-only counts directly from the seven subject JSON files at the pre-batch branch head. Before: 548 active, 1,552 review-only, 1,100 not transcribed. After this batch: 555 active, 1,545 review-only, 1,100 not transcribed. The corrected table above supersedes stale checkpoint counts for Gujarati, Sanskrit, and History.
- Geography Code 24 November 2025 Q1–Q7: visually checked English stems and all four English options against official PDF printed pages 3–4 (PDF page indexes 2–3). Final key D, B, D, B, A, D, B matches 7/7; session parity remains 100/100. No figures/tables occur in this range. Gujarati-side text was not populated in these English-only records.
- Official syllabus mappings: Q1 VI, Q2 V, Q3 VI, Q4 V, Q5 X, Q6 IV, Q7 VI. All seven promoted to active; Q8–Q100 remain review-only (93).
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- One attempt to render PDF page index 4 timed out; no verification beyond Q7 is claimed. No other subject, Paper-I, Code 01, Code 28, or Physical Sciences Code 02 changed. PR #22 remains unmerged; no CI/APK pass is claimed.


## 2026-11-14 — Geography Code 24 November 2025 Q8–Q10 source batch
- Before: Geography 107 active / 93 review-only / 500 not transcribed; seven-subject total 555 active / 1,545 review-only / 1,100 not transcribed.
- Official paper PDF page index 4 (printed page 5) rendered successfully. Q8–Q10 English stems and all four options were compared with the scan; Q8's date/event table was also visually checked.
- Official final key: Q8=A, Q9=B, Q10=C; all three match the canonical records. Session parity remains 100/100.
- Q9's placement is explicit in official Code 24 Unit VII (Geography of Federalism); promoted Q9 to active. Q8 and Q10 source-verified but retained review-only because their exact syllabus placement is not explicit; do not infer a unit.
- After: Geography 108 active / 92 review-only / 500 not transcribed; seven-subject total 556 active / 1,544 review-only / 1,100 not transcribed. Geography Nov 2025: 10/100 source-visually checked; 8 active; Q8/Q10 mapping review; Q11–Q100 source visual review pending.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not added. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI or APK success is claimed.


## 2026-11-15 — Geography Code 24 November 2025 Q11–Q18 source and syllabus batch
- Official question paper PDF indexes 5–6 (printed pages 6–7) visually checked. English stems and all four options for Q11–Q18 match the canonical transcriptions.
- Official final-key letters C, D, C, C, C, C, D, A independently match the eight records.
- Official Code 24 syllabus mappings verified: Q11 Unit VII (Cultural Ecology); Q12 Unit IV (Agenda 21); Q13 Unit VIII (Immanuel Kant); Q14 Unit II (Temperature); Q15 Unit VIII (Geographic Thought / man–environment traditions); Q16 Unit II (Thunderstorms); Q17 Unit VIII (regional vs. systematic dualism); Q18 Unit III (Warm and Cold Currents).
- Promoted Q11–Q18 from review-only to active. Geography now 116 transcribed records: 16 active and 84 review-only; 500 expected questions from five other papers remain not transcribed. In November 2025, Q1–Q18 are source-visually checked; Q1–Q7, Q9, Q11–Q18 active; Q8 and Q10 remain review-only pending mapping confirmation; Q38–Q100 remain source-visual pending.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q19–Q25 source batch
- Official PDF indexes 7–8 (printed pages 8–9) visually checked. English stems and all four options for Q19–Q25 match canonical transcriptions.
- Official final-key letters D, A, C, C, A, C, B match the canonical records and the registered November 2025 final-key table.
- Official syllabus mappings: Q19 Unit IX (remote sensing sensors); Q20 Unit III (ocean-floor relief); Q21 Unit IX (electromagnetic spectrum); Q22 Unit III (ocean salinity); Q23 Unit IX (GIS); Q24 Unit I (geomorphology/weathering); Q25 Unit IX (thematic maps and mapping organisations).
- Promoted Q19, Q20, Q21, Q22, Q24 and Q25 to active. Q23 is source-verified and mapped but remains review-only: official key A is preserved, although option B (Data acquisition) appears to fit digitization; expert review required. Geography now has 122 active and 78 review-only records; 500 expected questions remain untranscribed. November 2025 Q1–Q25 are visually checked; Q1–Q7, Q9, Q11–Q22 and Q24–Q25 active; Q8/Q10 remain mapping-review only; Q23 remains key-conflict review; Q38–Q100 remain source-visual pending.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q26–Q31 source batch
- Official PDF indexes 9–10 (printed pages 10–11) visually checked. English stems and all four options for Q26–Q31 match canonical transcriptions.
- Official final-key letters A, B, B, A, B, A match the registered official final-key table.
- Verified syllabus mappings: Q27 Unit X (Green Revolution/agriculture); Q28 Unit I (glacial geomorphology); Q29 Unit X (Indian physiographic regions); Q30 Unit I (geomorphic landforms); Q31 Unit X (Indian vegetation).
- Promoted Q27–Q31 to active. Q26 is source-verified and key-matched but remains review-only because the geological-period ordering is not explicitly scoped in the Code 24 syllabus. Geography now has 127 active and 73 review-only records; 500 expected questions remain untranscribed. November 2025 Q1–Q31 are visually checked; Q1–Q7, Q9, Q11–Q22, Q24–Q25 and Q27–Q31 active; Q8/Q10/Q26 mapping-review only; Q23 key-conflict review; Q38–Q100 source-visual pending.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q32–Q37 source batch
- Official PDF indexes 11–12 (printed pages 12–13) visually checked. English stems and all four options for Q32–Q37 match canonical transcriptions.
- Official final-key letters D, B, D, B, A, B match the registered official final-key table.
- Verified mappings: Q33 Unit V (fertility/mortality analysis); Q34 Unit V (rural settlements); Q35 Unit VI (agricultural systems of the world); Q36 Unit VII (social well-being and quality of life); Q37 Unit VI (A. Weber and industrial location theory).
- Promoted Q33–Q37 to active. Q32 is source-verified/key-matched but remains review-only pending a defensible syllabus placement for the coastal lagoon item. Geography now has 132 active and 68 review-only records; 500 expected questions remain untranscribed. November 2025 Q1–Q37 are visually checked; Q1–Q7, Q9, Q11–Q22, Q24–Q25, Q27–Q31 and Q33–Q37 active; Q8/Q10/Q26/Q32 mapping review; Q23 official-key/content conflict; Q38–Q100 visual review pending.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Canonical file and registry reconciliation
- Reconciled subject registry against current canonical JSON files for Codes 06, 07, 08, 24, 26 and 27. Corrected Code 08 and Code 24 loaded/review counts and refreshed their data_status descriptions.
- Sanskrit discrepancy found: questions.json has 130 records; questions_review_pending.json is empty; source_audit.json reports 720 pending and 33 review-required records, but none of the 130 question records has review_flag=true. The 720 records are not present in canonical JSON. Updated source audit and registry to make this a visible recovery blocker; did not fabricate or reconstruct missing question records.
- Current seven-subject totals: 580 active; 800 review-only records actually present in JSON; 720 Sanskrit review-only records reported but missing from JSON; 1,100 not transcribed (Geography 500, Social Work 600). PR #22 remains open/unmerged.


## 2026-11-15 — Geography Code 24 November 2025 Q38–Q45 source batch
- Official PDF indexes 13–14 (printed pages 14–15) visually checked. English stems and all four options for Q38–Q45 match canonical transcriptions.
- Official final-key letters D, C, C, C, D, A, A, C match the registered November 2025 final-key table.
- Verified syllabus mappings: Q38 Unit V (rural settlement patterns); Q39 Unit X (regional planning in India); Q40 Unit IV (Paris Agreement); Q41 Unit VII (Rimland Theory); Q42 Unit IV (water pollution/eutrophication); Q43 Unit VII (quality of life); Q44 Unit IV (environmental hazards); Q45 Unit VII (frontiers).
- Promoted all eight to active. Geography now has 140 active / 60 review-only out of 200 transcribed. November 2025 Q1–Q45 are source-visually checked; 40 are active and five earlier review-only items remain (Q8, Q10, Q23, Q26, Q32); Q46–Q100 remain source-visual pending. Five other Geography papers (500 questions) remain untranscribed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q46–Q51 source batch
- Official PDF indexes 15–16 (printed pages 16–17) visually checked. English stems and all options for Q46–Q51 match canonical transcriptions.
- Official final-key letters D, D, B, D, B, D match the registered November 2025 final-key table.
- Verified mappings: Q46 Unit IV (IPCC/international climate programmes); Q47 Unit VIII (Arab scholars); Q48 Unit II (atmospheric structure/temperature); Q49 Unit VIII (geographic thought and dualisms); Q50 Unit II (climatology/humidity).
- Promoted Q46–Q50 to active. Q51 is source-verified/key-matched but remains review-only pending an explicit syllabus placement for exploration/discovery. Geography now 145 active / 55 review-only; November 2025 Q1–Q51 visually checked, 45 active and six review-only items (Q8, Q10, Q23, Q26, Q32, Q51); Q52–Q100 remain visual-review pending. Five other Geography papers (500 questions) remain untranscribed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q52–Q59 source batch
- Official PDF indexes 17–18 (printed pages 18–19) visually checked. English stems/options and Q54's matching table/options match canonical transcriptions.
- Official final-key letters B, C, C, A, D, C, C, B match the registered November 2025 final-key table.
- Verified mappings: Q52 Unit II (Coriolis/pressure and winds); Q53 Unit IX (basin circularity ratio); Q55 Unit III (ocean circulation); Q56 Unit IX (GIS attribute data); Q57 Unit I (geomorphology/drainage); Q58 Unit IX (digital image processing); Q59 Unit I (slope development/Penck).
- Promoted Q52, Q53 and Q55–Q59 to active. Q54 is source-verified/key-matched but remains review-only because the island-origin classification has no unambiguous single-unit placement. Geography now 152 active / 48 review-only; November 2025 Q1–Q59 visually checked, 52 active and seven review-only items (Q8, Q10, Q23, Q26, Q32, Q51, Q54); Q60–Q100 remain visual-review pending. Five other Geography papers (500 questions) remain untranscribed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q60–Q65 source batch
- Official PDF indexes 19–20 (printed pages 20–21) visually checked. English stems and all four options for Q60–Q65 match canonical transcriptions.
- Official final-key letters B, D, B, A, C, C match the registered November 2025 final-key table.
- Verified mappings: Q60 Unit X (India/Tropic of Cancer); Q61 Unit I (earthquakes); Q63 Unit V (demographic transition); Q64 Unit V (Harris–Ullman urban model); Q65 Unit VI (WTO/world trade).
- Promoted Q60, Q61 and Q63–Q65 to active. Q62 is source-verified/key-matched but remains review-only pending explicit syllabus placement for nuclear power-station location. Geography now 157 active / 43 review-only; November 2025 Q1–Q65 visually checked, 57 active and eight review-only items (Q8, Q10, Q23, Q26, Q32, Q51, Q54, Q62); Q66–Q100 remain visual-review pending. Five other Geography papers (500 questions) remain untranscribed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q66–Q73 source batch
- Official PDF indexes 21–22 (printed pages 22–23) visually checked. English stems and all options for Q66–Q73 match canonical transcriptions.
- Official final-key letters D, D, D, D, A, D, D, C match the registered final-key table.
- Verified mappings: Q66 Unit IX (raster GIS data); Q67 Unit V (urban systems/population); Q69 Unit V (tribal distribution); Q70 Unit VI (primary economic activities); Q71 Unit II (climate change/greenhouse gases); Q72 Unit V (tribal population); Q73 Unit IV (ecosystem/trophic levels).
- Promoted Q66–Q67 and Q69–Q73 to active. Q68 is source-verified/key-matched but remains review-only pending explicit syllabus placement for Chandigarh's master plan. Geography now 164 active / 36 review-only; November 2025 Q1–Q73 visually checked, 64 active and nine review-only items (Q8, Q10, Q23, Q26, Q32, Q51, Q54, Q62, Q68); Q74–Q100 remain visual-review pending. Five other Geography papers (500 questions) remain untranscribed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q74–Q79 source batch
- Official PDF indexes 23–24 (printed pages 24–25) visually checked. English stems and all options for Q74–Q79 match canonical transcriptions.
- Official final-key letters A, D, C, D, D, A match the registered final-key table.
- Verified mappings: Q74 Unit VII (organic theory of state); Q75 Unit IV (Kyoto Protocol); Q76 Unit V (Toda tribe); Q77 Unit II (Köppen classification); Q78 Unit VIII (nature/scope and geographic traditions); Q79 Unit II (westerlies/pressure and winds).
- Promoted all six to active. Geography now 170 active / 30 review-only; November 2025 Q1–Q79 visually checked, 70 active and nine review-only items (Q8, Q10, Q23, Q26, Q32, Q51, Q54, Q62, Q68); Q80–Q100 remain visual-review pending. Five other Geography papers (500 questions) remain untranscribed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q80–Q85 source batch
- Official PDF indexes 25–26 (printed pages 26–27) visually checked. English stems/options and Q81's variable-gas matching table match canonical transcriptions.
- Official final-key letters D, A, A, C, B, B match the registered final-key table.
- Verified mappings: Q80 Unit VIII (scholarly contributions); Q81 Unit II (atmospheric composition); Q82 Unit IX (stream ordering/morphometry); Q83 Unit I (plate tectonics); Q84 Unit IX (PCA/cluster analysis); Q85 Unit III (ocean trenches).
- Promoted all six to active. Geography now 176 active / 24 review-only; November 2025 Q1–Q85 visually checked, 76 active and nine review-only items (Q8, Q10, Q23, Q26, Q32, Q51, Q54, Q62, Q68); Q86–Q100 remain visual-review pending. Five other Geography papers (500 questions) remain untranscribed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q86–Q93 source batch
- Official PDF indexes 27–28 (printed pages 28–29) visually checked. English stems/options and Q92's mineral-producer matching table match canonical transcriptions.
- Official final-key letters B, B, C, C, D, C, A, C match the registered final-key table.
- Verified mappings: Q86 Unit IX (remote-sensing platform); Q87 Unit I (graded river/fluvial equilibrium); Q88 Unit IX (regression); Q89 Unit I (dynamic equilibrium); Q90 Unit IX (GPS); Q91 Unit I (weathering); Q92 Unit X (Indian mineral producers); Q93 Unit X (Vindhyan mineral resources).
- Promoted all eight to active. Geography now 184 active / 16 review-only; November 2025 Q1–Q93 visually checked, 84 active and nine review-only items (Q8, Q10, Q23, Q26, Q32, Q51, Q54, Q62, Q68); Q94–Q100 remain visual-review pending. Five other Geography papers (500 questions) remain untranscribed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Geography Code 24 November 2025 Q94–Q100 source batch
- Official PDF indexes 29–30 (printed pages 30–31) visually checked. English stems/options and Q100's pass-to-state matching table match canonical transcriptions.
- Official final-key letters B, B, B, D, D, C, D match the registered final-key table.
- Verified mappings: Q94 Unit I (knickpoint/rejuvenation); Q95 Unit X (Gujarat Golden Corridor/industrial regions); Q96 Unit I (recumbent folding); Q97 Unit I (badland topography); Q98 Unit X (transport networks); Q99 Unit I (plate tectonics/vulcanicity); Q100 Unit X (Himalayan passes).
- Promoted all seven to active. Geography now 191 active / 9 review-only out of 200 transcribed; November 2025 Q1–Q100 source-visual review is complete. Nine review-only records remain for non-source gates: Q8, Q10, Q23, Q26, Q32, Q51, Q54, Q62 and Q68. Five other Geography papers (500 questions) remain untranscribed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf
- Gujarati-side text was not populated. No other subject, Code 01, Code 02, Code 28 or Paper-I changed. PR #22 remains open/unmerged. No CI/APK result is claimed for this PR branch.


## 2026-11-15 — Sanskrit 720-record review queue restored
- Recovered the original Library source `gset_sanskrit_07_consolidated_staging.json` (850 records, 850 unique IDs).
- Compared IDs against canonical active `questions.json`: 130 overlaps; restored the other 720 unique records to `questions_review_pending.json`.
- Restored queue integrity: 720 unique records, 687 `key_applied_pending_proofread`, 33 `review_required`; every record remains `source_verified=false` and `review_flag=true`.
- Preserved two official final-key Z/not-evaluated records (August 2017 Q22 and December 2019 Q94) with `official_answer=null` and `answer=Z`; did not invent option letters.
- Reconciled per-paper `papers.json`, `source_audit.json` and subject registry. Sanskrit is 130 active / 720 review-only, with all 850 unique records accounted for. Five keys-only sessions remain answer-entry metadata, not extra question text.
- Updated seven-subject totals: 639 active, 1,461 review-only present, zero missing from JSON, 1,100 not transcribed; expected total 3,200.


## 2026-11-15 — Sanskrit Code 07 November 2025 Q71–Q76 visual verification
- Official GSET Sanskrit November 2025 Paper-II printed page 12 (PDF zero-based page 11) visually checked against canonical transcription for Q71–Q76. All six stems and four-option sets match the scan.
- Official final-key letters B, B, C, C, D, A match the registered official final-key table. Q71–Q76 promoted from review-only to active; syllabus mapping remains pending.
- Sanskrit now 136 active / 714 review-only. November 2025 source visual verification is 37/100; Q70 and Q85–Q100 remain source-visual pending (other flagged/remaining ranges are recorded in source_audit.json). Seven-subject totals: 645 active, 1,455 review-only, zero missing, 1,100 not transcribed.


## 2026-11-15 — Sanskrit Code 07 November 2025 Q85–Q90 visual verification
- Official GSET Sanskrit November 2025 Paper-II printed page 14 (PDF zero-based page 13) visually checked against Q85–Q90.
- Official final-key letters C, A, C, A, B, C match the registered key table. Q86, Q87, Q89 and Q90 promoted active.
- Q85 remains review-only: source appears to read “चरितं” while canonical text reads “चरति”. Q88 remains review-only: source begins “वेदत्रयीपदार्थ...” while canonical text reads “वेदप्रतिदित...”. Both are source-verified/key-matched but require transcription correction confirmation.
- Sanskrit now 140 active / 710 review-only; November 2025 visual verification 43/100 (41 active; Q85/Q88 source-verified but review-only; 57 still awaiting source-page review). Seven-subject totals: 649 active, 1,451 review-only, zero missing, 1,100 not transcribed.


## 2026-11-15 — Sanskrit Code 07 November 2025 Q91–Q100 visual verification
- Official GSET Sanskrit November 2025 Paper-II printed page 14 (Q91–Q92) and printed page 15 (Q93–Q100) visually checked against the canonical queue.
- Official final-key letters C, D, D, A, C, A, D, B, B, A match the registered key table. Q92, Q95, Q96, Q98, Q99 and Q100 promoted active.
- Q91, Q93, Q94 and Q97 remain source-verified/key-matched but review-only because their current Devanagari transcription differs from the printed source; exact wording is documented in source_audit.json.
- Sanskrit now 146 active / 704 review-only; November 2025 visual verification 53/100 (47 active, six source-verified transcription-review items, 47 not yet visually checked). Seven-subject totals: 655 active, 1,445 review-only, zero missing, 1,100 not transcribed.


## 2026-11-15 — Sanskrit Code 07 official syllabus registration and mapping batch
- Retrieved and visually inspected the official GSET Code 07 syllabus PDF (7 pages); registered its ten official units in `assets/subjects/syllabus_units.json`.
- Mapped 18 November 2025 Sanskrit questions to explicit syllabus topics/texts: Q72 Unit VIII, Q74 Unit I, Q75 Unit VIII, Q76 Unit IX, Q78 Unit IX, Q80 Unit II, Q86 Unit III, Q88 Unit I, Q89 Unit IX, Q90 Unit X, Q91 Unit II, Q92 Unit VIII, Q93 Unit II, Q96 Unit IV, Q97 Unit VII, Q98 Unit VIII, Q99 Unit I and Q100 Unit VII.
- Q88, Q91, Q93 and Q97 remain review-only for source transcription discrepancies even though their topic-level syllabus units are now identified. 832 of 850 Sanskrit records remain unmapped; no speculative mapping was forced.
- Sanskrit counts unchanged: 146 active / 704 review-only. Seven-subject totals remain 655 active, 1,445 review-only, zero missing, 1,100 not transcribed.


## 2026-11-15 — Forensic Science Code 27 official syllabus mapping review
- Reviewed December 2024 Q50: “The study of insects in a forensic context to estimate the post-mortem interval is known as”. The official GSET Code 27 syllabus PDF, page 5, Unit X, explicitly includes “Forensic Entomology” and insects of forensic importance.
- Verified Q50's existing Unit 10 mapping. Stored answer B and official answer B were left unchanged. Changed only `syllabus_mapping_status` from provisional to `official_syllabus_content_reviewed`, with the official syllabus page/source recorded.
- Updated mapping audit: 1 verified, 298 provisional, 1 pending (November 2025 Q47 forensic-engineering scope). Q50 remains `source_verified=false` and `review_flag=true` because independent source-page visual verification is still pending; it remains review-only and is not activated.
- Official source: https://gujaratset.ac.in/assets/syllabus/27.pdf (page 5, Unit X). No other subject, Code 01, Code 02, Paper-I, or app UI changed. PR #22 remains open/unmerged; no CI/APK pass claimed.


## 2026-11-15 — Forensic Science Code 27 December 2024 Unit X mapping batch
- Verified Q48 (forensic autopsy) and Q49 (rigor mortis) against the official Code 27 syllabus, page 5, Unit X: post-mortem examination and post-mortem changes are explicitly listed. Q50 (forensic entomology) was verified in the preceding batch against the same Unit X.
- Changed only the syllabus mapping status/evidence fields for Q48 and Q49; answers and all source-review/activation fields were preserved. Q48, Q49 and Q50 remain review-only because independent second-pass source-page visual verification is pending.
- Updated aggregate mapping count to 3 verified, 296 provisional, 1 pending; Unit X distribution now 47. The unresolved forensic-engineering Q47 remains pending because no direct official unit placement is supported.
- Official source: https://gujaratset.ac.in/assets/syllabus/27.pdf, page 5. No other subject, Code 01, Code 02, Paper-I or app UI changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q43–Q50 verified and activated
- Visually checked official GSET PDF printed page 7 (Q43–Q45), page 8 (Q46–Q49), and page 9 (Q50); independently matched final answer key: Q43 A, Q44 A, Q45 C, Q46 B, Q47 A, Q48 C, Q49 D, Q50 B.
- Official syllabus mapping checked against Code 27 syllabus PDF page 5: Q43–Q45 -> Unit IX (forensic documents/handwriting); Q46–Q50 -> Unit X (forensic medicine, post-mortem examination and entomology). Eight records are active/source_verified with review_flag=false.
- Forensic Science Code 27 live canonical count: 92 active, 208 review-only; December 2024 has 8 source-verified/loaded questions. Mapping total: 8 verified, 291 provisional, 1 pending (November 2025 Q47 forensic-engineering scope). Subject-level source_verified remains false because the other records/sessions are not fully verified.
- Sanskrit Code 07: live review queue remains empty; 704 distinct staged records still missing from canonical review JSON. Do not claim recovered.
- Seven-subject totals: 663 active, 733 review-only present, 704 missing from canonical JSON (Sanskrit), 1,100 not transcribed (Geography 500; Social Work 600) = 3,200 expected.
- No other subject, Code 01, Code 02, Code 28, Paper-I, or app UI changed. PR #22 remains open/unmerged; no CI/APK pass claimed.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q35–Q50 verified
- Official GSET PDF printed page 7: Q35–Q42 visually checked; page 8: Q43–Q49; page 9: Q50. Official final-key answers matched: Q35 B, Q36 A, Q37 A, Q38 A, Q39 C, Q40 A, Q41 D, Q42 A, Q43 A, Q44 A, Q45 C, Q46 B, Q47 A, Q48 C, Q49 D, Q50 B.
- Source review now complete for December 2024 Q35–Q50 (16 questions); all 16 activated with source_verified=true and review_flag=false. Official syllabus content mapping verified for Q35–Q39 (Unit VIII), Q42–Q45 (Unit IX), Q46–Q50 (Unit X). Q40 and Q41 retain provisional mappings; they were source-verified, not mapped as verified.
- Forensic Science Code 27 live bank: 100 active, 200 review-only; all 100 December 2024 questions are now loaded, of which 16 have been visually verified. Subject remains source_verified=false because the other two sessions are not fully verified. Mapping totals: 14 verified, 285 provisional, 1 pending (November 2025 Q47 forensic-engineering scope).
- Sanskrit Code 07 queue is still empty; 704 distinct records from the 850-record Library staging source remain missing from canonical review JSON.
- Seven-subject totals: 671 active, 725 review-only present, 704 missing from canonical JSON (Sanskrit), 1,100 not transcribed (Geography 500; Social Work 600) = 3,200 expected.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI/APK pass claimed.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q35–Q50 verified
- Official GSET PDF printed page 7: Q35–Q42 visually checked; page 8: Q43–Q49; page 9: Q50. Official final-key answers matched: Q35 B, Q36 A, Q37 A, Q38 A, Q39 C, Q40 A, Q41 D, Q42 A, Q43 A, Q44 A, Q45 C, Q46 B, Q47 A, Q48 C, Q49 D, Q50 B.
- Source review complete for December 2024 Q35–Q50 (16 questions); all 16 activated with source_verified=true and review_flag=false. Official syllabus mapping verified for Q35–Q39 (Unit VIII), Q42–Q45 (Unit IX), Q46–Q50 (Unit X). Q40 and Q41 remain provisional mappings.
- Forensic Science Code 27 live bank: 100 active, 200 review-only; December 2024 has 16 source-verified questions. Mapping totals: 14 verified, 285 provisional, 1 pending (November 2025 Q47 forensic-engineering scope).
- Sanskrit Code 07 queue remains empty; 704 distinct staged records are missing from canonical review JSON.
- Seven-subject totals: 671 active, 725 review-only present, 704 missing from canonical JSON, 1,100 not transcribed = 3,200 expected.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI/APK pass claimed.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q51–Q57 source batch
- Before: Forensic Science 100 active / 200 review-only; December 2024 Q35–Q50 source-verified (16/100). Seven-subject totals: 671 active, 725 review-only present, 704 Sanskrit records missing from canonical JSON, 1,100 not transcribed.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf. Printed page 9 (PDF page index 8) visually checked for Q51–Q57. All seven stems and all four options match the canonical transcription; no figure or table occurs in this range.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf. Q51–Q57 letters D, A, D, D, A, A, C match all seven stored answers. No answer values changed.
- Official Code 27 syllabus: https://gujaratset.ac.in/assets/syllabus/27.pdf, page 5. Verified mappings: Q51 Unit X; Q52 Unit V; Q53 Unit X; Q54 Unit I; Q55 Unit III; Q56 Unit X; Q57 Unit X.
- After: Forensic Science 107 active / 193 review-only; December 2024 Q35–Q57 source-verified (23/100), 77 remain review-only in that session. Mapping totals: 21 verified, 278 provisional, 1 pending. Seven-subject totals: 678 active, 718 review-only present, 704 Sanskrit records missing from canonical JSON, 1,100 not transcribed = 3,200 expected.
- Next batch: Forensic Science Code 27 December 2024 Q58–Q64 (printed page 10), subject to the same official-source/key/syllabus checks. No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q58–Q64 source verification
- Official GSET question-paper printed page 10 (PDF page index 9) visually checked. All seven stems and all four options match the canonical transcription; no figure/table occurs in this range.
- Official final-key letters A, A, C, D, D, D, C match Q58–Q64 exactly. No answer values changed.
- Official Code 27 syllabus checked: Q58 Unit X (human dentition/individual identification); Q60 Unit X (post-mortem and individual identification); Q61 Unit IV (toxicology); Q62 Unit VIII (fingerprints); Q63 Unit IX (questioned documents); Q64 Unit III (blood/body fluids/serology). Q59 source/key verified but retained review-only because the rape-kit topic overlaps sexual-offence evidence and medicolegal treatment in Units I and X.
- Forensic Science Code 27: 107 -> 113 active; 193 -> 187 review-only. December 2024 source-verified/activated count 23 -> 29; 71 remain review-only in that session. Mapping totals: 21 -> 27 verified, 278 -> 272 provisional, 1 pending.
- Seven-subject totals: 678 -> 684 active; 718 -> 712 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next Forensic Science batch: December 2024 Q65–Q71.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q65–Q71 source verification
- Official GSET question-paper printed page 11 (PDF page index 10) visually checked. All seven stems and all four options match the canonical transcription; no figure/table occurs in this range.
- Official final-key letters A, C, C, D, C, A, A match Q65–Q71 exactly. No answer values changed.
- Official Code 27 syllabus page 5 mappings verified: Q65 Unit X (gunshot wounds); Q66–Q70 Unit IV (forensic toxicology); Q71 Unit V (ballistics/trajectory). All seven records moved from review-only to active.
- Forensic Science Code 27: 113 -> 120 active; 187 -> 180 review-only. December 2024 source-verified/activated count 29 -> 36; 64 remain review-only in that session. Mapping totals: 27 -> 34 verified, 272 provisional, 1 pending.
- Seven-subject totals: 684 -> 691 active; 712 -> 705 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next Forensic Science batch: December 2024 Q72–Q78.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q72–Q76 source verification
- Official GSET question-paper printed page 12 (PDF page index 11) visually checked. All five stems and all four options match the canonical transcription; no figure/table occurs in this range.
- Official final-key letters B, C, A, D, C match Q72–Q76 exactly. No answer values changed.
- Official Code 27 syllabus page 3, Unit V, explicitly covers firearms, ammunition, ballistics and propellant concepts. All five records moved from review-only to active with Unit V mapping.
- Forensic Science Code 27: 120 -> 125 active; 180 -> 175 review-only. December 2024 source-verified/activated count 36 -> 41; 59 remain review-only in that session. Mapping totals: 34 -> 39 verified, 272 provisional, 1 pending.
- Seven-subject totals: 691 -> 696 active; 705 -> 700 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next Forensic Science batch: December 2024 Q77–Q83.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q77–Q85 source verification
- Official GSET question-paper printed page 13 (PDF page index 12) visually checked. All nine stems and all four options match the canonical transcription; no figure/table occurs in this range.
- Official final-key letters B, A, C, A, B, B, A, A, D match Q77–Q85 exactly. No answer values changed.
- Official Code 27 syllabus page 5 mappings verified: Q77–Q78 Unit V (ballistics/firearms); Q79 Unit I (forensic laboratory organization); Q80 Unit X (human dentition); Q81–Q85 Unit VII (hair/fibres/pollens/diatoms). All nine records moved from review-only to active.
- Forensic Science Code 27: 125 -> 134 active; 175 -> 166 review-only. December 2024 source-verified/activated count 41 -> 50; 50 remain review-only in that session. Mapping totals: 39 -> 48 verified, 272 provisional, 1 pending.
- Seven-subject totals: 696 -> 705 active; 700 -> 691 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next Forensic Science batch: December 2024 Q86–Q92.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q86–Q92 source verification
- Official GSET question-paper printed page 14 (PDF page index 13) visually checked. All seven stems and all four options match the canonical transcription; no figure/table occurs in this range.
- Official final-key letters B, D, C, C, B, A, D match Q86–Q92 exactly. No answer values changed.
- Official Code 27 syllabus page 5 mappings verified: Q86 Unit III (wildlife forensics); Q87–Q88 and Q90–Q92 Unit V (firearms/ballistics); Q89 Unit II (comparison microscopy). All seven records moved from review-only to active.
- Forensic Science Code 27: 134 -> 141 active; 166 -> 159 review-only. December 2024 source-verified/activated count 50 -> 57; 43 remain review-only in that session. Mapping totals: 48 -> 55 verified, 272 provisional, 1 pending.
- Seven-subject totals: 714 -> 721 active; 682 -> 675 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next Forensic Science batch: November 2023 review or December 2024 Q93–Q100.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q93–Q100 source verification
- Official GSET question-paper printed page 15 (PDF page index 14) visually checked. All eight stems and all four options match the canonical transcription; no figure/table occurs in this range.
- Official final-key letters D, B, B, B, B, D, B, B match Q93–Q100 exactly. No answer values changed.
- Official Code 27 syllabus page 5 mappings verified: Q93 Unit V (ballistics/air resistance); Q94–Q97 Unit VII (computer forensics/digital evidence); Q98–Q100 Unit IX (paper, fibres and questioned documents). All eight records moved from review-only to active.
- Forensic Science Code 27: 141 -> 149 active; 159 -> 151 review-only. December 2024 source-verified/activated count 57 -> 65; 35 remain review-only in that session. All Q35–Q100 are now source-page visually checked; Q59 remains review-only for syllabus-unit ambiguity. Mapping totals: 55 -> 63 verified, 272 provisional, 1 pending.
- Seven-subject totals: 721 -> 729 active; 675 -> 667 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next work: review December 2024 Q1–Q34 and continue the other two Forensic Science sessions.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q1–Q8 source verification
- Official GSET question-paper printed page 3 (PDF page index 2) visually checked. All eight stems and all four options match the canonical transcription; no figure/table occurs in this range.
- Official final-key letters B, B, A, A, A, B, B, A match Q1–Q8 exactly. No answer values changed.
- Official Code 27 syllabus page 5 mappings verified: Q1–Q2 Unit V (firearms/ballistics); Q3 and Q5–Q8 Unit II (microscopy/instrumental methods); Q4 Unit I (brain fingerprinting/brain mapping). All eight records moved from review-only to active.
- Printed source wording “Ocular lance” (Q6) and “Abbey Condensers” (Q5) was retained exactly; no silent editorial correction.
- Forensic Science Code 27: 149 -> 157 active; 151 -> 143 review-only. December 2024 source-verified/activated count 65 -> 73; 27 remain review-only in that session (Q9–Q34 and Q59). Mapping totals: 63 -> 71 verified, 272 provisional, 1 pending.
- Seven-subject totals: 729 -> 737 active; 667 -> 659 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next Forensic Science batch: December 2024 Q9–Q16.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q9–Q16 source verification
- Official GSET question-paper printed page 4 (PDF page index 3) visually checked. All eight stems and all four options match the canonical transcription; no figure/table occurs in this range.
- Official final-key letters A, C, B, B, B, A, B, C match Q9–Q16 exactly. No answer values changed.
- Official Code 27 syllabus page 5 mappings verified: Q9 Unit VIII (fingerprint methods); Q10–Q11 Unit V (primer charge and rifled firearms); Q12 Unit I (lie detection/polygraphy); Q13–Q16 Unit III (DNA structure, profiling and extraction). Q16 was corrected from the earlier provisional Unit IV to Unit III based on the explicit DNA extraction coverage in Unit III.
- All eight records moved from review-only to active. Forensic Science Code 27: 157 -> 165 active; 143 -> 135 review-only. December 2024 source-verified count 74 -> 82; Q17–Q34 remain pending source review (18 questions), while Q59 remains review-only for syllabus ambiguity. Mapping totals: 71 -> 79 verified, 272 provisional, 1 pending.
- Seven-subject totals: 737 -> 745 active; 659 -> 651 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next Forensic Science batch: December 2024 Q17–Q24.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q17–Q24 source verification
- Official GSET question-paper printed pages 4–5 (PDF page indexes 3–4) visually checked. All eight stems and all four options match canonical transcription; no figures/tables in this range.
- Official final-key letters B, A, A, A, B, C, D, D match Q17–Q24 exactly. No answer values changed.
- Q17–Q19 and Q23–Q24 moved to active with explicit Unit III DNA/profiling mapping. Q20 (bacterial RNA polymerase sigma factor), Q21 (lac operon) and Q22 (purine metabolism) are source/key verified but remain review-only: these exact topics are not explicitly listed in the official Code 27 syllabus, so no forced mapping was applied.
- Forensic Science Code 27: 165 -> 170 active; 135 -> 130 review-only. December 2024 source-verified count 82 -> 90; Q20–Q22 and Q59 are source/key checked but retained review-only; Q25–Q34 (10 questions) remain source-review pending. Mapping totals: 79 -> 84 verified, 275 provisional, 1 pending.
- Seven-subject totals: 745 -> 750 active; 651 -> 646 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next Forensic Science batch: December 2024 Q25–Q34.


## 2026-11-15 — Forensic Science Code 27 December 2024 Q25–Q34 source verification
- Official GSET question-paper printed pages 5–6 (PDF page indexes 4–5) visually checked. All ten stems and all four options match canonical transcription; no figures/tables in this range.
- Official final-key letters D, B, A, B, D, D, A, D, A, D match Q25–Q34 exactly. No answer values changed.
- Q27–Q32 activated with official Unit III DNA/genetic-marker/profiling mapping; Q34 activated with Unit VIII fingerprint-development mapping (vacuum metal deposition). Q25 (epistasis), Q26 (protein tertiary structure) and Q33 (DMORT) source/key verified but remain review-only because exact topics are not explicitly listed in the official syllabus.
- Forensic Science Code 27: 170 -> 177 active; 130 -> 123 review-only. December 2024: all 100 questions now source-page checked; 93 active and seven retained review-only for syllabus resolution (Q20–Q22, Q25–Q26, Q33, Q59). Mapping totals: 84 -> 91 verified, 278 provisional, 1 pending.
- Seven-subject totals: 750 -> 757 active; 646 -> 639 review-only present; 704 Sanskrit records remain missing from canonical review JSON; 1,100 questions remain untranscribed (Geography 500; Social Work 600). Expected total 3,200.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed. Next work: resolve seven December 2024 syllabus holds and visually review November 2023 / November 2025 sessions.


## 2026-11-15 — Forensic Science Code 27 November 2023 Q82–Q100 source verification
- Official GSET November 2023 question paper printed pages 13–15 (PDF page indexes 12–14) visually checked. All 19 stems and all four options match the canonical transcription; no figures/tables in this range.
- Official November 2023 final-key letters Q82–Q100: B, D, D, B, A, A, C, B, B, B, C, D, C, B, C, B, A, A, A; all 19 match stored answers. No answer values changed.
- Official Code 27 syllabus checked: Q82 Unit II; Q83 Unit V; Q84 Unit VII; Q85 Unit VIII; Q86–Q88 Unit VII; Q89–Q90 Unit X; Q91 Unit VII; Q92 Unit I; Q93 Unit VI; Q94 Unit III; Q95 Unit VII; Q96 Unit V; Q97 Unit IV; Q98 Unit III; Q99 Unit VI; Q100 Unit IV. All 19 moved from review-only to active.
- November 2023 now 100/100 source-page verified and final-key matched; 100 active, zero pending. Forensic Science total: 196 active / 104 review-only. Remaining review-only: December 2024 Q20–Q22, Q25–Q26, Q33, Q59 (7); November 2025 Q4–Q100 except the three already active (97).
- Question-level syllabus mapping: 110 reviewed, 189 provisional, 1 pending. PR #22 remains open/unmerged. No CI or Combined APK pass claimed. No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed.


## 2026-11-15 — Forensic Science Code 27 November 2025 Q4–Q7 and Q9–Q10 source verification
- Official GSET November 2025 question paper printed page 3 (PDF page index 2) visually checked. All six stems and all four options match canonical transcription. Q8 was already active and visually checked in an earlier batch.
- Official November 2025 final-key letters Q4 A, Q5 B, Q6 A, Q7 B, Q9 C, Q10 C match all six stored answers. No answer values changed.
- Official Code 27 syllabus mappings: Q4 Unit IV (chemical examination of tissues/viscera); Q5 Unit VI (fire/arson and accelerants); Q6–Q7 Unit IV (pesticides and metallic poisons); Q9–Q10 Unit IV (trap-case chemicals and drugs of abuse). All six moved to active.
- November 2025 now 9 active / 91 awaiting source review. Forensic Science total: 202 active / 98 review-only. December 2024 holds remain seven (Q20–Q22, Q25–Q26, Q33, Q59); November 2025 remaining review queue 91.
- Question-level syllabus mapping: 116 reviewed, 183 provisional, 1 pending. PR #22 remains open/unmerged. No CI or Combined APK pass claimed. No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed.


## 2026-11-15 — Geography Code 24 November 2025 Q32 official syllabus mapping closure
- Rechecked the already source-verified Q32 record against official GSET Code 24 syllabus PDF. The question identifies Pulicat Lake as a lagoon enclosed by a spit; official Unit I is Geomorphology and explicitly includes landform occurrence. This is a direct geomorphic landform match, so Q32 is mapped to Unit I.
- Official question-paper printed page 12 and official November 2025 final answer key independently confirm the stem/options and answer D. No answer or source wording changed.
- Promoted Q32 from review-only to active. Geography now 192 active / 8 review-only across 200 transcribed questions; November 2025 has 92 active / 8 review-only, 100/100 source visual checks, 100/100 final-key parity, and 93 verified / 7 provisional syllabus mappings. The eight review-only records are Q8, Q10, Q23, Q26, Q51, Q54, Q62 and Q68.
- Updated canonical questions, review queue, source audits, paper manifest and subject registry. Five additional Geography papers (500 questions) and Social Work (600 questions) remain untranscribed. No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf.


## 2026-11-15 — Geography Code 24 November 2025 Q54 official syllabus mapping closure
- Rechecked the source-verified Q54 island-origin matching item against official GSET Code 24 syllabus. It tests geomorphic origin/classification (offshore, coral and volcanic islands), which falls directly under Unit I Geomorphology and landform occurrence.
- Official question-paper printed page 18 and final answer key confirm the matching set and answer C. No stem, option or answer was changed.
- Promoted Q54 from review-only to active. Geography now 193 active / 7 review-only across 200 transcribed questions; November 2025 has 93 active / 7 review-only, 100/100 source visual checks, 100/100 final-key parity, and 94 verified / 6 provisional syllabus mappings. Remaining review-only: Q8, Q10, Q23, Q26, Q51, Q62 and Q68.
- Updated canonical questions, review queue, source audits, paper manifest and subject registry. No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2524.pdf ; https://gujaratset.ac.in/assets/syllabus/24.pdf.


## 2026-11-15 — Forensic Science Code 27 November 2025 Q11–Q21 source and syllabus verification
- Official GSET November 2025 Forensic Science Paper-II printed page 4 (PDF page index 3) visually checked. All 11 question stems and four-option sets match the canonical transcriptions.
- Official final-key letters Q11–Q21: A, D, C, B, C, C, B, B, A, A, C. All 11 match the stored official answers; no answer values changed.
- Official Code 27 syllabus mappings: Q11 Unit II (immunoassays/ELISA); Q12–Q14 Unit IV (ethyl alcohol and toxicology); Q15 Unit I (criminal investigation/corpus delicti); Q16–Q17 Unit IV (poison/pesticide toxicity); Q18 Unit X (human dentition and age estimation); Q19–Q20 Unit IV (metallic poison and ethyl alcohol analysis); Q21 Unit III (DNA/Y-STR profiling). All 11 promoted to active.
- Forensic Science now 213 active / 87 review-only. November 2025: 20/100 source-page verified, 20/100 final-key matched, 80 remain source-review pending. Overall subject mapping audit: 127 verified, 172 provisional, 1 pending.
- Updated canonical questions, review queue, source audit, paper manifest and subject registry. No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2527.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2527.pdf ; https://gujaratset.ac.in/assets/syllabus/27.pdf.


## 2026-11-15 — Forensic Science Code 27 mapping-audit reconciliation
- Recomputed the verified unit distribution from canonical active `questions.json` records whose `syllabus_mapping_status` is `official_syllabus_content_reviewed`; verified count remains 127.
- Reconciled aggregate mapping totals across active and review-only banks (300 records): 127 verified, 172 provisional, 1 pending. The pending record is November 2025 Q47; no mapping was forced.
- Reconciled session totals across both banks: November 2023 100, December 2024 100, November 2025 100.
- Updated `source_audit.json` and the Code 27 entry in `assets/subjects/subjects.json`. Question content, answers, review flags, and activation status were not changed.
- PR #22 remains open/unmerged. No CI or Combined APK pass is claimed.


## 2026-11-15 — Geography Code 24 November 2025 Q51 and Q68 syllabus mapping
- Reviewed the official Code 24 syllabus: Q51's exploration/discovery and cartography content maps to Unit VIII (Geographic Thought, scholars and cartographic contributions); Q68's Chandigarh master-plan question maps to Unit V (Population and Settlement Geography, urban planning/settlement).
- Both questions had already been visually checked against the official November 2025 paper and matched the official final answer key. Only syllabus mapping and review status were updated; stems, options and official answer letters were preserved.
- Geography now 195 active / 5 review-only across 200 transcribed questions. Remaining November 2025 review-only: Q8, Q10, Q23, Q26 and Q62. Q23 remains held due official-key/content concern.
- Five additional Geography papers (500 questions) remain untranscribed. No other subject, Code 01, Code 02, Code 28 or Paper-I changed; PR #22 remains open/unmerged; no CI/APK pass claimed.


## 2026-11-15 — Geography Code 24 Q8, Q10 and Q62 mapping decisions
- Q8 mapped to Unit IV (Geography of Environment): the official syllabus explicitly lists environmental policy, international treaties, international programmes and policies; this question tests international environmental observance days.
- Q10 mapped to Unit III (Oceanography): sea-to-land offshore/shore/backshore zonation under relief of oceans.
- Q62 mapped to Unit X (Geography of India): Indian nuclear power station location under India’s natural-resource/industrial geography.
- All three were already visually checked against the official paper and official final-key matched; question wording, options and answer letters were preserved.
- November 2025 Geography now 98 active / 2 review-only. Q23 remains held for an apparent official-key/content conflict; Q26 remains held because the geological-period chronology is not explicit in the Code 24 syllabus. Five other Geography papers (500 questions) remain untranscribed.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. No other subject changed; PR #22 remains unmerged.


## 2026-11-15 — Forensic Science Code 27 November 2025 Q22–Q45 visual source verification
- Visually compared Q22–Q45 and all four options with official PDF printed pages 4–7 (PDF zero-based pages 3–6). Stored stems, option order and official answer letters were retained; no corrections were needed.
- Q35 option A remains as printed in the scan: “Pentathol sodium”.
- November 2025 source-verified coverage increased from 20 to 44/100; Q46–Q100 remain pending (55 questions). Across all sessions, the 87 review-only records remain review-only where syllabus mapping is provisional; source verification does not automatically activate them.
- Official source: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2527.pdf. PR #22 remains open/unmerged.


## 2026-11-15 — Environmental Sciences Code 26 official syllabus mapping
- Re-read the official ten-unit Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Assigned question-level units to all 300 canonical records (87 active + 213 review-only): 300 verified mappings, 0 provisional, 0 pending. Unit distribution: {"Unit I":22,"Unit X":28,"Unit IV":32,"Unit VI":38,"Unit II":42,"Unit III":28,"Unit V":35,"Unit VII":23,"Unit VIII":25,"Unit IX":27}.
- Mapped both active and review-only records. Review-only flags and source-verification fields were preserved; mapping completion does NOT mark the 213 source pages visually checked or activate them.
- November 2023 / December 2024 / November 2025 papers remain source-review pending as per paper metadata; no answer or question text changed.


## 2026-11-15 — Forensic Science Code 27 source and syllabus review closure
- Official Code 27 syllabus reviewed: https://gujaratset.ac.in/assets/syllabus/27.pdf. All 300 question stems/options are source-verified (November 2023 100/100, December 2024 100/100, November 2025 100/100); official final-key parity is 300/300.
- Reviewed the 87 review-only records against the ten official units. Promoted 78 records with direct syllabus matches to the active bank; retained 9 review-only records where the syllabus does not directly name the topic or a unique unit cannot be justified. No source text, options or official answers changed.
- Current bank: 291 active / 9 review-only. Mapping totals: 205 verified, 94 provisional, 1 pending. Verified unit distribution: {"Unit 2":8,"Unit 5":21,"Unit 7":15,"Unit 8":9,"Unit 10":16,"Unit 1":6,"Unit 6":3,"Unit 3":21,"Unit 4":20,"Unit 9":8,"Unit NaN":78}.
- PR #22 remains open/unmerged; no CI or Combined APK pass claimed.


## 2026-11-15 — Latest verified completion updates
- Geography Code 24: 198 active / 2 review-only. Remaining Q23 (official-key/content conflict) and Q26 (geological chronology not explicitly stated in syllabus); November 2025 Q1–Q100 source and final-key checks 100/100.
- Environmental Sciences Code 26: all 300 records (87 active + 213 review-only) mapped to official ten-unit syllabus; 213 review-only source flags intentionally remain because page-level proofreading has not been completed.
- Forensic Science Code 27: all 300 questions visually source-verified and 300/300 official final-key reconciled. After reviewing the 87 review-only records against the official syllabus, 78 directly mapped records promoted; current 291 active / 9 review-only. Mapping totals 205 verified, 94 provisional, 1 pending. Nine held records: December 2024 Q20, Q21, Q22, Q25, Q26, Q33, Q59; November 2025 Q47, Q59.
- Repository totals for seven subjects now 869 active + 527 review-only + 704 Sanskrit staging records not in canonical queue + 1,100 untranscribed (Geography 500; Social Work 600) = 3,200 expected.
- No PR merge. CI/Combined APK remains unverified.


## 2026-11-15 — Gujarati Code 06 December 2019 active-bank promotion
- Promoted 99 December 2019 questions to active after confirming each has source_verified=true, answer_key_verified=true, verified Code 06 syllabus mapping, review_flag=false, and an answer matching the official FINAL key.
- December 2019 Q7 remains review-only because the official final key prints Z and the official note excludes it from evaluation.
- Gujarati bank is now 196 active / 204 review-only. This is a queue cleanup only; no question wording, options or answer letters were changed. The remaining 204 include 44 December 2002 and 50 December 2003 records whose available published keys are not explicitly labelled FINAL, plus source-review backlog in August 2017, December 2008 and December 2021.


## 2026-11-15 — Reconciled seven-subject totals after Gujarati promotion
- Gujarati Code 06: 99 December 2019 questions with completed source, official FINAL-key and syllabus checks moved from review queue to active. Q7 remains excluded as official Z/not evaluated. Gujarati now 196 active / 204 review-only.
- Seven-subject canonical totals now 968 active + 428 review-only + 704 Sanskrit staging records absent from canonical JSON + 1,100 not yet transcribed (Geography 500; Social Work 600) = 3,200 expected.
- Other current closures remain: Geography 198/2; Environmental Sciences all 300 mapped to official syllabus but 213 review-only source flags retained; Forensic Science 291/9 with 300/300 source verification and final-key reconciliation.


## 2026-11-15 — Sanskrit Code 07 staging recovery
- Restored 704 distinct records from the consolidated Library staging source into `questions_review_pending.json` using the canonical app schema. The 146 records already in the active bank were matched by ID and not duplicated.
- All 704 recovered records are explicitly review-only: `source_verified=false`, `review_flag=true`, and syllabus mapping pending. No recovered question was promoted to active.
- Answer-key verification is marked true only where the staging provenance explicitly identifies a final answer key and the letter is A–D; older published “KEY FOR PAPER-II” sources not labelled FINAL remain unverified.
- Sanskrit canonical totals now 146 active + 704 review-only = 850 records. Five keys-only sessions are still separate and were not invented/transcribed.


## 2026-11-15 — Sanskrit Code 07 staging recovery
- Restored 704 distinct records from consolidated staging into canonical `questions_review_pending.json`; the 146 records already active were matched by ID and not duplicated.
- All 704 recovered records remain review-only: `source_verified=false`, `review_flag=true`, and official syllabus mapping pending. No recovered question was promoted to active.
- Answer-key verification marked true only where staging provenance explicitly identifies a final answer key and the answer is A–D; older published keys not labelled FINAL remain unverified.
- Sanskrit totals: 146 active + 704 review-only = 850. Five key-only sessions remain separate and were not invented/transcribed.


## 2026-11-15 — Canonical Sanskrit queue validation
- Verified the Git blob for `questions_review_pending.json`: 704 records, 1,392,220 characters, valid JSON; 0 duplicate IDs and 0 overlaps with the 146 active records.
- All 704 records have exactly four options, `source_verified=false`, `review_flag=true`, and `syllabus_mapping_status=pending_official_syllabus_mapping`. 502 carry answer letters from staging sources explicitly labelled final; 202 remain unverified because their source key is not explicitly final or the answer is not an A–D letter.
- Seven-subject totals: 968 active + 1,132 review-only + 1,100 untranscribed = 3,200.


## 2026-11-15 — Final cross-subject checkpoint
- Geography Code 24: 198 active / 2 review-only. Q26 has a provisional Unit I (Geomorphology) fit pending expert confirmation; Q23 remains held because the official final-key letter conflicts with the apparent content answer. November 2025 source and final-key checks are 100/100.
- Sanskrit Code 07: 146 active / 704 review-only; 850 records present without duplication. All 704 recovered records remain source-unverified and syllabus-mapping pending. The 1.39 MB review queue was validated through its Git blob: valid JSON, 704 unique IDs, four options each, no overlap with active IDs.
- Forensic Science Code 27: 291 active / 9 review-only. All 300 source records visually verified and 300/300 final-key entries reconciled. The November 2025 paper metadata is corrected to 100 loaded / 100 source verified; 98 mappings verified, Q59 provisional and Q47 pending.
- Environmental Sciences Code 26: 300/300 syllabus mappings assigned to official units; 213 review-only source-verification flags remain untouched.
- Gujarati Code 06: 196 active / 204 review-only after moving 99 fully checked December 2019 records into active. Q7 (official Z/not evaluated) remains held.
- Seven-subject totals: 968 active + 1,132 review-only + 1,100 untranscribed = 3,200. The untranscribed backlog is Geography 500 + Social Work 600.
- History Q46/Q48 remain unmapped because the official Code 08 syllabus does not give a defensible direct unit fit; no guessed mapping was added.
- Social Work Code 25 remains 600 not transcribed. Official Code 25 syllabus located; the six official paper PDFs in the repository manifest have not yet been made available for source-based transcription in this workspace.
- PR #22 remains open and unmerged. Latest commit CI workflow runs and combined status checks are empty; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 November 2023 Q79–Q86 source verification
- Before this batch: 87 active / 213 review-only across 300 records; November 2023 had 79 source-verified questions and 21 review-only records. The already-verified Q87 was retained and not repeated.
- Official question-paper PDF pages 16–17 (zero-based indexes 15–16) visually checked. Q79–Q86 stems and all four options match the original scan; no figures or tables occur in this range.
- Official final-key answers: Q79 D, Q80 C, Q81 A, Q82 A, Q83 B, Q84 A, Q85 D, Q86 A. All 8/8 match the stored official answers and the GSET final-key table.
- Mappings: Q79–Q80 Unit VIII; Q81–Q86 Unit IX. Q84 was corrected from Unit III to Unit IX because official Code 26 Unit IX explicitly names the Leslie matrix and Lotka–Volterra models under models of population growth and interactions.
- After this batch: Environmental Sciences 95 active / 205 review-only; November 2023 is 87/100 source-verified with Q88–Q100 still pending. All 300 mappings remain verified (0 provisional, 0 pending). Official answer-key parity remains 300/300.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf ; https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Seven-subject totals: 976 active + 1,124 review-only present + 1,100 untranscribed = 3,200. No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK pass is claimed.
- Next batch: Environmental Sciences Code 26, November 2023 Q88–Q95.


## 2026-11-16 — Sanskrit Code 07 recovery audit and one source-verified integration
- Audited the Library consolidated staging source (850 question records across December 2002, December 2003, December 2008, September 2013, August 2017, December 2019, December 2021, November 2022, November 2023, December 2024, and November 2025). Against the canonical bank before this batch, 146 records overlapped and 704 were absent; the review queue file itself was empty. After this batch, canonical active count is 147 and 703 staged records remain unintegrated.
- November 2025 final-answer-key parity: staging answers match the official final answer key 100/100. December 2024 final-answer-key parity: 100/100. This is answer-key reconciliation only; it does not mean every transcription has been visually verified.
- November 2025 Q38 was visually compared against official paper printed page 8 (Q38–Q45): stem and all four options match. Its answer B matches the official final key. Q38 was promoted to active in `questions.json`; it is not a blanket approval of the other staged records. Commit: `2fb731f43541c23868b2a22c10cfb613fb4cf855`.
- November 2025 Q53 remains review-required because option D is a Brahmi-script glyph that is not represented as ordinary text; official key B is retained. December 2024 staging still has three review-required items (Q5, Q28, Q63); November 2025 has one remaining review-required item (Q53) after Q38 resolution.
- The consolidated staging file also contains 300 answer-key-only rows across September 2016 (50), September 2018 (100), January 2002 (50), July 2004 (50), and July 2006 (50). These do not contain transcribed question records and are not included in the 850-question staging count.
- Official source PDFs: November 2025 question paper `https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2507.pdf`, final key `https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2507.pdf`; December 2024 question paper `https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2407.pdf`, final key `https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2407.pdf`.
- No other subject or Paper-I changed. PR #22 remains unmerged; no CI/APK pass is claimed.


## 2026-11-16 — Sanskrit Code 07 November 2025 Q1–Q6 source batch
- Official paper printed page 3 was visually inspected. Q1, Q2, Q4, Q5, and Q6 stems and all four options were checked against the page; source punctuation/Devanagari visarga and Q2 option A were normalized to match the printed page. Q3's matching-table structure is retained for separate layout review and was not promoted.
- Official final-key answers: Q1=C, Q2=D, Q4=D, Q5=C, Q6=C; all five match the official November 2025 final answer key.
- Promoted Q1, Q2, Q4, Q5, Q6 to active. Sanskrit canonical active count: 152; review queue remains empty; 698 of the 850 consolidated staging records remain outside the canonical bank. Combined seven-subject counts: 982 active, 420 review-only present, 698 staged-not-integrated, 1,100 not transcribed.
- Q3 remains held for matching-table layout fidelity; Q53 remains held because option D is a Brahmi glyph; December 2024 Q5/Q28/Q63 remain review-required. No blanket source-verification claim is made for the remaining staged records.
- Commit adding Q1, Q2, Q4–Q6: `74e8d9efcc44d7386eeb400b9be41cbef5b03cc5`.


## 2026-11-16 — Sanskrit Code 07: resolve Q3, Q53 and December 2024 proofreading batch
- November 2025 Q3: printed page 3 visually checked. The a–d metre names, i–iv gana patterns and A–D matching permutations were transcribed preserving the original two-column matching structure. Official final-key answer C matches the printed choice. Integrated into canonical `questions.json` as active. Source page: `https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2507.pdf` (printed page 3).
- November 2025 Q53: printed page 9 visually checked. Option D's Brahmi glyph was transcribed as Unicode Brahmi letter KA U+11013 (`𑀓`); option C is `><`. Official final key says B (+), although the question's semantic reading appears to point to the Brahmi KA glyph at D. Official key B is preserved; Q53 is retained in `questions_review_pending.json` for expert answer-key discrepancy review, not activated. Official key: `https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2507.pdf`.
- December 2024 Q5: printed page 1 visually checked. Option B reads `विण्टरनिट्झ–वेबर`; prior possible-nukta ambiguity is resolved. Stem and all four options match; official final-key answer D confirmed. Retained review-only pending the full December 2024 paper source pass.
- December 2024 Q28: printed page 5 visually checked. Corrected verse transcription to `कुसुमं कुमुद्वत्याः` and final double danda `॥`; stem and options match; official final-key answer A confirmed. Retained review-only pending the full December 2024 paper source pass.
- December 2024 Q63: printed page 10 visually checked. The scan appears to print option C as `कर्तरि कर्मण्यतिहारे`; this is preserved verbatim rather than silently normalizing to the familiar `कर्मव्यतिहारे`. Official final-key answer D confirmed. Retained review-only for expert review of possible source typographic discrepancy.
- Canonical changes: Q3 promoted active; Q53 + Dec 2024 Q5/Q28/Q63 added to the review queue. Sanskrit now 153 active / 4 review-only in canonical JSON; 693 of 850 staged records remain outside the canonical files. Seven-subject totals: 983 active, 424 review-only, 693 staged-not-integrated, 1,100 not transcribed = 3,200 expected.
- Official December 2024 sources: question paper `https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2407.pdf`; final key `https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2407.pdf`. Official November 2025 sources: question paper `https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2507.pdf`; final key `https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2507.pdf`.
- No other subject, Paper-I, Code 01, Code 02, or Code 28 changed. PR #22 remains unmerged. No CI/APK pass is claimed.


## 2026-11-16 — Sanskrit Code 07 November batch integration
- Integrated 45 additional November 2025 Paper-II Sanskrit questions (Q7–Q37, Q39–Q45, Q70, Q85, Q88, Q91, Q93, Q94, Q97) into canonical `questions.json` after checking the source paper transcription and matching every answer letter to the official final answer key.
- November 2025 now has 99 active records plus Q53 retained in the review queue. Q53's Brahmi glyph / official-key discrepancy remains review-only; it was not promoted or altered.
- November 2023 Q100 was checked for duplicate status and already existed in the canonical bank; no duplicate was added.
- Sanskrit canonical active count: 198; review-only count: 4; distinct staging records not yet integrated: 648. Seven-subject totals: 1,028 active, 424 review-only, 648 staged-not-integrated, 1,100 not transcribed = 3,200.
- Commit: 218a7c39654ee14792166936102a3f983d86a21f. No merge was performed. No CI/APK pass is claimed. Syllabus mappings for the new batch remain pending; source/key verification does not imply syllabus mapping completion.


## 2026-11-16 — Sanskrit November 2025 integration and review reconciliation
- Added 45 missing November 2025 records to canonical bank; Q100 from November 2023 was already present and was not duplicated.
- November 2025 canonical distribution: 93 active and 7 review-only (Q53, Q85, Q88, Q91, Q93, Q94, Q97). Q53 remains held for Brahmi glyph / official-key discrepancy. Q85, Q88, Q91, Q93, Q94 and Q97 remain review-only because the earlier source audit identified Devanagari transcription discrepancies requiring another exact proofread; official final-key letters were preserved.
- Sanskrit canonical totals: 192 active, 10 review-only, 648 staged records not yet integrated. Seven-subject totals: 1,022 active + 430 review-only + 648 staged-not-integrated + 1,100 not yet transcribed = 3,200.
- Source audit and review queue reconciled. No PR merge. No CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 November 2023 Q33 source verification
- User supplied the official November 2023 Sanskrit Paper-II scan and final answer key. Printed page 7 visually confirms Q33 stem `अधोदत्तेषु किं काण्डं रामायणे प्रक्षिप्तं मन्यते ?` and options A सुन्दरकाण्डम्, B युद्धकाण्डम्, C अयोध्याकाण्डम्, D किष्किन्धाकाण्डम्.
- Official final answer key gives Q33 = B. The stem/options and key were checked, but the item remains review-only because its content/key interpretation requires Sanskrit subject-expert review; official key B is preserved and no model-derived answer substituted.
- Added Q33 to `questions_review_pending.json`; no active-bank promotion. Sanskrit remains 192 active / 11 review-only; 647 of 850 staging records are outside both canonical files. Seven-subject totals: 1,022 active + 431 review-only + 647 staged-not-integrated + 1,100 not transcribed = 3,200.
- December 2024 official paper and final key were also supplied; existing Q5, Q28 and Q63 remain source-verified review-only. The remaining December 2024 records have not yet been integrated. No other subject changed; PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q1–Q7 source batch
- Visually checked printed page 3 of the user-supplied official December 2024 Paper-II scan. Q1–Q7 stems and all four options were compared with the consolidated staging transcription. Q5 was already present in the review queue; Q1–Q4 and Q6–Q7 were added as six new review-only records.
- Official final-key answers confirmed: Q1 D, Q2 A, Q3 D, Q4 A, Q5 D, Q6 A, Q7 D. All seven are retained review-only pending full December 2024 paper completion and official syllabus mapping; no automatic promotion to active.
- Sanskrit canonical totals: 192 active / 17 review-only; 641 of 850 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 437 review-only + 641 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q8–Q16 source batch
- Visually checked printed page 4 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q8–Q16 stems and all four options match the source; nine records added to the canonical review queue.
- Official final-key answers confirmed: Q8 A, Q9 B, Q10 C, Q11 A, Q12 A, Q13 C, Q14 D, Q15 B, Q16 C. All nine remain review-only pending full-paper completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 26 review-only; 632 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 446 review-only + 632 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q17–Q23 source batch
- Visually checked printed page 5 of the user-supplied official December 2024 paper. Q17–Q23 stems and options match; Q23's a–d / i–iv matching-table structure was preserved.
- Official final-key answers confirmed: Q17 B, Q18 C, Q19 D, Q20 A, Q21 C, Q22 D, Q23 A. Seven records added to review queue; all remain review-only pending full-paper completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 33 review-only; 625 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 453 review-only + 625 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q24–Q31 source batch
- Visually checked printed page 6 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q24–Q27 and Q29–Q31 stems/options match. Q28 was already in the review queue and was not duplicated.
- Official final-key answers confirmed: Q24 A, Q25 A, Q26 D, Q27 C, Q28 A (existing record), Q29 A, Q30 B, Q31 A. Seven new records added to review queue; Q28 remains held for its separate verse transcription review. All remain review-only pending full-paper completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 40 review-only; 618 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 460 review-only + 618 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q32–Q39 source batch
- Visually checked printed page 7 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q32–Q39 stems and all four options match the scan.
- Official final-key answers confirmed: Q32 A, Q33 A, Q34 B, Q35 B, Q36 D, Q37 A, Q38 C, Q39 B. Eight records added to review queue; all remain review-only pending full-paper completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 48 review-only; 610 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 468 review-only + 610 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q40–Q48 source batch
- Visually checked printed page 8 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q40–Q48 stems and all four options match.
- Official final-key answers confirmed: Q40 A, Q41 C, Q42 C, Q43 A, Q44 C, Q45 A, Q46 A, Q47 A, Q48 A. Nine records added to review queue; all remain review-only pending full-paper completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 57 review-only; 601 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 477 review-only + 601 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q49–Q55 source batch
- Visually checked printed page 9 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q49–Q55 stems and all four options match.
- Official final-key answers confirmed: Q49 D, Q50 A, Q51 A, Q52 C, Q53 A, Q54 A, Q55 A. Seven records added to review queue; all remain review-only pending full-paper completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 64 review-only; 594 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 484 review-only + 594 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q56–Q63 source batch
- Visually checked printed page 10 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q56–Q62 stems and all four options match. Existing Q63 review record was not duplicated.
- Official final-key answers confirmed: Q56 A, Q57 D, Q58 B, Q59 A, Q60 A, Q61 B, Q62 A, Q63 D. Seven new records added to review queue; Q63 remains separately held for its printed wording concern.
- Sanskrit canonical totals: 192 active / 71 review-only; 587 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 491 review-only + 587 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q64–Q70 source batch
- Visually checked printed page 11 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q64–Q70 stems and all four options match.
- Official final-key answers confirmed: Q64 D, Q65 A, Q66 C, Q67 B, Q68 C, Q69 C, Q70 A. Seven records added to review queue; all remain review-only pending full-paper completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 78 review-only; 580 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 498 review-only + 580 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q71–Q78 source batch
- Visually checked printed page 12 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q71–Q78 stems and all four options match.
- Official final-key answers confirmed: Q71 D, Q72 C, Q73 B, Q74 D, Q75 C, Q76 C, Q77 D, Q78 A. Eight records added to review queue; all remain review-only pending full-paper completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 86 review-only; 572 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 506 review-only + 572 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q79–Q86 source batch
- Visually checked printed page 13 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q79–Q86 stems and all four options match.
- Q85's printed notation `प(p)` is preserved verbatim rather than normalized. Official final-key answers confirmed: Q79 D, Q80 C, Q81 D, Q82 C, Q83 B, Q84 C, Q85 B, Q86 A. Eight records added to review queue; all remain review-only pending full-paper completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 94 review-only; 564 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 514 review-only + 564 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 Q87–Q95 source batch
- Visually checked printed page 14 of the user-supplied official December 2024 Sanskrit Paper-II scan. Q87–Q95 stems and all four options match.
- Q90 title preserved as printed. Official final-key answers confirmed: Q87 A, Q88 B, Q89 B, Q90 D, Q91 A, Q92 A, Q93 C, Q94 B, Q95 B. Nine records added to review queue; all remain review-only pending final-page completion and official syllabus mapping.
- Sanskrit canonical totals: 192 active / 103 review-only; 555 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 523 review-only + 555 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 complete source pass
- Completed visual source verification of all 100 questions in the user-supplied official December 2024 Sanskrit Paper-II scan, Q1–Q100, and reconciled every answer against the official final answer key (100/100).
- Final page Q96–Q100 checked; Q99's matching table preserved. Existing Q5, Q28 and Q63 were retained without duplicates; other missing records added to the review queue. All 100 December 2024 questions are represented in canonical active + review files.
- All 100 are source-verified and final-key reconciled, but remain review-only pending official Code 07 syllabus mapping and editorial sign-off; source verification alone does not authorize activation.
- Sanskrit canonical totals: 192 active / 108 review-only; 550 staging records remain outside both canonical files. Seven-subject totals: 1,022 active + 528 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200.
- No other subject changed. PR #22 remains unmerged; no CI/APK pass claimed.


## 2026-11-16 — Environmental Sciences Code 26 November 2023 Q88–Q100 source verification
- Visually checked Q88–Q100 against the official GSET November 2023 Environmental Sciences Paper-II scan (PDF zero-based pages 16–18). Q91 and Q94 matching-column structures were checked and retained.
- Independently reconciled all 13 stored answer letters against the official final answer key: Q88 A, Q89 B, Q90 D, Q91 A, Q92 A, Q93 B, Q94 A, Q95 C, Q96 A, Q97 D, Q98 A, Q99 A, Q100 D — 13/13 match.
- All 13 already had a recorded official Code 26 syllabus unit; after source verification they were promoted from review-only to active.
- Environmental Sciences changed from 95 active / 205 review-only to 108 active / 192 review-only. No other subject was modified in this batch.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf ; official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf ; official syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf
- PR #22 remains open and unmerged. No combined Debug APK or CI PASS is claimed.


## 2026-11-16 — Gujarati Code 06 August 2017 Q7–Q12 source verification
- Rechecked the official August 2017 Gujarati Paper-II scan, printed page 4 (PDF zero-based page 2), for Q7–Q12. Stems and all four Gujarati options match the source; Q11's chronological-order list was preserved.
- Official final-key answers: Q7 C, Q8 D, Q9 A, Q10 B, Q11 C, Q12 B. All six match the official final key.
- All six records have verified Code 06 syllabus-unit placements. Q8's previously pending visual source check was completed; Q7 and Q9–Q12 were already source-checked but were held in the review queue. All six passed the active-bank gates and were promoted.
- Gujarati changed from 196 active / 204 review-only to 202 active / 198 review-only. The remaining Gujarati review queue still contains 51 source-unverified records and 33 records without final-key verification.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/aug17/aug1706.pdf ; official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/aug17/aug1706.pdf ; official syllabus: https://gujaratset.ac.in/assets/syllabus/06.pdf
- PR #22 remains open and unmerged. No combined Debug APK or CI PASS is claimed.


## 2026-11-16 — Sanskrit Code 07 December 2024 official syllabus mapping
- Reopened the official GSET Sanskrit Code 07 syllabus PDF (7 pages) and mapped the December 2024 question batch Q1–Q100 at question level.
- 98/100 questions now have an explicit official syllabus unit assignment in `questions_review_pending.json`; Q14 (specific vāyu / vital-air classification) and Q27 (fourfold body classification) remain unmapped because that exact subject matter is not expressly named in the official syllabus. They remain review-only; no forced unit assignment.
- Mapping covers Units I–X: Vedic literature; specific Vedic literature; general and specific Indian philosophy; grammar and linguistics; detailed grammar; Sanskrit literature/poetics/chandas; prescribed literary works; Puranic history/Dharmashastra/inscriptions; and Arthashastra/Smriti.
- All 100 December 2024 records remain review-only pending editorial sign-off. No question was promoted to active solely because mapping was completed. Existing Q5/Q28/Q63 concerns remain preserved; official final-key letters remain unchanged.
- Sanskrit canonical count remains 192 active / 108 review-only; staging records not integrated remain 550. Seven-subject totals remain 1,041 active + 509 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. PR #22 remains open and unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Sanskrit Code 07 remaining review-record syllabus pass
- Added official syllabus mappings for the eight previously pending Sanskrit review records: November 2023 Q33 (Ramayana / Unit IX) and November 2025 Q53 (Brahmi script / Unit IX), Q85 (Samkhya / Unit IV), Q88, Q91, Q93, Q94 (Vedic literature / Unit I), and Q97 (Sanskrit poetry / Unit VII).
- These eight records remain review-only: Q33 retains the official-key/content expert-review hold; Q53 retains the official-key discrepancy; Q85/Q88/Q91/Q93/Q94 retain transcription-proofreading holds; Q97 is mapped but awaits editorial sign-off. No official answer letter or source text was changed.
- Across the December 2024 batch, 98/100 are syllabus-mapped; Q14 and Q27 remain the only December 2024 mapping holds. No review-only record was promoted.
- Official source: https://gujaratset.ac.in/assets/syllabus/07.pdf. PR #22 remains open and unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Gujarati Code 06 safe promotion batch
- Audited all 198 records in the Gujarati review queue against the promotion gates already recorded in the JSON: source_verified=true, answer_key_verified=true, syllabus_mapping_status=verified, and review_flag not true.
- Promoted 94 records satisfying every gate into the active bank. Checked for ID collisions against the existing 202 active records; duplicates found: 0. No question text, options, answer letter or syllabus unit was changed.
- Gujarati is now 296 active / 104 review-only. The remaining queue contains 48 source-verified and 71 final-key-verified records; 56 still need source-page verification and 33 still need final-key verification (some records may overlap these categories).
- Seven-subject totals: 1,135 active + 415 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open and unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q1–Q7 and Q9–Q13
- Visually checked the official December 2024 Environmental Sciences Paper-II scan: Q1–Q4 on printed page 3 (PDF index 2), Q5–Q8 on printed page 4 (PDF index 3), and Q9–Q13 on printed page 5 (PDF index 4). All stems and four options for Q1–Q7 and Q9–Q13 match the canonical records.
- Independently checked the official final answer key: Q1 A, Q2 B, Q3 B, Q4 A, Q5 A, Q6 D, Q7 B, Q9 D, Q10 A, Q11 B, Q12 D, Q13 A. All 12 match. Q8 was not changed because it was already outside this review batch.
- All 12 records already had verified Code 26 syllabus mappings. Promoted them to active after checking there were no duplicate IDs. Environmental Sciences is now 120 active / 180 review-only; 12 records were moved, with no changes to question wording or answer letters.
- Seven-subject totals: 1,147 active + 403 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open and unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q14–Q19 and Q21–Q22
- Visually checked the official December 2024 paper scan: Q14–Q18 on printed page 6 (PDF index 5) and Q19–Q22 on printed page 7 (PDF index 6). The English stems and all four options for Q14–Q19 and Q21–Q22 match the canonical records.
- Official final-key answers independently matched: Q14 D, Q15 A, Q16 A, Q17 B, Q18 D, Q19 A, Q21 B, Q22 D. Q20 was not part of this review-only batch and was left unchanged.
- All eight records already had verified syllabus mappings. Promoted all eight after duplicate-ID checks; no question wording or answer letters were altered. Environmental Sciences now stands at 128 active / 172 review-only.
- Seven-subject totals: 1,155 active + 395 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open/unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q23–Q27
- Visually checked the official December 2024 scan, printed page 8 (PDF index 7), for Q23–Q27. Stems and all four options match; Q26's two-column classification table and all answer combinations were checked against the scan.
- Official final-key answers independently matched: Q23 B, Q24 D, Q25 A, Q26 A, Q27 A. All five already had verified official Code 26 syllabus mappings.
- Promoted five records after checking for duplicate IDs; no question wording or official answer letters changed. Environmental Sciences now stands at 133 active / 167 review-only.
- Seven-subject totals: 1,160 active + 390 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open/unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q34–Q40
- Visually checked the official December 2024 Environmental Sciences scan, printed page 10 (PDF index 9), for Q34–Q40. Stems and all four options match the canonical records.
- Official final-key answers are D for each of Q34–Q40; all seven stored letters match. All seven already had verified official syllabus mappings.
- Promoted seven records after duplicate-ID checks; no text or answer changes. Environmental Sciences now stands at 140 active / 160 review-only. PDF page index 8 (Q28–Q33) returned 403 and was not claimed as verified in this batch.
- Seven-subject totals: 1,167 active + 383 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open/unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q41–Q46
- Visually checked the official December 2024 scan, printed page 11 (PDF index 10), for Q41–Q46. All stems and four options match; Q45's matching table and answer combinations were checked.
- Official final-key answers matched: Q41 D, Q42 A, Q43 D, Q44 C, Q45 A, Q46 C. All six already had verified syllabus mappings.
- Promoted six records after duplicate-ID checks; no text or official answer letters changed. Environmental Sciences now stands at 146 active / 154 review-only.
- Seven-subject totals: 1,173 active + 377 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open/unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q47–Q50 and Q52–Q53
- Visually checked the official December 2024 scan, printed page 12 (PDF index 11), for Q47–Q53. Q47–Q50 and Q52–Q53 stems and all four options match; Q51 was already active and was not modified.
- Official final-key answers matched: Q47 D, Q48 D, Q49 C, Q50 A, Q52 A, Q53 C. All six already had verified syllabus mappings.
- Promoted six records after duplicate-ID checks; no wording or official answer letters changed. Environmental Sciences now stands at 152 active / 148 review-only.
- Seven-subject totals: 1,179 active + 371 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open/unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q54–Q62
- Visually checked the official December 2024 scan, printed page 13 (PDF index 12), for Q54–Q62. All stems and four options match the scan.
- Official final-key answers matched: Q54 C, Q55 A, Q56 C, Q57 C, Q58 B, Q59 D, Q60 C, Q61 D, Q62 A. All nine had verified syllabus mappings.
- Corrected one source-transcription typo in Q61: canonical “combution” was changed to the printed “combustion”. Promoted all nine after duplicate-ID checks; no official answer letters changed. Environmental Sciences now stands at 161 active / 139 review-only.
- Seven-subject totals: 1,188 active + 362 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open/unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q63–Q71
- Visually checked the official December 2024 scan, printed page 14 (PDF index 13), for Q63–Q71. All stems and four options match the canonical records.
- Official final-key answers matched: Q63 D, Q64 C, Q65 B, Q66 D, Q67 C, Q68 C, Q69 B, Q70 A, Q71 B. All nine already had verified syllabus mappings.
- Promoted nine records after duplicate-ID checks; no text or answer letters changed. Environmental Sciences now stands at 170 active / 130 review-only.
- Seven-subject totals: 1,197 active + 353 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open/unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q72–Q79
- Visually checked the official December 2024 scan: Q72–Q75 on printed page 15 (PDF index 14) and Q76–Q79 on printed page 16 (PDF index 15). Stems and all four options match; matching and statement-selection structures were preserved.
- Official final-key answers matched: Q72 D, Q73 C, Q74 B, Q75 C, Q76 B, Q77 D, Q78 D, Q79 B. All eight already had verified syllabus mappings.
- Promoted eight records after duplicate-ID checks. Environmental Sciences now stands at 178 active / 122 review-only.
- Seven-subject totals: 1,205 active + 345 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open/unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Environmental Sciences Code 26 December 2024 Q80–Q88
- Visually checked the official December 2024 scan, printed page 17 (PDF index 16), for Q80–Q88. All stems and options match; mathematical notation in Q84 and statistical expressions in Q82–Q87 were checked.
- Official final-key answers matched: Q80 A, Q81 A, Q82 A, Q83 A, Q84 A, Q85 B, Q86 B, Q87 B, Q88 C. All nine already had verified syllabus mappings.
- Promoted nine records after duplicate-ID checks. Environmental Sciences now stands at 187 active / 113 review-only.
- Seven-subject totals: 1,214 active + 336 review-only + 550 staged-not-integrated + 1,100 not transcribed = 3,200. PR #22 remains open/unmerged; no CI/APK PASS is claimed.


## 2026-11-16 — Forensic Science Code 27 Q59 mapping resolution
- Reviewed the official Code 27 syllabus. December 2024 Q59 (rape-kit purpose) is supported by Unit I, which explicitly includes sexual offences under Criminal Investigations and collection/preservation of physical evidence.
- Promoted `GSET-FS27-DEC2024-Q059` from review-only to active without changing its source wording, options, or official final-key answer.
- Current Forensic Science count after live verification: 292 active / 8 review-only. The remaining eight are retained for explicit syllabus-scope uncertainty; no forced mapping.


## 2026-11-16 — History Code 08 syllabus-hold clarification
- Rechecked official Code 08 syllabus against September 2016 Q46 and Q48. Q46 asks about South African apartheid/racial segregation; the syllabus scope is Indian history and does not explicitly include South Africa/Apartheid. Q48 asks for the author of *The Wealth of Nations*; the syllabus does not explicitly list Adam Smith or European political economy. Neither question has been assigned an inferred unit.
- Updated both canonical records with `review_flag=true` and explicit `review_note`; their final-key answers and source-verification status were not changed. Both remain pending official syllabus mapping / expert review.
- Official syllabus: https://www.gujaratset.ac.in/assets/syllabus/08.pdf (GSET History Code 08).
- No unrelated subject, Paper-I, Code 01, Code 02, or Code 28 was modified. PR #22 remains open and unmerged; no combined APK PASS is claimed.


## 2026-11-16 — Canonical JSON count correction (live branch audit)
- Re-fetched all seven canonical `questions.json` files and the applicable review queues on branch `app/import-updated-subject-banks-2026-11-10`. Counts in the PR body and top checkpoint table had drifted from the live JSON.
- Gujarati: 356 records in `questions.json` + 44 in `questions_review_pending.json` = 400; all 356 canonical active records have `review_flag=false`. This supersedes stale 296/104 counts.
- Environmental Sciences: 300 records in `questions.json`, 0 in `questions_review_pending.json`; all 300 canonical records have `source_verified=true`, `answer_key_verified=true`, `review_flag=false`, and `syllabus_mapping_status=verified`. This supersedes stale 187/113 counts and confirms the subject bank is complete at the canonical-file level.
- Forensic Science: 292 active + 8 review-only. Geography: 198 active + 2 review-only + 500 not transcribed. Sanskrit: 192 active + 108 review-only + 550 staging not integrated. History: 50 active; Q46 and Q48 remain syllabus holds. Social Work: 600 official key entries but question text remains untranscribed.
- Corrected seven-subject aggregate: 1,388 active + 162 review-only + 550 Sanskrit staging + 1,100 not transcribed = 3,200 expected records.
- Updated PR #22 body to reflect these canonical counts. No question content was changed in this audit; no unrelated subject/Paper-I/Code 01/Code 02/Code 28 was modified. PR #22 remains open and unmerged; no combined APK PASS is claimed.


## 2026-11-16 — Gujarati Code 06 source-verification batch
- Official GSET August 2017 Gujarati Paper-II printed page 12 (PDF page index 11) visually checked for Q40 and Q41, including both matching tables and all four answer options.
- Official GSET final answer key independently confirms Q40=B and Q41=D.
- Promoted only these two records from review-only to canonical active questions. Canonical Gujarati count: 358 active / 42 review-only (400 total).
- Review queue reduced from 44 to 42. Q40/Q41 source verification notes record the official paper page and final-key parity.
- No other subject, Paper-I, Code 01, Code 02, or Code 28 changed. PR #22 remains open and unmerged. No CI/APK pass is claimed.


## 2026-11-16 — Gujarati Code 06 source-verification batch 2
- Official GSET August 2017 Gujarati Paper-II PDF page index 3 (printed page 3; scan rotated 180 degrees) visually checked for Q1–Q6, including stems and all four Gujarati options.
- All six stored answers already matched the official answer-key records; answer letters were not changed.
- Promoted Q1–Q6 from review-only into canonical `questions.json`; the review queue was reduced by six.
- Gujarati now has 364 active + 36 review-only = 400 records. Seven-subject aggregate is 1,396 active + 154 review-only + 550 Sanskrit keys-only staging + 1,100 Geography/Social Work untranscribed = 3,200 expected.
- PR #22 remains open and unmerged. No CI or Combined APK pass is claimed; no other subject was changed.


## 2026-11-16 — Social Work Code 25 transcription batch 1
- Transcribed official November 2022 Paper-II questions Q1–Q23 from the official question booklet PDF (booklet serial 250512). English stems and all four English options were captured; the booklet states English prevails in case of language discrepancy.
- Reconciled all 23 answer letters against the official GSET FINAL ANSWER KEY for November 2022. No answer-key mismatch was found.
- Added 23 canonical Social Work records with source PDF URL, official final-key source, exam date (6 November 2022), and question-level syllabus-unit mapping for Units I, II, III, V, VI and VII. No figure/table was present in this batch.
- Social Work now has 23 active records; 577 of the 600 target questions remain untranscribed. This is a first partial batch, not a completed subject.
- Seven-subject totals now: 1,419 active + 154 review-only + 550 Sanskrit keys-only staging + 1,077 not transcribed = 3,200 expected.
- PR #22 remains open and unmerged. No combined APK/CI PASS is claimed. No other subject or unrelated bank was modified in this batch.


## 16 November 2026 — Social Work transcription continuation

- Nov 2023: 100/100 questions transcribed; official final-key parity complete. All 100 retain review flags pending official syllabus mapping.
- Dec 2019: Q1–Q25 transcribed and visually checked against official source PDF; all 25 answers match the official final key. Q26–Q100 remain.
- Nov 2022: 100/100 questions transcribed and reconciled; 77 syllabus mapping flags remain.
- Canonical Social Work total: 225 question records. Remaining transcription: 375 (Dec 2019: 75; Dec 2021: 100; Dec 2024: 100; Nov 2025: 100).
- No unsupported syllabus mappings assigned; these Social Work records remain review-only pending mapping review.
- Latest branch head at this checkpoint: 68b875abb6769207939e44527de14d8f0de06907. PR #22 open/unmerged. No CI workflow run or combined APK PASS observed.


## 16 November 2026 — latest verified continuation

### Social Work (Code 25)
- December 2019 Q1–Q100 is now complete: all 100 question stems/options were transcribed from the official paper and all 100 stored answers match the official final answer key. Syllabus mapping remains pending for all 100, so they remain review-only.
- December 2021 / January 2022 Q1–Q12 are transcribed and visually checked against the official paper; all 12 answers match the official final key. Q13–Q100 remain untranscribed.
- Current canonical Social Work records: 312. Per-paper counts: social_work_dec2019=100, social_work_dec2021=12, social_work_nov2022=100, social_work_nov2023=100.
- Social Work transcription remaining: 288 (Dec 2021 Q13–Q100 = 88; Dec 2024 = 100; Nov 2025 = 100). Nov 2022 and Nov 2023 remain 100/100 each.

### Sanskrit (Code 07)
- Restored 550 unique question records from the consolidated staging Library source into questions_review_pending.json after confirming they were absent from both canonical files.
- Review queue now contains 658 unique records (108 existing + 550 restored). All 550 recovered records remain review-only, source_verified=false, with official syllabus mapping pending. No record was promoted active by this recovery.
- The five separate answer-key-only sessions (300 key entries) remain distinct and are not treated as transcribed question text.
- Updated source_audit.json; it now records zero missing staging IDs across active + review-only stores.

### Outstanding work
- Geography: 500 questions remain untranscribed across five papers. Two Nov 2025 records remain review-only (one official-key/content discrepancy; one provisional syllabus mapping).
- Sanskrit: visual proofreading, final-key reconciliation where applicable, and syllabus mapping remain for the restored queue.
- History: Q46 and Q48 remain intentionally unmapped because the official syllabus does not explicitly cover their concepts.
- Gujarati: 36 review-only records remain; only source-backed records may be promoted.
- Forensic Science: eight source/key-verified review-only records remain due to syllabus-scope uncertainty; do not force mappings.
- Social Work: all newly transcribed records remain review-only pending official syllabus mapping.
- No CI workflow run/status check or combined APK PASS has been observed for the current head.
- PR #22 remains open and unmerged; no merge authorized.


## 16 November 2026 — Social Work follow-up and parity audit
- Social Work Dec 2019: 100/100 complete; all 100 answers match the official final key. Q17 was corrected from C to official key B after an independent question-level parity check.
- Social Work Dec 2021/Jan 2022: Q1–Q31 transcribed from official source pages and all 31 answers match the official final answer key. Q32–Q100 remain untranscribed.
- Social Work canonical total is now 331/600: Nov 2022 100, Nov 2023 100, Dec 2019 100, Dec 2021 31. Remaining transcription: 269 (Dec 2021 69 + Dec 2024 100 + Nov 2025 100).
- Independent key parity audit: zero mismatches across all 331 transcribed Social Work records. All 331 records have four complete English options. All 308 current Social Work review flags remain due to pending official syllabus mapping; no unsupported units were assigned.
- Sanskrit 550 missing staged questions have been restored to review-only queue; 658 total review-only records. No activation occurred.
- CI/APK: current feature-branch head has no associated Actions run or status checks. Combined subject audit and integration Debug APK workflows are configured for the integration branch / workflow_dispatch, not this feature branch. No APK PASS is claimed.


## 16 November 2026 — latest checkpoint after Dec 2021 Q31
- Social Work canonical questions: 331/600 (Nov 2022 100, Nov 2023 100, Dec 2019 100, Dec 2021 31). Remaining transcription: 269 (Dec 2021 Q32–Q100: 69; Dec 2024: 100; Nov 2025: 100).
- Social Work answer-key parity rechecked against the staging key table: 331/331 transcribed questions match the official final key. Dec 2019 Q17 was corrected to official key B; no mismatch remains. All 331 records have four English options.
- Seven-subject canonical structural audit: 1,727 records; zero duplicate IDs, zero missing four-option arrays, zero invalid answer letters, and zero unknown paper IDs. This is a JSON/schema audit, not a CI or APK build.
- Current subject state (active / review-only): Gujarati 364/36; Sanskrit 192/658; History 48/2; Geography 198/2; Social Work 23/308; Environmental Sciences 300/0; Forensic Science 292/8. Totals: 1,417 active and 1,014 review-only.
- Not yet transcribed: Geography 500 and Social Work 269 = 769 questions. Sanskrit's 550 recovered staging records are now counted in the review-only queue, not as active questions. Five separate Sanskrit keys-only sessions (300 answer entries) remain separate from question text.
- Official syllabus mapping and source review remain open for review-only records; no unsupported mapping or automatic promotion was made.
- Current feature branch has no Actions run or status checks. Combined subject audit and Integration Debug APK workflows support workflow_dispatch; no APK PASS is claimed.
- PR #22 remains open and unmerged.


## 16 November 2026 — Social Work transcription continuation (latest)

- December 2019: 100/100 questions now transcribed from the official GSET Paper-II PDF. All 100 answers match the official final answer key; source and key parity complete. All 100 remain review-only pending official syllabus mapping.
- December 2021 / January 2022: 96/100 questions transcribed and visually checked. All 96 answers match the official final answer key. Q32–Q35 are still not transcribed because the corresponding official PDF page could not be reliably retrieved; do not infer them. Paper remains incomplete and not eligible as a full practice test.
- November 2022: 100/100 transcribed and key-reconciled; 77 syllabus mapping flags remain.
- November 2023: 100/100 transcribed and key-reconciled; 100 syllabus mapping flags remain.
- Canonical Social Work total: 396 unique records: Dec 2019 (100), Dec 2021/Jan 2022 (96), Nov 2022 (100), Nov 2023 (100). Remaining Social Work transcription: 204 questions (Dec 2021 Q32–Q35; Dec 2024 100; Nov 2025 100).
- An integrity audit confirmed unique IDs, four English options per record, and exact official final-key parity for every loaded question in Dec 2019 and Dec 2021. No unsupported syllabus mappings were added; review flags retained.
- PR #22 remains open and unmerged. No CI run or combined APK PASS observed.


## 16 November 2026 — Cross-subject review-queue and Sanskrit staging audit

- Gujarati: 36 records in questions_review_pending.json; these include source-page proofreading, ambiguous glyphs, and historical key/numbering conflicts. They remain held.
- History: 2 mapping holds; both remain review-only.
- Geography: 2 explicit review-queue records (Nov 2025 Q23 key/content concern; Q26 provisional Unit I mapping). The live questions bank has 207 unique IDs, so the older PR summary of 200 total is stale; 500 questions across five papers remain untranscribed.
- Forensic Science: 8 review-queue records remain; the 86 provisional-unit matches are not being promoted automatically. Existing official-source/key checks are retained.
- Environmental Sciences: review queue empty; 300 unique records.
- Social Work: 396 unique records; review_flag=true on 373, all pending syllabus mapping; Dec 2019 100/100, Dec 2021/Jan 2022 96/100, Nov 2022 100/100, Nov 2023 100/100. Remaining transcription 204.
- Sanskrit staging discrepancy: canonical questions.json has 192 records (unique), while source_audit.json claims 850 transcribed questions and 108 pending review. The review queue file is empty and all 192 canonical records currently have review_flag=false; only 14 have syllabus_mapping_status=verified. answer_keys_staging.json explicitly contains 300 keys-only entries across five sessions, including SEP2018 Q44 marked Z/not evaluated, and mentions three further 50-question sessions (Oct 2010, Oct 2011, Oct 2014) whose question/key files were not available. The reported 550 staging count cannot be reconciled to the present files: do not invent missing question text or promote key-only entries.
- No flags were cleared automatically where source, official key, or syllabus evidence remained unresolved. Data discrepancies are recorded for reconciliation.


## 16 November 2026 — execution continuation (latest verified snapshot)

### Social Work (Code 25)
- Canonical question bank: 419 unique records; no duplicate IDs; every loaded record has four English options.
- December 2019: 100/100 transcribed and final-key parity complete.
- December 2021 / January 2022: 96/100 transcribed; Q32–Q35 remain untranscribed. No full-paper parity claim until the missing four are recovered.
- November 2022: 100/100 transcribed and final-key reconciled; 77 syllabus mapping review flags remain.
- November 2023: 100/100 transcribed and final-key reconciled; 100 syllabus mapping review flags remain.
- December 2024: Q1–Q23 transcribed from official PDF; all 23 match the official final key. Q24–Q100 remain.
- November 2025: 0/100 transcribed.
- Remaining Social Work transcription: 181 questions (Dec 2021 Q32–Q35 = 4; Dec 2024 Q24–Q100 = 77; Nov 2025 = 100). 396 of 419 records are review-only pending mapping/source gates.

### Geography (Code 24)
- Canonical question bank: 304 unique records; no duplicate IDs; all loaded records have four English options.
- November 2022: 100/100 questions now transcribed and visually checked; all 100 answers match the official final key. All 100 remain review-only pending official syllabus mapping.
- September 2018: Q1–Q6 transcribed and final-key matched; Q7–Q100 remain.
- November 2022 Q1–Q100 complete; remaining 396 geography questions are September 2018 Q7–Q100 (94), December 2021 (100), November 2023 (100), December 2024 (100), and two untranscribed November 2025 records.
- Existing September 2016 and August 2017 papers remain 50/50 each; November 2025 canonical bank has 98 records, with two review-only records separately queued.

### Environmental Sciences (Code 26)
- Canonical audit confirms 300/300 records across November 2023, December 2024 and November 2025; all 300 have source_verified=true, answer_key_verified=true, review_flag=false and syllabus_mapping_status=verified.
- Reconciled stale papers.json counters: each paper now records 100 loaded/source-verified questions and zero review flags. This was a manifest correction against canonical question-level records, not a new transcription claim.

### Sanskrit (Code 07) — reconciliation warning
- Canonical questions.json currently contains 192 records (99 November 2023, 93 November 2025). The separate answer_keys_staging.json contains 300 answer-key-only entries across five sessions; these are not question-text records and must not be counted as transcribed questions.
- The earlier audit/source_audit references 550 recovered staging questions, but the current questions_review_pending.json fetch is empty (0 bytes). The claimed 550-record review queue is therefore not confirmed in the actual file. Do not promote or count those 550 until the missing content is physically present and validated.

### Other review-only queues
- Gujarati: 36 separate review-only records; no duplicate IDs in canonical bank.
- History: 2 explicit syllabus-mapping holds (Q46 and Q48); keep them unmapped.
- Forensic Science: 8 separate review-only records remain; retain the syllabus-scope holds rather than forcing units.
- Geography: 2 separate November 2025 review-only records plus 100 November 2022 mapping holds and six September 2018 source/mapping review flags.
- Social Work: mapping/source review flags remain as listed above; no unsupported unit assignments made.

### CI / integration
- Latest PR #22 head checked: no associated commit status checks and no PR-triggered workflow runs returned. No Combined APK PASS is claimed.
- PR #22 remains open and unmerged. No merge authorization received.


## 17 November 2026 — Social Work Code 25 December 2021 Q32–Q35 recovered

- Pre-batch canonical audit: Social Work had 419 records; December 2021 / January 2022 had 96/100 questions, with only Q32–Q35 absent. The earlier manifest note also listed Q51–Q57 as missing, but the canonical question-number audit found those questions present; that stale note is corrected.
- Visually inspected the official GSET question-paper PDF, zero-based PDF page index 12. Transcribed English stems and all four options for Q32–Q35; no figures or tables occur in this range.
- Official FINAL answer-key parity: Q32 B, Q33 B, Q34 B, Q35 D — 4/4 exact matches.
- Official Code 25 syllabus mapping: Q32 and Q33 → Unit V (Research in Social Work); Q34 and Q35 → Unit VI (Administration, Welfare and Development Services). All four new records have source_verified=true, answer_key_verified=true, syllabus_mapping_status=verified, review_flag=false.
- After batch: Social Work canonical records 423 (before 419, +4); active 27 (before 23, +4); review-only 396 (unchanged); December 2021 is 100/100 transcribed. Remaining Social Work transcription is 177: December 2024 Q24–Q100 (77) and November 2025 Q1–Q100 (100). The other 96 December 2021 records remain review-only pending syllabus mapping, so the paper is not yet fully cleared for practice use.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec21/dec2125.pdf; FINAL answer key https://gujaratset.ac.in/assets/anskey/paperII/dec21/dec2125.pdf; syllabus https://gujaratset.ac.in/assets/syllabus/25.pdf.
- Next batch: Social Work Code 25, December 2024 Q24–Q31 (official question paper and final-key URLs resolve).
- The earlier planned Environmental Sciences November 2023 Q88–Q95 batch was not repeated: those canonical records already carry source_verified=true, answer_key_verified=true, review_flag=false and visual-source notes.
- PR #22 remains open and unmerged. No unrelated subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. No CI or Combined Debug APK PASS is claimed.


## 2026-11-18 — Social Work Code 25 December 2024 Q24–Q31 verified
- Pre-batch live canonical audit: Social Work had 423 records, 27 active and 396 review-only. December 2024 had Q1–Q23 transcribed; Q24–Q31 were absent. Total Social Work transcription remaining was 177 (December 2024 Q24–Q100: 77; November 2025 Q1–Q100: 100).
- Visually checked the official GSET December 2024 Social Work Paper-II scan on zero-based PDF page indexes 10 and 11. Q24–Q31 stems and all four English options match the scan; no figures or tables occur in this range. Gujarati-side text was not added.
- Official FINAL answer-key parity: Q24 C, Q25 A, Q26 B, Q27 D, Q28 A, Q29 D, Q30 C, Q31 B — 8/8 exact matches.
- Official Code 25 syllabus mapping: Q24 Unit II (Theories of Personality); Q25 Unit II (Human Behavior and Life Span Development); Q26–Q29 Unit III (Social Group Work); Q30 Unit II (Sociological Concepts / Social Groups); Q31 Unit IV (Community Organization). All eight records have source_verified=true, answer_key_verified=true, syllabus_mapping_status=verified and review_flag=false.
- After batch: Social Work canonical records 431 (before 423, +8); active 35 (before 27, +8); review-only 396 (unchanged). December 2024 is 31/100 transcribed, with Q1–Q23 still review-only pending mapping and Q32–Q100 untranscribed. Remaining Social Work transcription is 169: December 2024 Q32–Q100 (69) and November 2025 Q1–Q100 (100).
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf; FINAL answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf; syllabus https://gujaratset.ac.in/assets/syllabus/25.pdf.
- Next batch: Social Work Code 25, December 2024 Q32–Q39. No previously completed question was repeated.
- PR #22 remains open and unmerged. No unrelated subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. No CI or Combined Debug APK PASS is claimed.


## 2026-11-18 — Social Work Code 25 December 2024 Q32–Q39
- Pre-batch live canonical audit: 431 Social Work records; 35 active and 396 review-only. December 2024 Q1–Q31 were present; Q32–Q39 were absent. Previously committed December 2021 Q32–Q35 and December 2024 Q24–Q31 were not repeated.
- Visually inspected the official GSET December 2024 Social Work Paper-II scan: zero-based PDF page index 12 (Q32–Q35) and 13 (Q36–Q39). English stems and all four options were checked. No figures or tables occur in this range. Gujarati-side transcription was not added.
- Official FINAL answer-key parity: Q32 C, Q33 B, Q34 C, Q35 B, Q36 A, Q37 D, Q38 C, Q39 A — 8/8 exact matches.
- Syllabus review: Q33–Q39 mapped to official Code 25 Unit IV (community organization / development). Q32 (Elizabethan Poor Law) has source and key verification but the official syllabus does not explicitly name the Poor Law; Unit I is provisional only, so Q32 remains review-only with review_flag=true. No unsupported promotion.
- After batch: Social Work canonical records 439 (before 431, +8); active 42 (before 35, +7); review-only 397 (before 396, +1). December 2024 is 39/100 transcribed. Remaining Social Work transcription: 161 (December 2024 Q40–Q100 = 61; November 2025 Q1–Q100 = 100). December 2024 mapping state: 15 verified, 1 provisional, 24 pending/review-only.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf; FINAL answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf; syllabus https://gujaratset.ac.in/assets/syllabus/25.pdf.
- Data commits: questions Q32–Q39 b6bda72fb98f467b4920dcfa2b99f59c5c9d4f1b; retain Q32 review-only f642ddc46f338f16d64c3f8cd65cdc5d8263558f; paper metadata c68d867b28af777fa0dba37d614b44129da7466c and 743bcea86dd8249216e88ae017bff7cd0d6dc731. Checkpoint commit recorded separately after this note.
- Next batch: Social Work Code 25, December 2024 Q40–Q47. PR #22 remains open and unmerged. No unrelated subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. No CI or Combined Debug APK PASS is claimed.


## 2026-11-18 — Social Work Code 25 December 2024 Q40–Q47
- Pre-batch canonical audit: 439 Social Work records (42 active / 397 review-only); December 2024 Q1–Q39 were present. Q40–Q47 were missing. No completed question was repeated.
- Retrieved the exact English stems and four options for Q40–Q47 from the official GSET December 2024 Social Work Paper-II PDF using targeted PDF extraction. No unreadable text was returned; Gujarati-side transcription was not added.
- Official FINAL answer-key parity: Q40 B, Q41 B, Q42 A, Q43 D, Q44 C, Q45 C, Q46 B, Q47 B — 8/8 exact matches.
- Official Code 25 syllabus mapping: Q40 → Unit IV (Social Work with Communities and Social Action / community practice); Q41–Q47 → Unit V (Research in Social Work: research problem, hypothesis, design, descriptive statistics, statistical tests, citing and paraphrasing). All eight records marked source_verified=true, answer_key_verified=true, syllabus_mapping_status=verified, review_flag=false.
- After batch: Social Work canonical records 447 (before 439, +8); active 50 (before 42, +8); review-only 397 (unchanged). December 2024 is 47/100 transcribed. Remaining Social Work transcription: 153 (December 2024 Q48–Q100 = 53; November 2025 Q1–Q100 = 100). December 2024 mapping counters: 23 verified, 1 provisional (Q32), 24 pending (Q1–Q23 and Q32).
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf; FINAL answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf; syllabus https://gujaratset.ac.in/assets/syllabus/25.pdf.
- Data commits: questions Q40–Q47 cebb4c359f3eec28cc3f258c3efedf971fbeda16; paper manifest 046002642de75d882db4f6b017f6c3b28ed68d8d. Checkpoint commit recorded separately after this note.
- Next batch: Social Work Code 25, December 2024 Q48–Q55. PR #22 remains open and unmerged. No unrelated subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. No CI or Combined Debug APK PASS is claimed.


## 2026-11-18 — Social Work Code 25 December 2024 Q48–Q55
- Pre-batch canonical audit: 447 Social Work records (50 active / 397 review-only); December 2024 Q1–Q47 were present. Q48–Q55 were missing. No completed question was repeated.
- Visually checked official GSET December 2024 Social Work Paper-II PDF pages: zero-based page index 16 (Q48), 17 (Q49–Q51), and 18 (Q52–Q55). English stems and all four options checked against the scan.
- Official FINAL answer-key parity: Q48 C, Q49 B, Q50 D, Q51 A, Q52 C, Q53 D, Q54 B, Q55 B — 8/8 exact matches.
- Official Code 25 syllabus mapping: Q48–Q50 → Unit V (Research in Social Work / statistical tests); Q51–Q53 and Q55 → Unit VI (Administration, Welfare and Development Services). Q54 (NITI Aayog chairperson) remains review-only: the official Code 25 syllabus does not explicitly mention NITI Aayog, so no forced mapping was assigned. All eight source and final-key checks are complete.
- After batch: Social Work canonical records 455 (before 447, +8); active 57 (before 50, +7); review-only 398 (before 397, +1). December 2024 is 55/100 transcribed. Remaining Social Work transcription: 145 (December 2024 Q56–Q100 = 45; November 2025 Q1–Q100 = 100). December 2024 mapping counters: 30 verified, 1 provisional (Q32), 25 pending/review-only (Q1–Q23, Q32 and Q54).
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf; FINAL answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf; syllabus https://gujaratset.ac.in/assets/syllabus/25.pdf.
- Data commits: questions Q48–Q55 cee11019257ba03e1f18db4428037ce6b55b9382; paper manifest 8588f363619154c5360eda8a5344481d124bbf41. Checkpoint commit recorded separately after this note.
- Next batch: Social Work Code 25, December 2024 Q56–Q63. PR #22 remains open and unmerged. No unrelated subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. No CI or Combined Debug APK PASS is claimed.


## 2026-11-18 — Social Work Code 25 December 2024 Q56–Q63
- Pre-batch canonical audit: 455 Social Work records (57 active / 398 review-only); December 2024 Q1–Q55 were present. Q56–Q63 were missing. No completed question was repeated.
- Visually checked official GSET December 2024 Social Work Paper-II PDF pages: zero-based page index 18 (Q56), 19 (Q57–Q60), and 20 (Q61–Q63). English stems and all four options checked against the scan.
- Official FINAL answer-key parity: Q56 D, Q57 A, Q58 C, Q59 D, Q60 C, Q61 A, Q62 C, Q63 A — 8/8 exact matches.
- Official Code 25 syllabus mapping: Q57–Q59 and Q62 → Unit VI (Administration, Welfare and Development Services). Q56 (productivity), Q60 (co-operative movement), Q61 (Problems of Social Policy / Richard Titmuss) and Q63 (T. H. Marshall / citizenship in social policy) remain review-only because the official syllabus does not explicitly cover these specific topics. No forced units.
- After batch: Social Work canonical records 463 (before 455, +8); active 61 (before 57, +4); review-only 402 (before 398, +4). December 2024 is 63/100 transcribed. Remaining Social Work transcription: 137 (December 2024 Q64–Q100 = 37; November 2025 Q1–Q100 = 100). December 2024 mapping counters: 34 verified, 1 provisional (Q32), 29 pending/review-only (Q1–Q23, Q32, Q54, Q56, Q60, Q61 and Q63).
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf; FINAL answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf; syllabus https://gujaratset.ac.in/assets/syllabus/25.pdf.
- Data commits: questions Q56–Q63 722b84cf7bed41af59ba0b7549b8ecafa37a4410; paper manifest d9210bfc09a1362555b3191a521b35cdad3cc249. Checkpoint commit recorded separately after this note.
- Next batch: Social Work Code 25, December 2024 Q64–Q71. PR #22 remains open and unmerged. No unrelated subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. No CI or Combined Debug APK PASS is claimed.


## 2026-11-18 — Social Work Code 25 December 2024 Q64–Q71
- Pre-batch canonical audit: 463 Social Work records (61 active / 402 review-only); December 2024 Q1–Q63 were present. Q64–Q71 were missing. No completed question was repeated.
- Visually checked official GSET December 2024 Social Work Paper-II PDF pages: zero-based page index 20 (Q64–Q65), 21 (Q66–Q69), and 22 (Q70–Q71). English stems and all four options checked against the scan.
- Official FINAL answer-key parity: Q64 C, Q65 A, Q66 B, Q67 D, Q68 B, Q69 C, Q70 C, Q71 B — 8/8 exact matches.
- Official Code 25 syllabus mapping: Q66, Q68 and Q69 → Unit VI (Administration, Welfare and Development Services / history, coordination, development services). Q64, Q65, Q67, Q70 and Q71 remain review-only because the official syllabus does not explicitly identify the institutional-redistributive model, social-policy analysis, policy statements, democratic sources of social policy or Article 38. No forced units.
- After batch: Social Work canonical records 471 (before 463, +8); active 64 (before 61, +3); review-only 407 (before 402, +5). December 2024 is 71/100 transcribed. Remaining Social Work transcription: 129 (December 2024 Q72–Q100 = 29; November 2025 Q1–Q100 = 100). December 2024 mapping counters: 37 verified, 1 provisional (Q32), 34 pending/review-only (Q1–Q23, Q32, Q54, Q56, Q60, Q61, Q63–Q65, Q67, Q70 and Q71).
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf; FINAL answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf; syllabus https://gujaratset.ac.in/assets/syllabus/25.pdf.
- Data commits: questions Q64–Q71 cd9110893991245411779329ee78ae14e1be102a; paper manifest 61b19e8b997ec2fb09013895deb1f4bb00c61dab. Checkpoint commit recorded separately after this note.
- Next batch: Social Work Code 25, December 2024 Q72–Q79. PR #22 remains open and unmerged. No unrelated subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. No CI or Combined Debug APK PASS is claimed.


## 2026-11-18 — Social Work Code 25 December 2024 Q72–Q79
- Pre-batch canonical audit: 471 Social Work records (64 active / 407 review-only); December 2024 Q1–Q71 were present. Q72–Q79 were missing. No completed question was repeated.
- Visually checked official GSET December 2024 Social Work Paper-II PDF pages: zero-based page index 22 (Q72–Q73), 23 (Q74–Q76), and 24 (Q77–Q79). English stems and all four options checked against the scan.
- Official FINAL answer-key parity: Q72 B, Q73 B, Q74 C, Q75 C, Q76 C, Q77 B, Q78 B, Q79 C — 8/8 exact matches.
- Source transcription and answer-key verification are complete for all eight. All eight remain review-only because exact mapping to an explicit official Code 25 syllabus topic has not been established. No unsupported syllabus units assigned.
- After batch: Social Work canonical records 479 (before 471, +8); active 64 (unchanged); review-only 415 (before 407, +8). December 2024 is 79/100 transcribed. Remaining Social Work transcription: 121 (December 2024 Q80–Q100 = 21; November 2025 Q1–Q100 = 100). December 2024 mapping counters: 37 verified, 1 provisional (Q32), 42 pending/review-only (including Q1–Q23, Q32, Q54, Q56, Q60, Q61, Q64–Q65, Q67, Q70–Q79).
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf; FINAL answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf; syllabus https://gujaratset.ac.in/assets/syllabus/25.pdf.
- Data commits: questions Q72–Q79 1398aad994a127a9b67b4d90765ccc5abf3f90a6; paper manifest 0f01585987b933da7307ea7e03d96bb32fbb29c0. Checkpoint commit recorded separately after this note.
- Next batch: Social Work Code 25, December 2024 Q80–Q87. PR #22 remains open and unmerged. No unrelated subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. No CI or Combined Debug APK PASS is claimed.


## 2026-11-18 — Social Work Code 25 December 2024 Q80–Q85
- Pre-batch canonical audit: 479 Social Work records (64 active / 415 review-only); December 2024 Q1–Q79 were present. Q80–Q85 were missing. No completed question was repeated.
- Visually checked official GSET December 2024 Social Work Paper-II PDF: Q80 on zero-based page index 24 and Q81–Q85 on index 25. English stems and all four options checked against the scan.
- Official FINAL answer-key parity: Q80 B, Q81 B, Q82 C, Q83 B, Q84 B, Q85 C — 6/6 exact matches.
- Source transcription and final-key verification are complete for all six. All six remain review-only pending exact mapping to explicit Code 25 syllabus topics; no unsupported units assigned.
- After batch: Social Work canonical records 485 (before 479, +6); active 64 (unchanged); review-only 421 (before 415, +6). December 2024 is 85/100 transcribed. Remaining Social Work transcription: 115 (December 2024 Q86–Q100 = 15; November 2025 Q1–Q100 = 100). December 2024 mapping counters: 37 verified, 1 provisional (Q32), 48 pending/review-only.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf; FINAL answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf; syllabus https://gujaratset.ac.in/assets/syllabus/25.pdf.
- Data commits: questions Q80–Q85 759fa0a2deec286e9bb3ed588aef881b431d0b80; paper manifest 98539a2cc12afad3d45c814dd72df0e129fef1c1. Checkpoint commit recorded separately after this note.
- Next batch: Social Work Code 25, December 2024 Q86–Q93. PR #22 remains open and unmerged. No unrelated subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. No CI or Combined Debug APK PASS is claimed.


## 2026-11-18 — Social Work Code 25 December 2024 syllabus-mapping batch
- Re-audited the existing December 2024 Q64–Q85 records against the official GSET Code 25 syllabus: https://gujaratset.ac.in/assets/syllabus/25.pdf
- Promoted 18 already source-verified and final-key-verified records to active using explicit syllabus matches: Q64, Q65, Q67, Q70 → Unit VII; Q71–Q75 and Q77–Q80 → Unit VIII; Q81–Q85 → Unit IX.
- Q76 (Panchayati Raj Institutions) remains review-only because the syllabus does not name this topic explicitly; no unit was forced. All other unresolved questions remain review-only.
- December 2024 Social Work now has 85/100 question stems transcribed, 55 active, and 30 review-only for syllabus mapping. Q86–Q100 remain untranscribed. The official final answer-key parity remains verified for the 85 transcribed records; full 100-question parity is not claimed.
- No Gujarati-side transcription was added in this batch. No other subject, Paper-I, Code 01, Code 02 or Code 28 was modified. PR #22 remains unmerged; no CI or APK pass is claimed.


## Social Work Code 25 — November 2022 syllabus mapping batch (18 November 2026)
- Official source: https://gujaratset.ac.in/assets/syllabus/25.pdf
- 59 of 77 previously unmapped questions (Q27, Q29–Q64 except Q65, Q66–Q76, Q88–Q92, Q94–Q97, Q99–Q100) were assigned only where the official syllabus text gave a direct topic match.
- Unit distribution: Unit II: 2; Unit V: 1; Unit VI: 2; Unit VII: 3; Unit VIII: 26; Unit IX: 11; Unit X: 14.
- These 59 records already had source_verified=true, answer_key_verified=true, and four English options; those values and answers were not changed. Each mapped record now has syllabus_mapping_status=verified, official syllabus source, unit fields, and review_flag=false.
- 18 remain review-only: Q24–Q26, Q28, Q65, Q77–Q87, Q93, Q98. No unsupported mappings were assigned.
- Commits: questions `18d3d27bbeda2983b55bc2ca12bae05426deff71`; manifest `5e059d957bb23e19ee406089f8fb7f0aa623cd55`; manifest note correction `5e531efd855c9be21d6a94da69803519779df8e1`.


## Social Work Code 25 — December 2021 syllabus mapping batch (18 November 2026)
- Official syllabus used: https://gujaratset.ac.in/assets/syllabus/25.pdf
- 95 additional questions were mapped in this batch: 94 first-pass mappings plus Q56 (Article 24 / child labour) after a final explicit constitutional check. Together with the earlier Q32–Q35, 99/100 questions now have verified unit mappings.
- Unit distribution of the 95 new mappings: Unit I: 10; Unit II: 7; Unit III: 6; Unit IV: 3; Unit V: 9; Unit VI: 1; Unit VII: 11; Unit VIII: 32; Unit IX: 9; Unit X: 13.
- Q31 (a general search-engine question) remains review-only because the official Code 25 syllabus provides no defensible unit match.
- Existing source and official final-key checks were preserved; answer letters and question text were not changed. All mapped records were already source_verified and answer_key_verified with four English options.
- Commits: questions `0484b00cdd1b2d8b12bb76878eb0d26ff129244a`, `ee79d05e7076ab431dae34a111bf9a346889337c`; manifest `2761592ce66aef3a25852168bd595620333536d7`, `18473a8f647b944d58b3dcbf89665133f55bb217`.


## Social Work Code 25 — November 2023 syllabus mapping batch (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/25.pdf
- 99/100 questions received verified mappings across Units I–X. Unit distribution: I: 9; II: 14; III: 5; IV: 10; V: 10; VI: 9; VII: 10; VIII: 8; IX: 13; X: 11.
- Q21 (“bug in the ear” / field-work supervision) remains review-only because the Code 25 syllabus does not explicitly identify field-work supervision as a separate topic. No unsupported mapping was assigned.
- Existing source-page checks, official final-key checks, question text, options and answer letters were preserved; all 99 mapped records were already source_verified and answer_key_verified with four English options.
- Commits: questions `217c9a9f558fe241e82f291a06ffbc2f5c8719b6`; manifest `b8244c3d72903af9049c91933c93e137064ca373`.


## Social Work Code 25 — December 2019 syllabus mapping completed (18 November 2026)
- Official Code 25 syllabus: https://gujaratset.ac.in/assets/syllabus/25.pdf
- 100/100 December 2019 questions now have explicit mappings across Units I–X; 100 Active, 0 review-only for syllabus mapping.
- All 100 records already had source_verified=true, answer_key_verified=true and four English options. Question stems, options and answer letters were not modified.
- Manifest: unit_mapping_verified_count=100; unit_mapping_pending_count=0; review_flags_remaining_count=0; status=source_verified_final_key_reconciled_syllabus_mapped.
- Questions file SHA after update: `0ae5e460fbc5fa76bd9b988d3e05cd45a849668f`; manifest SHA: `e715e677f756cab6d046165d738ec145c562d1aa`.


## Social Work Code 25 — November 2022 mapping review continued (18 November 2026)
- 16 additional questions mapped to explicit topics in the official Code 25 syllabus: Q25, Q28, Q65, Q77–Q87, Q93 and Q98.
- November 2022 now has 98/100 verified mappings. Q24 (MOOC) and Q26 (image-file extensions) remain review-only because these are not explicitly identified as Social Work syllabus topics.
- Source and official final-key flags were already verified for all mapped records; answer letters, stems and options were not changed.
- Commits: questions `c1868a3cdff92941824c28eaf51e26acf5d0f9ba`; manifest `f6f32d10d9a610463f0984d4f4fd7c28cc8c824d`.


## Social Work Code 25 — December 2024 syllabus mapping review (18 November 2026)
- 29 additional questions mapped to the official Code 25 syllabus: Q1–Q23, Q32, Q54, Q60, Q61, Q63 and Q76.
- December 2024 now has 84/85 verified mappings. Q56 (productivity as a mathematical input-output relationship) remains review-only because no exact syllabus topic is explicit.
- Q1–Q85 source verification and official FINAL answer-key parity remain unchanged; no question text, options or answer letters were modified. Q86–Q100 are still not transcribed.
- Commits: questions `910f4817af60ed06472eb3453f8742e282ac95da`; manifest `24e67f555d1090b5eef6408cf7c803d3bd4e280d`.


## Social Work Code 25 — December 2024 Q86–Q93 source transcription (18 November 2026)
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf. Visually checked all English stems and four options: Q86–Q90 on zero-based PDF page index 26, Q91–Q92 on index 27, and Q93 on index 28. No figures/tables in this range; Gujarati text was not transcribed.
- Official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf. Exact stored-key matches: Q86 A, Q87 B, Q88 B, Q89 C, Q90 B, Q91 A, Q92 C, Q93 A (8/8). The official key was retained as authoritative.
- Official Code 25 syllabus: https://gujaratset.ac.in/assets/syllabus/25.pdf. Mappings: Q86–Q87 Unit II; Q88–Q91 Unit VIII; Q92–Q93 Unit X. All eight received explicit unit mappings. Q91 remains review-only because option A appears to describe the SC/ST (Prevention of Atrocities) Act more closely than the Protection of Civil Rights Act. Q92 remains review-only because both options B and C describe important purposes of the Juvenile Justice Act and the wording/key needs expert interpretation. Q56 remains review-only for mapping uncertainty.
- After batch: Social Work canonical question file 493 records total; December 2024 is 93/100 transcribed, with 92/93 mapped and three review flags in that paper (Q56, Q91, Q92). December 2024 Q94–Q100 and November 2025 Q1–Q100 remain untranscribed (107 questions total).
- Commits: questions `bfea560d530cdaf478bea27a61459e1cd8bf2ac7`; paper manifest `67d8f5895c3225a0109c6989595d8bd10c3fe622`.
- No other subject, Paper-I, Code 01, Code 02, Code 28, or app UI changed. PR #22 remains open and unmerged. CI/Combined APK status must be checked separately; no APK PASS is claimed.
- Next batch: Social Work Code 25, December 2024 Q94–Q100.


## Social Work Code 25 — December 2024 Q94 (18 November 2026)
- Official GSET December 2024 Social Work paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2425.pdf. Q94 stem and all four options visually checked on zero-based PDF page index 28; no figure/table. Gujarati-side text not transcribed.
- Official FINAL key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2425.pdf. Q94 = C; stored answer matches exactly.
- Official Code 25 syllabus: https://gujaratset.ac.in/assets/syllabus/25.pdf. Q94 mapped to Unit X (Social Work with Families; family dynamics and interventions).
- December 2024 now 94/100 transcribed; 93 mapped. Review-only: Q56 (mapping), Q91 and Q92 (official-key/question wording requires subject-expert review). Q95–Q100 remain untranscribed: attempts to render official PDF page indexes 29–31 timed out, and direct PDF retrieval failed. No transcription or visual verification is claimed for Q95–Q100.
- Commits: questions `7d9ac14059180b0ee7480a2134d0572abd9deaa1`; paper manifest `910a49a882300fbcae0895fe2ca718ee24ba4dbd`.
- PR #22 remains open and unmerged. No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. No CI/Combined APK PASS is claimed.
- Next: continue Q95–Q100 only after official PDF pages are retrievable; otherwise switch to another independently verifiable subject batch.


## Sanskrit Code 07 — November 2023 Q1–Q8 official syllabus mapping (18 November 2026)
- Official syllabus reviewed: https://gujaratset.ac.in/assets/syllabus/07.pdf (printed pages 4–5; PDF indexes 3–4).
- Mapped eight already source-verified and final-key-verified questions without changing stems, options or answers: Q1 Unit VIII (Kavyashastra / Kavyalakshana / Alankara); Q2 Unit VI (Bhartrihari / Vakyapadiya); Q3–Q8 Unit VI (Paninian grammar, case usage, Anga-sanjna, Agama, Sandhi and Samasa).
- Sanskrit canonical file: 192 records. Verified syllabus mappings increased from 14 to 22; pending official mappings decreased from 178 to 170. No question was promoted or marked source-verified by this mapping-only batch; no answer or transcription changed.
- Questions commit: `41ac81955e5bcb4881c7d3666e95daa020d89904`. PR #22 remains open and unmerged. Other subjects and protected areas remain untouched.
- Next mapping batch: Sanskrit November 2023 Q9–Q16, subject to exact fit in the official syllabus.


## Sanskrit Code 07 — November 2023 Q9–Q16 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight existing source/key-verified records without changing question text, options or answers: Q9–Q10 Unit VI (Paninian grammar); Q11 Unit VIII (Chhanda); Q12 Unit IV (Patanjali Yoga Sutra); Q13 Unit I (Vedic literature); Q14 Unit IV (Sankhya); Q15 Unit IX (epigraphy/Brahmi/Ashoka); Q16 Unit VIII (Kavyaprakasha and Kavyaprayojana).
- Sanskrit mappings: 22 → 30 verified; pending official syllabus mappings: 170 → 162 (192 canonical records). No source verification or question promotion was claimed.
- Questions commit: `de587314821beb4dd1596db52f60f841565b8ee5`. PR #22 remains open and unmerged; other subjects and protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q17–Q24, only where an explicit official syllabus fit exists.


## Sanskrit Code 07 — November 2023 Q17–Q24 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight source/key-verified records without changing text/options/answers: Q17 Unit VIII (Buddhacharita); Q18–Q19 Unit II (Vedic/Rigvedic literature); Q20 Unit I (Vedanga Shiksha); Q21 Unit II (Rkpratishakhya); Q22 Unit VI (Karaka/Paninian grammar); Q23 Unit II (Brihadaranyaka Upanishad); Q24 Unit VIII (Bharata Natyashastra/Rasa).
- Sanskrit verified syllabus mappings: 30 → 38; pending: 162 → 154 (192 canonical records). No source verification or activation was claimed.
- Questions commit: `9a0b3e002e7780b3a3c6b541084cfa357d4a61fc`. PR #22 remains open and unmerged; all other subjects and protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q25–Q32, only where explicit syllabus coverage is present.


## Sanskrit Code 07 — November 2023 Q25–Q32 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight source/key-verified records without modifying question text/options/answers: Q25 Unit I (Vedanga Shiksha); Q26 Unit VIII (Sanskrit drama); Q27 Unit IX (Puranic literature); Q28 Unit VI (grammar); Q29 Unit VIII (Chhanda); Q30 Unit IV (Nyaya philosophy); Q31 Unit VIII (Nalachampu); Q32 Unit VIII (Vakroktijivita/Kuntaka).
- Sanskrit verified syllabus mappings: 38 → 46; pending: 154 → 146 (192 canonical records). No source verification or activation was claimed.
- Questions commit: `35f28c46007c305c9686eaaf5bac8caf54ed94d9`. PR #22 remains open and unmerged; other subjects and protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q33–Q40, only where explicit syllabus coverage exists.


## Sanskrit Code 07 — November 2023 Q34–Q40 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped seven existing source/key-verified records without changing text/options/answers: Q34–Q37 Unit IV (Vedanta and Sankhya); Q38–Q40 Unit VIII (Kavyashastra, Alankara and Rasa theory).
- Q33 is absent from the current canonical Sanskrit JSON for this session; it was not created or inferred. It remains a separate data-completeness check.
- Sanskrit verified mappings: 46 → 53; pending: 146 → 139 (192 canonical records). No source verification or activation was claimed.
- Questions commit: `5825f2e4b8ff650f8540a9229221d554cb8b1f78`. PR #22 remains open and unmerged; all other subjects and protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q41–Q48, only where exact syllabus coverage exists.


## Sanskrit Code 07 — November 2023 Q41–Q48 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight source/key-verified records without modifying question text/options/answers: Q41 Unit VIII (Venisamhara); Q42 Unit X (Yajnavalkya Smriti, Vyavahara); Q43–Q45 Unit X (historical epigraphy); Q46 Unit VIII (dramatic theory); Q47 Unit VIII (Uttararamacharita); Q48 Unit VIII (Ratnavali).
- Sanskrit verified mappings: 53 → 61; pending: 139 → 131 (192 canonical records). Q33 remains absent from the current canonical JSON; it was not fabricated.
- Questions commit: `01ca95d8e02286210103c89b3c7ad51e2b003e57`. PR #22 remains open and unmerged; all other subjects and protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q49–Q56, subject to exact syllabus coverage.


## Sanskrit Code 07 — November 2023 Q49–Q56 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight source/key-verified records without changing text/options/answers: Q49 Unit X (Kautilya Arthashastra); Q50–Q51 Unit IX (Ramayana/Purana); Q52–Q54 Unit II (Nirukta, Hiranyagarbha Sukta, Taittiriya Upanishad); Q55 Unit VI (Kashikavritti/grammar); Q56 Unit V (Grassmann's Law and phonetic change).
- Sanskrit verified mappings: 61 → 69; pending: 131 → 123 (192 canonical records). Q33 remains absent from the canonical file and is not fabricated.
- Questions commit: `4f7e9c0ca1c3d1cb6e03ef86a484f64393ac6737`. PR #22 remains open and unmerged; other subjects and protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q57–Q64.


## Sanskrit Code 07 — November 2023 Q57–Q64 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight source/key-verified records without modifying text/options/answers: Q57 Unit V (phonetics); Q58 Unit IV (Sankhya); Q59 Unit V (phonetic classification); Q60 Unit VI (Samasa); Q61 Unit X (Brahmi decipherment); Q62 Unit II (Vedic accents); Q63 Unit V (linguistics); Q64 Unit VI (Sandhi).
- Sanskrit verified mappings: 69 → 77; pending: 123 → 115 (192 canonical records). Q33 remains absent and uncreated.
- Questions commit: `3f33ef89a0f9b59142d0a180c3e7341f7d46c7d5`. PR #22 remains open and unmerged; all other subjects and protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q65–Q72.


## Sanskrit Code 07 — November 2023 Q65–Q72 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight source/key-verified records to Unit VI: Q65–Q67 and Q72 (Paninian grammar: Samasa, Sandhi, verbal forms and case inflection); Q68–Q71 (Bhartrihari/Vakyapadiya and the nature of Shabda).
- Sanskrit verified mappings: 77 → 85; pending: 115 → 107 (192 canonical records). No question text/options/answers or source flags changed.
- Questions commit: `2da75d353fdf809e6d49fa6f82140844ab1d76e2`. PR #22 remains open and unmerged; all other subjects and protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q73–Q80.


## Sanskrit Code 07 — November 2023 Q73–Q79 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped seven source/key-verified records without modifying question text/options/answers: Q73 Unit II (Vedic hymn); Q74–Q75 Unit VI (Samasa/Karaka); Q76 and Q78 Unit II (Rigvedic hymns); Q77 Unit X (Manusmriti); Q79 Unit VIII (Visheshokti Alankara).
- Q80 remains pending: the cited Vishrutacharita is not explicitly named in the prescribed literary works list; no unsupported unit assigned.
- Sanskrit verified mappings: 85 → 92; pending: 107 → 100 (192 canonical records). Q33 remains absent and uncreated.
- Questions commit: `ba10c6af8526cdc4c43fba32f38f677140baf550`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q81–Q88, only where explicit coverage exists.


## Sanskrit Code 07 — November 2023 Q81–Q88 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight source/key-verified records without changing text/options/answers: Q81–Q83 Unit VIII (Chhanda and Dhvani/Kavyashastra); Q84–Q86 Unit VI (Paninian grammar, Mahabhashya and Vakyapadiya); Q87 Unit IV (Badarayana Brahmasutra); Q88 Unit VIII (Uttararamacharita).
- Sanskrit verified mappings: 92 → 100; pending: 100 → 92 (192 canonical records). Q33 remains absent and Q80 remains on hold pending an explicit syllabus fit.
- Questions commit: `7c49bafd282dfb0aadc3d824d7315cb50968e6d1`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q89–Q96.


## Sanskrit Code 07 — November 2023 Q89–Q96 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped seven source/key-verified records without changing text/options/answers: Q89 Unit IV (Indian philosophical systems); Q90 Unit VIII (Magha); Q91 Unit IX (Ramayana); Q93 Unit VI (verb forms); Q94 Unit IV (Patanjali Yoga Sutra); Q95 Unit VIII (Natyashastra); Q96 Unit II (Vishvamitra-Nadi Sukta).
- Q92 (Varnikar's Shivrajyodaya) remains pending because the author/work is not explicitly included in the official prescribed author/text list; no forced unit assigned.
- Sanskrit verified mappings: 100 → 107; pending: 92 → 85 (192 canonical records). Q33 and Q80 remain separate unresolved holds.
- Questions commit: `03221f701f0901a6807234f8523f30466122b876`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next mapping batch: Sanskrit November 2023 Q97–Q100, then audit the next paper's records.


## Sanskrit Code 07 — November 2023 Q97–Q100 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped four source/key-verified records without changing text/options/answers: Q97 Unit II (Aksha Sukta); Q98 Unit IV (Jain philosophy); Q99 Unit VIII (Naishadhiyacharita/Sriharsha); Q100 Unit VIII (Kiratarjuniya).
- Sanskrit verified mappings: 107 → 111; pending: 85 → 81 (192 canonical records). Q33 remains absent from the November 2023 canonical set; Q80 and Q92 remain unmapped due to no explicit prescribed-text fit.
- Questions commit: `c037195522aae7d75a8ac545e3420d339f593e3c`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next: audit Sanskrit December 2024 Q1–Q8 mapping; do not assume that other sessions have the same unit distribution.


## Sanskrit Code 07 — November 2025 Q1–Q8 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight existing source-verified and final-key-verified records without changing stems/options/answers: Q1–Q2 Unit II (Taittiriya/Kena Upanishads); Q3 Unit VIII (Chhanda); Q4–Q7 Unit IV (Mimamsa, Vaisheshika, Sankhya and Yoga); Q8 Unit VIII (prescribed Sanskrit authors/works).
- All eight passed source and final-key gates before mapping; no source flags or activation changed.
- Sanskrit total verified mappings: 111 → 119; pending official mappings: 73 → 65 (192 canonical records). November 2023 Q33 absent; Q80 and Q92 held pending explicit fit.
- Questions commit: `d6956a3d970e2102393174877b43a94cdc2ccc49`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next batch: Sanskrit November 2025 Q9–Q16; inspect source/key flags individually before mapping.


## Sanskrit Code 07 — November 2025 Q9–Q16 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped seven existing source/key-verified records without changing text/options/answers: Q9 Unit IV (Buddhist philosophy); Q10 Unit I (Yajnavalkya Shiksha); Q11–Q13 Unit IV (Vedanta/Yoga); Q14 Unit VIII (Raghuvamsa); Q16 Unit IV (Sankhya).
- Q15 (V. Raghavan's birth year) remains pending because the official syllabus does not explicitly list this modern scholar as a prescribed author/topic.
- Sanskrit verified mappings: 119 → 126; pending: 65 → 58 (192 records). No source or key flags changed.
- Questions commit: `c612e1f7fc7274e190415764a52c64ddf4e8abc6`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next batch: Sanskrit November 2025 Q17–Q24, subject to source/key and syllabus checks.


## Sanskrit Code 07 — November 2025 Q17–Q24 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight existing source/key-verified records without changing text/options/answers: Q17 Unit VIII (Riti/Kavyashastra); Q18–Q19 Unit X (Arthashastra/Manusmriti); Q20–Q23 Unit VIII (Rasa, Guna, Shabdashakti and Dasharupaka); Q24 Unit IV (Mimamsa/Arthasangraha).
- Sanskrit verified mappings: 126 → 134; pending: 58 → 50 (192 records). Q15 remains pending; no source/key flags changed.
- Questions commit: `9244caf18c989b3bc5670f4c7fd8b0d8de3dc475`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next mapping batch: Sanskrit November 2025 Q25–Q32.


## Sanskrit Code 07 — November 2025 Q25–Q32 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped seven source/key-verified records without changing text/options/answers: Q25–Q26 Unit IV (Charvaka and Patanjali Yoga); Q27 Unit VIII (Abhijnana Shakuntalam); Q28 Unit VI (Sphota/Vakyapadiya); Q30–Q31 Unit VI (grammar); Q32 Unit VIII (Lakshana/Shabdashakti).
- Q29 (Ramananda as commentator of Tattvadipika) remains pending because this specific work/commentator is not explicit in the published syllabus.
- Sanskrit verified mappings: 134 → 141; pending: 50 → 43 (192 records). Q15 and Q29 held; no source/key flags changed.
- Questions commit: `e61b659d2a39a3532b6d73b19854bb66986c29b9`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next batch: Sanskrit November 2025 Q33–Q40.


## Sanskrit Code 07 — November 2025 Q33–Q39 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped seven source/key-verified records without changing text/options/answers: Q33 Unit VIII (Arthashlesha); Q34 and Q36 Unit II (Vedic deities); Q35 Unit V (phonetics); Q37 Unit VI (Dvandva); Q38 Unit VIII (Mudrarakshasa); Q39 Unit V (historical linguistics/Kentum-Satem).
- Q40 (Trivikrama Bhatta verse) remains pending because the poet is not explicitly listed in the official prescribed author list.
- Sanskrit verified mappings: 141 → 148; pending: 43 → 36 (192 records). Q15, Q29 and Q40 remain held.
- Questions commit: `86beb401c057823912ebd9cc8b024addbe5fd0ec`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next batch: Sanskrit November 2025 Q41–Q48.


## Sanskrit Code 07 — November 2025 Q41–Q48 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight source/key-verified records without changing text/options/answers: Q41 Unit X (Yajnavalkya Smriti); Q42–Q43 Unit VIII (Natyashastra/dramaturgy); Q44–Q46 Unit V (phonetics); Q47 Unit II (Vedic grammar); Q48 Unit VI (Paninian grammar).
- Sanskrit verified mappings: 148 → 156; pending: 36 → 28 (192 records). Q15, Q29 and Q40 remain held; no source/key flags changed.
- Questions commit: `bbd4a1a191c823cb29517f7f274756b2cdc6f6b8`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next batch: Sanskrit November 2025 Q49–Q56.


## Sanskrit Code 07 — November 2025 Q49–Q56 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped seven source/key-verified records without changing text/options/answers: Q49–Q52 Unit VI (Paninian verbal morphology and derivation); Q54 Unit X (writing traditions); Q55 Unit IX (history of writing); Q56 Unit X (James Prinsep/Ashokan Brahmi inscriptions).
- Q53 is absent from the current canonical JSON; it was not created or inferred. No unsupported mapping was assigned.
- Sanskrit verified mappings: 156 → 163; pending: 28 → 21 (192 records). Q15, Q29, Q40 and Q53 remain missing/held as noted in the subject audit.
- Questions commit: `d4ec756207bab7ed125d68693e56a02411786f9c`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next batch: Sanskrit November 2025 Q57–Q64.


## Sanskrit Code 07 — November 2025 Q57–Q64 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped eight source/key-verified records without changing text/options/answers: Q57–Q60 Unit IX (Ramayana/Mahabharata/Itihasa-Purana); Q61 Unit X (Manava/ancient polity); Q62 Unit I (Brahmana literature); Q63 Unit VIII (Natyashastra); Q64 Unit IV (Mimamsa/Parisankhya Vidhi).
- Sanskrit verified mappings: 163 → 171; pending: 21 → 13 (192 records). Q15, Q29, Q40 and Q53 remain missing/held as recorded.
- Questions commit: `b277e91c06f584aefa78ebb0c40ee754cb5a62d6`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next mapping batch: Sanskrit November 2025 Q65–Q72.


## Sanskrit Code 07 — November 2025 Q65–Q72 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/07.pdf. Mapped six source/key-verified records without changing text/options/answers: Q65 Unit IV (philosophical concept of Vikara); Q66–Q67 Unit VIII (Dashakumaracharita/Kadambari); Q68 Unit I (Vedic mantra classification); Q69–Q70 Unit IV (Nyaya inference and Upadhi).
- Q71 remains pending because the quoted verse is not clearly anchored to a prescribed text or explicit syllabus item. Q72 was already verified and was not rewritten.
- Sanskrit verified mappings: 171 → 177; pending: 13 → 7 (192 records). Remaining pending: Q71, Q80, Q92, Q15, Q29 and Q40. Q33 and Q53 are absent from canonical data.
- Questions commit: `7abb5ffc90f4dd1201414fef96a76c0c942764b8`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next: final audit of the seven remaining pending mappings and missing question IDs; do not force unsupported mappings.


## Sanskrit Code 07 — branch-content audit correction and November 2025 Q73/Q77/Q81–Q84/Q95 mapping (18 November 2026)
- A direct audit of the current branch blob found 15 pending mappings, not the earlier interim count of 7. The previous summary undercounted the remaining queue; this correction supersedes that interim figure.
- Seven source/key-verified records mapped using https://gujaratset.ac.in/assets/syllabus/07.pdf: Q73 Unit II (Shakapuni/Nirukta); Q77 Unit IV (Vedanta/Dama); Q81–Q82 Unit I (Vedic chronology/Kalpa); Q83 Unit V (linguistics); Q84 Unit VIII (Abhinaya); Q95 Unit II (Samaveda/Samagana).
- Q79 (Vichitra Parishadyatra) and Q87 (Vikramabahu's chamberlain) remain pending because the relevant author/work is not explicit in the prescribed list. Other held records: Nov 2023 Q80/Q92; Nov 2025 Q15/Q29/Q40/Q71.
- Current canonical status after correction: 184/192 mappings verified; 8 pending (the six held items above plus Q79 and Q87). Two absent question IDs, Nov 2023 Q33 and Nov 2025 Q53, are not fabricated.
- Questions commit: `2f1501ecc2d4188ae9ca8c5bcb791bbc19f57937`. PR #22 remains open/unmerged; no CI/Combined APK PASS claimed.


## Geography Code 24 — November 2022 Q1–Q9 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Nine source-verified and final-key-verified questions mapped without changing stems/options/answers: Q1 Unit X (Kumaon Himalaya); Q2 Unit VI (Detour Index/transport); Q3 Unit VII (social and cultural geography); Q4 Unit VI (regional/economic models); Q5 Unit VII (cultural diffusion); Q6 Unit V (population distribution); Q7–Q9 Unit VIII (geographic thought, positivism and paradigm shift).
- November 2022 manifest: 100/100 source-verified and final-key-reconciled; 9 mappings verified, 91 pending. The nine mapped records are no longer review-only.
- Questions commit: `9801975ba1722f1447a6bf7b909331ff8636ff36`; manifest commit: `98611eb1d8458c5c18cb02e763c0106627f8c99b`. PR #22 remains open and unmerged. Other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q10–Q18, only after checking exact question content and official syllabus fit.


## Geography Code 24 — November 2022 Q10–Q18 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped nine source/key-verified records without changing text/options/answers: Q10 Unit VIII (Greek geographers); Q11 Unit IX (rank correlation); Q12 Unit II (tropical cyclones); Q13 Unit IX (Lorenz curve/inequality); Q14 Unit IV (environmental treaties); Q15–Q16 Unit X (Indian dams/rivers and population density); Q17–Q18 Unit VII (Indian Ocean geopolitics and federalism).
- November 2022 now has Q1–Q18 mapped and verified; Q19–Q100 remain pending (82). Manifest reflects 18 verified mappings and 82 pending.
- Questions commit: `52aa8ecc5daec7fbef243c3f29ae1216331a64bf`; manifest commit: `7bcd8573f2237fa618ac734117309948a05001c8`. PR #22 remains open and unmerged; other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q19–Q27.


## Geography Code 24 — November 2022 Q19–Q27 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped eight source/key-verified records: Q19 Unit VII (federalism); Q21–Q24 Unit I (continental drift, earthquakes, plate tectonics and faulting); Q25 Unit IV (Urban Heat Island); Q26–Q27 Unit IX (aerial photography/photogrammetry and spatial data).
- Q20 (chronology of religions) remains unmapped because the syllabus lists religion in the context of spatial distribution of social groups, not a chronology of world religions.
- Q24 is mapped but review-flagged: the stem appears to describe strike-slip faulting while the official key says A (Normal fault). Official answer A is retained; no correction is made without authority.
- November 2022 now has 26 mappings verified, 74 mapping-pending (Q20 and Q28–Q100), and 1 additional content review flag (Q24); manifest review count 75.
- Questions commit: `44264c27a4d0b7d9b1fb1b0f1b34e7574181144e`; manifest commit: `32fd9210048ba0e3a112567ccda2d796fb1c0650`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q28–Q36.


## Geography Code 24 — November 2022 Q28–Q36 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped nine source/key-verified records: Q28–Q29 Unit IX (GIS/statistics); Q30 Unit IV (ecosystem energy flow); Q31 Unit I (weathering); Q32–Q34 Unit III (ocean salinity, trench relief and tides); Q35–Q36 Unit IV (ecological pyramids and water pollution).
- November 2022 now has Q1–Q19 and Q21–Q36 mapped (35 total); Q20 and Q37–Q100 remain pending (65). Q24 remains one additional review flag; manifest review count 66.
- Questions commit: `8ea413394f642afd4a71d77646c1880e93309e5d`; manifest commit: `bf7059cb5e0832c036fe9253e527cfcbc760a577`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q37–Q45.


## Geography Code 24 — November 2022 Q37–Q45 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped nine source/key-verified records: Q37–Q38 Unit IV (Agenda 21/environmental management and water pollution); Q39–Q41 Unit II (thunderstorms, hurricanes and Koppen classification); Q42 Unit IV (environmental organisations); Q43 Unit VII (tribal geography); Q44 Unit V (Mobility Transition Theory); Q45 Unit X (Gujarat sex ratio).
- Q42 remains review-flagged: official key D is retained, but WWF is an environmental organisation and the keyed option appears questionable. Q24 remains review-flagged for the fault-type discrepancy. No official answer was changed.
- November 2022 now has 44 mapped, 56 mapping-pending (Q20 and Q46–Q100), plus 2 content review flags; manifest review count 58.
- Questions commit: `4e0eeed4c237cde287d32e0d21e0700a888e1bf9`; manifest commit: `b4b209c301ead9318724b3705507038e81ba65e7`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q46–Q54.


## Geography Code 24 — November 2022 Q46–Q53 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped eight source/key-verified records: Q46 Unit III (wind-driven ocean circulation); Q47 Unit VII (Heartland/Rimland/Shatterbelt); Q48 Unit V (Mumford's urban development); Q49 Unit I (folding/nappes); Q50–Q52 Unit VIII (Greek geographers, Ritter and positivism); Q53 Unit IX (factor analysis).
- Q54 remains pending because its matching concepts span Units V and VI and no single unit is unambiguous. Q20 also remains pending. Q24 and Q42 remain content-review flags with official keys preserved.
- November 2022 now has 52 mapped, 48 mapping-pending (Q20 and Q54–Q100), and 2 content review flags; manifest review count 50.
- Questions commit: `6a4d361b8c577ef8dd8f5e18da6f10345efe6e12`; manifest commit: `52e92f4a4507f8c44a58293b10525627155cecb9`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q55–Q63.


## Geography Code 24 — November 2022 Q55–Q63 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped nine source/key-verified records: Q55–Q59 Unit II (winds, cloudburst, air masses, pressure belts, insolation/temperature); Q60 Unit IV (ecosystem); Q61–Q62 Unit IX (thematic mapping and sampling); Q63 Unit VII (social well-being).
- November 2022 now has 61 mapped, 39 mapping-pending (Q20, Q54 and Q64–Q100), plus 2 content-review flags (Q24, Q42); manifest review count 41.
- Questions commit: `13dbfc87c8c2be949fa87ac4885632c4174452ef`; manifest commit: `d4e30a2fa90eafc48cc0d8b7248ccf442a8f7e11`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q64–Q72.


## Geography Code 24 — November 2022 Q64–Q72 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped nine source/key-verified records: Q64 Unit VII (cultural realm); Q65–Q67 Unit I (avalanche, Penck slope model, volcanoes); Q68 Unit II (cold waves/westerlies); Q69 Unit III (tides); Q70–Q72 Unit X (Indian minerals/industries, earthquake hazards and roads).
- November 2022 now has 70 mappings verified, 30 mapping-pending (Q20, Q54 and Q73–Q100), plus 2 content-review flags (Q24/Q42); manifest review count 32.
- Questions commit: `a57182b9ed6e9607d62aa75119e51b87cb55756b`; manifest commit: `7823317742036db5dd2b38e4ecff6789883408c1`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q73–Q81.


## Geography Code 24 — November 2022 Q73–Q81 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped nine source/key-verified records: Q73–Q77 Unit X (Indian soils, planning, monsoon, sex ratio and population growth); Q78–Q80 Unit III (pycnocline, ocean relief and tsunami); Q81 Unit V (natural increase of population).
- November 2022 now has 79 mappings verified, 21 mapping-pending (Q20, Q54 and Q82–Q100), plus 2 content-review flags (Q24/Q42); manifest review count 23.
- Questions commit: `6b01a665892c93607e0dbe99dec85796af43d3b4`; manifest commit: `2bde26cdf54aaa422de1300bf1087e544aeb4e7e`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q82–Q90.


## Geography Code 24 — November 2022 Q82–Q90 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped nine source/key-verified records: Q82–Q85 Unit V (demographic transition, optimum population, Central Place Theory and migration); Q86 Unit III (Gulf Stream); Q87–Q90 Unit VI (Myrdal, Weber, crop-combination methods and Von Thunen).
- November 2022 now has 88 mappings verified, 12 mapping-pending (Q20, Q54 and Q91–Q100), plus 2 content-review flags (Q24/Q42); manifest review count 14.
- Questions commit: `0e8552bdaa431c1d1658ad0699754f5c449b7089`; manifest commit: `a78e0b64001f7f021ecd9e03fd6ad03a6f41583d`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next batch: Geography November 2022 Q91–Q100 and close the paper mapping audit.


## Geography Code 24 — November 2022 Q91–Q100 official syllabus mapping (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped ten source/key-verified records: Q91–Q93 Unit VI (resource management, economic sectors and Estancia); Q94 Unit III (West Australian current); Q95–Q96 Unit IV (resource conservation and global warming); Q97 Unit VIII (Humboldt/Ritter/Darwin); Q98–Q100 Unit IX (map scales and statistical/thematic representations).
- November 2022 mapping audit complete: 98/100 mapped; Q20 (chronology of religions) and Q54 (mixed Unit V/VI concepts) remain pending rather than forcing a unit. Q24 and Q42 remain content-review flags; official final-key letters preserved. Manifest review count 4 (2 mapping holds + 2 content flags).
- Questions commit: `0f8bbee9f909dfdddf2c481fc266381420ddc6b0`; manifest commit: `257cd6da72fadb61179ceeea64305a8698aeb898`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next: audit the three Geography provisional mappings from August 2017, then proceed to November 2022 review-only items Q20/Q54 only if explicit evidence is found.


## Geography Code 24 — September 2018 Q1–Q6 mapping and Nov 2022 Q95 refinement (18 November 2026)
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mapped the six already source/key-verified September 2018 records: Q1 Unit VIII (Humboldt/Kosmos); Q2 Unit X (Indian river deltas); Q3 Unit II (CO2/greenhouse effect); Q4 Unit III (West Australian Current); Q5 Unit V (transhumance); Q6 Unit X (literacy/education). Q7–Q100 remain untranscribed.
- Refined November 2022 Q95 to Unit VI because the official syllabus explicitly places natural resource management in Geography of Economic Activities and Regional Development. November 2022 now 99 mapped, 1 mapping hold (Q20), plus Q24/Q42 content-review flags.
- Geography canonical file now has 298 verified mappings, 4 provisional mappings, and 2 pending mappings; 6 review-only flags remain (Q20, Q24, Q42, Q54, plus four provisional records remain separately provisional). September 2018 still has 94 untranscribed questions.
- Questions commit: `93a81678291f622bf6cf7b80d2fc0d0e26791bc7`; manifest commit: `9e23bc561118afbe31492cf92500680dce6bc966`. PR #22 remains open/unmerged; other subjects/protected areas untouched.
- Next: audit the four provisional Aug 2017/Sept 2016 records and the two mapping holds, then continue transcription for Sep 2018.


## Audit corrections and Social Work Nov 2025 source blocker (18 November 2026)
- Geography manifest correction: November 2022 is 98/100 mapped, not 99/100. Q20 and Q54 both remain unmapped; Q95 was a unit refinement of an already mapped record, not a new mapping. Q24/Q42 remain content-review flags. Overall Geography: 298 verified, 4 provisional, 2 pending; review flags currently 4.
- Social Work Nov 2025: official FINAL answer key confirmed for all 100 questions at https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2525.pdf. Official question paper URL recorded as https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2525.pdf. The official PDF is 10.86 MB and exceeded the web fetch limit; Firecrawl retrieval was not run because connected-app credits were exhausted. No question text/options were transcribed. Paper remains blocked and not practice-ready.
- Manifest commits: Geography `5ff5f3fb4ed0e4d7da2ff4a44d082254520fa31b`; Social Work `598fb9334f3b10511bfda4d8b377742917118be2`. PR #22 remains open/unmerged; no CI result is claimed for the latest head.


## Final count clarification — Geography Code 24 (18 November 2026)
- Current canonical status is 298 `verified`, 4 `provisional`, 2 `pending` out of 304 records. The four `review_flag=true` records are exactly Nov 2022 Q20, Q24, Q42 and Q54. The four provisional records (Aug 2017 Q10, Q21, Q44 and Sep 2016 Q37) are a separate mapping state, not review flags.
- November 2022 manifest: 98 mapped, 2 pending; content review flags Q24/Q42; Q20/Q54 are mapping holds. September 2018: Q1–Q6 mapped; Q7–Q100 still untranscribed.


## 2026-11-19 — Environmental Sciences Code 26 November 2023 Q1–Q10 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q1–Q10 against official printed pages 3–5 (PDF zero-based page indexes 2–4). All ten stems and all four options match the official scan. Q8's two-column institute/location matching table was checked; no figures occur in this range.
- Official final-key letters B, C, D, A, A, C, D, A, B, C match the stored answers 10/10. Question text, options, and answer letters were not changed.
- Syllabus re-audit: Q1 Unit I; Q2 Unit X; Q3–Q5 Unit I; Q6 Unit IV; Q7 Unit I; Q10 Unit I remain verified. Q8 (environmental institute/location matching) and Q9 (author of *Silent Spring*) are now review-only: the official syllabus does not explicitly prescribe those items, so their previous Unit VI/Unit IV assignments were removed. No unit guessed.
- Before → after: active 300 → 298; review-flagged 0 → 2; verified mappings 300 → 298; mapping pending 0 → 2; independent second-pass verified 9 → 19; pass-1 records still awaiting second pass 291 → 281. All 300 remain source-verified and final-key matched. The two review flags are syllabus-only; the review-queue JSON remains empty.
- Evidence batch: GSET-ENV26-NOV2023-Q001, GSET-ENV26-NOV2023-Q002, GSET-ENV26-NOV2023-Q003, GSET-ENV26-NOV2023-Q004, GSET-ENV26-NOV2023-Q005, GSET-ENV26-NOV2023-Q006, GSET-ENV26-NOV2023-Q007, GSET-ENV26-NOV2023-Q008, GSET-ENV26-NOV2023-Q009, GSET-ENV26-NOV2023-Q010. Cumulative independent second-pass IDs: 19.
- Next batch: Environmental Sciences November 2023 Q11–Q20 independent second-pass; inspect official pages and re-check the four options and final-key letters before updating.
- No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.


## 2026-11-19 — Environmental Sciences Code 26 November 2023 Q11–Q20 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q11–Q20 against official printed pages 5–6 (PDF zero-based page indexes 4–5). Q11–Q18 are on printed page 5; Q19–Q20 are on printed page 6. All ten stems and all four options match the official scan. No figures or tables occur.
- Official final-key letters B, D, A, A, C, A, A, C, D, B match the stored answers 10/10. All ten records map to Unit II, supported by the official syllabus topics (environmental chemistry, calorimetry, toxic chemicals, pesticides, radioisotopes and analytical methods). No question text, options, answer letters or unit fields changed.
- Before → after: independent second-pass verified 19 → 29; pass-1 records still awaiting second pass 281 → 271. Canonical questions remain 300; active 298; review-only 2 (Q8/Q9 syllabus holds); mappings verified 298, pending 2; source and final-key verified 300/300.
- Evidence IDs: GSET-ENV26-NOV2023-Q011, GSET-ENV26-NOV2023-Q012, GSET-ENV26-NOV2023-Q013, GSET-ENV26-NOV2023-Q014, GSET-ENV26-NOV2023-Q015, GSET-ENV26-NOV2023-Q016, GSET-ENV26-NOV2023-Q017, GSET-ENV26-NOV2023-Q018, GSET-ENV26-NOV2023-Q019, GSET-ENV26-NOV2023-Q020. Cumulative independent second-pass IDs: 29.
- Next batch: Environmental Sciences November 2023 Q21–Q30; inspect official pages and re-check stems, four options, final-key letters and syllabus mapping before updating.
- No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.


## 2026-11-20 — Environmental Sciences Code 26 November 2023 Q21–Q30 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q21–Q30 against official printed pages 6–8 (PDF zero-based page indexes 5–7). Q21–Q24 are on printed page 6, Q25–Q29 on page 7, and Q30 on page 8. All ten stems and all four options match the scan. Q25's Column I/Column II matching table was checked; no figures occur.
- Official final-key letters D, B, B, B, A, B, B, B, B, A match the stored answers 10/10. No question wording, option wording or answer letter changed.
- Syllabus re-audit: Q21–Q30 all map directly to Unit III (Environmental Biology). Corrected Q24 from Unit II because Unit III explicitly lists acute/chronic toxicity; Q25 from Unit VI because Unit III explicitly covers community ecology and ecological interactions; and Q30 from Unit IV because Unit III explicitly covers biodiversity and conservation. Q8 and Q9 remain the only syllabus mapping holds.
- Before → after: independent second-pass verified 29 → 39; pass-1 records still awaiting second pass 271 → 261. Canonical questions remain 300; active 298; review-only 2; mappings verified 298, pending 2; source and final-key verified 300/300. Unit distribution adjusted: Unit II 42→41, Unit VI 37→36, Unit IV 31→30, Unit III 27→30.
- Evidence IDs: GSET-ENV26-NOV2023-Q021, GSET-ENV26-NOV2023-Q022, GSET-ENV26-NOV2023-Q023, GSET-ENV26-NOV2023-Q024, GSET-ENV26-NOV2023-Q025, GSET-ENV26-NOV2023-Q026, GSET-ENV26-NOV2023-Q027, GSET-ENV26-NOV2023-Q028, GSET-ENV26-NOV2023-Q029, GSET-ENV26-NOV2023-Q030. Cumulative independent second-pass IDs: 39 (includes the prior nine checks and Q1–Q30).
- Next batch: Environmental Sciences November 2023 Q31–Q40; independently inspect the official source pages, final-key letters and explicit syllabus fit before changing any status.
- No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.


## 2026-11-21 — Environmental Sciences Code 26 November 2023 Q31–Q40 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q31–Q40 against official printed pages 8–9 (PDF zero-based page indexes 7–8). All ten stems and all four options match the scan. No figures or tables occur.
- Official final-key letters A, C, B, B, A, B, C, A, B, C match the stored answers 10/10. Existing syllabus mappings were checked and retained: Unit IV (Q31–Q34, Q36, Q38–Q40), Unit VI (Q35), Unit I (Q37). No mapping corrections were needed.
- Before → after: independent second-pass verified 39 → 49; pass-1 records still awaiting second pass 261 → 251. Canonical questions remain 300; active 298; review-only 2; mappings verified 298, pending 2; source and final-key verified 300/300.
- Evidence IDs: GSET-ENV26-NOV2023-Q031, GSET-ENV26-NOV2023-Q032, GSET-ENV26-NOV2023-Q033, GSET-ENV26-NOV2023-Q034, GSET-ENV26-NOV2023-Q035, GSET-ENV26-NOV2023-Q036, GSET-ENV26-NOV2023-Q037, GSET-ENV26-NOV2023-Q038, GSET-ENV26-NOV2023-Q039, GSET-ENV26-NOV2023-Q040.
- No canonical question text, options, answer letters or syllabus assignments changed. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: Environmental Sciences November 2023 Q41–Q50.


## 2026-11-21 — Environmental Sciences Code 26 November 2023 Q41–Q50 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q41–Q50 against official PDF page indexes 8–10 (printed pages 9–11). All ten stems and all four options match the official scan. No figures or tables occur.
- Official final-key letters B, A, C, D, C, D, C, D, C, A match the stored answers 10/10. Existing syllabus mappings were checked and retained: Unit V (Q41–Q46, Q48–Q50); Unit I (Q47). No mapping corrections were needed.
- Before → after: independent second-pass verified 49 → 59; pass-1 records still awaiting second pass 251 → 241. Canonical questions remain 300; active 298; review-only 2; mappings verified 298, pending 2; source and final-key verified 300/300.
- Evidence IDs: GSET-ENV26-NOV2023-Q041, GSET-ENV26-NOV2023-Q042, GSET-ENV26-NOV2023-Q043, GSET-ENV26-NOV2023-Q044, GSET-ENV26-NOV2023-Q045, GSET-ENV26-NOV2023-Q046, GSET-ENV26-NOV2023-Q047, GSET-ENV26-NOV2023-Q048, GSET-ENV26-NOV2023-Q049, GSET-ENV26-NOV2023-Q050. Cumulative independent second-pass IDs: 59.
- No canonical question text, options, answer letters or syllabus assignments changed. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: Environmental Sciences November 2023 Q51–Q60.


## 2026-11-21 — Environmental Sciences Code 26 November 2023 Q51–Q60 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q51–Q60 against official PDF page indexes 10–11 (printed pages 11–12). All ten stems and all four options match the official scan. No figures or tables occur.
- Official final-key letters A, C, B, C, A, D, D, C, D, D match the stored answers 10/10. Syllabus re-audit corrected Q55 from Unit IV to Unit VI because the official syllabus explicitly lists marine pollution in Unit VI. Other mappings retained: Unit VI Q51/Q52/Q54/Q56/Q58/Q60; Unit V Q53; Unit II Q57/Q59.
- Before → after: independent second-pass verified 59 → 69; pass-1 records still awaiting second pass 241 → 231. Canonical questions remain 300; active 298; review-only 2; mappings verified 298, pending 2; source and final-key verified 300/300.
- Evidence IDs: GSET-ENV26-NOV2023-Q051, GSET-ENV26-NOV2023-Q052, GSET-ENV26-NOV2023-Q053, GSET-ENV26-NOV2023-Q054, GSET-ENV26-NOV2023-Q055, GSET-ENV26-NOV2023-Q056, GSET-ENV26-NOV2023-Q057, GSET-ENV26-NOV2023-Q058, GSET-ENV26-NOV2023-Q059, GSET-ENV26-NOV2023-Q060. Cumulative independent second-pass IDs: 69.
- Question text, options and answer letters were not changed. Q55's syllabus unit was corrected. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: Environmental Sciences November 2023 Q61–Q70.


## 2026-11-21 — Environmental Sciences Code 26 November 2023 Q61–Q70 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q61–Q70 against official PDF page indexes 11–13 (printed pages 12–14). All ten stems and all four options match the official scan. Q67's two-column chemical-property matching table was visually checked; no figures occur.
- Official final-key letters A, B, C, D, D, C, A, C, A, A match the stored answers 10/10. Syllabus re-audit corrected Q63 (Unit III), Q65 (Unit V) and Q67 (Unit VI) to Unit VII based on explicit solid-waste recovery, plastic-waste and hazardous-waste syllabus coverage. Q61, Q64, Q66, Q68–Q70 map to Unit VII; Q62 remains Unit II.
- Before → after: independent second-pass verified 69 → 79; pass-1 records still awaiting second pass 231 → 221. Canonical questions remain 300; active 298; review-only 2; mappings verified 298, pending 2; source and final-key verified 300/300.
- Evidence IDs: GSET-ENV26-NOV2023-Q061, GSET-ENV26-NOV2023-Q062, GSET-ENV26-NOV2023-Q063, GSET-ENV26-NOV2023-Q064, GSET-ENV26-NOV2023-Q065, GSET-ENV26-NOV2023-Q066, GSET-ENV26-NOV2023-Q067, GSET-ENV26-NOV2023-Q068, GSET-ENV26-NOV2023-Q069, GSET-ENV26-NOV2023-Q070. Cumulative independent second-pass IDs: 79.
- Question text, options and answer letters were not changed. Three syllabus unit assignments were corrected. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: Environmental Sciences November 2023 Q71–Q80.


## 2026-11-21 — Environmental Sciences Code 26 November 2023 Q71–Q80 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q71–Q80 against official PDF page indexes 13–15 (printed pages 14–16). All ten stems and all four options match the official scan. No figures or tables occur.
- Official final-key letters D, A, C, D, B, C, D, A, D, C match the stored answers 10/10. Existing syllabus mappings were checked and retained: Unit X Q71; Unit VIII Q72–Q75 and Q77–Q80; Unit VI Q76. No mapping corrections were needed.
- Before → after: independent second-pass verified 79 → 89; pass-1 records still awaiting second pass 221 → 211. Canonical questions remain 300; active 298; review-only 2; mappings verified 298, pending 2; source and final-key verified 300/300.
- Evidence IDs: GSET-ENV26-NOV2023-Q071, GSET-ENV26-NOV2023-Q072, GSET-ENV26-NOV2023-Q073, GSET-ENV26-NOV2023-Q074, GSET-ENV26-NOV2023-Q075, GSET-ENV26-NOV2023-Q076, GSET-ENV26-NOV2023-Q077, GSET-ENV26-NOV2023-Q078, GSET-ENV26-NOV2023-Q079, GSET-ENV26-NOV2023-Q080. Cumulative independent second-pass IDs: 89.
- No canonical question text, options, answer letters or syllabus assignments changed. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: Environmental Sciences November 2023 Q81–Q90.


## 2026-11-21 — Environmental Sciences Code 26 November 2023 Q81–Q90 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q81–Q90 against official PDF page indexes 15–16 (printed pages 16–17). All ten stems and all four options match the official scan. Q87's paired t-test formula and radical/fraction formatting were checked visually. No tables or figures occur.
- Official final-key letters A, A, B, A, D, A, B, A, B, D match the stored answers 10/10. All ten questions map to Unit IX (Statistical Approaches and Modelling in Environmental Sciences); no mapping corrections were needed.
- Before → after: independent second-pass verified 89 → 99; pass-1 records still awaiting second pass 211 → 201. Canonical questions remain 300; active 298; review-only 2; mappings verified 298, pending 2; source and final-key verified 300/300.
- Evidence IDs: GSET-ENV26-NOV2023-Q081, GSET-ENV26-NOV2023-Q082, GSET-ENV26-NOV2023-Q083, GSET-ENV26-NOV2023-Q084, GSET-ENV26-NOV2023-Q085, GSET-ENV26-NOV2023-Q086, GSET-ENV26-NOV2023-Q087, GSET-ENV26-NOV2023-Q088, GSET-ENV26-NOV2023-Q089, GSET-ENV26-NOV2023-Q090. Cumulative independent second-pass IDs: 99.
- No question text, options, answer letters or syllabus assignments changed. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: Environmental Sciences November 2023 Q91–Q100.


## 2026-11-21 — Environmental Sciences Code 26 November 2023 Q91–Q100 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov23/nov2326.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov23/nov2326.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently rechecked Q91–Q100 against official PDF page indexes 17–18 (printed pages 18–19). All ten stems and all four options match the official scan. Q91 and Q94 matching tables, headings, row labels and answer-code choices were visually checked and preserved.
- Official final-key letters A, A, B, A, C, A, D, A, A, D match the stored answers 10/10. Syllabus re-audit moved Q91 from Unit II to Unit VIII (explicit Montreal Protocol coverage) and Q95 from Unit VI to Unit X (explicit vehicular-emission norms in India); Q92–Q94 and Q96–Q100 map to Unit X.
- Before → after: independent second-pass verified 99 → 109; pass-1 records still awaiting second pass 201 → 191. Canonical questions remain 300; active 298; review-only 2; mappings verified 298, pending 2; source and final-key verified 300/300.
- Evidence IDs: GSET-ENV26-NOV2023-Q091, GSET-ENV26-NOV2023-Q092, GSET-ENV26-NOV2023-Q093, GSET-ENV26-NOV2023-Q094, GSET-ENV26-NOV2023-Q095, GSET-ENV26-NOV2023-Q096, GSET-ENV26-NOV2023-Q097, GSET-ENV26-NOV2023-Q098, GSET-ENV26-NOV2023-Q099, GSET-ENV26-NOV2023-Q100. Cumulative independent second-pass IDs: 109.
- Question text, options and answer letters were not changed. Two syllabus unit assignments were corrected. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: reconcile the two remaining syllabus holds (Q8 and Q9), then continue independent second-pass review of earlier sessions.


## 2026-11-21 — Environmental Sciences Code 26 December 2024 Q1–Q10 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2426.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2426.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Rechecked Q1–Q10 against printed pages 3–5 (PDF indexes 2–4). All stems and four options match. Q8 atmospheric-species matching table visually checked; no figures occur.
- Official final-key letters A, B, B, A, A, D, B, A, D, A match stored answers 10/10. Corrected Q5 Unit V → Unit IV (natural hazards/tsunami), Q8 Unit VI → Unit II (atmospheric ions/radicals), Q9 Unit I → Unit I (explicit scope of Environmental Science).
- Unique independent second-pass IDs: 109 → 117; remaining 183. Code 26 remains 300 canonical, 298 active, 2 review-only (Nov 2023 Q8/Q9), source/key 300/300, mappings 298/300.
- Evidence IDs: GSET-ENV26-DEC2024-Q001, GSET-ENV26-DEC2024-Q002, GSET-ENV26-DEC2024-Q003, GSET-ENV26-DEC2024-Q004, GSET-ENV26-DEC2024-Q005, GSET-ENV26-DEC2024-Q006, GSET-ENV26-DEC2024-Q007, GSET-ENV26-DEC2024-Q008, GSET-ENV26-DEC2024-Q009, GSET-ENV26-DEC2024-Q010. Q8 had a prior visual review record; this batch rechecked it.
- No question text/options/answers changed; no other subject modified. PR #22 remains open/unmerged; no CI or APK PASS claimed.
- Next: Environmental Sciences December 2024 Q11–Q20.


## 2026-11-21 — Audit note clarification (Environmental Sciences December 2024 Q1–Q10)
- Q9 was not remapped: its existing Unit I assignment was confirmed because the official syllabus explicitly includes the scope of Environmental Science. Only Q5 (Unit V → IV) and Q8 (Unit VI → II) required unit corrections.
- Updated the audit unit distribution to reflect those two changes. No question text, options, answers, subject counts, or review statuses changed.


## 2026-11-21 — Environmental Sciences Code 26 December 2024 Q11–Q20 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2426.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec2426.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Independently checked Q11–Q20 against printed pages 5–7 (PDF indexes 4–6). All ten stems and all four options match. Q20 radical and ionic notation checked visually.
- Official final-key letters B, D, A, D, A, A, B, D, A, B match stored answers 10/10. Q20 mapping corrected from Unit I to Unit II because official Unit II explicitly covers atmospheric particles, ions/radicals and CO chemistry; Q11/Q15 retained Unit VI (pollution monitoring), Q12–Q14/Q16–Q17/Q19 Unit II, and Q18 Unit X.
- Independent second-pass unique IDs: 117 → 126; remaining 174. Code 26 remains 300 canonical, 298 active, 2 review-only (Nov 2023 Q8/Q9), source/key 300/300, mappings 298/300.
- Evidence IDs: GSET-ENV26-DEC2024-Q011, GSET-ENV26-DEC2024-Q012, GSET-ENV26-DEC2024-Q013, GSET-ENV26-DEC2024-Q014, GSET-ENV26-DEC2024-Q015, GSET-ENV26-DEC2024-Q016, GSET-ENV26-DEC2024-Q017, GSET-ENV26-DEC2024-Q018, GSET-ENV26-DEC2024-Q019, GSET-ENV26-DEC2024-Q020. No question text, options or answer letters changed. No other subject modified. PR #22 remains open/unmerged; no CI or APK PASS claimed.
- Next: Environmental Sciences December 2024 Q21–Q30.


## 2026-11-22 — Geography Code 24 December 2024 Q1–Q10 official-source and syllabus batch
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf; official Code 24 syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf.
- PDF retrieval succeeded (HTTP 200; 32 pages). Q1–Q10 crosschecked against extracted official PDF text for printed pages 3–5 (zero-based indexes 2–4). Official final-key letters A, C, B, A, D, B, D, A, A, C match 10/10. Existing manual visual sign-off covers Q1–Q14: `DEC2024_VISUAL_SIGNOFF_BATCH2_Q1_Q14_2026-11-21.json`. No figures/tables occur; Q9 has a statement list.
- Corrected clear transcription defects: Q1 missing space in “type of rocks”; Q4 option D OCR residue removed (“Tsunamis”); Q5 restored “is”; Q8 restored printed blank “_____” before “energy”. Q6 was not guessed: sign-off explicitly says option A/B wording was clipped and needs direct p-04 image confirmation, so `source_verified` is now false and Q6 remains review-only.
- Mapped and promoted: Q2 Unit I, Q3 Unit I, Q4 Unit I, Q7 Unit II, Q9 Unit VII, Q10 Unit I. Q1, Q5 and Q8 remain mapping-pending; Q6 remains source-transcription-pending.
- Before → after: Geography canonical 606; active 298 → 304; review-only 308 → 302; source-verified 606 → 605; official final-key verified 606 → 606; syllabus mappings verified 298 → 304. December 2024 review-only 100 → 94.
- No answer letters changed. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: Geography Code 24 December 2024 Q11–Q20.

## 2026-11-23 — Geography Code 24 December 2024 Q11–Q20 official-source reconciliation and provisional syllabus review
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf; official Code 24 syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf.
- Official PDF retrieved successfully (HTTP 200; 32 pages); text extracted for the first eight PDF pages. Existing manual visual sign-off files cover Q11–Q14 (batch 2) and Q15–Q20 (batch 3). Printed pages 5–8 (PDF indexes 4–7) were reconciled against canonical records. No figure/table-dependent questions occur in this range; Q11, Q12 and Q18 are statement/list items.
- Official final-key letters D, A, B, B, A, B, B, A, A, B match stored answers 10/10. No answer letters changed.
- Corrected Q13's clipped OCR stem and all four options from official PDF extraction; normalized Q14's printed quote punctuation and Q19's sequence dashes. Q11–Q19 are source-verified. Q20 remains source-unverified because its option-D pronoun is unresolved: PDF text extraction reads “The move…” while prior visual sign-off explicitly flags a likely pronoun OCR issue. Do not guess; keep Q20 review-only with official answer B preserved.
- Official-syllabus candidates: Q11 Unit II (GLOF); Q12 Unit II (tropical cyclones); Q13 Unit X (north-west India winter weather); Q14–Q19 Unit II (cloudburst, tropopause, albedo/heat budget, easterlies, fog, atmospheric layers). All nine remain provisional/review-only because MAPPING_SECOND_REVIEW_2026-11-22.json explicitly requires human approval before promotion. Q20 mapping remains pending.
- Before → after: canonical 606; active 304 → 304; review-only 302 → 302; source-verified 605 → 604; official key 606 → 606; verified mappings 304 → 304; provisional mappings 6 → 15; pending mappings 296 → 287. December 2024 review-only remains 94; source verified 98/100; final key 100/100; mappings verified 6, provisional 9, pending 85.
- Source holds: Geography December 2024 Q6 (clipped option A/B, prior hold) and Q20 (option-D pronoun). September 2018 Q7–Q100 remain untranscribed (94). No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: Geography Code 24 December 2024 Q21–Q30.


## 2026-11-24 — Checkpoint reconciliation and Environmental Sciences Code 26 December 2024 Q28–Q30 second-pass
- Before selecting a new batch, reconciled the previous Geography next-batch note: Geography December 2024 Q21–Q30 were already manually signed off in `DEC2024_VISUAL_SIGNOFF_BATCH3_Q15_Q40_2026-11-21.json` (Q21 p-08, Q22–Q24 p-09, Q25–Q27 p-10, Q28–Q30 p-11). The mapping second-review workpaper also already contains Q21–Q30. This completed work was not repeated; the earlier “next Q21–Q30” line is superseded by that existing evidence.
- Selected the next genuinely uncompleted second-pass records in the live seven-subject audit: Environmental Sciences Code 26, December 2024 Q28–Q30. Q21–Q27 already had independent second-pass evidence; Q34–Q70 were also already checked. Q28–Q30 had no second-pass marker before this batch.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2426.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2426.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually checked official printed page 9 (PDF page index 8). All three stems and all four options match. Q28 is an assertion/reason item; no figures or tables occur.
- Official final-key letters B, D, D match stored answers 3/3. Existing syllabus mappings retained: Unit III Q28 (island biogeography/species diversity/ecological habitat), Unit II Q29 (nitrogen biogeochemical cycle), Unit III Q30 (ecological niche/competitive exclusion). No text, options, answers or unit assignments changed.
- Environmental Sciences before → after: independent second-pass unique IDs 169 → 172; remaining 131 → 128. Canonical questions remain 300; active 298; review-only 2 (November 2023 Q8/Q9 mapping holds); source verified 300/300; final-key verified 300/300; syllabus mappings verified 298/300.
- Evidence IDs: GSET-ENV26-DEC2024-Q028, GSET-ENV26-DEC2024-Q029, GSET-ENV26-DEC2024-Q030. No other subject data changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS is claimed.
- Next batch: Environmental Sciences Code 26 December 2024 Q31–Q33.


## 2026-11-25 — Environmental Sciences Code 26 December 2024 Q31–Q33 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2426.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec2426.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually checked official printed page 9 (PDF zero-based index 8). All three stems and all four options match the scan. No figures or tables occur.
- Official final-key letters B, C, B match stored answers 3/3. Existing Unit IV mappings retained: Q31 geostrophic wind field; Q32 authigenic sediment formation; Q33 Darcy's law/hydrogeology. The official syllabus explicitly covers geostrophic wind, sediment processes and Darcy's law under Unit IV.
- Before → after: independent second-pass unique IDs 172 → 175; remaining 128 → 125. Canonical questions remain 300; active 298; review-only 2 (November 2023 Q8/Q9 mapping holds); source verified 300/300; final-key verified 300/300; syllabus mappings verified 298/300.
- Evidence IDs: GSET-ENV26-DEC2024-Q031, GSET-ENV26-DEC2024-Q032, GSET-ENV26-DEC2024-Q033. No canonical question text, options, answers or syllabus assignments changed. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS is claimed.
- Next batch: continue Environmental Sciences December 2024 with the next unverified question IDs after Q33; Q34-Q40 already have second-pass evidence.


## 2026-11-26 — Environmental Sciences Code 26 December 2024 Q71–Q80 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2426.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec2426.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually checked Q71–Q80 against official printed pages 14–16 (PDF zero-based indexes 13–15). All ten stems and all four options match. Q76 matching columns and four answer-code options were checked; statement sets Q74, Q75, Q77 and Q79 were checked; no figures occur.
- Official final-key letters B, D, C, B, C, B, D, D, B, A match stored answers 10/10. Official syllabus review corrected Q76 Unit VI → Unit VIII (EIA impact-assessment methodology/reporting) and Q78 Unit VI → Unit VIII (constitutional environmental provisions, Articles 48A/51A). Q79 retained Unit VII for explicit e-waste coverage; other mappings retained as Unit VIII.
- Second-pass IDs: 175 → 185; remaining 115. Canonical remains 300 questions, 298 active, 2 review-only (November 2023 Q8/Q9 mapping holds), source/key 300/300, syllabus mappings 298/300.
- Evidence IDs: GSET-ENV26-DEC2024-Q071, GSET-ENV26-DEC2024-Q072, GSET-ENV26-DEC2024-Q073, GSET-ENV26-DEC2024-Q074, GSET-ENV26-DEC2024-Q075, GSET-ENV26-DEC2024-Q076, GSET-ENV26-DEC2024-Q077, GSET-ENV26-DEC2024-Q078, GSET-ENV26-DEC2024-Q079, GSET-ENV26-DEC2024-Q080. No question text/options/answer letters changed; only two syllabus units corrected. No other subject or protected file changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Note: Q41–Q50 already carried independent second-pass markers in canonical question records before this run and were not repeated. The checkpoint's earlier next-batch note for Q71–Q80 is now completed.
- Next batch: Environmental Sciences December 2024 Q91–Q100; inspect existing independent second-pass markers first.


## 2026-11-27 — Environmental Sciences Code 26 December 2024 Q81–Q90 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2426.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec2426.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected official printed pages 17–18 (PDF zero-based indexes 16–17). All ten stems and all four options match; no figures or tables occur.
- Official final-key letters A, A, A, A, B, B, B, C, D, D match stored official answers 10/10. No answer letter changed.
- Corrected Q89 option B spelling “Bionomial” → “Binomial” to match the scan. Corrected Q88 syllabus Unit I → Unit III because the official Unit III covers population ecology and population growth.
- Important key conflict: Q88 official key is C (k), retained as authoritative. Logistic growth dN/dt=rN(1−N/K) reaches maximum at K/2 (option B); Q88 is now review-only with explicit review_note pending expert adjudication.
- Before → after: canonical 300; active 298 → 297; review-only 2 → 3; source verified 300/300; final key 300/300; verified mappings 298/300; independent second-pass unique IDs 185 → 195; remaining 115 → 105.
- Evidence IDs: GSET-ENV26-DEC2024-Q081, GSET-ENV26-DEC2024-Q082, GSET-ENV26-DEC2024-Q083, GSET-ENV26-DEC2024-Q084, GSET-ENV26-DEC2024-Q085, GSET-ENV26-DEC2024-Q086, GSET-ENV26-DEC2024-Q087, GSET-ENV26-DEC2024-Q088, GSET-ENV26-DEC2024-Q089, GSET-ENV26-DEC2024-Q090. No other subject or protected subject changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next: Environmental Sciences December 2024 Q91–Q100, only after checking independent markers; Q89/Q90 had earlier first-pass review, but this second-pass batch is now recorded.


## 2026-11-28 — Environmental Sciences Code 26 December 2024 Q91–Q100 independent second-pass
- Before batch: canonical 300; active 297; review-only 3; source verified 300/300; official final-key verified 300/300; syllabus mappings verified 298/300 with 2 pending; independent second-pass 195/300 (105 pending).
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2426.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec2426.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 18 (PDF index 17) for Q91–Q96 and printed page 19 (PDF index 18) for Q97–Q100. All 10 stems and all four options match canonical records. Q97 matching table and answer-code rows checked. No figures; no unreadable content inferred.
- Official final-key letters A, A, D, D, C, A, C, C, D, D match stored answers 10/10. Q96 source option A is printed “Rear driving emission norms”; preserved as printed and key A retained.
- Corrected Q97 mapping Unit VI → Unit X because official Unit X explicitly includes environmental disasters (including Chernobyl/Fukushima) and contemporary issues. Other mappings retained.
- After batch: canonical 300; active 297; review-only 3; source verified 300/300; final-key verified 300/300; mappings verified 298/300; independent second-pass 205/300 (95 pending).
- Evidence IDs: GSET-ENV26-DEC2024-Q091, GSET-ENV26-DEC2024-Q092, GSET-ENV26-DEC2024-Q093, GSET-ENV26-DEC2024-Q094, GSET-ENV26-DEC2024-Q095, GSET-ENV26-DEC2024-Q096, GSET-ENV26-DEC2024-Q097, GSET-ENV26-DEC2024-Q098, GSET-ENV26-DEC2024-Q099, GSET-ENV26-DEC2024-Q100. No answer letters or question/option text changed; Q97 syllabus unit corrected. No other subject or protected subject changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q1–Q5; inspect the live per-question second-pass markers before starting.


## 2026-11-29 — Environmental Sciences Code 26 November 2025 Q1–Q5 independent second-pass
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Before batch: canonical 300; active 297; review-only 3; source verified 300/300; final-key verified 300/300; syllabus mappings verified 298/300 with 2 pending; independent second-pass 205/300 (95 pending).
- Visually inspected printed page 3 (PDF zero-based index 2) for Q1–Q4 and printed page 4 (PDF index 3) for Q5. All five stems and all four options match canonical records. Q1 matching columns/code rows and Q4 statement set checked; no figures.
- Official final-key letters A, D, B, C, A match stored answers 5/5. Existing official syllabus mappings retained: Unit X Q1/Q2 (environmental observance dates and SDGs), Unit II Q3 (chemical kinetics), Unit I Q4/Q5 (remote sensing/GIS and thermodynamics). No mapping changes.
- After batch: canonical 300; active 297; review-only 3; source/key 300/300; mappings verified 298/300; independent second-pass 210/300 (90 pending).
- Evidence IDs: GSET-ENV26-NOV2025-Q001, GSET-ENV26-NOV2025-Q002, GSET-ENV26-NOV2025-Q003, GSET-ENV26-NOV2025-Q004, GSET-ENV26-NOV2025-Q005. No question text, options, answers or unit assignments changed. No other subject or protected subject changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q6–Q10 after checking per-question independent second-pass markers.


## 2026-11-30 — Environmental Sciences Code 26 November 2025 Q7, Q9, Q10 independent second-pass
- Before batch: canonical 300; active 297; review-only 3; source verified 300/300; final-key verified 300/300; syllabus mappings verified 298/300 with 2 pending; independent second-pass 210/300 (90 pending).
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 4 (PDF zero-based index 3) for Q7 and Q9, and printed page 5 (PDF index 4) for Q10. All three stems and all four options match canonical records. Q7 lapse-rate statements and Q10 realm list checked; no figures or tables.
- Official final-key letters C, D, D match stored answers 3/3. Existing official syllabus units retained: Unit I Q7/Q10; Unit X Q9.
- Q6 and Q8 were already present in the source-audit independent second-pass ID ledger, so they were not repeated or counted as new in this run.
- After batch: canonical 300; active 297; review-only 3; source/key 300/300; mappings verified 298/300; independent second-pass 213/300 (87 pending).
- Evidence IDs: GSET-ENV26-NOV2025-Q007, GSET-ENV26-NOV2025-Q009, GSET-ENV26-NOV2025-Q010. No question text, options, answers or unit assignments changed. No other subject or protected subject changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch after 2026-12-01: Environmental Sciences Code 26 November 2025 Q16–Q20, excluding Q19 because it is already in the independent second-pass ledger; recheck per-question markers first.


## 2026-12-01 — Environmental Sciences Code 26 November 2025 Q11–Q14 independent second-pass
- Before: canonical 300; active 297; review-only 3; source/key 300/300; mappings 298/300 (2 pending); second-pass ledger 213/300 (87 pending).
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf; https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 5 (PDF index 4) for Q11-Q13 and printed page 6 (PDF index 5) for Q14. All four stems/options match. Q11 isotope superscripts, Q12 Bragg equation, Q13 matching columns/code rows and Q14 element-sequence choices checked; no figures.
- Official key C,A,A,B matches 4/4. Mapping retained: Unit II Q11/Q12/Q14; Unit VI Q13.
- After: canonical 300; active 297; review-only 3; source/key 300/300; mappings 298/300; second-pass ledger 217/300 (83 pending).
- Evidence IDs: GSET-ENV26-NOV2025-Q011, GSET-ENV26-NOV2025-Q012, GSET-ENV26-NOV2025-Q013, GSET-ENV26-NOV2025-Q014. Q15 already existed in ledger and was excluded. No question/options/answers/mappings changed. PR #22 open/unmerged; no CI/APK PASS claimed.
- Audit-integrity blocker: aggregate ledger 217 IDs vs canonical embedded markers 132 (85 pre-existing difference). This batch did not backfill old records without evidence review.
- Next: November 2025 Q16-Q20 after marker check; exclude Q19 already audited.


## 2026-12-02 — Environmental Sciences Code 26 November 2025 Q16–Q18 and Q20 independent second-pass
- PR #22 branch head before this batch was inspected; PR remains open, target integration/combined-subject-banks, not merged.
- Official question-paper PDF printed pages 6–7 (PDF page indexes 5–6) visually checked: Q16 contact pesticide, Q17 photochemical/classical smog statements, Q18 oxygen-demand definition, Q20 temporary hardness and removal statements. All stems and all four options matched the canonical English records. No figures or tables in this range.
- Official final key letters A, A, A, C match stored answers 4/4. Existing syllabus mappings retained: Q16 Unit II; Q17 Unit VI; Q18 Unit II; Q20 Unit II. Official Code 26 syllabus supports pesticide classification, photochemical smog, BOD/COD and water treatment topics.
- Q19 was already present in the second-pass ID ledger and was deliberately excluded.
- Before → after: second-pass ledger 217/300 → 221/300; remaining 83 → 79. Canonical 300; active 297; review-only 3; source verified 300; key verified 300; mappings verified 298; pending mappings 2 (unchanged).
- Existing ledger-vs-canonical embedded second-pass metadata discrepancy remains 85 (ledger 221; embedded 136). No old records were bulk backfilled.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf ; https://gujaratset.ac.in/assets/syllabus/26.pdf
- No other subject modified. PR #22 not merged. No CI or APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q21–Q25, first exclude any IDs already in the ledger.


## 2026-12-03 — Environmental Sciences Code 26 November 2025 Q21–Q25 independent second-pass
- Pre-batch PR #22 head: 1d6c47334ca3244e583452345eb133f6ad10363a; PR #22 open, base `integration/combined-subject-banks`, not merged.
- Before: canonical 300; active 297; review-only 3; source/key verified 300/300; syllabus mappings 298/300 (2 pending); independent second-pass ledger 221/300 (79 pending); embedded per-question second-pass metadata 136.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 7 (PDF index 6) for Q21–Q23 and printed page 8 (PDF index 7) for Q24–Q25. All five stems and all four options match the canonical records. No figures or tables occur in this range.
- Official final-key letters D, B, C, C, D match 5/5.
- Q21 (k-selected species), Q22 (keystone species), Q23 (ecotone), and Q25 (biodiversity hotspot) retain explicit Unit III mapping. Q24 (fermentation products) is source/key verified but moved to review-only: fermentation is not explicitly named in the official Code 26 syllabus, so no unit was inferred. Q24 review_flag=true, review_note records the mapping blocker, syllabus_mapping_status=pending.
- After: canonical 300; active 296; review-only 4; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 226/300 (74 pending); embedded metadata 141. Ledger-vs-embedded discrepancy remains 85.
- Evidence IDs: GSET-ENV26-NOV2025-Q021, GSET-ENV26-NOV2025-Q022, GSET-ENV26-NOV2025-Q023, GSET-ENV26-NOV2025-Q024, GSET-ENV26-NOV2025-Q025. No answer letters or question text changed. No other subject or protected subject changed.
- Next batch: Environmental Sciences Code 26 November 2025 Q26–Q30; first recheck per-question second-pass IDs before inspection.
- PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.


## 2026-12-05 — Environmental Sciences Code 26 November 2025 Q26–Q30 independent second-pass
- Pre-batch PR #22 head: 0a4f46b568c4d8b609cfb59ceb2dfc18f315cf42; PR #22 open, base integration/combined-subject-banks, unmerged.
- Before: canonical 300; active 296; review-only 4; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 226/300 (74 pending); embedded markers 141; ledger/embedded discrepancy 85.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 8 (PDF index 7) for Q26–Q27 and printed page 9 (PDF index 8) for Q28–Q30. All five stems and all four options match canonical records. Q26 matching table and all four answer-code rows were inspected; no other figures/tables.
- Official final-key letters A, B, B, C, C match stored official answers 5/5. Q26 answer A was not altered, but its apparent semantic/code inconsistency is recorded for subject-expert review; it remains review-only. Q26 mapping corrected Unit VI→Unit III because the official syllabus explicitly covers community ecology/species interactions. Q27–Q30 existing Unit III/Unit X mappings retained.
- After: canonical 300; active 295; review-only 5; source/key verified 300/300; mappings 297/300 (3 pending); independent second-pass ledger 231/300 (69 pending); embedded markers 146; discrepancy 85.
- Evidence IDs: GSET-ENV26-NOV2025-Q026, GSET-ENV26-NOV2025-Q027, GSET-ENV26-NOV2025-Q028, GSET-ENV26-NOV2025-Q029, GSET-ENV26-NOV2025-Q030. No answer letter or stem/option text changed. No other subject or protected subject changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q31–Q35, after checking the source-audit ledger and per-question markers first.


## 2026-12-06 — Environmental Sciences Code 26 November 2025 Q31–Q35 independent second-pass
- Pre-batch PR #22 head: 490addf91efbf24e1242d95956428cbf55a506af; PR #22 open, base integration/combined-subject-banks, unmerged.
- Before: canonical 300; active 295; review-only 5; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 231/300 (69 pending); embedded markers 146; ledger/embedded discrepancy 85.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 9 (PDF index 8) for Q31–Q33 and printed page 10 (PDF index 9) for Q34–Q35. All five stems and all four options match canonical records. Q32's three statements/NOT-true prompt and Q34's chemical-formula subscripts were checked. No figures or tables occur.
- Official final-key letters D, B, A, D, B match stored official answers 5/5. Q31, Q33 and Q35 retain Unit IV; Q32 retains Unit I. Q34 corrected from Unit II to Unit IV because official Unit IV explicitly covers minerals and rocks; formula options normalized to printed subscripts (SiO₄, Si₂O₃, Al₂O₃, SiO₂).
- After: canonical 300; active 295; review-only 5; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 236/300 (64 pending); embedded markers 151; discrepancy 85.
- Evidence IDs: GSET-ENV26-NOV2025-Q031, GSET-ENV26-NOV2025-Q032, GSET-ENV26-NOV2025-Q033, GSET-ENV26-NOV2025-Q034, GSET-ENV26-NOV2025-Q035. No answer letters changed. No other subject or protected subject changed.
- PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q36–Q40 after rechecking the live second-pass ID ledger and embedded markers.


## 2026-12-07 — Environmental Sciences Code 26 November 2025 Q36–Q40 independent second-pass
- Pre-batch branch/PR #22 head verified as 03bfa51ab659433804962496509bb9f89bbe61e8; PR #22 remains open, base integration/combined-subject-banks, unmerged.
- Before: canonical 300; active 295; review-only 5; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 236/300 (64 pending); embedded markers 151; ledger/embedded discrepancy 85.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 10 (PDF zero-based index 9). All five stems and all four options for Q36–Q40 match the canonical records. No figures or tables occur.
- Official final-key letters A, A, D, B, D match stored answers 5/5. All five existing Unit IV mappings retained: soil-water availability/soil properties (Q36), Uttarakhand cloudburst/natural hazards (Q37), crustal composition/geochemistry (Q38), chalcophile geochemical affinity (Q39), and elastic rebound/earthquake mechanics (Q40).
- After: canonical 300; active 295; review-only 5; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 241/300 (59 pending); embedded markers 156; discrepancy 85.
- Evidence IDs: GSET-ENV26-NOV2025-Q036, GSET-ENV26-NOV2025-Q037, GSET-ENV26-NOV2025-Q038, GSET-ENV26-NOV2025-Q039, GSET-ENV26-NOV2025-Q040. No question text, options, answers, mapping assignments or review flags changed. No other subject or protected subject changed.
- PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q41–Q45 after checking the live second-pass ID ledger and embedded markers first.


## 2026-12-08 — Environmental Sciences Code 26 November 2025 Q41–Q45 independent second-pass
- Pre-batch PR #22 head: f84d9e48f148769f275d94f97991b93dfd1803c8; PR #22 open, base integration/combined-subject-banks, unmerged.
- Before: canonical 300; active 295; review-only 5; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 241/300 (59 pending); embedded markers 156; discrepancy 85.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 11 (PDF index 10). Q41–Q45 stems and all four options match canonical records. No figures or tables. Official final-key letters D, D, D, D, B match stored answers 5/5.
- Q41–Q44 mappings retained as Unit V. Q45 mapped to Unit III (Environmental Biotechnology/biofuels), directly supported by the official syllabus.
- After: canonical 300; active 295; review-only 5; source/key verified 300/300; mappings 297/300 (3 pending); independent second-pass ledger 246/300 (54 pending); embedded markers 161; discrepancy 85.
- Evidence IDs: GSET-ENV26-NOV2025-Q041, GSET-ENV26-NOV2025-Q042, GSET-ENV26-NOV2025-Q043, GSET-ENV26-NOV2025-Q044, GSET-ENV26-NOV2025-Q045. No answer letters or question text/options changed. No other subject or protected subject changed.
- PR #22 remains open/unmerged. No current CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q46–Q50, after checking live IDs and markers.


## 2026-12-09 — Environmental Sciences Code 26 November 2025 Q46–Q50 independent second-pass
- Pre-batch PR #22 head: 506d6bef48d2bff5b940be6c6c36de7c3b2f9ee2; PR #22 remains open, base integration/combined-subject-banks, unmerged.
- Before: canonical 300; active 295; review-only 5; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 246/300 (54 pending).
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected official printed page 12 (PDF zero-based index 11). Q46–Q50 stems and all four options match canonical English records. No figures or tables occur.
- Official final-key letters A, D, B, B, C match stored answers 5/5. Existing Unit V mappings retained; no text, answer, or mapping changes.
- After: canonical 300; active 295; review-only 5; source/key verified 300/300; mappings 297/300 (3 pending); independent second-pass ledger 251/300 (49 pending).
- Evidence IDs: GSET-ENV26-NOV2025-Q046, GSET-ENV26-NOV2025-Q047, GSET-ENV26-NOV2025-Q048, GSET-ENV26-NOV2025-Q049, GSET-ENV26-NOV2025-Q050. No other subject or protected subject changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q51–Q55, after checking per-question second-pass IDs first.



## 2026-12-10 — Environmental Sciences Code 26 November 2025 Q51–Q55 independent second-pass
- Pre-batch PR #22 head: 6cb64730972b7b256a604c9e094c90aae37c94fa; PR #22 open, base integration/combined-subject-banks, unmerged.
- Before: canonical 300; active 295; review-only 5; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 251/300 (49 pending).
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected official printed page 12 (PDF zero-based index 11) for Q51–Q53 and printed page 13 (PDF zero-based index 12) for Q54–Q55. All five English stems and all four options match the canonical records. No figures or tables occur.
- Official final-key letters A, B, D, A, C match stored answers 5/5. Q51, Q52, Q53 and Q55 map directly to Unit VI (noise/air pollution and pollution control); Q54 maps to Unit II (radioisotopes). All five mappings retained.
- After: canonical 300; active 295; review-only 5; source/key verified 300/300; mappings 297/300 (3 pending); independent second-pass ledger 256/300 (44 pending).
- Evidence IDs: GSET-ENV26-NOV2025-Q051, GSET-ENV26-NOV2025-Q052, GSET-ENV26-NOV2025-Q053, GSET-ENV26-NOV2025-Q054, GSET-ENV26-NOV2025-Q055. No question text, options, answers, mappings or review flags changed. No other subject or protected subject changed.
- PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q56–Q60, after checking the live second-pass ID ledger first.


## 2026-12-11 — Environmental Sciences Code 26 November 2025 Q56–Q60 independent second-pass

- Pre-batch PR #22 head: ee9131678dbd5e42fed9b38a51e9f14bc653ea8f; PR #22 remains open, base `integration/combined-subject-banks`, unmerged.
- Before: canonical 300; active 295; review-only 5; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 256/300 (44 pending).
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf; official FINAL answer key: https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf; official Code 26 syllabus: https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 13 (PDF index 12) for Q56–Q59 and printed page 14 (PDF index 13) for Q60. All five stems and all four options match canonical records. Q59 matching columns and four code rows were checked; no other figures/tables occur.
- Official final-key letters B, A, C, A, C match stored answers 5/5. Existing mappings retained: Q56 Unit VI, Q57 Unit I, Q58 Unit VI, Q59 Unit VI, Q60 Unit II.
- After: canonical 300; active 295; review-only 5; source/key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 261/300 (39 pending).
- Evidence IDs: GSET-ENV26-NOV2025-Q056, GSET-ENV26-NOV2025-Q057, GSET-ENV26-NOV2025-Q058, GSET-ENV26-NOV2025-Q059, GSET-ENV26-NOV2025-Q060. No question text, options, answers, mappings or review flags changed. No other subject or protected subject changed.
- Existing aggregate-ledger versus embedded per-question marker discrepancy remains 85; no historical bulk backfill performed.
- PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q61–Q65 after checking the live second-pass ID ledger first.


## 2026-12-12 — Environmental Sciences Code 26 November 2025 Q61–Q65 independent second-pass verification
- Before: canonical bank 300 questions; 295 active, 5 review-flagged; 300/300 source-verified and 300/300 official-final-key verified; 297 syllabus mappings verified, 3 pending. Independent second-pass ledger 261/300, 39 pending; embedded per-question independent_second_pass markers 166 (counted directly from canonical questions.json).
- Official question-paper printed page 14 (PDF page index 13) visually checked. Q61–Q65 stems and all four options match the original scan. Q62's matching columns and answer-code rows were inspected; no figure/table appears elsewhere in this range.
- Official final-key answers: Q61 C, Q62 A, Q63 C, Q64 A, Q65 A. Exact parity: 5/5; no answer changes.
- Official Code 26 syllabus checked: Q61 Unit VII (plastic waste); Q62 Unit VIII (environmental laws); Q63–Q65 Unit VII (hazardous waste characteristics, biomethanation, hazardous-waste rules). All five mappings already present and directly supported; retained.
- After: independent second-pass ledger 266/300, 34 pending; embedded markers 171 (counted directly from canonical questions.json). Active/review counts unchanged at 295/5; 300 source verified, 300 answer-key verified; syllabus mapping 297 verified / 3 pending. No question text, option, answer, mapping or review flag changed.
- Question IDs: GSET-ENV26-NOV2025-Q061 through Q065.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf ; final answer key https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf ; official syllabus https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Evidence is recorded in questions.json, source_audit.json and papers.json. A direct recount found a pre-existing discrepancy: 266 unique IDs in the aggregate second-pass ledger versus 171 embedded per-question markers (difference 95). The prior 12/11 live-reconciliation embedded count was stale; the current 12/12 audit now records the directly counted values. No historical bulk backfill was performed.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS is claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q66–Q70, after confirming none of those IDs already exists in the independent second-pass ledger.


## 2026-12-13 — Environmental Sciences Code 26 November 2025 Q66–Q67 and Q69–Q70 independent second-pass
- Pre-batch branch head 68c784ca373334f58a19eeaddca1e6701a1bebc5; PR #22 open, target integration/combined-subject-banks, unmerged. Inspected PR, branch head/history, canonical question data, source audit, paper manifest and checkpoint. Q66, Q67, Q69 and Q70 had no independent second-pass markers; Q68 was already present in the audit ledger and was deliberately excluded.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov2526.pdf ; https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected official printed page 14 (PDF index 13). Four stems and all four options match. No figures/tables. Official final-key letters C, B, C, C match 4/4. Existing mappings retained: Q66 Unit III, Q67 Unit VII, Q69-Q70 Unit VII. No text, answer, mapping or review state changed.
- Before → after: canonical 300; active 295 → 295; review-only 5 → 5; source verified 300/300; final-key verified 300/300; syllabus mappings 297/300 (3 pending); second-pass ledger 266/300 → 270/300; remaining 34 → 30; embedded markers 171 → 175. Pre-existing ledger/embedded discrepancy remains 95; no bulk backfill.
- Evidence IDs: GSET-ENV26-NOV2025-Q066, GSET-ENV26-NOV2025-Q067, GSET-ENV26-NOV2025-Q069, GSET-ENV26-NOV2025-Q070. No unrelated subject changed. PR #22 remains open/unmerged; no CI or Combined APK PASS claimed.
- Next: Environmental Sciences November 2025 Q71–Q75, excluding any IDs already in the ledger.


## 2026-12-14 — Environmental Sciences Code 26 November 2025 Q71–Q75 independent second-pass
- Pre-batch PR #22 head: e04d43e1ae05656546ce57344615ba0cf57faccf; PR #22 open, target integration/combined-subject-banks, unmerged. Inspected PR metadata, current branch files, latest commit, canonical question records, source-audit ledger and checkpoint. Q71–Q75 were absent from the second-pass ID ledger; no prior batch repeated.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf ; https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Visually inspected printed page 15 (PDF index 14) for Q71–Q74 and printed page 16 (PDF index 15) for Q75. All five stems and all four options match canonical records. Q75 assertion/reason text checked; no figures or tables occur.
- Official final-key letters A, C, D, B, B match stored answers 5/5. All five existing Unit VIII mappings directly supported by official Code 26 syllabus; retained.
- Before → after: canonical 300; active 295 → 295; review-only 5 → 5; source verified 300/300; final-key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 270/300 → 275/300; remaining 30 → 25. No answer, wording, mapping, source-verification or review flag changed.
- Evidence IDs: GSET-ENV26-NOV2025-Q071, GSET-ENV26-NOV2025-Q072, GSET-ENV26-NOV2025-Q073, GSET-ENV26-NOV2025-Q074, GSET-ENV26-NOV2025-Q075. The existing ledger/embedded-marker discrepancy remains; no historical bulk backfill performed.
- No other subject, Code 01, Code 02, Code 28, Paper-I or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q76–Q80, after checking the live second-pass ledger first.


## 2026-12-15 — Forensic Science Code 27 syllabus-scope re-audit; Environmental Sciences visual-source blocker

### Repository preflight
- Live PR #22 is OPEN and UNMERGED; base `integration/combined-subject-banks`; head branch `app/import-updated-subject-banks-2026-11-10`.
- The live branch head before this run was `d7e7dcb013e557b71d554bb56415e0d0e837a792` (Environmental Sciences Nov 2025 Q71–Q75). An earlier checkpoint line that cited `e04d43e...` as the branch head was stale; live PR metadata and branch ref are authoritative.
- Checked the canonical subject files and progress ledger before selecting new IDs. No previously completed Forensic Science syllabus audit batch was found.

### Environmental Sciences Code 26 — November 2025 Q76–Q80 BLOCKED, NOT VERIFIED
- Official question paper URL: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf
- Official final key URL: https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf
- Official syllabus URL: https://gujaratset.ac.in/assets/syllabus/26.pdf
- Live second-pass ledger contains Q71–Q75 but not Q76–Q80. The official PDF text parser returned Q76–Q80 text and the final key gives B, B, B, B, D; however, a visual/page-image retrieval could not be obtained in this run, and extracted text for Q78 is garbled across its options. Therefore no question in this range was counted as visually verified, no marker or source flag was changed, and no second-pass completion was claimed.
- Blocker: visual inspection of the original official PDF page is required before this batch can be completed. The next batch was moved to a different actionable subject.

### Forensic Science Code 27 — December 2024 Q20–Q22, Q25–Q26, Q33; November 2025 Q47 and Q59
- Re-audited all eight existing review-only records in `questions_review_pending.json` against the official Code 27 syllabus: https://gujaratset.ac.in/assets/syllabus/27.pdf.
- Official paper sources: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2427.pdf and https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2527.pdf.
- Official final keys: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2427.pdf and https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2527.pdf.
- Q20 bacterial RNA polymerase sigma factor, Q21 lac operon regulation, Q22 purine metabolism, Q25 epistasis, Q26 protein tertiary structure, Q33 DMORT, Q47 forensic engineering, and Q59 the AAFS/LIMS/BATF/PCR role matching are not explicitly covered by the Code 27 syllabus text. Broad adjacent unit labels are not sufficient evidence for a mapping.
- Before → after: 300 canonical; 292 active; 8 review-only; 300/300 source-verified; 300/300 official-final-key verified. No change in active/review counts. Zero promotions; all eight retained review-only with existing notes.
- No question wording, options, stored answers, or syllabus unit assignments changed. Detailed evidence is recorded in `assets/subjects/forensic_science/source_audit.json` under `syllabus_scope_reaudit_2026_12_15`.
- No other subject, Paper-I, Code 01, Code 02, Code 28, or app UI was changed.

### Commit and next step
- Source-audit commit: `2c0d6c0bb422d51126da0a94654b4b8d024e7e4e`.
- Next actionable batch: continue a different subject's official-source work; return to Environmental Sciences Q76–Q80 only after original PDF page imagery is available. Do not count this blocked range as completed.
- PR #22 remains open/unmerged. No current CI or Combined Debug APK PASS is claimed.


## 2026-12-16 — Geography Code 24 December 2024 Q21–Q30 official-source and Unit III mapping batch
- Preflight: live PR #22 OPEN/UNMERGED; branch `app/import-updated-subject-banks-2026-11-10`, head `0dbcd6dee03ef963c66af0fd811044f32482026f`. Inspected PR metadata, branch ref, recent commit history, Geography canonical questions, source audit, paper manifest and seven-subject checkpoint. Q21-Q30 were present but syllabus-mapping pending; no prior completed mapping batch for this range was found.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf ; final answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf ; syllabus https://gujaratset.ac.in/assets/syllabus/24.pdf.
- Directly inspected official PDF page images: zero-based pages 7-10 (printed pages 8-11). Q21-Q30 stems and all 40 English options visually checked. No figures/tables in this range. Q24 option OCR restored to exact sequences; Q25 'temperatu1' corrected to 'temperature'; Q27 'NOT notice' corrected to 'NOT noticed'.
- Official final-key parity: Q21 D, Q22 B, Q23 D, Q24 B, Q25 C, Q26 A, Q27 A, Q28 C, Q29 C, Q30 A; 10/10 match canonical answers.
- Official Code 24 Unit III explicitly covers Oceanography: currents/circulation, seawater temperature/salinity/density, ocean relief and margins, tsunami hazard, and ocean-floor features. All ten mapped to Unit III. They remain review-only (review_flag=true) under the existing human promotion gate; no active promotion.
- Before → after Geography canonical: 606 total, 304 active, 302 review-only, 604 source-verified, 606 final-key verified. Syllabus mapping verified 304→314; provisional 15 unchanged; pending 287→277. December 2024 mapping verified 6→16; provisional 9 unchanged; pending 85→75. Review-only and active counts unchanged.
- Evidence recorded in Geography questions.json, source_audit.json, papers.json and this checkpoint. No other subject changed. PR #22 remains open/unmerged. No CI or APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q31-Q40 after checking the current audit ledger for duplicates.

## 2026-12-17 — Geography Code 24 December 2024 Q31-Q40 visual source and syllabus-mapping batch
- Preflight: PR #22 OPEN/UNMERGED; base `integration/combined-subject-banks`; working branch `app/import-updated-subject-banks-2026-11-10`; starting PR head `1cfa13fe4c4380cd21b33eed6ef2ef834bbb6c67`. Inspected repository metadata, PR metadata/diff, working branch, recent commits, Geography questions, source audit, paper manifest and checkpoint. Q31-Q40 existed, were already source/final-key verified, and all ten had pending syllabus mappings; no prior mapping batch for these IDs existed.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf ; final key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf ; syllabus https://gujaratset.ac.in/assets/syllabus/24.pdf.
- Directly inspected official PDF page images: zero-based indexes 11, 12, 13 (printed pages 12-14). Q31-Q33 on index 11; Q34-Q38 on index 12; Q39-Q40 on index 13. All ten English stems and 40 options visually checked; no figures/tables. Restored OCR-damaged question text/options to the visible printed wording, preserving spellings “Maeckel”, “Transley” and “Photoclinal”.
- Official final-key parity: Q31 C, Q32 D, Q33 C, Q34 C, Q35 C, Q36 A, Q37 C, Q38 D, Q39 D, Q40 B; 10/10 match.
- Verified mappings: Q31 Unit IV (ecosystem productivity/energy hierarchy); Q32 Unit IV (ecosystem); Q34 Unit IV (ecology); Q35 Unit II (climate change/IPCC projection); Q37 Unit X (India water resources); Q38 Unit IV (ecosystem energy/decomposers); Q39 Unit IV (atmospheric pollution); Q40 Unit II (atmospheric structure). Q33 (soil classification) and Q36 (Ozone Day observance) have no sufficiently explicit syllabus fit and remain pending. Eight verified; two pending.
- Before → after Geography: 606 total, 304 active, 302 review-only, 604 source-verified, 606 final-key verified. Verified mappings 314→322; provisional 15 unchanged; pending 277→269. December 2024 mapping verified 16→24; provisional 9 unchanged; pending 75→67. Active/review/source/key totals unchanged. All ten remain review-only under the human promotion gate; no promotion.
- Updated `geography/questions.json`, `geography/source_audit.json`, `geography/papers.json`, and this checkpoint. No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed.
- PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q41-Q50, after duplicate/ledger preflight.


## 2026-12-18 — Geography Code 24 December 2024 Q41–Q50 visual re-audit and syllabus mapping
- Preflight: live PR #22 OPEN/UNMERGED; base `integration/combined-subject-banks`; working branch `app/import-updated-subject-banks-2026-11-10`; live head before this batch `3f11ba842a53e16d75158dcd0469c77f9b79b45b`. Inspected PR #22 metadata/body, branch ref, repository commit history, canonical Geography questions, source-audit ledger, paper manifest and this checkpoint. Q41-Q50 existed with source/key flags set but mapping pending; no prior Q41-Q50 mapping batch existed.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf ; final answer key https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf ; syllabus https://gujaratset.ac.in/assets/syllabus/24.pdf.
- Directly inspected official PDF page images: printed pages 14-17 (zero-based PDF indexes 13-16). All ten English stems and 40 options checked. Q45 and Q48 assertion/reason structures and Q49 matching list/code table checked; no separate figures. Corrected canonical Q41-Q50 text/options to match the actual Geography paper; the prior stored Q41-Q50 stems/options did not match the inspected official Geography pages and were replaced with source-grounded text.
- Official final-key letters B, B, D, B, A, D, D, A, C, B match the stored official letters 10/10. However Q41, Q42, Q43, Q44, Q48 and Q49 show apparent semantic/content conflicts between the official key letter and the visible option content. The official key remains authoritative: no answer letter was changed; all six remain review-flagged for expert review.
- Official Code 24 mappings: Q41 Unit VII; Q42 Unit IV; Q43-Q45 Unit VII; Q46 Unit II; Q47 Unit VIII; Q48 Unit II; Q49 Unit VIII; Q50 Unit II. All ten mapped from explicit syllabus descriptions. No automatic promotion; all ten remain review-only.
- Before → after Geography: 606 total; 304 active; 302 review-only; 604 source-verified; 606 final-key matched. Verified syllabus mappings 322→332; provisional 15 unchanged; pending 269→259. December 2024 mapping verified 24→34; provisional 9 unchanged; pending 67→57. Active/review/source/key totals unchanged.
- Evidence recorded in Geography questions.json, source_audit.json, papers.json and this checkpoint. No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed.
- PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q51-Q60 after duplicate-ID and source/mapping ledger preflight.


## 2026-12-18 — Corrective Geography Code 24 December 2024 Q31–Q40 source re-audit
- During the Q41-Q50 re-audit, a cross-subject contamination was discovered: canonical Geography Q31-Q40 contained Environmental Sciences question stems/options. The earlier `dec2024_q31_q40_environmental_mapping_batch` is marked superseded in `geography/source_audit.json`; its eight prior mappings must not be counted.
- Official Geography source: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf ; official final key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf ; official Code 24 syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf.
- Directly inspected PDF page images: printed pages 11-14 (zero-based indexes 10-13). All ten actual Geography stems and 40 options were transcribed from the official scan. Q36 matching-code layout inspected. Final-key letters C,D,C,C,C,A,C,D,D,B match 10/10 at letter level.
- Corrected canonical Q31-Q40 to actual Geography content. Mappings: Q31 Unit X; Q32 Unit I; Q33-Q34 Unit V; Q35 Unit VI; Q36 Unit VII; Q37 Unit VI; Q38 Unit V; Q39 Unit X; Q40 Unit IV. Q31, Q33, Q34 and Q35 remain review-flagged because their official key letters appear inconsistent with the visible option content; official key letters were not changed. All ten remain review-only.
- Before → after Geography: 606 total; 304 active; 302 review-only; 604 source-verified; 606 official-key letters reconciled. Verified mappings 332→334 (net +2 after removing eight invalid mappings from superseded batch and applying ten actual Geography mappings); provisional 15 unchanged; pending 259→257. December 2024 verified 34→36; provisional 9 unchanged; pending 57→55.
- No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged; no CI/APK PASS claimed.
- Next: Geography Code 24 December 2024 Q51-Q60 after fresh duplicate/source ledger preflight.


## 2026-12-18 — Safety correction: December 2024 Geography PDF unavailable; Q31–Q50 audit attempts invalidated
- Critical source-session mismatch discovered: the page images used in the attempted Q31-Q50 verification were opened from the official November 2025 Geography URL (`nov2524.pdf`), while the canonical records and audit labels were for December 2024 (`dec2424.pdf`). The November 2025 pages cannot verify December 2024 questions.
- Correct December 2024 paper URL: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. This URL returned an Internal Error/inaccessible result from both `gujaratset.ac.in` and `www.gujaratset.ac.in`; direct download attempts also failed. Official final key and syllabus were accessible, but they do not replace the missing question-paper visual evidence.
- The attempted Q31-Q40 Environmental Sciences-content batch, its later Geography correction attempt, and the Q41-Q50 attempt are all marked superseded in `geography/source_audit.json`. None of Q31-Q50 is counted as verified for December 2024.
- Q31-Q50 records remain review-only; `source_verified=false`, `answer_key_verified=false`, syllabus mapping pending, and an explicit source-session blocker note. Their existing question text/options are not certified for use and must be re-transcribed only from the correct December 2024 official PDF.
- Before → after Geography: 606 total; 304 active; 302 review-only; source verified 604→584; question-level final-key verified 606→586; verified mappings 334→314; provisional 15 unchanged; pending 257→277. December 2024: verified mappings 36→16; provisional 9 unchanged; pending 55→75. Existing Q6/Q20 source holds remain.
- No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Blocker: correct official December 2024 Geography question-paper PDF retrieval/visual access. Do not retry Q31-Q50 until that source is accessible. A different subject/session may proceed only after its own official PDF is retrieved and visually inspected.


## 2026-12-18 — Environmental Sciences Code 26 November 2025 Q76–Q80 independent second-pass visual verification
- Preflight: PR #22 remains OPEN/UNMERGED; branch `app/import-updated-subject-banks-2026-11-10`; checked current branch head, canonical Environmental Sciences question records, source-audit ID ledger, paper manifest and checkpoint. Q76-Q80 were absent from the unique second-pass ledger; no duplicate IDs.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf ; final answer key https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf ; Code 26 syllabus https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Directly inspected official PDF page images: printed page 16 (zero-based index 15) for Q76-Q78 and printed page 17 (index 16) for Q79-Q80. All five stems and all four options visually match canonical records. Q76 ISO 14000-series matching table and code rows inspected; no other figures/tables.
- Official final-key letters B,B,B,B,D match stored answers 5/5. Existing official mappings retained: Q76 Unit VIII, Q77 Unit X, Q78 Unit VIII, Q79 Unit VIII, Q80 Unit VII. No wording, option, answer, mapping, source flag, review flag or active status changed.
- Before → after: canonical 300; active 295; review-only 5; source verified 300/300; final-key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 275/300→280/300; remaining 25→20; embedded per-question markers 180→185. Existing ledger/embedded discrepancy remains 95; no historical bulk backfill.
- No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q81-Q85 after fresh duplicate-ID preflight.


## 2026-12-19 — Environmental Sciences Code 26 November 2025 Q81–Q85 independent second-pass visual verification
- Preflight: PR #22 is OPEN/UNMERGED; working branch `app/import-updated-subject-banks-2026-11-10`; live branch head matched PR #22 head. Inspected recent commit history, canonical questions, source-audit ledger, paper manifest and checkpoint. Q81-Q85 were present in canonical data but absent from the unique second-pass ID ledger; no duplicate batch.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf ; final answer key https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf ; Code 26 syllabus https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Directly inspected official PDF page image: printed page 17 (zero-based index 16). All five stems and all 20 options visually match canonical records. Q85 matching table and answer-code rows inspected; no figures.
- Official final-key letters B,C,D,A,C match stored answers 5/5. All five questions map explicitly to Unit IX. Corrected Q85's previous Unit VI mapping to Unit IX because the official Unit IX covers statistical approaches and measures of central tendency. No answer, question text, options, source flag, final-key flag, review flag or active status changed.
- Before → after: canonical 300; active 295; review-only 5; source verified 300/300; final-key verified 300/300; syllabus mappings 297/300 (3 pending); independent second-pass ledger 280/300→285/300; remaining 20→15; embedded per-question second-pass markers 185→190. Pre-existing ledger/embedded-marker discrepancy remains 95; no historical bulk backfill.
- No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q86-Q90 after fresh duplicate-ID and source preflight.


## 2026-12-20 — Environmental Sciences Code 26 November 2025 Q86–Q90 independent second-pass visual verification
- Preflight: PR #22 OPEN/UNMERGED; base `integration/combined-subject-banks`; working branch `app/import-updated-subject-banks-2026-11-10`; live PR head `9e1b4ebe630ff3fd32859fff8b92dd3a35bdb81d`. Inspected repository metadata, PR #22 scope/head, recent commits, canonical Environmental Sciences questions, source-audit ledger, paper manifest and checkpoint. Q86–Q90 were present in canonical data but absent from the unique second-pass ID ledger; no duplicate IDs.
- Official sources: question paper https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf ; final answer key https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf ; Code 26 syllabus https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Directly inspected official PDF page image: printed page 18 (zero-based PDF index 17). All five stems and all 20 options visually match canonical records. No figures or tables.
- Official final-key letters D,A,C,A,B match stored answers 5/5. All five directly map to official Unit IX: statistical significance/probability, paired t-test, Leslie matrix/population modelling, chi-square analysis and regression/correlation. Existing mappings retained.
- Before → after: canonical 300; active 295; review-only 5; source verified 300/300; final-key verified 300/300; syllabus mapping verified 297/300 (3 pending); independent second-pass ledger 285/300→290/300; remaining 15→10; embedded independent second-pass markers 190→195. Existing ledger/embedded-marker discrepancy remains 95; no historical bulk backfill.
- No question text, options, answer letters, review flags, active status or mappings changed. No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q91–Q95, after duplicate-ID and source preflight.


## 2026-12-21 — Environmental Sciences Code 26 November 2025 Q91–Q95 independent second-pass visual verification
- Preflight: PR #22 is OPEN/UNMERGED; branch `app/import-updated-subject-banks-2026-11-10`; live head `a50511eb4f02f783eda25aca95f35ecb93582d19`. Inspected PR #22, branch, head commit/diff, canonical Environmental Sciences questions, source-audit ledger, paper manifest and checkpoint. Q91-Q95 were present in canonical data but absent from the unique second-pass ledger and had no embedded independent_second_pass record; no duplicate IDs.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf ; https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Directly inspected official PDF page image: printed page 18 (zero-based PDF index 17). All five stems and all 20 options visually match canonical records. No figures or tables.
- Official final-key letters C,C,D,C,D match stored answers 5/5. Existing mappings retained: Q91-Q94 Unit X (Ramsar sites, GRIHA/sustainable habitat, environmental campaign and conservation programmes); Q95 Unit III (biodiversity conservation/protected areas and sanctuaries). No mapping inference or change.
- Before → after: canonical 300; active 295; review-only 5; source verified 300/300; final-key verified 300/300; syllabus mapping verified 297/300 (3 pending); independent second-pass ledger 290/300→295/300; remaining 10→5; embedded independent second-pass markers 195→200. Pre-existing ledger/embedded-marker discrepancy remains 95; no historical bulk backfill.
- No question text, options, answers, mappings, review flags, active status or source flags changed. No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Environmental Sciences Code 26 November 2025 Q96-Q100 after fresh duplicate-ID and source preflight.


## 2026-12-22 — Environmental Sciences Code 26 November 2025 Q96–Q100 independent second-pass visual verification
- Preflight: PR #22 OPEN/UNMERGED; base `integration/combined-subject-banks`; working branch `app/import-updated-subject-banks-2026-11-10`; live PR head `9526169d52d5cf6317489e0c7c8675326ab1a831`. Inspected PR metadata, branch, recent repository commits, canonical questions, source-audit ledger, paper manifest and checkpoint. Q96–Q100 were present in canonical JSON but absent from the 295-ID second-pass ledger; no duplicates.
- Official sources: https://gujaratset.ac.in/assets/papers/paperII/nov25/nov2526.pdf ; https://gujaratset.ac.in/assets/anskey/paperII/nov25/nov2526.pdf ; https://gujaratset.ac.in/assets/syllabus/26.pdf.
- Directly inspected official PDF page image: printed page 19 (zero-based PDF index 18). All five stems and all 20 options match canonical records. No figures or tables.
- Official final-key letters A,D,B,A,A match stored answers 5/5.
- Syllabus re-audit: Q96 corrected Unit III→Unit VI because Unit VI explicitly covers marine pollution; Q100 corrected Unit V→Unit X because Unit X explicitly lists the National Solar Mission. Q97 Unit X, Q98 Unit V and Q99 Unit X retained. All five mappings are now aligned with explicit official syllabus coverage.
- Before → after: canonical 300; active 295; review-only 5; source verified 300/300; final-key verified 300/300; syllabus mapping verified 297/300 (3 pending); independent second-pass ledger 295/300→300/300; remaining 5→0; embedded independent second-pass markers 200→205. The existing aggregate-ledger/embedded-marker discrepancy remains 95; no historical bulk backfill.
- No question text, options, answers, review flags, active status or unrelated subject files changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next actionable batch: re-audit unresolved official-syllabus mappings in Environmental Sciences (identify the three pending IDs from canonical JSON/source audit) or continue the next subject's uncompleted official-source batch after fresh branch/duplicate preflight.

## 2026-12-22 — Geography Code 24 December 2024 Q31–Q35 official-source re-audit
- Preflight: PR #22 OPEN/UNMERGED; working branch `app/import-updated-subject-banks-2026-11-10`; pre-batch head `a22cc7f5c9b4fa6f94f57cd250bb777f43fe2d38`. Inspected PR metadata, branch, commit history, checkpoint, Geography canonical questions, source-audit ledger and paper manifest. Q31–Q35 existed but carried false source/key flags and review-only status; no prior valid December 2024 visual verification existed. Earlier Q31–Q50 audit attempts using November 2025 Geography pages were explicitly superseded and not reused.
- Fresh official PDF retrieval succeeded: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Direct page images inspected: PDF indexes 11–12 (printed pages 12–13). All five English stems and all 20 options were transcribed/compared against the scan. No figures or tables.
- Official final key: Q31 C, Q32 D, Q33 C, Q34 C, Q35 C; exact parity 5/5. Key URL: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf.
- Syllabus URL: https://gujaratset.ac.in/assets/syllabus/24.pdf. Explicit mappings: Q31/Q32 Unit IV (ecosystem structure/functions); Q33 Unit X (soil as an Indian natural resource); Q35 Unit II (climate change/IPCC projection). Q34 remains mapping-pending because the historical origin of the term ecology/its introducer is not explicitly named in the official syllabus. All five remain review-only pending human promotion.
- Before → after for the five records: source-verified 0→5; final-key verified 0→5; syllabus verified 0→4; syllabus pending 5→1; active 0→0; review-only 5→5. Geography Code 24 December 2024 aggregate: canonical 100; source-verified 78→83; final-key reconciled 80→85; verified mappings 16→20; provisional 9 unchanged; pending mappings 75→71; review-only 94 unchanged. Across the full Geography canonical bank: source-verified 584→589; final-key verified 586→591; active 304 unchanged; review-only 302 unchanged.
- Earlier source retrieval blocker is superseded for Q31–Q35 only. Q36–Q50 remain unverified and require direct official December 2024 page-image inspection. Q6 and Q20 remain separate source holds.
- No unrelated subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q36–Q40, after duplicate-ID/source preflight and direct official PDF page inspection.


## 2026-12-23 — Geography Code 24 December 2024 Q36–Q40 official-source re-audit
- Preflight: PR #22 remains OPEN/UNMERGED; confirmed working branch exists; fetched PR #22 scope/status and current Geography questions, source audit, paper manifest and checkpoint. Q36-Q40 were present but carried blocked/invalid question text; no duplicate IDs.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Directly inspected PDF page images at zero-based indexes 12–13 (printed pages 13–14). All five English stems and all 20 options checked; no figures or tables.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf. Letters Q36 A, Q37 C, Q38 D, Q39 D, Q40 B; exact parity 5/5.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Q37 Unit X (Indian water resources); Q38 Unit IV (ecosystem functions/trophic levels/energy flow); Q39 Unit IV (atmospheric pollution); Q40 Unit II (atmospheric structure). Q36 remains pending because Ozone Day observance is not explicitly named; no unit inferred.
- Replaced the five mismatched/blocked canonical stems and options with text visually checked from the correct December 2024 PDF. Source verified 5/5; answer-key parity 5/5; syllabus mappings 4/5. All five remain review-only; no promotion.
- Geography bank before → after: {"total":606,"source":589,"key":591,"mapped":318,"pending":273,"active":304,"review":302} → {"total":606,"source":594,"key":596,"mapped":322,"pending":269,"active":304,"review":302}. December 2024 paper source-verified 83→88; final-key reconciled 85→90; syllabus verified 20→24; provisional 9 unchanged; pending 71→67. Overall Geography source-verified 589→594; final-key verified 591→596; verified syllabus mappings 318→322; pending mappings 273→269. Active/review-only unchanged.
- No unrelated subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q41–Q45 after duplicate-ID and source-ledger preflight.


## 2026-12-24 — Geography Code 24 December 2024 Q41–Q45 corrective official-source re-audit
- Preflight: confirmed working branch exists; inspected current branch files, prior checkpoint and commit history. Latest known branch checkpoint was the 2026-12-23 Q36–Q40 audit. Canonical Q41–Q45 were present but their stems/options were mismatched to the official December 2024 Geography paper; all five were source/key false and review-only. No duplicate IDs.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Directly inspected PDF page indexes 13–14 (printed pages 14–15): Q41 on index 13; Q42–Q45 on index 14. Replaced all five stems and all 20 options with the visible official English text. No figures or tables.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf. Letters Q41 B, Q42 B, Q43 D, Q44 B, Q45 A; exact parity 5/5.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mappings verified: Q41 Unit II (Climatology: humidity); Q42 Unit V (Christaller central-place theory); Q43 Unit V (fertility determinants); Q44 Unit V (birth rate/natality); Q45 Unit V (population data/census). No inferred mappings.
- Before → after, five records: source-verified 0→5; final-key verified 0→5; syllabus verified 0→5; pending mappings 5→0; active 0→0; review-only 5→5 (all remain under human-promotion gate).
- Geography full bank before → after: 606 total; source-verified 594→599; final-key verified 596→601; verified syllabus mappings 322→327; provisional 15 unchanged; pending mappings 269→264; active 304 unchanged; review-only 302 unchanged.
- Geography December 2024 paper before → after: source-verified 88→93; final-key reconciled 90→95; verified mappings 24→29; provisional 9 unchanged; pending mappings 67→62; review-only 94 unchanged. Q6/Q20 remain separate source holds. Q31–Q45 have now been inspected against the correct December 2024 PDF.
- No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 was not merged. No CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q46–Q50, after fresh duplicate-ID and source-ledger preflight; inspect assertion/reason and matching/table content on the official page images before editing.


## 2026-12-25 — Geography Code 24 December 2024 Q46–Q50 official-source re-audit
- Preflight: PR #22 is OPEN/UNMERGED; working branch `app/import-updated-subject-banks-2026-11-10`; fetched live PR head, commit diff/history, canonical Geography questions, source audit, paper manifest and seven-subject checkpoint. Q46-Q50 existed as review-only with source/key flags false and no verified syllabus mapping; unique IDs, no duplicate records.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Fresh retrieval succeeded; the official PDF reports 32 pages. Directly inspected PDF indexes 14-15 (printed pages 15-16): Q46 on index 14; Q47-Q50 on index 15. All five stems and 20 English options visually checked. No figures or tables.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf. Letters Q46 D, Q47 D, Q48 A, Q49 C, Q50 B; exact parity 5/5.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. All five map directly to Unit V — Population and Settlement Geography: Q46 urban hierarchy; Q47 primate-city law/urban systems; Q48 satellite settlements/changing urban forms; Q49 fertility measures; Q50 migration.
- Before → after Geography bank: 606 total; source verified 599→604; final-key verified 601→606; verified syllabus mappings 327→332; provisional 15 unchanged; pending mappings 264→259; active 304 unchanged; review-only 302 unchanged. December 2024: source verified 93→98; final-key reconciled 95→100; verified mappings 29→34; provisional 9 unchanged; pending 62→57. All five remain review-only under the human-promotion gate.
- Earlier December 18 source blocker is superseded for Q46-Q50 only. Q6 and Q20 remain separate source holds. No unrelated subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 was not merged. No CI or Combined Debug APK PASS claimed.
- Next: Geography Code 24 December 2024 Q51–Q60 after fresh duplicate-ID and source-ledger preflight.


## 2026-12-26 — Geography Code 24 December 2024 Q51–Q60 corrective official-source re-audit
- Preflight: live PR #22 OPEN/UNMERGED; head `b5af3c38deaf507424f6bbe81c3a98bcc1286ff1`; confirmed working branch. Inspected canonical Geography questions, source audit, paper manifest and checkpoint. Q51–Q60 already existed; the stored OCR text contained visible defects (Q51 option C duplicated “Statement I”; Q52 misspelled Whittlesey; Q53–Q55 damaged line/OCR text; Q58 option B read “Zipt”). This was a corrective transcription/mapping audit, not a new question batch.
- Official paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Direct page-image inspection: PDF indexes 16–19 (printed pages 17–20). Q51–Q52 index 16; Q53–Q55 index 17; Q56–Q59 index 18; Q60 index 19. All ten English stems and 40 options checked. No figures or tables.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf. Q51–Q60 letters C,D,C,C,D,C,A,A,B,B; parity 10/10, no key-letter changes.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mappings verified: Q51–Q55 and Q57/Q60 Unit VI; Q56/Q58 Unit V; Q59 Unit II. Q51 remains review-flagged for expert review of statement/key semantics; official key C retained.
- Before → after Geography: 606 total; source verified 604→604 (already recorded for this range); final-key verified 606→606; verified mappings 332→342; provisional 15 unchanged; pending mappings 259→249; active 304 unchanged; review-only 302 unchanged. December 2024: source verified 98 unchanged; final-key reconciled 100 unchanged; verified mappings 34→44; provisional 9 unchanged; pending 57→47. No records promoted.
- Updated only Geography `questions.json`, `source_audit.json`, `papers.json` and this checkpoint. No unrelated subjects, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q61–Q70, after fresh duplicate-ID and source-ledger preflight.


## 2026-12-27 — Geography Code 24 December 2024 Q61–Q70 official-source correction and mapping audit
- Preflight: live PR #22 OPEN/UNMERGED; head 5d3f931a52e8562dd0fc3a2904caa7bbfa29af76; working branch confirmed. Inspected commit, canonical Geography questions, source audit, paper manifest and seven-subject checkpoint. Q61-Q70 already existed as source/key verified from an uploaded scan, but had no official question-paper URL and retained OCR-damaged stems/options; this is corrective official-source transcription and mapping, not new records.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Direct page-image inspection: PDF index 19 / printed page 20 (Q61-Q63) and index 20 / printed page 21 (Q64-Q70). All ten English stems and 40 options checked; no figures or tables.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf. Q61-Q70 A,C,D,B,B,C,B,A,B,B; exact parity 10/10.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Mappings verified: Q61-Q65 Unit VII; Q66-Q68 Unit VIII; Q69 Unit II. Q70 remains mapping-pending and review-flagged because organic theory of state is not explicit in the syllabus and official key B may conflict semantically with printed option A (Ratzel); official key B retained, no inference.
- Corrected all ten canonical stems and 40 options from official PDF page images; attached official question-paper URL and page-level evidence. Q61-Q69 mapping status set verified; Q70 remains pending. All ten remain review-only; no promotion.
- Before → after Geography: 606 total; source verified 604→604; final-key verified 606→606; verified syllabus mappings 342→351; provisional 15 unchanged; pending mappings 249→240; active 304 unchanged; review-only 302 unchanged. December 2024: source verified 98 unchanged; final-key reconciled 100 unchanged; verified mappings 44→53; provisional 9 unchanged; pending 47→38. Q6 and Q20 remain source holds.
- Reconciled December 2024 source-reviewed question list to include Q41-Q45 (verified on 2026-12-24 but omitted from the numeric list) alongside Q46-Q50. The corrected list now contains 98 question numbers, matching the 98 official-source-verified records; Q61-Q70 were already represented in the list and do not inflate the count.
- Updated only Geography questions.json, source_audit.json, papers.json and this checkpoint. No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains unmerged; no CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q71-Q80 after duplicate-ID/source-ledger preflight.


## 2026-12-28 — Geography Code 24 December 2024 Q71–Q75 official-source verification and mapping
- Preflight: confirmed PR #22 OPEN/UNMERGED, base `integration/combined-subject-banks`, working branch `app/import-updated-subject-banks-2026-11-10`, branch head `5f248ceea95cb6fee766c9a6ddb9a54a97321738`. Inspected latest commit history, checkpoint, Geography canonical questions, source-audit ledger and paper manifest. Q71–Q75 already existed as five unique review-only records with source/key flags from an uploaded scan but no official PDF URL; this was an official-source confirmation and mapping audit, not new question insertion.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Direct page-image inspection: PDF index 21 / printed page 22 (Q71) and index 22 / printed page 23 (Q72–Q75). All five English stems and 20 options checked. No figures or tables.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf. Q71–Q75 B,A,D,C,D; exact parity 5/5, no key changes.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Q71 and Q73–Q75 mapped to Unit VIII (Geographic Thought; contributions of geographers, including Greek and Arab scholars). Q72 remains mapping-pending because the syllabus does not explicitly name probabilism; no unit inferred.
- Printed wording retained, including source spellings “Probabalism”, “Emmanual Martone”, “Muhammod al-Idrisi” and “Anaxi Mander”; Q71's closing quotation mark restored to match the printed stem. All five remain review-only; no active promotion.
- Before → after Geography: total 606; source verified 604→604; final-key verified 606→606; syllabus mappings 351→355; provisional 15 unchanged; pending 240→236; active 304 unchanged; review-only 302 unchanged. December 2024: source verified 98→98; final-key reconciled 100→100; mappings 53→57; provisional 9 unchanged; pending 38→34. Source/key totals did not increase because these records already carried flags from an uploaded scan; official PDF evidence was newly confirmed.
- No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 not merged. No CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q76–Q80 after fresh duplicate-ID/source-ledger preflight.


## 2026-12-29 — Geography Code 24 December 2024 Q76–Q80 official-source re-audit
- Preflight: confirmed PR #22 OPEN/UNMERGED, base `integration/combined-subject-banks`, working branch `app/import-updated-subject-banks-2026-11-10`, head `06878a6d862085e671400074a4b51ea6c37f850c`. Inspected PR metadata, latest branch commit history, Geography questions, source audit, paper manifest and this checkpoint. Q76–Q80 already existed as five unique records with uploaded-scan source/key flags; this was official-source confirmation and corrective transcription/mapping, not new question insertion.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Direct page-image inspection: PDF index 23 / printed page 24 (Q76–Q79) and PDF index 24 / printed page 25 (Q80). All five English stems and 20 options checked. No figures or tables.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf. Q76–Q80 D,D,C,D,A; exact parity 5/5, no answer changes.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Q76 and Q77 mapped to Unit VIII (Geographic Thought: Kant and man-environment relationship). Q78–Q80 remain mapping-pending because the specific book/editor, racial classification match and applied-science attribution are not explicitly listed; no unit inferred.
- Corrected Q78 stem from OCR “20%” to printed “20th”; rechecked Q76–Q80 stems/options against the official page images. All five remain review-only; no active promotion.
- Before → after Geography: 606 total; source verified 604→604; final-key verified 606→606; verified syllabus mappings 355→357; provisional 15 unchanged; pending mappings 236→234; active 304 unchanged; review-only 302 unchanged. December 2024: source verified 98 unchanged; final-key reconciled 100 unchanged; mappings 57→59; provisional 9 unchanged; pending 34→32. Q6 and Q20 remain source holds.
- Updated only Geography questions.json, source_audit.json, papers.json and this checkpoint. No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q81–Q85 after fresh duplicate-ID/source-ledger preflight.


## 2026-12-30 — Geography Code 24 December 2024 Q81–Q85 official-source re-audit
- Preflight: checked live PR #22, working branch, latest commit history, canonical Geography questions, source-audit ledger, paper manifest and this checkpoint. Q81–Q85 already existed as five unique review-only records; no duplicate IDs. Existing source/key flags came from an uploaded scan, but the official question-paper URL was blank. This is corrective official-source evidence/transcription, not new insertion.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Direct page-image inspection: Q81–Q84 on PDF index 24 / printed page 25; Q85 on PDF index 25 / printed page 26. All five English stems and 20 options checked. Q85's six-row stream-order table and values (I 392, II 92, III 25, IV 06, V 02, VI 01) visually checked; one table, no other figures.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf. Q81–Q85 A,B,A,C,B; exact parity 5/5.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. Q82, Q84 and Q85 mapped to Unit IX (Digital Elevation Model; correlation analysis; stream ordering and bifurcation ratio). Q81 (Euclidean space) and Q83 (metadata) remain mapping-pending because these exact concepts are not explicitly named in the syllabus; no forced mappings.
- Corrected Q84 OCR in the stem/options and restored Q85's Roman-numeral stream-order table rows/values. All five remain review-only; no active promotion.
- Before → after Geography bank: 606 total; source verified 604→604; final-key verified 606→606; verified syllabus mappings 357→360; provisional 15 unchanged; pending mappings 234→231; active 304 unchanged; review-only 302 unchanged. December 2024: source verified 98→98; final-key reconciled 100→100; verified mappings 59→62; provisional 9 unchanged; pending 32→29. Source/key totals did not increase because these records already carried flags from the uploaded scan; official PDF evidence was newly confirmed.
- Q6 and Q20 remain source holds. No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open and unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q86–Q90, after fresh duplicate-ID and source-ledger preflight.


## 2026-12-31 — Geography Code 24 December 2024 Q86–Q90 official-source re-audit
- Preflight: confirmed PR #22 open/unmerged, working branch `app/import-updated-subject-banks-2026-11-10`, branch/PR head `e85a9b8eefc35a9cbdb2f8a6fb9fbdef9f67b1ab`; inspected commit history, checkpoint, Geography questions, source audit and paper manifest. Q86–Q90 already existed as five unique review-only records; no duplicate IDs. Their prior source URLs were blank and stems contained OCR line-break corruption. This was corrective official-source confirmation, not new insertion.
- Official question paper: https://gujaratset.ac.in/assets/papers/paperII/dec24/dec2424.pdf. Direct page-image inspection: Q86–Q88 on PDF index 25 / printed page 26; Q89–Q90 on PDF index 26 / printed page 27. All five English stems and 20 options checked. Q90's six-row frequency table (x, f, fx) and values checked; one table, no separate figures.
- Official final answer key: https://gujaratset.ac.in/assets/anskey/paperII/dec24/dec2424.pdf. Q86–Q90 B,D,C,A,A; exact parity 5/5.
- Official syllabus: https://gujaratset.ac.in/assets/syllabus/24.pdf. All five mapped to Unit IX: Q86 sensors/platforms; Q87 digital image processing; Q88 electromagnetic spectrum in remote sensing; Q89 GPS components; Q90 measures of central tendency. All mappings are explicit in the official syllabus.
- Corrected Q86 and Q87 OCR-broken stems; normalized Q90's table into explicit rows. All five remain review-only under the human-promotion gate; no active promotion.
- Before → after Geography: 606 total; source verified 604→604; final-key verified 606→606; verified syllabus mappings 360→365; provisional 15 unchanged; pending mappings 231→226; active 304 unchanged; review-only 302 unchanged. December 2024: source verified 98→98; final-key reconciled 100→100; mappings 62→67; provisional 9 unchanged; pending 29→24. Source/key totals unchanged because these records already carried uploaded-scan flags; direct official PDF evidence is now attached.
- Q6 and Q20 remain source holds. No other subject, Paper-I, Code 01, Code 02, Code 28 or app UI changed. PR #22 remains open/unmerged. No CI or Combined Debug APK PASS claimed.
- Next batch: Geography Code 24 December 2024 Q91–Q95 after fresh duplicate-ID/source-ledger preflight.
