"""Read-only GSET repository audit: every question record -> A..E, per subject and paper."""
import json, os, glob, re, sys, collections
R = sys.argv[1]
J = lambda p: json.load(open(p, encoding="utf-8"))
cat = J(f"{R}/assets/subjects/subjects.json")["subjects"]

def L(d):
    if isinstance(d, list): return d
    return next((v for v in d.values() if isinstance(v, list) and v and isinstance(v[0], dict)), [])

def opts(q):
    for k in ("options_en", "options", "options_gu"):
        o = q.get(k)
        if isinstance(o, dict): o = list(o.values())
        if isinstance(o, list) and sum(1 for x in o if str(x or "").strip()) >= 4: return 4
    return 0

def text(q):
    return str(q.get("question_en") or q.get("question_text") or q.get("question_gu") or "").strip()

def answer(q):
    for k in ("official_answer", "answer", "correct_answer"):
        v = q.get(k)
        if v not in (None, "", []): return str(v).strip()
    return ""

def flag(q):
    v = q.get("review_flag")
    return bool(v) and str(v).lower() not in ("false", "0", "none", "no")

def sverified(q):
    v = q.get("source_verified", q.get("question_source_verified"))
    return v is True or str(v).lower() in ("true", "verified", "yes", "1")

def syllabus(q):
    st = str(q.get("syllabus_mapping_status") or q.get("unit_mapping_status") or "").lower()
    unit = q.get("syllabus_unit") or q.get("unit_id") or q.get("unit")
    if unit and st in ("", "verified", "official", "mapped", "confirmed", "official_verified"): return "verified"
    if unit or q.get("source_syllabus_unit_provisional"): return "provisional"
    return "missing"

def klass(q):
    a = answer(q)
    if not a or a.upper() in ("Z", "NONE", "NULL", "-", "NA", "N/A") or q.get("answer_key_unverified") is True and not a:
        return "E" if text(q) and opts(q) == 4 else "C"
    if not text(q) or opts(q) < 4: return "C"
    if flag(q): return "C"
    if sverified(q) and syllabus(q) == "verified": return "A"
    return "B"

subj_dirs = {os.path.basename(d.rstrip("/")): d for d in glob.glob(f"{R}/assets/subjects/*/")}
rows, detail = [], {}
for s in cat:
    sid, code = s["id"], s["code"]
    files = sorted(glob.glob(f"{R}/assets/subjects/{sid}/questions*.json")) if sid in subj_dirs else []
    files = [f for f in files if "review_pending" not in f]
    recs = []
    for f in files:
        try: recs += [(os.path.basename(f), q) for q in L(J(f))]
        except Exception as e: print("ERR", f, e)
    c = collections.Counter(klass(q) for _f, q in recs)
    papers = collections.Counter(str(q.get("paper_id") or q.get("paperId") or q.get("exam") or q.get("exam_session") or "?") for _f, q in recs)
    why = collections.Counter()
    for _f, q in recs:
        k = klass(q)
        if k == "B": why["B: not source-verified" if not sverified(q) else "B: syllabus " + syllabus(q)] += 1
        if k == "C": why["C: review flag" if flag(q) and text(q) and opts(q) == 4 and answer(q) else
                         "C: <4 options" if opts(q) < 4 else "C: no text" if not text(q) else "C: no answer"] += 1
        if k == "E": why["E: Z / no official answer"] += 1
    status = "D: not started" if not recs else "in repo"
    rows.append((code, s["name_en"], len(recs), len(papers), c["A"], c["B"], c["C"], c["E"], status, dict(why.most_common(4))))
print(f"{'code':4} {'subject':38} {'recs':>5} {'papers':>6} {'A':>5} {'B':>5} {'C':>5} {'E':>4}")
tot = collections.Counter()
for r in rows:
    print(f"{r[0]:4} {r[1][:38]:38} {r[2]:>5} {r[3]:>6} {r[4]:>5} {r[5]:>5} {r[6]:>5} {r[7]:>4}  {r[8] if not r[2] else ''} {r[9] if r[2] else ''}")
    tot.update(dict(recs=r[2], A=r[4], B=r[5], C=r[6], E=r[7], D=1 if not r[2] else 0))
print("TOTAL", dict(tot))
