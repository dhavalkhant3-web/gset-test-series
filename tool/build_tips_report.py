#!/usr/bin/env python3
"""Count the exam tips and write one readable tips file for each subject whose tips are complete."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "assets/subjects"
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
OUT = ROOT / "reports/tips"
OUT.mkdir(exist_ok=True)


def language(text):
    if any("\u0a80" <= c <= "\u0aff" for c in text):
        return "Gujarati"
    return "Hindi / Sanskrit" if any("\u0900" <= c <= "\u097f" for c in text) else "English"


total = [0] * 6
t = """# Exam tips by subject

Tips are study notes written for this app by Claude. They do not come from the official papers or keys.

"Complete" means a tip and a concept to remember, in the language of the question. "General" means a pattern sentence that does not explain the question.

| Code | Subject | Questions | Complete | Tip only | General | No tip |
| --- | --- | --- | --- | --- | --- | --- |
"""
for s in load(S / "subjects.json")["subjects"]:
    f = S / s["id"] / "questions.json"
    if not f.exists():
        continue
    q = load(f)
    q = q if isinstance(q, list) else q["questions"]
    if s["code"] == "03":
        q = q + load(S / s["id"] / "questions_sep16_p2.json")
    no = lambda x: int(x["question_no"] if "question_no" in x else x["question_number"])
    text = lambda x, k: str(x.get(k + "_en") or x.get(k + "_gu") or "").strip()
    seen = Counter(text(x, "tip") for x in q)
    kind = Counter()
    for x in q:
        tip = text(x, "tip")
        kind["none" if not tip else "full" if text(x, "concept") else "general" if "Key clue:" in tip or "final answer key" in tip or seen[tip] > 5 else "tip"] += 1
    v = [len(q), kind["full"], kind["tip"], kind["general"], kind["none"]]
    total = [a + b for a, b in zip(total, v)]
    t += f"| {s['code']} | {s['name_en']} | " + " | ".join(f"{n:,}" for n in v) + " |\n"
    if kind["full"] != len(q):
        continue
    r = f"# {s['name_en']} ({s['code']})\n\nThe answer is the official final answer key. Tips are study notes written for this app.\n"
    paper = None
    for x in sorted(q, key=lambda x: (str(x.get("paper_id") or x.get("paperId")), no(x))):
        p = str(x.get("paper_id") or x.get("paperId"))
        if p != paper:
            paper = p
            r += f"\n## {p}\n"
        for lang in ("en", "gu"):
            tip = str(x.get("tip_" + lang) or "").strip()
            if not tip:
                continue
            r += f"\n**Q{no(x)}**\n\n- Question language: {({'sa': 'Sanskrit', 'hi': 'Hindi'}).get(x.get('language')) or language(str(x.get('question_' + lang) or x['question_en']))}\n- Correct answer: {x['answer'] if x['answer'] not in ('X', 'Z', None) else 'no official answer held' if 'covers only' in str(x.get('explanation_en')) else 'not evaluated by the official key'}{' (under review)' if x.get('review_flag') else ''}\n- Tip / Hint: {tip}\n- Concept to remember: {x['concept_' + lang]}\n"
            if x.get("trick_" + lang):
                r += f"- Shortcut / Memory trick: {x['trick_' + lang]}\n"
    (OUT / f"{s['code']}_{s['id']}.md").write_text(r, encoding="utf-8")
t += "|  | **Total** | " + " | ".join(f"{n:,}" for n in total) + " |\n"
(ROOT / "reports/TIPS_STATUS.md").write_text(t, encoding="utf-8")
print(total)
