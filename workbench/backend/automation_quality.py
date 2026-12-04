"""Deterministic, review-first quality checks for GSET question-bank records.

These checks never approve a question or silently assign a syllabus unit.
"""
from __future__ import annotations
import re
from collections import Counter, defaultdict

LATIN_RE = re.compile(r"[A-Za-z]")
GUJARATI_RE = re.compile(r"[\u0A80-\u0AFF]")
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

def language_signals(text: str) -> dict:
    text = text or ""
    return {
        "latin": bool(LATIN_RE.search(text)),
        "gujarati": bool(GUJARATI_RE.search(text)),
        "devanagari": bool(DEVANAGARI_RE.search(text)),
    }

def audit_question_records(rows: list[dict], expected_medium: str | None = None) -> dict:
    """Return issue counts and per-question findings. No DB writes."""
    issues = []
    qnos = Counter(str(r.get("qno") or "").strip().lstrip("0") or "0" for r in rows)
    for r in rows:
        qid = r.get("id")
        qno = str(r.get("qno") or "").strip()
        problems = []
        if not qno or not qno.isdigit():
            problems.append("INVALID_QUESTION_NUMBER")
        elif qnos[qno.lstrip("0") or "0"] > 1:
            problems.append("DUPLICATE_QUESTION_NUMBER")
        if not (r.get("question") or "").strip():
            problems.append("MISSING_QUESTION_TEXT")
        for key in ("option_a", "option_b", "option_c", "option_d"):
            if not (r.get(key) or "").strip():
                problems.append("MISSING_OPTION_" + key[-1].upper())
        if not (r.get("source_file") or "").strip():
            problems.append("MISSING_SOURCE_FILE")
        if not r.get("source_page"):
            problems.append("MISSING_SOURCE_PAGE")
        if not (r.get("official_answer") or "").strip():
            problems.append("ANSWER_NOT_RECONCILED")
        if r.get("review_flag", 1) or not r.get("approved", 0):
            problems.append("NOT_APPROVED")
        text = (r.get("question") or "") + " " + " ".join(
            (r.get(k) or "") for k in ("option_a","option_b","option_c","option_d"))
        sig = language_signals(text)
        if expected_medium == "Gujarati" and not sig["gujarati"]:
            problems.append("EXPECTED_GUJARATI_NOT_DETECTED")
        elif expected_medium == "Hindi" and not sig["devanagari"]:
            problems.append("EXPECTED_DEVANAGARI_NOT_DETECTED")
        if problems:
            issues.append({"question_id": qid, "qno": qno, "issues": sorted(set(problems))})
    counts = Counter(code for row in issues for code in row["issues"])
    return {"questions_checked": len(rows), "questions_with_issues": len(issues),
            "issue_counts": dict(sorted(counts.items())), "findings": issues}

def syllabus_candidates(question: str, units: list[dict], limit: int = 3) -> list[dict]:
    """Simple transparent lexical suggestions; candidates are never auto-applied."""
    tokens = {t.lower() for t in re.findall(r"[A-Za-z]{3,}|[\u0900-\u0AFF]{2,}|[\u0900-\u097F]{2,}", question or "")}
    scored = []
    for u in units:
        label = " ".join(str(u.get(k) or "") for k in ("unit_name","description"))
        terms = {t.lower() for t in re.findall(r"[A-Za-z]{3,}|[\u0900-\u0AFF]{2,}|[\u0900-\u097F]{2,}", label)}
        overlap = tokens & terms
        if overlap:
            scored.append({"unit_id": u.get("id"), "unit_name": u.get("unit_name"),
                           "score": round(len(overlap) / max(1, len(tokens)), 3),
                           "matched_terms": sorted(overlap)})
    return sorted(scored, key=lambda x: (-x["score"], str(x["unit_name"])))[:limit]
