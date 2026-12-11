# V1.14.16 - reviewed syllabus units and cleaner tips (all subjects)

* `reviewed_mappings/<subject code>.json` - `{"mappings": {"<app question id>": <unit number>}}`.
  The exporter gives each listed question that unit (`unit_mapping_status: reviewed`). Used only when the
  subject's official units were read completely; a unit number the syllabus does not have is ignored.
  Questions not listed keep the automatic mapping (only when clear) or stay unmapped.
  `04.json`: every Life Sciences question was read and placed in one of the 13 official units
  (1027 of 1103; unclear ones left out).
* `reviewed_tips/<subject code>.json` (optional) - `{"tips": {"<id>": {"en": "...", "gu": "..."}}}` replaces the
  generated hint.
* Generated hints: the PRELIMINARY mark is removed once the question is verified, the provisional
  "Syllabus area" guess is removed and the final unit is named instead; the Gujarati-mode tip is never empty.
* With `--refresh`, workbench sessions that the current run does not export again also get these.
