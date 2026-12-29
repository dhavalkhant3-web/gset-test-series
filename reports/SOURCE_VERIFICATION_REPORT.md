# Question text and sources

| State | Questions |
| --- | --- |
| English text matched with the official scan by machine | 19,868 |
| Compared, not matched by machine | 1,732 |
| Only the answer compared (Mathematics, Physics, Chemistry, Hindi, Gujarati, Sanskrit) | 7,486 |
| Compared with the printed page | 29,072 |
| Not yet compared with the printed page | 14 |

## The 1,732 unmatched texts

| Class | Questions | Meaning |
| --- | --- | --- |
| stem_not_found | 1,213 | The machine did not find the stem, mostly tables, two-language pages and poor scans |
| stem_partly_read | 189 | Part of the stem was read |
| codes_or_short_options | 184 | Stem matched; answer codes or symbols were unreadable |
| option_wording | 146 | Stem matched; an option read differently. These led to the cleanup below |

Every ID is in `audit/text_match_classes.json`. They are not confirmed errors, and they are not confirmed as right either.

## Compared page by page on 28 December

All 1,050 open English questions (16 papers), all 1,300 Law questions (19 papers) and all 1,300 Physical Education questions (19 papers). Each page of the official PDF was opened and read by Claude, and also read by machine. 10 English, 87 Law and 17 Physical Education questions were corrected. No answer letter was changed. The most serious errors were options that repeated or missed a line, for example Physical Education December 2021 Q28 and December 2019 Q48. Where the paper itself has a clear misprint and the app already showed the right word, the app text was kept and the difference recorded. 15 flags about cut lines were cleared, and the poem missing from September 2018 Q96 to Q100 was added. Record: `audit/print_verification.json`.

## Chemistry: all texts compared again

All 1,300 Chemistry questions were marked as compared in an earlier round. On 28 December, 319 of them were compared with the page crops stored in the project, and 30 needed a correction. On 29 December every other question was compared with the 19 papers the owner sent. In all, 242 questions needed a correction; November 2025 Q18, Q19 and Q20 held other questions than the paper and were replaced by the printed ones. No answer changed. The Gujarati fields of 106 Chemistry questions held explanations or an unofficial translation and now show the English text; the removed text is in `audit/chemistry_unofficial_gujarati_removed.json`. `MASTER_SUBJECT_PROGRESS.md` explains how strong the mark is for each subject.

## Computer Science and Philosophy

On 29 December all 1,298 Computer Science and 700 Philosophy questions were compared with the official papers, word by word against a machine reading, and every difference was looked at. Computer Science needed no correction. In 47 Philosophy questions the Gujarati spelling was set back to the print; the list is in `audit/philosophy_exact_spelling.json`.

## Earlier cleanup and open points

This comparison was made by Claude, not by a person. The 1,732 texts without a machine match keep that label, also where the page comparison is done.

Before the page comparison, a spelling and noise search found wrong text that the machine match could not see, because both sides had the same scanning mistakes. Management had four such cases. The clear ones are fixed (163 edits, old and new text in `audit/text_corrections.json`).

14 unclear Law questions were compared with images of the printed paper (`evidence/law_unclear`). 10 were corrected to match the print, the answers were kept, and all 14 stay flagged until a person confirms them: NOV22 Q016, NOV22 Q017, NOV22 Q062, NOV22 Q071, DEC24 Q084, NOV23 Q089, NOV25 Q048, NOV25 Q052, SEPT18 Q010, JY04 Q042, NOV22 Q009, NOV22 Q012, NOV22 Q034, DEC21 Q001.

The 14 open Visual Art questions were compared earlier, but stay unmarked while their official keys are in doubt.
