# Question text and sources

| State | Questions |
| --- | --- |
| English text matched with the official scan by machine | 19,868 |
| Compared, not matched by machine | 1,732 |
| Only the answer compared (Mathematics, Physics, Chemistry, Hindi, Gujarati, Sanskrit) | 7,486 |
| Compared with the printed page | 26,522 |
| Not yet compared with the printed page | 2,564 |

## The 1,732 unmatched texts

| Class | Questions | Meaning |
| --- | --- | --- |
| stem_not_found | 1,213 | The machine did not find the stem, mostly tables, two-language pages and poor scans |
| stem_partly_read | 189 | Part of the stem was read |
| codes_or_short_options | 184 | Stem matched; answer codes or symbols were unreadable |
| option_wording | 146 | Stem matched; an option read differently. These led to the cleanup below |

Every ID is in `audit/text_match_classes.json`. They are not confirmed errors, and they are not confirmed as right either.

## Compared page by page on 28 December

All 1,050 open English questions (16 papers) and Law January 2002 (50). Each page of the official PDF was opened and read by Claude, and also read by machine. 10 English questions were corrected, 15 flags about cut lines were cleared, and the poem missing from September 2018 Q96 to Q100 was added. Record: `audit/print_verification.json`.

## Law and Physical Education need a full comparison

2,550 of these questions are left. All 2,600 were read by machine from scans. A spelling and noise search found wrong text that the machine match could not see, because both sides had the same scanning mistakes. Management had four such cases. The clear ones are fixed (163 edits, old and new text in `audit/text_corrections.json`). Some words that look misspelt, such as "Aritotle", may be printed that way and were left.

14 unclear Law questions were compared with images of the printed paper (`evidence/law_unclear`). 10 were corrected to match the print, the answers were kept, and all 14 stay flagged until a person confirms them: NOV22 Q016, NOV22 Q017, NOV22 Q062, NOV22 Q071, DEC24 Q084, NOV23 Q089, NOV25 Q048, NOV25 Q052, SEPT18 Q010, JY04 Q042, NOV22 Q009, NOV22 Q012, NOV22 Q034, DEC21 Q001.

The 14 open Visual Art questions were compared earlier, but stay unmarked while their official keys are in doubt.
