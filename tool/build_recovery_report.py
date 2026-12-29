#!/usr/bin/env python3
"""Write RECOVERED_WORK_AND_FINAL_BACKLOG_REPORT.md from the banks and the audit records. Never edits a bank."""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S, A = ROOT / "assets/subjects", ROOT / "reports/audit"
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
n = lambda v: f"{v:,}"
HELD = {"16", "21"}
RECORD_ONLY = {"01", "02", "05", "06", "07"}
OWNER = load(ROOT / "reports/audit/owner_supplied_banks.json") if (ROOT / "reports/audit/owner_supplied_banks.json").exists() else {}
subjects = {s["code"]: s for s in load(S / "subjects.json")["subjects"]}
summary = load(A / "completion_summary.json")["subjects"]
gu = load(A / "gujarati_missing_sources.json")["papers"]
chem = load(A / "chemistry_crop_check.json")
ledger = [json.loads(x) for x in open(A / "completion_ledger.jsonl", encoding="utf-8")]
opened = {r["id"] for r in ledger if r["open"]}
key = Counter()
for p in load(ROOT / "reports/official_source_check.json")["papers"]:
    key[p["code"]] += p["answers_matching"]
added = load(A / "gujarati_text_added.json")["papers"]
pages = len(load(A / "recovered_page_images.json")["images"])
PDFS = {"25": 5, "08": 14, "03": 5, "06": 1, "28": 1}
assert all(PDFS[c] == sum(p["code"] == c for p in gu) for c in ("25", "08", "28"))


def bank(c):
    d = S / subjects[c]["id"]
    return load(d / "questions.json") + (load(d / "questions_sep16_p2.json") if c == "03" else [])


R = {}
for c in sorted(summary):
    q, o = bank(c), summary[c]["open"]
    g = lambda k: o.get(k, 0)
    m = "text_not_machine_matched:"
    unread = sum(v for k, v in o.items() if k.startswith(m))
    eye = g("text_not_proofread_by_eye")
    miss = g("gujarati_text_missing")
    have = sum(bool(re.search("[\u0a80-\u0aff]", str(x.get("question_gu") or ""))) for x in q)
    pics = [x["image_asset"] for x in q if x.get("image_asset")]
    units = sum(v for k, v in o.items() if k.startswith("syllabus_unit"))
    done = {x["id"] for x in q} - opened
    if c in OWNER:
        done = set()
    if c == "03":
        done &= set(chem["compared_ids"])
    gd = g("review_flag:gujarati_differs_or_unclear")
    R[c] = dict(q=len(q), key=key[c], text=0 if c in OWNER else chem["compared"] if c == "03" else len(q) - g(m + "stem_not_found") - g(m + "stem_partly_read") - eye,
                opt=0 if c in OWNER else chem["compared"] if c == "03" else len(q) - unread - eye, miss=miss, gu=None if not (miss or have) or c in ("02", "03") else (have - gd, have + miss),
                pics=len(pics), pok=sum((ROOT / p).exists() for p in pics), unit=len(q) - units, flags=sum(v for k, v in o.items() if k.startswith("review_flag")),
                units=units, unread=unread, eye=eye, done=len(done), o=o)
T = lambda k: sum(r[k] for r in R.values())
missing = T("miss")
in_hand = sum(p["missing"] for p in gu if p["code"] in HELD)
need = sum(PDFS.values())
pct = lambda a, b: f"{100 * a / b:.1f}%" if a in (0, b) or 0.1 <= 100 * a / b < 99.95 else ("99.9%" if a < b else "100.0%")

t = f"""# Recovered work and final backlog

Date: 29 December 2026. Branch `integration/final-31-subject-release`, draft PR #33. `main` was not changed. The audit was finished before any question was edited (commit `b01940ac`). The numbers below include the work done since.

**Done since the audit:** Gujarati text of {n(sum(p['questions'] for p in added))} questions in {len(added)} papers, copied from the recovered pages and, for Geography and six Physical Education papers, from the PDFs you sent: {', '.join(p['paper'] for p in added)}.

**Spelling exactly as printed (29 December):** the Gujarati of Geography (700), Physical Education (1,300) and Law January 2002 (50) was compared with the pages word by word. Earlier copying had tidied some spellings, such as રાજ્ય for the printed રાજય. They are back to the print. The list is in `reports/audit/gujarati_exact_spelling.json`.

## Main results

- The app data holds {n(T('q'))} questions in {len(R)} subjects. {n(T('key'))} answers match the official final keys and none differs.
- No subject is COMPLETE under your rule. {len(R)} are PARTIAL and {len(subjects) - len(R)} are BLOCKED because they have no papers. (Earlier versions of this report said 26 PARTIAL; that count was wrong, it was 31.)
- **New on 28 December, supplied by the owner:** {', '.join(f"{o['subject']} ({n(o['questions'])} questions, {o['papers']} papers)" for o in OWNER.values())}. They are in the app data. Their answers and text were not checked again against the official PDFs.
- No finished question work was lost. Nothing on the 45 other branches is missing from the app data, apart from translations that must not count as official.
- **Recovered:** page images of all 38 Law and Physical Education papers. 2,550 missing Gujarati texts could be copied from them; {n(in_hand)} are left. An earlier PDF list asked you for these papers by mistake.
- **New gap:** the 14 History papers are printed in English and Gujarati, but earlier reports treated History as English only. Its 1,000 Gujarati texts are missing. The true total was 4,844, not 3,844. Now {n(missing)}.
- **PDFs still needed: {need}**, not 57, plus all papers of the {len(subjects) - len(R)} blocked subjects.

## 1. Work successfully recovered

| What | Where it was | Use |
| --- | --- | --- |
| {pages} page images covering all 2,600 Law and Physical Education questions, both languages | Work space, from the page check of 28 December | Copy the Gujarati text; {n(in_hand)} left |
| Page image of Law December 2019 Q62 | Same place | Settles the doubt: the paper itself prints options A and D alike |
| Machine readings of the official papers and keys | Check runs of 27 December | Showed that History is bilingual |

The images are not in the repository. The list with a checksum for each image, and the page of each question, is in `reports/audit/recovered_page_images.json`.

Searched: every file and all 46 branches, the full commit history, stored build files, work folders and your uploads. There is no Paper-II PDF in any of them. The PDFs in the repository all belong to Paper-I.

One stored build file could not be opened from here: machine-read page data of Chemical Sciences December 2021 (`chemical-dec21-ocr-300dpi`, 14 MB, in GitHub Actions). It may contain pages of that paper.

## 2. Work already integrated

- All {n(T('q'))} questions, 426 papers and the answers.
- Law January 2002 Gujarati (50) and Social Work November 2025 Gujarati, with 6 more from December 2024 (106).
- Corrections from the page check of English, Law and Physical Education, and {len(chem['corrected'])} Chemical Sciences corrections.
- {n(T('pics'))} figures and page crops. Every file they name exists.

## 3. Completed but not integrated

| Item | Where | Decision |
| --- | --- | --- |
| Visual Art, Gujarati for 300 questions | PR #12 (12 of them also in PR #22) | Leave out. The file calls it a translation by an assistant, and the official papers are in English |
| Physical Sciences 95 and Mathematics 6 Gujarati texts | Older branches | Leave out. They have no official Gujarati source |
| Different syllabus units: Geography 6 papers, Social Work 5, Environmental Sciences 6, Forensic Science 5 | PR #22 | A subject expert decides |
| Different answers for 109 scored questions, nearly all in Mathematics, Physics and Chemistry | Older branches | Leave out. The answers in the app match the official keys |
| History Paper-III | Older branch | Leave out. It is not Paper-II |

## 4. Work genuinely pending

| Work | Questions | What it needs |
| --- | --- | --- |
| Copy Gujarati for Law | {n(in_hand)} | Nothing. The pages are in hand |
| Copy Gujarati for History, Social Work and Hindu Studies | {n(missing - in_hand)} | {PDFS['25'] + PDFS['08'] + PDFS['28']} PDFs |
| Compare Chemical Sciences text with the print | {n(chem['not_compared_with_a_page_in_this_check'])} | 5 PDFs for the known doubts; the other papers for a full check |
| Look at the page where the machine could not match the text | {n(T('unread'))} | The page, by eye |
| Review flags | {n(T('flags'))} | Mostly a subject expert |
| Syllabus units read by Claude | 7,895 | Expert confirms |
| Syllabus units doubtful or not set | 1,732 | Someone reads each question against the unit list; an expert decides the doubtful ones |
| Mathematics questions without an official key | 136 | An official key, if one exists |
| Phone test, signing, approval to merge | - | You |

## 5. PDFs already available

- Law: all 19 papers, as page images.
- Physical Education: all 19 papers with their final keys, received on 29 December. All 1,300 answers were compared again and match.
- English: page images of most papers. That check is finished.
- Geography: all 8 papers with their final keys, received on 28 December. All 700 answers were compared again and match.
- Paper-I: the PDFs in the repository.

Please do not send any of these.

## 6. PDFs genuinely missing

{need} question papers. The exact file names are in `reports/PDFs_PENDING.md`.

| Order | Subject | Files | For |
| --- | --- | --- | --- |
"""
W = {"25": "494 Gujarati texts", "08": "1,000 Gujarati texts", "03": "December 2021 and November 2023 in full; August 2017 Q44; July 2006 Q18 and Q27; October 2011 Q30",
     "06": "December 2003 Q21", "28": "November 2023: only to see whether Gujarati is printed (100 questions)"}
for i, c in enumerate(PDFS, 1):
    t += f"| {i} | {subjects[c]['name_en']} | {PDFS[c]} | {W[c]} |\n"
blocked = [c for c in subjects if c not in R]
t += "\nFor " + ", ".join(f"{subjects[c]['name_en']} ({c})" for c in blocked) + ": every Paper-II question paper, its final key and the syllabus.\n"
t += f"""
## 7. Status and percentages by subject

"Fully verified" counts a question only if the answer matches the key, the text and options are confirmed, the Gujarati is present where the paper prints it, the syllabus unit is confirmed and no flag is open.

| Code | Subject | Questions | Answers match key | English text | Options | Gujarati | Figures present | Unit confirmed | Flags | PDFs missing | Fully verified | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
"""
for c in sorted(subjects):
    s = subjects[c]
    if c not in R:
        t += f"| {c} | {s['name_en']} | 0 | - | - | - | - | - | - | - | All | 0% | BLOCKED |\n"
        continue
    r = R[c]
    star = "*" if c in RECORD_ONLY else ""
    full = r["done"] == r["q"]
    assert not full
    t += (f"| {c} | {s['name_en']} | {n(r['q'])} | {n(r['key'])} | {n(r['text'])}{star} | {n(r['opt'])}{star} | {'not printed' if r['gu'] is None else n(r['gu'][0]) + ' of ' + n(r['gu'][1])} | "
          f"{str(r['pok']) + ' of ' + str(r['pics']) if r['pics'] else '-'} | {n(r['unit'])} | {r['flags']} | {PDFS.get(c, 0)} | {pct(r['done'], r['q'])} | PARTIAL |\n")
t += f"|  | **Total** | {n(T('q'))} | {n(T('key'))} | {n(T('text'))} | {n(T('opt'))} | {n(missing)} missing | {T('pok')} of {T('pics')} | {n(T('unit'))} | {T('flags')} | {need} | {pct(T('done'), T('q'))} | {len(R)} PARTIAL, {len(subjects) - len(R)} BLOCKED |\n"
t += f"""
\\* The files record these texts as checked against the paper, but the later machine check covered only the answers. For Hindi, Gujarati and Sanskrit the text column means the question in that language.

- {' and '.join(o['subject'] for o in OWNER.values())}: the owner's files state that every answer matches the official final key. 0 is shown until that is checked here.
- Chemical Sciences: only the {chem['compared']} questions compared with stored crops count as confirmed.
- The 136 questions without a matching answer are Mathematics questions that have no official key.
- "Figures present" means that the picture file exists. Whether each picture is the right one was checked for Chemical Sciences only.
- "Not printed" was measured on the papers of Life Sciences, English, Management (8 of 9), Earth Sciences, Environmental Sciences, Forensic Science, Indian Knowledge System, Public Administration and Visual Art. For Mathematics, Physical Sciences and Chemical Sciences it rests on the listed medium, English.
- Indian Knowledge System was called complete in earlier reports. It has no flag, but the machine could not match 38 of its texts, so it is PARTIAL here.

### Pending by subject

"""
for c in sorted(R):
    r, o = R[c], R[c]["o"]
    k = []
    if r["miss"]:
        k.append(f"copy {n(r['miss'])} Gujarati texts ({'pages in hand' if c in HELD else 'PDFs needed'})")
    if c == "03":
        k.append(f"compare {chem['not_compared_with_a_page_in_this_check']} texts with the print")
    if c in OWNER:
        k.append(f"compare {n(r['q'])} answers and texts with the official keys and papers (the owner's file says this was done)")
    if r["unread"]:
        k.append(f"look at {n(r['unread'])} unmatched texts on the page")
    if r["eye"]:
        k.append(f"{r['eye']} questions not marked as compared")
    for f, w in (("official_key_doubtful", "doubtful keys"), ("no_official_answer", "questions without a key"), ("independent_review_pending", "second content reviews"), ("gujarati_differs_or_unclear", "Gujarati wordings to settle"), ("print_or_scan_problem", "print or scan problems"), ("dated_answer", "dated answers"), ("other_note", "other notes"), ("not_evaluated_by_official_key", "dropped questions with a note")):
        if o.get("review_flag:" + f):
            k.append(f"{o['review_flag:' + f]} {w}")
    if o.get("syllabus_unit:content_reviewed"):
        k.append(f"expert confirms {n(o['syllabus_unit:content_reviewed'])} units")
    x = o.get("syllabus_unit:provisional", 0) + o.get("syllabus_unit:pending", 0)
    if x:
        k.append(f"{x} units doubtful or not set")
    if o.get("syllabus_unit:outside"):
        k.append(f"{o['syllabus_unit:outside']} outside the syllabus, keep or not")
    t += f"- **{subjects[c]['name_en']} ({c}):** " + "; ".join(k) + ".\n"
t += f"""
## 8. Next steps, in order

1. **Law Gujarati, {n(R['16']['miss'])} left.** Read each saved page by eye and copy question and options, spelled exactly as printed. Unclear words stay flagged. Nothing is translated.
2. **When the PDFs arrive:** Social Work, History, then Chemical Sciences, Gujarati and Hindu Studies.
3. **Unmatched texts, {n(T('unread'))}.** Needs the pages. English, Law and Physical Education are already done.
4. **Expert sheets** in `reports/expert_review/`: put the returned answers into the app.
5. **At the end:** all checks, one test APK, your phone test, signing, then your approval to merge.

Rebuild this file with `python3 tool/build_recovery_report.py`.
"""
(ROOT / "RECOVERED_WORK_AND_FINAL_BACKLOG_REPORT.md").write_text(t, encoding="utf-8")
print(json.dumps({"fully_verified": T("done"), "percent": pct(T("done"), T("q")), "gujarati_missing": missing, "in_hand": in_hand, "pdfs": need, "pages": pages}))
