# GSET Workbench v1.14.11: numbered syllabus units read completely (all subjects)

The official Life Sciences syllabus (04.pdf) first lists its 13 unit names, then repeats each one as a section
heading. PDF text extraction often puts the number on its own line ("1." and then
"MOLECULES AND THEIR ..." on the next line). Only headings with the number and the title on the same line were
read, so only units 5, 8 and 10 were found.

## What changed, for every subject
* `parse_numbered_units` now handles:
  * the number on its own line;
  * unit names in any letter case;
  * a contents list before the sections.
* The units are the longest run numbered 1, 2, 3 ... n in the document. If there are two such runs (contents
  and sections), the run whose headings have text under them is used.
* Sub-lists numbered 1, 2 ... inside a unit are not counted as units.
* 04.pdf: all 13 units are read, from their section headings (pages 2-10). The v1.14.10 trust check passes.
* A syllabus whose earlier automatic units are not trustworthy is read again:
  * The new units replace the old ones only when they pass the trust check.
  * Automatic mappings made from the old units are withdrawn and made again (audit `syllabus_units_reread`).
  * Units a person edited are never replaced.

## Check against the 834 Paper-II questions
* With the 13 units, 366 questions get a clear (provisional) unit and spread over all 13 units. With the old
  reader, 437 questions went into 3 units.
* Samples look right in most cases. Some are still wrong; for example, "primary function of insulin" went to
  Plant Physiology.
* Mapping stays `auto_mapped_provisional`. Keyword matching is not certain. Questions without a clear unit
  stay unmapped.

Tests: tests/test_v11411_numbered_syllabus.py.
