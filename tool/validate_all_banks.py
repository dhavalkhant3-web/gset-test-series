#!/usr/bin/env python3
"""Structural checks for every registered Paper-II bank.

A pass means the app can load and score the data. It does NOT prove that an
answer or a transcription is right; see tool/verify_official_sources.py.
"""
from __future__ import annotations
import json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The official paper itself prints options A and C alike.
PRINTED_TWICE = {"chemical_jul06_q34", "GSET_30_DEC24_071"}
GUJARATI = re.compile("[\u0a80-\u0aff]")
S = ROOT / "assets/subjects"
errors, notes = [], []


def read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{path.relative_to(ROOT)}: {exc}")
        return None


def bank(sid):
    rows = read(S / sid / "questions.json") or []
    if sid == "chemical_sciences":
        rows = rows + (read(S / sid / "questions_sep16_p2.json") or [])
    return rows


def number(q):
    n = q.get("question_no") or q.get("question_number")
    return int(n) if n else int(re.findall(r"(\d+)$", q["id"])[0])


def filled(value):
    return isinstance(value, list) and len(value) > 0 and all(str(x or "").strip() for x in value)


def true_false(q):
    return [str(x).strip().lower() for x in q.get("options_en") or []] == ["true", "false"]


def main():
    registry = read(S / "subjects.json")["subjects"]
    pubspec = (ROOT / "pubspec.yaml").read_text(encoding="utf-8")
    seen_ids = {}
    total = loaded = 0
    if len({s["code"] for s in registry}) != len(registry):
        errors.append("registry: duplicate subject codes")
    for s in registry:
        code, sid = s["code"], s["id"]
        if not (S / sid / "questions.json").exists():
            if s.get("questions_loaded") or s.get("papers_loaded"):
                errors.append(f"{code} {sid}: registry claims questions but there is no bank")
            notes.append(f"{code} {s['name_en']}: no bank, awaiting official papers")
            continue
        rows = bank(sid)
        loaded += 1
        total += len(rows)
        where = f"{code} {sid}"
        if f"- assets/subjects/{sid}/" not in pubspec:
            errors.append(f"{where}: folder not declared in pubspec.yaml")
        papers = defaultdict(list)
        for q in rows:
            qid = q.get("id")
            if not qid:
                errors.append(f"{where}: record without an ID")
                continue
            if qid in seen_ids:
                errors.append(f"{where}: ID {qid} already used in {seen_ids[qid]}")
            seen_ids[qid] = where
            pid = str(q.get("paper_id") or q.get("paperId") or "")
            if q.get("paper_type") == "Paper-III" or re.search(r"_p3(_|$)", pid) or re.search(r"_p3_", qid):
                errors.append(f"{where}: Paper-III record {qid} inside the Paper-II bank")
            papers[pid].append(number(q))
            if not str(q.get("question_en") or q.get("question_gu") or "").strip():
                errors.append(f"{where}: {qid} has no question text")
            answer = q.get("answer")
            if answer not in ("A", "B", "C", "D", "X", "Z", None):
                errors.append(f"{where}: {qid} has answer {answer!r}")
            if answer is None and q.get("official_answer") not in (None, "Z", "X"):
                errors.append(f"{where}: {qid} has an official answer but no scored answer")
            if q.get("official_answer") and answer and q["official_answer"] != answer:
                errors.append(f"{where}: {qid} answer {answer} differs from official_answer {q['official_answer']}")
            shown = q.get("options_en") if filled(q.get("options_en")) else q.get("options_gu")
            if not filled(shown) or (len(shown) != 4 and not true_false(q)):
                errors.append(f"{where}: {qid} does not have four usable options")
            elif answer in ("A", "B", "C", "D") and "ABCD".index(answer) >= len(shown):
                errors.append(f"{where}: {qid} answer {answer} is outside its options")
            texts = [str(x).strip() for x in shown or []]
            if answer in ("A", "B", "C", "D") and len(set(texts)) < len(texts) and q.get("review_flag") is not True and qid not in PRINTED_TWICE:
                errors.append(f"{where}: {qid} shows two identical options without a review flag")
            # An English-only question may carry its English text a second time; the app shows that copy in Gujarati mode.
            copy_q, copy_o = str(q.get("question_gu") or ""), q.get("options_gu") or []
            if copy_q and q.get("question_en") and not GUJARATI.search(copy_q + str(copy_o)):
                if copy_q != q["question_en"] or (copy_o and copy_o != q.get("options_en")):
                    errors.append(f"{where}: {qid} the second English copy differs from the corrected text")
            image = q.get("image_asset")
            figure = image or (f"assets/images/{qid}.png" if sid == "chemical_sciences" else "")
            if any("(see figure)" in x for x in texts) and not (figure and (ROOT / str(figure)).is_file()) and q.get("review_flag") is not True:
                errors.append(f"{where}: {qid} refers to a figure that is not in the app")
            if image and not (ROOT / str(image)).is_file():
                errors.append(f"{where}: {qid} image {image} is missing")
            if image and f"- {str(Path(image).parent)}/" not in pubspec:
                errors.append(f"{where}: {qid} image folder is not declared in pubspec.yaml")
        listed = read(S / sid / "papers.json")
        listed = listed.get("papers", []) if isinstance(listed, dict) else (listed or [])
        for pid, numbers in papers.items():
            repeats = [n for n, c in Counter(numbers).items() if c > 1]
            if repeats:
                errors.append(f"{where}: {pid} repeats question numbers {repeats[:5]}")
            gaps = sorted(set(range(1, max(numbers) + 1)) - set(numbers))
            left_out = next((x.get("left_out_questions") for x in listed if x.get("paper_id") == pid), None)
            if gaps and gaps == left_out:  # recorded in papers.json with the reason; only this exact list is accepted
                notes.append(f"{where}: {pid} leaves out question {gaps}, not evaluated by the official key")
            elif gaps:
                errors.append(f"{where}: {pid} is missing question numbers {gaps[:10]}")
        if s.get("questions_loaded") != len(rows):
            errors.append(f"{where}: registry says {s.get('questions_loaded')}, bank has {len(rows)}")
        if s.get("papers_loaded") != len(papers):
            errors.append(f"{where}: registry says {s.get('papers_loaded')} papers, bank has {len(papers)}")
        missing = set(papers) - {p.get("paper_id") for p in listed}
        if missing:
            errors.append(f"{where}: papers.json does not list {sorted(missing)[:5]}")

    # Answer parity with the official final keys kept in the repository.
    def parity(name, sid, keys):
        by = {(str(q.get("paper_id") or q.get("paperId")), number(q)): q for q in bank(sid)}
        checked = 0
        for (pid, n), official in keys.items():
            q = by.get((pid, n))
            if q is None:
                errors.append(f"{name}: official key has {pid} Q{n} but the bank does not")
            elif q.get("answer") != official:
                errors.append(f"{name}: {q['id']} stores {q.get('answer')}, official key says {official}")
            checked += 1
        notes.append(f"{name}: {checked} answers compared with official keys stored in the repo")

    keys = {}
    for f in sorted((ROOT / "tool/official_keys/physical_sciences").glob("*.json")):
        d = read(f)
        a = d["answers"]
        items = a.items() if isinstance(a, dict) else [(x["question_no"], x["answer"]) for x in a]
        keys.update({(d["paper_id"], int(n)): v for n, v in items})
    parity("Physical Sciences", "physical_sciences", keys)
    chem = read(ROOT / "assets/sources/chemical_official_answer_keys.json")["papers"]
    parity("Chemical Sciences", "chemical_sciences", {(p, i): a for p, d in chem.items() for i, a in enumerate(d["key"], 1)})
    keys = {}
    for f in (S / "mathematical_sciences/answer_keys").glob("*.json"):
        d = read(f)
        keys.update({(f"mathematical_sciences_{f.name.split('_')[0]}", int(n)): v for n, v in d["answers"].items()})
    parity("Mathematical Sciences", "mathematical_sciences", keys)

    # An answer without an official key is never scored; the worked answer stays separate and labelled.
    unscored = 0
    for q in bank("mathematical_sciences"):
        if q.get("answer_key_verified") is False:
            unscored += 1
            if q.get("answer") != "Z" or q.get("official_key_status") != "not_available":
                errors.append(f"Mathematical Sciences: {q['id']} has no official key but is scored")
        elif q.get("unofficial_worked_answer"):
            errors.append(f"Mathematical Sciences: {q['id']} has both an official and a worked answer")
    notes.append(f"Mathematical Sciences: {unscored} questions without an official key, all unscored")

    # Every mapped unit exists in the official unit list, and Gujarati fields hold Gujarati script.
    units = read(S / "syllabus_units.json")["subjects"]
    for s in read(S / "subjects.json")["subjects"]:
        listed_units = (units.get(s["id"]) or {}).get("units", [])
        known = {str(u.get("id")).lower() for u in listed_units}
        known |= {str(u.get("number")) for u in listed_units} | {m[1] for u in listed_units if (m := re.search(r"(\d+)$", str(u.get("id") or "")))}
        for q in bank(s["id"]) if s.get("questions_loaded") else []:
            used = [str(q[k]) for k in ("unit_id", "unit_number") if q.get(k)]
            if used and known and not any(u.lower() in known or u.lower().replace("unit_", "") in known for u in used):
                errors.append(f"{s['id']}: {q['id']} points to unit {used}, which is not in the official unit list")
            if s["id"] in ("law", "physical_education", "social_work", "geography") and str(q.get("question_gu") or "").strip() \
                    and not re.search(r"[\u0A80-\u0AFF]", q["question_gu"]):
                errors.append(f"{s['id']}: {q['id']} has a Gujarati field without Gujarati text")
            tail = r"\s(ee+|eee?\s?ae|rae|eae|een)$|®\)|©\)" if s["id"] in ("law", "physical_education", "management") else r"®\)|©\)"
            noise = [o for o in q.get("options_en") or [] if re.search(tail, str(o or ""))]
            if noise:
                errors.append(f"{s['id']}: {q['id']} has scanning noise in an option: {noise[0]!r}")

    paper1 = read(ROOT / "assets/questions.json")
    if len(paper1) != 1070 or len({q["id"] for q in paper1}) != 1070:
        errors.append(f"Paper-I: {len(paper1)} records, expected 1,070 unique")

    for line in notes:
        print("NOTE:", line)
    if errors:
        for line in errors[:200]:
            print("FAIL:", line, file=sys.stderr)
        print(f"{len(errors)} problem(s)", file=sys.stderr)
        raise SystemExit(1)
    print(f"PASS: {loaded} subject banks, {total} unique Paper-II questions")


if __name__ == "__main__":
    main()
