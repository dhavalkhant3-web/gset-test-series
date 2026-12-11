# GSET Workbench v1.14.14: syllabus units reach the app's unit-wise test (all subjects)

Run c74ca5d6 (v1.14.13):
* 286 of the 1020 verified Life Sciences questions are mapped: 238 Paper-II and 48 Paper-III, spread over
  12 of the 13 units;
* answers are unchanged.

The app's "Unit-wise test" reads `unit_id` / `unit` on each question and the unit list in
`assets/subjects/syllabus_units.json`. The export did not write either.

Now:
* each mapped question gets `unit_id` ("unit_<n>") and `unit` (the official unit name);
* `export_to_app.bat` adds the subject's units to `syllabus_units.json` only when the app has no units for
  that subject yet; units already in the app are never changed, and a backup is made first;
* the units come from the official syllabus PDF, and only when they were read completely (the
  `syllabus_units_trustworthy` check);
* `app_export/syllabus_units_<subject>.json` shows what would be added.

Unmapped questions stay unassigned in the app.

Test: test_v114_app_export.py::test_units_reach_the_app_unit_wise_test.
