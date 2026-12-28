# Final completion report

28 December 2026. **The project is not complete and not ready for public release.**

1. **Subjects:** 31 integrated, 5 hidden because no official papers are available.
2. **Unique Paper-II questions:** 29,086.
3. **Counts by subject:** `COMPLETION_LEDGER.md`.
4. **Source verification:** 29,072 are marked as compared with the printed paper. 14 are not: Visual Art, where the official key is in doubt. English (1,050), Law (1,300) and Physical Education (1,300) were completed on 28 December.
5. **Answer keys:** 28,950 of 28,950 answers match the official key. 136 Mathematics questions have no official key and are not scored; see `reports/MATHEMATICS_136_INVESTIGATION.md`.
6. **Syllabus units:** 22,631 confirmed, 5,915 read in short form by Claude and waiting for an expert, 420 doubtful, 16 missing, 104 outside the syllabus.
7. **Review flags:** 829 (1,255 on 27 December). Sheets for the experts: `reports/EXPERT_REVIEW_GUIDE.md`.
8. **Figures:** all linked files exist; no question marked with a figure lacks it.
9. **Languages:** 3,844 questions have no Gujarati text and show English with a notice.
10. **Duplicates:** no duplicate question IDs.
11. **Tests:** 10 of 10 validators pass on the current data. 21 of 21 app tests passed on `efa7d1a5`.
12. **GitHub Actions:** all 8 runs passed on `efa7d1a5`. The failed Geography run 52220028853 belongs to PR #22; see `reports/AUTOMATED_TEST_REPORT.md`.
13. **Debug APK:** version 1.60.1 (61) from `efa7d1a5`, 204,416,172 bytes, SHA-256 `32049b2f78665e788816be1599e815397811920a413244d0d3a5fcc050016d84`. The build log confirms the version. The previous build was 1.60.0 (60) from `7e4f7185`.
14. **Signed APK and AAB:** not built.
15. **Unresolved:** `reports/FINAL_PENDING_WORK.md`.
16. **Content commit:** `efa7d1a53027f83ea1f11627f8a2578c4304cf31`. Later commits change reports only.
17. **Artifact:** [debug APK 1.60.1](https://github.com/dhavalkhant3-web/gset-test-series/actions/runs/52272567577/artifacts/18039379672), expires 27 January 2027.

## Paper-reading tool

`tool/paper_to_json.py` reads an official PDF from disk and writes a draft: English and Gujarati text, options, confidence, page crops, source checksum, duplicate check, unit suggestion and differences from the bank. It never changes a bank.

Tested on two samples, not on a complete official paper:

- 6 pages made from the saved Law images: 5 of the 7 questions were found, each with four options and Gujarati text. Small codes such as "iii" were sometimes misread.
- A 50-question sample made from the bank: 41 questions were found and 36 had four options. The other 9 were reported as not found.

Its output needs a person or a second reading before use.
