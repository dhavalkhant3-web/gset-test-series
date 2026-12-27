# GSET Test Series

Flutter app for the GSET Paper-I test series (1,070 questions, 20 papers) and Paper-II subject banks (29,086 questions, 31 subjects).

Five registered subjects have no questions yet because no official papers were supplied: Computer Science & Applications (19), Philosophy (22), Indian Culture (34), Yoga (35) and Statistics (36). The app shows them as empty.

## Status of the data

See `reports/subject_verification_matrix.csv` for every subject and `reports/final_execution_status.md` for a summary. Paper-III questions are stored separately and never counted in Paper-II.

## Checks

- `bash tool/run_all_validators.sh`: structure, counts, duplicates, figures and stored official keys. No network needed.
- `python3 tool/verify_official_sources.py CODE`: compares a subject with the official GSET PDFs.
- `flutter test`: loading of every bank, scoring, unscored questions, figures and language fallback.

## Build

`flutter pub get`, then `flutter build apk --debug`. The signed release is built by the "Build GSET Android Release" workflow and needs four repository secrets, listed in `reports/blocked_items_and_required_sources.md`.
