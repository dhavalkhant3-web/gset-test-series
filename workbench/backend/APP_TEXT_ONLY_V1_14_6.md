# GSET Workbench v1.14.6 — app export is text only

Found on the phone (Life Sciences, APK from main 26d6f06):
* some question images were incomplete crops (only one list line of the question was visible);
* the same image was shown twice (an app bug);
* Sep 2013 / Sep 2016 / Aug 2017 Paper-III were listed with 0 questions.

The user decided: no picture of the printed question, because it only repeats the text. A real figure (diagram) may be shown.

Workbench changes:
* `gset_export_app.py` exports only real figures as `image_asset`. The picture of the whole printed question
  is exported only with `--with-images`.
* `papers.json` `question_count` is now the highest exported question number. Before, unverified records with
  wrongly read numbers could raise it, for example to 380 for Dec 2008.

App changes are on branch `claude/life-sciences-app-fix` of the app repository. They go to main only with the
user's OK:
* the Life Sciences data has no images;
* Life Sciences has Paper-II and Paper-III sections, like History;
* an image is never shown twice.

Tests: tests/test_v114_app_export.py::test_text_only_by_default_images_on_request.
