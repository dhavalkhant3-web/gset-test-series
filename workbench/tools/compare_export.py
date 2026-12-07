"""Compare the app export (app_export/assets/subjects/life_sciences/questions.json) with the independent
Life Sciences Paper-II transcription (benchmarks/life_sciences_paper2_transcription_950.json).
Usage: python compare_export.py <questions.json>
Prints per session: exported, compared, WRONG ANSWERS (must be 0), text similarity; Paper-III is skipped."""
import json, os, re, sys
from collections import defaultdict
from difflib import SequenceMatcher

T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "benchmarks",
                                "life_sciences_paper2_transcription_950.json"), encoding="utf-8"))
truth = {(q["session"], int(q["question_number"])): q for q in T}
doc = json.load(open(sys.argv[1], encoding="utf-8"))
items = doc if isinstance(doc, list) else doc.get("questions", [])
n = lambda s: re.sub(r"[\W_]+", " ", (s or "").lower()).strip()
sim = lambda a, b: SequenceMatcher(None, n(a), n(b)).ratio()
per = defaultdict(lambda: {"exported": 0, "compared": 0, "wrong": [], "low": [], "z": 0})
for it in items:
    m = re.search(r"-([A-Z]{3}\d{4})(-P3)?-Q(\d+)$", it.get("id", ""))
    if not m or m.group(2) or it.get("review_flag"):
        continue
    sess, qno = m.group(1), int(m.group(3))
    s = per[sess]
    s["exported"] += 1
    t = truth.get((sess, qno))
    if not t:
        continue
    s["compared"] += 1
    if it.get("answer") == "Z":
        s["z"] += 1
    elif it.get("answer") != t["official_answer"]:
        s["wrong"].append((qno, it.get("answer"), t["official_answer"]))
    opts = it.get("options_en") or []
    sc = min([sim(it.get("question_en"), t["question_text"])] +
             [sim(opts[i] if i < len(opts) else "", t["options"][k]) for i, k in enumerate("ABCD")])
    if sc < 0.9:
        s["low"].append((qno, round(sc, 2)))
tot_w = 0
for sess in sorted(per):
    s = per[sess]
    tot_w += len(s["wrong"])
    print(f"{sess}: exported {s['exported']} | in transcription {s['compared']} | WRONG ANSWERS {len(s['wrong'])} "
          f"{s['wrong'][:10]} | Z {s['z']} | text <0.9: {len(s['low'])} {s['low'][:8]}")
print(f"TOTAL wrong answers: {tot_w}")
