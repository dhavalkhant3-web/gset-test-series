# GSET Workbench v1.14.13: earlier automatic mappings are checked again

Run 4b622933 (v1.14.12) still reported 632 mapped questions. The stricter rule (margin 0.20) was used only
for questions that had no unit yet. Questions mapped automatically in earlier runs kept their old unit.

Now, on every run and for every subject, each automatic mapping is checked against the current rules:
* if the current rules give a different unit, or no clear unit, the mapping is withdrawn (audit
  `syllabus_mapping_withdrawn`, reason "current mapping rules no longer give this unit");
* the question then gets a fresh suggestion, and it is mapped again only if the result is clear.

Human mappings are never touched.

Expected for Life Sciences: about 286 of the 1020 verified questions are mapped. The report counts every
question, verified or not, so its number is higher.

Test: test_v112_indic.py::test_stale_auto_mapping_is_withdrawn_and_redone.
