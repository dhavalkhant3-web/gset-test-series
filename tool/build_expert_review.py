#!/usr/bin/env python3
"""Write the expert-review sheets and the Mathematics (136 questions) report. Reads the banks, never changes them."""
import csv, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_ledger as B
ROOT = Path(__file__).resolve().parent.parent
load = lambda p: json.load(open(p, encoding="utf-8"))
OUT = ROOT / "reports/expert_review"
OUT.mkdir(parents=True, exist_ok=True)
ASK = {
    "official_key_doubtful": "Official key looks wrong or arguable. Is it right? Yes / No, with a source.",
    "no_official_answer": "No official answer exists. Check the worked answer. The question stays unscored.",
    "scan_text_unclear": "Compare with the printed paper.", "print_or_scan_problem": "Compare with the printed paper.",
    "gujarati_differs_or_unclear": "Gujarati and English differ or are unclear. Which wording is printed?",
    "dated_answer": "The answer was right on the exam date. Is a note needed?",
    "independent_review_pending": "Confirm question, answer and syllabus unit.",
    "not_evaluated_by_official_key": "The key drops this question. Check the other remark in the note.", "other_note": "Read the note and decide."}
COLS = ["question_id", "paper", "question", "option_a", "option_b", "option_c", "option_d", "answer_in_app", "syllabus_unit", "why", "what_to_decide", "note", "expert_decision", "expert_name_and_source"]
one = lambda v: re.sub(r"\s+", " ", str(v or "")).strip()
state = lambda q: str(q.get("syllabus_mapping_status") or q.get("unit_mapping_status") or "")
rows = []
for s in load(ROOT / "assets/subjects/subjects.json")["subjects"]:
    f = ROOT / "assets/subjects" / s["id"] / "questions.json"
    if not f.exists():
        continue
    bank = load(f) + (load(f.parent / "questions_sep16_p2.json") if s["code"] == "03" else [])
    out, units = [], Counter()
    for q in bank:
        unit = one(q.get("unit_id") or q.get("unit_number") or q.get("unit"))
        m = B.mapping(q)
        if m in ("content_reviewed", "provisional", "pending"):
            units[(unit or "none", m)] += 1
        why = []
        if q.get("review_flag") is True:
            r = B.flag_reason(q); why.append((r, ASK[r]))
        if m in ("provisional", "pending"):
            why.append(("syllabus_unit_" + m, "Choose the correct syllabus unit, or outside the syllabus."))
        if not why:
            continue
        o = [one(x) for x in (q.get("options_en") or q.get("options_gu") or [])] + [""] * 4
        out.append([q["id"], q.get("paper_id") or q.get("paperId"), one(q.get("question_en") or q.get("question_gu")), *o[:4], q.get("answer") or "", unit, "; ".join(a for a, _ in why), " ".join(b for _, b in why), one(q.get("review_note")), "", ""])
    with open(OUT / f"{s['code']}_{s['id']}.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh); w.writerow(COLS); w.writerows(out)
    c = Counter(x for r in out for x in r[9].split("; "))
    read = sum(v for (_, m), v in units.items() if m == "content_reviewed")
    rows.append((s["code"], s["name_en"], len(out), c["official_key_doubtful"], sum(v for k, v in c.items() if not k.startswith("syllabus_unit")) - c["official_key_doubtful"], sum(v for k, v in c.items() if k.startswith("syllabus_unit")), read))
t = [sum(r[i] for r in rows) for i in range(2, 7)]
md = ["# Expert review guide", "", "One sheet per subject is in `reports/expert_review/`. Fill in only the last two columns: the decision, and the name with a source.", "",
      "Rules: the official key stays the scored answer unless GSET itself corrects it. Do not choose a unit without the official syllabus. Leave a row empty if unsure.", "",
      "\"Units to sample\" were read by Claude and look right. An expert only needs to confirm them; they are listed in `reports/audit/mapping_review.json`, not in the sheets.", "",
      "| Code | Subject | Rows in sheet | Doubtful official keys | Other flags | Unit to choose | Units to sample |", "| --- | --- | --- | --- | --- | --- | --- |"]
md += [f"| {r[0]} | {r[1]} | " + " | ".join(f"{x:,}" for x in r[2:]) + " |" for r in rows] + ["| | **Total** | " + " | ".join(f"**{x:,}**" for x in t) + " |", "", "One row can count in two columns. Created by `tool/build_expert_review.py`.", ""]
(ROOT / "reports/EXPERT_REVIEW_GUIDE.md").write_text("\n".join(md), encoding="utf-8")
print(t)
# Mathematics
bank = load(ROOT / "assets/subjects/mathematical_sciences/questions.json")
g = defaultdict(list)
for q in bank:
    if q.get("official_key_status") == "not_available":
        g[q["paper_id"]].append(q)
chk = {p.get("paper_id") or p.get("paper"): p for p in load(ROOT / "reports/official_source_check.json")["papers"] if p["code"] == "01"}
letter = lambda q: bool(re.search(r"[A-D]", str(q.get("unofficial_worked_answer") or "")))
md = ["# Mathematics: 136 questions without an official answer", "", "**Result: still no official answer. All 136 stay unscored.** Each has the stored answer `Z` and the status `not_available`.", "",
      "The official GSET key files for these six papers list answers only for questions 1 to 50. The later questions are printed in the papers, but have no official answer.", "",
      "| Paper | Questions | Count | Worked answer (not official) | No worked answer |", "| --- | --- | --- | --- | --- |"]
for k, v in sorted(g.items(), key=lambda x: x[1][0]["exam"][-4:] + x[0]):
    a = sum(map(letter, v)); miss = ", ".join("Q%d" % q["question_number"] for q in v if not letter(q))
    md.append(f"| {v[0]['exam']} | {v[0]['question_number']}–{v[-1]['question_number']} | {len(v)} | {a} | {miss or '–'} |")
a = sum(letter(q) for v in g.values() for q in v); n = sum(map(len, g.values()))
md += [f"| **Total** | | **{n}** | **{a}** | **{n - a}** |", "", "## Search in other official papers", "",
       "Each question was compared with the other Mathematics questions that do have an official key.", "",
       "- **January 2002 Q60** is the same question, with the same options, as October 2014 Q49. The official key there is D. The worked answer is also D. This supports the answer, but it is not a key for the 2002 paper, so the question stays unscored.",
       "- **December 2008 Q63** is similar to September 2016 Q42, but the options differ. No conclusion.", "- No other match was found.", "",
       "## What would settle it", "", "A full official key from the GSET office for these six papers. An expert can confirm the worked answers, but that would still not make them official.", ""]
(ROOT / "reports/MATHEMATICS_136_INVESTIGATION.md").write_text("\n".join(md), encoding="utf-8")
