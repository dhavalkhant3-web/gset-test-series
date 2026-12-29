#!/usr/bin/env python3
"""Write the subject-wise progress reports from the banks and the audit records. Never edits a bank."""
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S, A, OUT = ROOT / "assets/subjects", ROOT / "reports/audit", ROOT / "reports"
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
n = lambda v: f"{v:,}"
FIRST = ["24", "25", "07", "06", "08", "27", "26"]  # the owner's order; the rest follows by code
B = "https://gujaratset.ac.in/assets/papers/paperII/"

subjects = {s["code"]: s for s in load(S / "subjects.json")["subjects"]}
summary = load(A / "completion_summary.json")["subjects"]
gu = load(A / "gujarati_missing_sources.json")["papers"]
chem = load(A / "chemistry_crop_check.json")
printed = load(A / "print_verification.json")["papers"]
check = load(OUT / "official_source_check.json")["papers"]
key_ok = Counter()
for p in check:
    key_ok[p["code"]] += p["answers_matching"]
owner = load(A / "owner_supplied_banks.json")  # received as a finished file; keys and text not checked again here
order = FIRST + sorted(c for c in summary if c not in FIRST)
PAGE = defaultdict(list)  # single questions that need a printed page
PAGE["03"] = ["Chemical Sciences November 2025, whole paper|nov25/nov2503.pdf",
              "Chemical Sciences December 2024, whole paper|dec24/dec2403.pdf",
              "Chemical Sciences November 2022, whole paper|nov22/nov2203.pdf",
              "Chemical Sciences December 2019, whole paper|dec19/dec1903.pdf",
              "Chemical Sciences September 2018, whole paper|sept18/sept1803.pdf",
              "Chemical Sciences September 2016, whole paper|sept16/sept1603.pdf",
              "Chemical Sciences October 2014, whole paper|oct14/oct1403.pdf",
              "Chemical Sciences September 2013, whole paper|sept13/sept1303.pdf",
              "Chemical Sciences October 2010, whole paper|oct10/oct1003.pdf",
              "Chemical Sciences December 2008, whole paper|dec08/dec0803.pdf",
              "Chemical Sciences July 2004, whole paper|jy04/jy0403.pdf",
              "Chemical Sciences December 2003, whole paper|dec03/dec0303.pdf",
              "Chemical Sciences December 2002, whole paper|dec02/dec0203.pdf",
              "Chemical Sciences January 2002, whole paper|jan02/jan0203.pdf"]
HELD = {"16", "21"}  # every page of these papers was recovered, see recovered_page_images.json; no PDF is needed


def rows_of(code):
    s = subjects[code]
    rows = load(S / s["id"] / "questions.json")
    if code == "03":
        rows += load(S / s["id"] / "questions_sep16_p2.json")
    return rows


def facts(code):
    q, o = rows_of(code), summary[code]["open"]
    flags = {k.split(":")[1]: v for k, v in o.items() if k.startswith("review_flag")}
    unit = {k.split(":")[1]: v for k, v in o.items() if k.startswith("syllabus_unit")}
    left = sum(unit.get(k, 0) for k in ("provisional", "pending", "content_reviewed"))
    pdfs = len({p["official_paper"] for p in gu if p["code"] == code and code not in HELD} | {B + x.split("|")[1] for x in PAGE[code]})
    open_items = sum(flags.values()) + left + o.get("gujarati_text_missing", 0) + o.get("text_not_proofread_by_eye", 0) + sum(v for k, v in o.items() if k.startswith("text_not_machine")) + (1 if code == "03" or code in owner else 0)
    return dict(name=summary[code]["subject"], q=len(q), papers=len({x.get("paper_id") or x.get("paperId") for x in q}),
                marked=sum(x.get("source_verified") is True for x in q), key=key_ok[code], flags=flags, unit=unit, left=left,
                gu=o.get("gujarati_text_missing", 0), unread=sum(v for k, v in o.items() if k.startswith("text_not_machine")),
                eye=o.get("text_not_proofread_by_eye", 0), pdfs=pdfs, done=not open_items)


F = {c: facts(c) for c in order}
tot = lambda k: sum(f[k] for f in F.values())
flags = lambda f: sum(f["flags"].values())
HEAD = "Built by `tool/build_master_reports.py` from the question banks and `reports/audit/`. Do not edit by hand.\n\n"


def write(name, text):
    (OUT / name).write_text(text.rstrip() + "\n", encoding="utf-8")


t = "# Progress by subject\n\n" + HEAD
t += ("**Complete** means no review flag, no open syllabus unit, no missing Gujarati and no text that still needs a look at the page. **Partial** means the subject works in the app but has open items.\n\n"
      "| Code | Subject | Papers | Questions | Marked compared with print | Answers matching the key | Gujarati missing | Units open | Flags | PDFs needed | Status |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")
for c in order:
    f = F[c]
    t += f"| {c} | {f['name']} | {f['papers']} | {n(f['q'])} | {n(f['marked'])} | {n(f['key'])} | {n(f['gu'])} | {n(f['left'])} | {n(flags(f))} | {f['pdfs']} | {'Complete' if f['done'] else 'Partial'} |\n"
t += f"|  | **Total** | {tot('papers')} | {n(tot('q'))} | {n(tot('marked'))} | {n(tot('key'))} | {n(tot('gu'))} | {n(tot('left'))} | {n(sum(map(flags, F.values())))} | {tot('pdfs')} | {sum(f['done'] for f in F.values())} complete |\n"
t += "\n" + " and ".join(o["subject"] for o in owner.values()) + " came as finished files from the owner on 28 December 2026. The files say that every answer is the official final key and that the text was read against the papers. That was not checked again here, so 0 is shown under the key.\n"
t += "\nBlocked, no bank: " + ", ".join(f"{s['name_en']} ({c})" for c, s in subjects.items() if c not in F) + ".\n"
only = sum(F[c]["q"] for c in ("01", "02", "03", "05", "06", "07"))
t += (f"\n## How far to trust \"marked compared with print\"\n\nThe mark comes from several rounds of work and is not equally strong.\n\n"
      f"- English 1,050, Law 1,300 and Physical Education 1,300: every page was compared on 28 December 2026.\n"
      f"- Chemical Sciences: {chem['compared']} questions were compared with the printed page: 319 with crops stored in the project, the rest with five whole papers sent by the owner on 29 December. {len(chem['corrected'])} needed a correction, some with a wrong option. The other {n(chem['not_compared_with_a_page_in_this_check'])} were not part of that check and may hold similar errors. Of the 238 texts first compared on 29 December, 71 needed a correction, so the other 14 papers should be compared too.\n"
      f"- Mathematics, Physics, Chemistry, Hindi, Gujarati and Sanskrit ({n(only)} questions): a machine compared the answers with the keys, but not the question text.\n"
      f"- The other subjects: the text was also matched by machine with the scans; {n(tot('unread'))} questions could not be matched, which is not a confirmed error.\n")
write("MASTER_SUBJECT_PROGRESS.md", t)

NAME = {"official_key_doubtful": "official keys that look wrong", "no_official_answer": "questions without an official answer", "independent_review_pending": "questions waiting for a second content review",
        "gujarati_differs_or_unclear": "questions where Gujarati differs or is unclear", "print_or_scan_problem": "print or scan problems", "dated_answer": "answers that changed since the exam",
        "other_note": "other notes", "not_evaluated_by_official_key": "questions the key drops, with a note", "scan_text_unclear": "unclear scans"}
t = "# Pending work by subject\n\n" + HEAD
for c in order:
    f = F[c]
    t += f"## {f['name']} ({c})\n\n"
    items = []
    if f["gu"]:
        items.append(f"Gujarati text for {n(f['gu'])} questions. " + (f"All {sum(p['code'] == c for p in gu)} papers are in hand as page images; no PDF is needed." if c in HELD else f"Needs {sum(p['code'] == c for p in gu)} official papers."))
    if c == "03":
        items.append(f"Compare the text of {n(chem['not_compared_with_a_page_in_this_check'])} questions with the printed pages. Start with November 2025 and December 2024.")
    if c in owner:
        items.append(f"Compare {n(f['q'])} answers and texts with the official keys and papers. The owner's file says this was done; it was not checked again here.")
    if f["unread"]:
        items.append(f"Look at the printed page for {n(f['unread'])} questions whose text the machine could not match.")
    for k, v in sorted(f["flags"].items(), key=lambda x: -x[1]):
        items.append(f"{n(v)} {NAME.get(k, k)}.")
    for k, w in (("provisional", "doubtful syllabus units"), ("pending", "questions without a syllabus unit"), ("content_reviewed", "syllabus units read by Claude, for an expert to confirm")):
        if f["unit"].get(k):
            items.append(f"{n(f['unit'][k])} {w}.")
    if f["unit"].get("outside"):
        items.append(f"{n(f['unit']['outside'])} questions outside the current syllabus: keep or not.")
    if f["eye"]:
        items.append(f"{f['eye']} questions not marked as compared, because the official key is in doubt.")
    t += ("\n".join("- " + i for i in items) if items else "Nothing open.") + "\n\n"
write("SUBJECT_WISE_PENDING_WORK.md", t)

t = "# Official PDFs needed\n\n" + HEAD + "Please attach these in the chat. Only question papers are needed. All final keys for the loaded papers were already compared. The links show which file is meant.\n\n"
t += "| Order | Subject | Paper | File | Needed for |\n| --- | --- | --- | --- | --- |\n"
k = 0
groups = [("25", "gu"), ("08", "gu"), ("03", "page"), ("06", "page"), ("28", "gu")]
listed = set()
for c, kind in groups:
    if kind in ("page", "both"):
        for x in PAGE[c]:
            what, path = x.split("|")
            if any(p["official_paper"] == B + path for p in gu):
                continue
            k += 1
            t += f"| {k} | {F[c]['name']} | {what.split(',')[0].replace(F[c]['name'] + ' ', '')} | [{path.split('/')[1]}]({B + path}) | {what.split(', ', 1)[1]} |\n"
    if kind in ("gu", "both"):
        for p in gu:
            if p["code"] == c:
                k += 1
                listed.add(p["paper"])
                extra = [x.split("|")[0].split(", ")[1] for x in PAGE[c] if B + x.split("|")[1] == p["official_paper"]]
                t += f"| {k} | {F[c]['name']} | {p['exam']} | [{p['official_paper'].rsplit('/', 1)[1]}]({p['official_paper']}) | Gujarati text of {p['question_numbers']} ({p['missing']}){'; check ' + extra[0] if extra else ''} |\n"
assert listed == {p["paper"] for p in gu if p["code"] not in HELD}
PENDING = k
assert PENDING == tot("pdfs")
t += "\nPhilosophy December 2019: neither the paper nor the key was in the owner's package. Send both if Philosophy was held that year.\n"
t += "\n## Do not send: already recovered\n\nAll 19 Law and all 19 Physical Education papers. Page images of every question are in hand.\n"
t += "\n## Subjects without any papers\n\nFor each: every Paper-II question paper, its final key, and the syllabus.\n\n" + "\n".join(f"- {s['name_en']} ({c})" for c, s in subjects.items() if c not in F) + "\n"
write("PDFs_PENDING.md", t)

pdf = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "assets").rglob("*.pdf"))
t = "# Official PDFs received or used\n\n" + HEAD
t += f"## Stored in the repository: {len(pdf)}\n\nAll belong to Paper-I. No Paper-II question paper is stored.\n\n" + "\n".join(f"- `{p}`" for p in pdf)
seen = {}
for p in printed:
    seen.setdefault(p["pdf"], [p["subject"], p["date"]])
t += f"\n\n## Read on gujaratset.ac.in on 28 December 2026: {len(seen)}\n\nThey were read page by page and not stored. Since the new rule of 28 December, further PDFs come from the owner.\n\n| Subject | File |\n| --- | --- |\n"
t += "".join(f"| {s.replace('_', ' ').title()} | [{u.rsplit('/', 1)[1]}]({u}) |\n" for u, (s, d) in sorted(seen.items(), key=lambda x: (x[1], x[0])))
t += "\n## Sent by the owner on 28 December 2026\n\nGeography (24): 8 question papers, 8 official final keys and the syllabus in English and Gujarati. Used for the Gujarati text, a second comparison of all 700 answers, and 70 English texts the machine could not match. The files are not stored in the repository.\n\n## Sent by the owner on 29 December 2026\n\nPhysical Education (21): all 19 question papers, 19 official final keys and the syllabus in English and Gujarati. Used for the Gujarati text of the six papers from December 2019 to November 2025, the exact spelling of all 1,300 questions, and a second comparison of all 1,300 answers. The question files (JSON) sent with them hold no Gujarati and nothing the app lacks. The files are not stored in the repository.\n\nLaw (16): 20 question files (JSON), successive versions of the same 19 papers and 1,300 questions. All 1,300 answers agree with the app, including the 3 excluded ones. Eight of the files hold a machine-read Gujarati text that they themselves mark as not proofread; it was not used, because some of it sits at the wrong question. The Gujarati in the app was read from the page images.\n\nHistory (08): the question papers and final keys of December 2002, December 2003, December 2008 and August 2017, and the syllabus in English and Gujarati. Used for the Gujarati text of the 200 questions, a second comparison of the 200 answers (all agree) and 20 English texts the machine could not match. The Paper-III files of the same four sessions were not used. A second set brought the question papers of January 2002, July 2004, July 2006, December 2019, December 2021, November 2022, November 2023, December 2024 and November 2025, with the final keys of the first four. Used for the Gujarati text of 750 questions, a second comparison of 250 answers (all agree) and 60 English texts the machine could not match; one of them, December 2019 Q51, had a word in the wrong list and was corrected. The Paper-III files in that set were not used. The last paper, September 2016, came the same day with its final key: 50 Gujarati texts copied, all 50 answers agree, and the last 4 unmatched English texts were compared.\n\nSocial Work (25): all 6 question papers, December 2019 to November 2025, with their final keys. Used for the Gujarati text of 494 questions, a second comparison of all 600 answers (all agree) and 25 English texts compared by eye. November 2023 Q30 had lost its list of four names and was corrected; four other English texts were brought to the exact print. Three official keys look doubtful and carry a note: November 2022 Q36, November 2023 Q2 and December 2024 Q73. The official answers were kept.\n\nHindu Studies (28): the question paper of November 2023 and its final key. The questions are printed in English and Sanskrit only, so there is no Gujarati to copy. All 100 answers agree. All 100 texts were compared by eye; the verses of Q28 to Q30, which the app only pointed to, were added in full, and 10 other texts were brought to the exact print.\n\nChemical Sciences (03): the question papers and final keys of July 2006, October 2011, August 2017, December 2021 and November 2023. All 350 answers agree. All 350 texts were compared by eye; 71 were corrected, among them wrong or repeated options, missing statements and missing reactions. Nine figures were added or cut again. The six old doubts in these papers are settled. The Paper-III files of October 2011 and August 2017 were not used.\n\nGujarati (06): the question paper and key of December 2003. All 50 answers agree. The paper itself prints options A and D of Q21 alike, so the note stays.\n\nGeography (24): one question file (JSON) for November 2025. All 100 answers agree with the app; it holds no Gujarati.\n"
write("PDFs_RECEIVED.md", t)

t = "# Answer key audit\n\n" + HEAD + f"{n(tot('key'))} answers match the official final key, and none differs. For {' and '.join(o['subject'] for o in owner.values())} the owner's files state a match for every question; not checked again here. The keys were compared on 27 December 2026; no answer has changed since.\n\n| Code | Subject | Questions | Match the key | No official key | Dropped by the key | Key looks doubtful |\n| --- | --- | --- | --- | --- | --- | --- |\n"
for c in order:
    q = rows_of(c)
    none = sum(x.get("official_key_status") == "not_available" for x in q)
    z = sum((x.get("answer") or "Z") in "ZX" for x in q) - none
    t += f"| {c} | {F[c]['name']} | {n(len(q))} | {n(key_ok[c])} | {none} | {z} | {F[c]['flags'].get('official_key_doubtful', 0)} |\n"
t += "\nQuestions without a key and dropped questions are not scored. A doubtful key is kept as it is until an expert decides.\n\n## Same question, different official answers\n\nThese 9 questions were flagged on 28 December because another official paper keys the same question differently. The answers were not changed.\n\n| Question | Official answer | Note |\n| --- | --- | --- |\n"
for c in ("21", "14"):
    for x in rows_of(c):
        if x.get("review_flag") is True and "officially keys this question as" in str(x.get("review_note")):
            t += f"| {x['id']} | {x['answer']} | {x['review_note'].split(') ', 1)[-1].split('). ', 1)[-1].replace(' Official key retained; confirm.', '')} |\n"
write("OFFICIAL_ANSWER_KEY_AUDIT.md", t)

t = "# Syllabus mapping audit\n\n" + HEAD + "| Code | Subject | Confirmed | Read by Claude, expert to confirm | Doubtful | No unit | Outside the syllabus |\n| --- | --- | --- | --- | --- | --- | --- |\n"
s4 = Counter()
for c in order:
    u = F[c]["unit"]
    v = [F[c]["q"] - sum(u.values())] + [u.get(k, 0) for k in ("content_reviewed", "provisional", "pending", "outside")]
    for i, x in enumerate(v):
        s4[i] += x
    t += f"| {c} | {F[c]['name']} | " + " | ".join(map(n, v)) + " |\n"
t += "|  | **Total** | " + " | ".join(n(s4[i]) for i in range(5)) + " |\n"
t += "\nNo unit was forced. PR #22 leaves some units open that are set here, or sets another one: Geography 6 papers, Social Work 5 questions, Environmental Sciences 6, Forensic Science 5. An expert should compare those first.\n"
write("SYLLABUS_MAPPING_AUDIT.md", t)

guide = Counter()
for f in F.values():
    guide.update(f["flags"])
t = "# Expert review required\n\n" + HEAD + f"{n(sum(guide.values()))} questions carry a review flag. The app shows the note with the question. The sheets to fill in are in `reports/expert_review/`, one per subject, with the guide in `EXPERT_REVIEW_GUIDE.md`.\n\n| Reason | Questions |\n| --- | --- |\n"
t += "".join(f"| {NAME.get(k, k)[0].upper() + NAME.get(k, k)[1:]} | {n(v)} |\n" for k, v in guide.most_common())
t += "\n| Code | Subject | Flags | Units to settle | Units to confirm |\n| --- | --- | --- | --- | --- |\n"
t += "".join(f"| {c} | {f['name']} | {n(flags(f))} | {n(f['unit'].get('provisional', 0) + f['unit'].get('pending', 0))} | {n(f['unit'].get('content_reviewed', 0))} |\n" for c, f in F.items() if flags(f) or f["left"])
write("EXPERT_REVIEW_REQUIRED.md", t)
print(json.dumps({"subjects": len(F), "complete": [c for c in F if F[c]["done"]], "flags": sum(guide.values()), "key": tot("key"), "pdfs": PENDING, "questions": tot("q")}))
