# GSET Workbench V1.14.1 — fixes for the biggest exception groups (Life Sciences run 175d1052)

Input: `exceptions_ALL.json` (872 question exceptions, 3 file exceptions), `autonomous_report_ALL.md`,
`EXPORT_REPORT.md` of the v1.14.0 run (1490 extracted, 1084 key-matched, 618 verified).

## Exception groups (one question can have several reasons)
| Group | Questions | Papers | Root cause found |
|---|---:|---|---|
| Key coverage < 90 % ("paper/key mismatch suspected") | 629 | sept13p3 60 %, oct14p3 46 %, oct14 36 %, dec03 75 %, jy04 51 %, oct11 77 %, dec08 43 %, jy06 57 %, oct10 70 %, sept13 59 % | Not a wrong key: the missing answers are scattered over the paper. Scanned key tables: one lost row shifts every later answer of the column; the two OCR readings then agree only by chance |
| No official answer (MISSING) | 326 | same papers + dec02 (0 %) | same as above; dec02: no answer read from its key at all |
| Duplicate number → AMBIGUOUS | 78 | nov22 (Q1-6), nov23 (Q1-4), dec21 (Q1-6), oct14 | numbered statements / List-II items inside a question ("1. … 2. … 3. …") were taken as new questions 1, 2, 3 on later pages |
| Options missing ("extraction marked incomplete") | 229 | scanned papers (sept18p3, dec19, oct10p3, oct11p3, jy04, aug17, jan02 …) | partly the same statement-list split (the real question loses its options to the last list item); the rest is OCR of scanned pages |
| OCR uncertainty / OCR text not consensus | 317 | scanned papers | two OCR readings did not agree — stays an exception |
| No paper + key pair | 40 | oct10p3 (17), jan02p3 (12), oct11p3 (11) | key not paired with the Paper-III workspace — needs the diagnose output (`gset_diagnose.py`) |
| Neighbour number missing | 111 | various | follows from the groups above |
| File exceptions | 3 | dec2404.pdf (OCR conf 52), sept1604.pdf + key (cover says Paper-I) | user decision (unchanged) |

## Fixes
1. **Statement lists stay inside their question** (`parse_candidates_from_pages`, `_sub_item`). A numbered line
   is a list item only when: same page, the list starts at 1 (or 2) right after a stem announcing a list
   (ends with ':' / 'statements' / 'following' / 'List-II' …, or a Match/List question), continues one by one,
   and the page is not an instruction page. Lettered List-I lines read as options before a numbered List-II are
   given back to the stem. The next real question number after the options is always a new question.
2. **Key table columns anchored by the printed numbers** (`_align_key_column`). An isolated misread number is
   ignored; two or more consecutive readable numbers with the same offset prove a lost / doubled row; rows
   between disagreeing anchors get NO answer; later columns start at their printed number.
3. **Safer and fuller OCR key consensus** (`key_table_consensus`). An answer needs two readings that agree AND
   agree on most neighbouring answers (±4 questions, ≥ 75 %) — chance matches of a shifted reading are never
   accepted. When the first two readings disagree or one is not a readable table, two more readings of that
   key page (400 dpi, psm 4 and 6) are made; still two agreeing readings needed, and two trusted pairs with
   different answers leave the question without an answer.
4. **Duplicates outside the question sequence** (`resolve_duplicates`, `_in_sequence`). When exactly one record
   of a number sits between the pages of its uniquely numbered neighbours, the others are archived (never
   deleted, audit log). Locked (approved / human-edited) records and bilingual halves are never touched.
5. `RECOVERY_VERSION` r7: cached re-reads are made again with the new parser.

Unchanged safety rules: nothing invented, official FINAL key only, 90 % key coverage gate, OCR answers need two
agreeing readings, uncertain → exception.

## Not verifiable here
The real PDFs are on the user's PC; these fixes are tested with synthetic tables / pages and the real oct14
Paper-III key OCR text already in the tests. The real effect shows only after the next run.

## Tests
351 passed, 0 skipped (Linux, Tesseract 5.3.4 eng/guj/hin/san, Noto fonts), 15 of them new (`tests/test_v1141_exception_fixes.py`).
