"""Replace one Mathematical Sciences paper with a clean source transcription.

Usage: python3 tool/apply_math_transcription.py nov25 [nov25_key_override.json]

Reads tool/math_transcriptions/<tag>.txt (### N / question / A: B: C: D:),
takes answers from assets/subjects/mathematical_sciences/answer_keys/<tag>_paper2.json
(or from the optional answer-key override passed as the second argument),
and replaces every question of paper mathematical_sciences_<tag> in questions.json.
Mathematics is written in TeX between \\( \\) delimiters, which MathAwareText renders.
A question the official key does not cover may carry an "ANS: <A-D|X>" line after its options: a
worked-out answer, stored with answer_key_verified false and review_flag true (X: no single correct option).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUBJ = ROOT / "assets/subjects/mathematical_sciences"


def parse(path):
    items, cur = {}, None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line or (line.startswith("#") and not line.startswith("###")):
            continue
        m = re.match(r"^### (\d+)$", line)
        if m:
            cur = int(m.group(1))
            assert cur not in items, f"duplicate question {cur}"
            items[cur] = {"q": [], "opts": {}, "ans": None}
            continue
        m = re.match(r"^ANS: ([ABCDX])$", line)
        if m and cur is not None:
            assert list(items[cur]["opts"]) == ["A", "B", "C", "D"], f"Q{cur}: ANS before options"
            items[cur]["ans"] = m.group(1)
            continue
        m = re.match(r"^([ABCD]): (.*)$", line)
        if m and cur is not None:
            items[cur]["opts"][m.group(1)] = m.group(2).strip()
            continue
        assert cur is not None, f"text before first question: {line}"
        assert not items[cur]["opts"], f"Q{cur}: question text after options: {line}"
        items[cur]["q"].append(line.strip())
    out = {}
    for n, it in items.items():
        assert list(it["opts"]) == ["A", "B", "C", "D"], f"Q{n}: options {list(it['opts'])}"
        q = " ".join(it["q"]).strip()
        assert q, f"Q{n}: empty question"
        for s in [q, *it["opts"].values()]:
            assert s.count("\\(") == s.count("\\)"), f"Q{n}: unbalanced math delimiters: {s}"
        out[n] = {"q": q, "opts": [it["opts"][k] for k in "ABCD"], "ans": it["ans"]}
    return out


def main():
    tag = sys.argv[1]
    paper_id = f"mathematical_sciences_{tag}"
    trans = parse(ROOT / "tool/math_transcriptions" / f"{tag}.txt")
    key_path = Path(sys.argv[2]) if len(sys.argv) > 2 else SUBJ / "answer_keys" / f"{tag}_paper2.json"
    key = json.loads(key_path.read_text(encoding="utf-8"))
    answers = {int(k): v for k, v in key["answers"].items()}

    papers = json.loads((SUBJ / "papers.json").read_text(encoding="utf-8"))
    paper = next(p for p in papers["papers"] if p["paper_id"] == paper_id)
    total = paper["question_count"]
    assert sorted(trans) == list(range(1, total + 1)), f"expected Q1..Q{total}, got {len(trans)}"
    for n in range(1, total + 1):
        assert (n in answers) != (trans[n]["ans"] is not None), f"Q{n}: needs exactly one of official key / ANS line"

    qpath = SUBJ / "questions.json"
    bank = json.loads(qpath.read_text(encoding="utf-8"))
    first = next(i for i, q in enumerate(bank) if q["paper_id"] == paper_id)
    rest = [q for q in bank if q["paper_id"] != paper_id]
    src = f"{paper['question_paper_url'].rsplit('/', 1)[-1]} (official GSET question paper) + official final answer key"
    new = []
    for n in range(1, total + 1):
        t = trans[n]
        official = n in answers
        ans = answers[n] if official else t["ans"]
        assert ans in {"A", "B", "C", "D", "Z", "X"}, f"Q{n}: bad answer {ans}"
        if not official:
            expl = (f"The official GSET answer key covers only Q1-Q{max(answers)} of this paper. "
                    + (f"Worked-out answer (not official): {ans}." if ans in "ABCD"
                       else "As printed, no single option is correct, so this question is not scored."))
        elif ans in "ABCD":
            expl = "Official GSET final answer key: " + ans + "."
        else:
            expl = "Marked Z in the official GSET final answer key: not considered for evaluation."
        new.append({
            "id": f"{paper_id}_q{n}",
            "paper_id": paper_id,
            "exam": paper["exam"],
            "question_number": n,
            "question_en": t["q"],
            "question_gu": t["q"],
            "options_en": t["opts"],
            "options_gu": t["opts"],
            "answer": ans,
            "topic": "Mathematical Sciences",
            "difficulty": "Not specified",
            "explanation_en": expl,
            "explanation_gu": expl,
            "review_flag": not official,
            "review_note": "Question text, symbols and options re-transcribed question by question from the official "
                           "question-paper scan; mathematics in TeX. Paper medium is English, so the Gujarati fields "
                           "repeat the English text."
                           + ("" if official else " Answer is not from an official key: please verify."),
            "tip_en": "",
            "tip_gu": "",
            "source_verified": True,
            "answer_key_verified": official,
            "answer_key_source": str(key_path.relative_to(ROOT)) if key_path.is_relative_to(ROOT) else key_path.name,
            "source": src,
        })
    bank = rest[:first] + new + rest[first:]
    qpath.write_text(json.dumps(bank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    paper.update({
        "questions_loaded": total,
        "questions_count": total,
        "answer_key_verified": all(q["answer_key_verified"] for q in new),
        "source_verified": True,
        "question_source_verified": True,
        "status": "verified_complete" if all(q["answer_key_verified"] for q in new) else "verified_complete_with_review",
    })
    (SUBJ / "papers.json").write_text(json.dumps(papers, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    z = [q["question_number"] for q in new if q["answer"] in "ZX"]
    unofficial = [q["question_number"] for q in new if not q["answer_key_verified"]]
    print(f"{paper_id}: {total} questions written; not-evaluated (Z/X): {z}; "
          f"unofficial answers: {unofficial or 'none'}; bank size {len(bank)}")


if __name__ == "__main__":
    main()
