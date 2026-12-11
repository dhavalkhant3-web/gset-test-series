# GSET Workbench v1.14.12: stricter automatic syllabus mapping (all subjects)

I checked 80 questions mapped by v1.14.11 (run 05ab87c2, 13 Life Sciences units) by eye:
* 7 were clearly in the wrong unit and 5 were doubtful;
* for example, insulin went to Plant Physiology and Aspergillus citric acid to Plant Physiology.

8 of those 12 had a margin below 0.20 over the second-best unit. `syllabus_mapper.MIN_MARGIN` goes from
0.10 to 0.20, for every subject.

Result on the 1020 verified Life Sciences questions:
* 286 questions are mapped (provisional), down from 435;
* a new sample of 50 had no clear error, and a few borderline cases remain;
* the other questions stay unmapped, with the top candidates kept as REVIEW suggestions in the UI.

The answers did not change: 834 Paper-II and 186 Paper-III, 0 differences against the previous run.
