#!/usr/bin/env python3
"""Validate the structure and provenance fields of the Public Administration bank.

This validates data integrity only. It does NOT independently verify the question
wording or official answers against GSET source PDFs.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "assets/subjects/public_administration/questions.json"
PAPERS = ROOT / "assets/subjects/public_administration/papers.json"
REGISTRY = ROOT / "assets/subjects/subjects.json"
EXPECTED_SESSIONS = {
    "November 2023": ("public_administration_nov23", 100),
    "December 2024": ("public_administration_dec24", 100),
    "November 2025": ("public_administration_nov25", 100),
}
VALID_ANSWERS = {"A", "B", "C", "D"}
EXPECTED_OFFICIAL_KEYS = {
    "November 2023": "BCDACADDACBCCBDCACDBCDADAACDADABDABCAADBDDCBCDDCDBBCCADCDBCCBCBCDBAADBACDBCDCCAABDCDABBCCBCCDBDCADBA",
    "December 2024": "CDCBCCDBADCDBAAACBDBBDBDAADCACDAABCCCACDBACCBAACCDDBDBADBDCADBBCDAABCBCDBCCACABABAACBCABBACBDABAABAD",
    "November 2025": "DDBDABCCAADCAABBDAACCABDCBADBBBDCDACBDDAACBBCBCCBDCDCBACCBDACAAAAABADCDDBADAACAABACDDDBACCDCADCCDBDA"
}

def fail(message):
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)

def load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"cannot parse {path.relative_to(ROOT)}: {exc}")

def main():
    bank = load(BANK)
    papers = load(PAPERS)
    registry = load(REGISTRY)
    if not isinstance(bank, list) or len(bank) != 300:
        fail(f"expected 300 questions, found {len(bank) if isinstance(bank, list) else type(bank).__name__}")
    if not isinstance(papers.get("papers"), list):
        fail("papers.json must contain a papers list")
    paper_by_id = {p.get("paper_id"): p for p in papers["papers"]}
    if len(paper_by_id) != 3:
        fail(f"expected 3 unique session papers, found {len(paper_by_id)}")
    counts = Counter(q.get("exam_session") for q in bank)
    if counts != Counter({s: n for s, (_, n) in EXPECTED_SESSIONS.items()}):
        fail(f"session distribution mismatch: {dict(counts)}")
    seen_ids, seen_questions = set(), set()
    flags = 0
    for q in bank:
        qid = q.get("id")
        if not qid or qid in seen_ids:
            fail(f"missing/duplicate question id: {qid!r}")
        seen_ids.add(qid)
        session = q.get("exam_session")
        if session not in EXPECTED_SESSIONS:
            fail(f"{qid}: unexpected session {session!r}")
        expected_paper_id, _ = EXPECTED_SESSIONS[session]
        if q.get("paper_id") != expected_paper_id or q.get("paperId") != expected_paper_id:
            fail(f"{qid}: paper id mismatch")
        if expected_paper_id not in paper_by_id:
            fail(f"{qid}: no matching paper metadata")
        number = q.get("question_no")
        if not isinstance(number, int) or not 1 <= number <= 100:
            fail(f"{qid}: invalid question number {number!r}")
        key = (session, number)
        if key in seen_questions:
            fail(f"duplicate question number: {session} Q{number}")
        seen_questions.add(key)
        if not isinstance(q.get("question_en"), str) or not q["question_en"].strip():
            fail(f"{qid}: missing question text")
        for field in ("explanation_en", "explanation_gu", "tip_en", "tip_gu"):
            if not isinstance(q.get(field), str) or not q[field].strip():
                fail(f"{qid}: missing bilingual explanation/tip field {field}")
        options_en = q.get("options_en")
        if not isinstance(options_en, list) or len(options_en) != 4 or any(not isinstance(x, str) or not x.strip() for x in options_en):
            fail(f"{qid}: options_en must contain exactly four non-empty strings")
        options_gu = q.get("options_gu")
        # Official subject medium is English; empty Gujarati options are correct and must not be auto-translated.
        if not isinstance(options_gu, list) or (options_gu != [] and (len(options_gu) != 4 or any(not isinstance(x, str) or not x.strip() for x in options_gu))):
            fail(f"{qid}: options_gu must be empty or four source-transcribed strings")
        answer = q.get("official_answer", q.get("answer", ""))
        if answer not in VALID_ANSWERS and not q.get("review_flag"):
            fail(f"{qid}: non-standard official answer must be review flagged")
        expected_key = EXPECTED_OFFICIAL_KEYS[session]
        expected_answer = expected_key[number - 1]
        if answer != expected_answer:
            fail(f"{qid}: stored official answer {answer!r} differs from official final key {expected_answer!r}")
        if q.get("answer") != answer and answer in VALID_ANSWERS:
            fail(f"{qid}: app answer differs from official_answer field")
        if q.get("review_flag"):
            flags += 1
            if not q.get("review_note"):
                fail(f"{qid}: review flag has no review note")
        if not q.get("answer_source"):
            fail(f"{qid}: missing answer source")
    subject = next((s for s in registry.get("subjects", []) if s.get("id") == "public_administration"), None)
    if not subject:
        fail("Public Administration missing from subjects registry")
    if subject.get("questions_loaded") != len(bank) or subject.get("papers_loaded") != len(papers["papers"]):
        fail("subject registry counts do not match the question/paper files")
    verified_by_paper = Counter(q.get("paper_id") for q in bank if q.get("source_verified") is True)
    all_source_verified = len(verified_by_paper) == 3 and all(verified_by_paper.get(pid, 0) == 100 for pid, _ in EXPECTED_SESSIONS.values())
    if subject.get("source_verified") is not all_source_verified:
        fail(f"subject source_verified status must reflect question-level audit count; actual verified={sum(verified_by_paper.values())}/300")
    for p in papers["papers"]:
        pid = p.get("paper_id")
        if p.get("answer_key_verified") is not True:
            fail(f"{pid}: official final answer key comparison must be recorded as verified")
        paper_source_complete = verified_by_paper.get(pid, 0) == 100
        if p.get("source_verified") is not paper_source_complete or p.get("question_source_verified") is not paper_source_complete:
            fail(f"{pid}: paper source verification status must reflect the 100-question source audit count (found {verified_by_paper.get(pid, 0)}/100)")
        if p.get("source_reviewed_question_count") != verified_by_paper.get(pid, 0):
            fail(f"{pid}: source_reviewed_question_count does not match question-level source_verified records")
        if not str(p.get("question_paper_url", "")).startswith(("https://gujaratset.ac.in/", "https://www.gujaratset.ac.in/")):
            fail(f"{pid}: question paper URL is not official GSET domain")
        if not str(p.get("answer_key_url", "")).startswith(("https://gujaratset.ac.in/", "https://www.gujaratset.ac.in/")):
            fail(f"{pid}: answer key URL is not official GSET domain")
    print(f"PASS: {len(bank)} questions; {len(papers['papers'])} sessions; {flags} review-flagged records; 300 official final-key comparisons; source text verified {sum(verified_by_paper.values())}/300.")
    print("NOTE: Validator checks stored key parity and manifest synchronization; it does not independently inspect source PDF bytes. Review flags remain active for mapping/content review.")

if __name__ == "__main__":
    main()
