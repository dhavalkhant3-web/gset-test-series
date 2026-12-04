"""Compare a Workbench database with the independent Life Sciences Paper-II transcription.
Usage: python compare.py <data>/workbench.sqlite3 DEC2024 "December 2024""""
import json, sqlite3, re, sys
from difflib import SequenceMatcher
db, session, sess_label = sys.argv[1], sys.argv[2], sys.argv[3]
import os
T=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "benchmarks",
                              "life_sciences_paper2_transcription_950.json"), encoding="utf-8"))
truth={q["question_number"]:q for q in T if q["session"]==session}
c=sqlite3.connect(db); c.row_factory=sqlite3.Row
rows=c.execute("select q.* from questions q join papers p on p.id=q.paper_id where p.exam_session=? and p.paper_type='Paper-II'",(sess_label,)).fetchall()
n=lambda s: re.sub(r"[\W_]+"," ",(s or "").lower()).strip()
sim=lambda a,b: SequenceMatcher(None,n(a),n(b)).ratio()
ver=[r for r in rows if r["verification_status"]=="VERIFIED"]
bad=[(r["qno"],r["official_answer"],truth[int(r["qno"])]["official_answer"]) for r in ver if int(r["qno"]) in truth and r["official_answer"]!=truth[int(r["qno"])]["official_answer"]]
sims=[]; low=[]
for r in ver:
    t=truth.get(int(r["qno"]))
    if not t: low.append((r["qno"],"NOT IN TRUTH")); continue
    s=min([sim(r["question"],t["question_text"])]+[sim(r["option_"+k.lower()],t["options"][k]) for k in "ABCD"]); sims.append(s)
    if s<0.9: low.append((r["qno"],round(s,2),[(r["option_"+k.lower()][:30],t["options"][k][:30]) for k in "ABCD" if sim(r["option_"+k.lower()],t["options"][k])<0.9] or (r["question"][:70],t["question_text"][:70])))
print(f"{session}: truth {len(truth)} | extracted {len(rows)} | VERIFIED {len(ver)} | WRONG ANSWERS {len(bad)} {bad}")
print(f"   text >=0.98: {sum(s>=0.98 for s in sims)} | 0.9-0.98: {sum(0.9<=s<0.98 for s in sims)} | <0.9: {len(low)}")
for x in low[:12]: print("   ", x)
import collections
print("   not verified:", collections.Counter((json.loads(r["auto_validation_reasons"] or '["-"]') or ["-"])[0] for r in rows if r["verification_status"]!="VERIFIED"))
