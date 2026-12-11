# GSET Workbench v1.14.15: one click for every subject (AUTO_GSET.bat)

`AUTO_GSET.bat` does everything, in this order:
1. Reads the official PDFs folder: question papers, final keys "(1)" and the subject syllabus.
2. Processes them: classification, extraction, official key check, safety gates, syllabus mapping.
3. Builds the app files: text only, real figures only, Paper-II and Paper-III, syllabus units for the
   unit-wise test.
4. **App data check** (new, `gset_export_app.check_app_data`). If any problem is found, nothing is written
   into the app. The check looks for:
   * a duplicate id;
   * a record without its paper;
   * a Paper-II/III mix-up;
   * missing question text;
   * not exactly 4 options, or 2 options the same;
   * an answer that is not A-D;
   * a picture of the printed question;
   * a missing figure file;
   * a unit that is not in the official syllabus.
5. Writes everything into the app folder. Backups now go to `gset_app_backups\` NEXT TO the app folder, not
   inside it, so GitHub Desktop no longer lists them.

The two folders are asked only once and remembered in `auto_settings.json`. To change them, run
`AUTO_GSET.bat --change-folders`.

Safety:
* If the app folder is a backup folder or has no `pubspec.yaml`, it is refused.
* If git is available and the app copy is behind GitHub, the run stops and asks for "Pull origin" first.

Afterwards only GitHub Desktop is needed: Commit, then Push.

Tests: tests/test_v11415_auto.py, test_v114_app_export.py::test_app_data_check_blocks_bad_records.
