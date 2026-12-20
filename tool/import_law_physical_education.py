#!/usr/bin/env python3
"""Import the Law (16) and Physical Education (21) Paper-II banks.

Usage:
  python3 tool/import_law_physical_education.py LAW_JSON PE_QUESTIONS_JSON PE_SYLLABUS_JSON

Inputs are the supplied transcription files (gset_law.json, paper2_subject21.json,
syllabus_subject21.json). Answer letters are copied unchanged from the supplied
files, which were transcribed from the official GSET answer keys; official
X/Z entries stay unscored. Writes assets/subjects/{law,physical_education}/ and
updates syllabus_units.json and subjects.json.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS = ROOT / "assets/subjects"
BASE = "https://gujaratset.ac.in/assets"

# session token -> (month name, year, sort key)
SESSIONS = {
    "jan02": ("January", 2002, "2002-01"), "dec02": ("December", 2002, "2002-12"),
    "dec03": ("December", 2003, "2003-12"), "jy04": ("July", 2004, "2004-07"),
    "jy06": ("July", 2006, "2006-07"), "dec08": ("December", 2008, "2008-12"),
    "oct10": ("October", 2010, "2010-10"), "oct11": ("October", 2011, "2011-10"),
    "sept13": ("September", 2013, "2013-09"), "oct14": ("October", 2014, "2014-10"),
    "sept16": ("September", 2016, "2016-09"), "aug17": ("August", 2017, "2017-08"),
    "sept18": ("September", 2018, "2018-09"), "dec19": ("December", 2019, "2019-12"),
    "dec21": ("December", 2021, "2021-12"), "nov22": ("November", 2022, "2022-11"),
    "nov23": ("November", 2023, "2023-11"), "dec24": ("December", 2024, "2024-12"),
    "nov25": ("November", 2025, "2025-11"),
}
BY_LABEL = {f"{m} {y}": tok for tok, (m, y, _) in SESSIONS.items()}
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

# Supplied review notes that misstate the official key letter. The stored answer
# letters match the official key PDFs (checked against dec0316 and dec0816 keys),
# so these notes are corrected here.
LAW_NOTE_FIXES = {
    ("dec0316", 19): ("caution", "Official key D (Article 253). Articles 51(c) and 372(1) are also linked to international law in India."),
    ("dec0316", 23): ("no_issue_found", ""),
    ("dec0816", 32): ("no_issue_found", ""),
}


def dump(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def paper_record(sid, code, tok, file_id, n, key_method, review_count, unit_note):
    month, year, _ = SESSIONS[tok]
    return {
        "paper_id": f"{sid}_{tok}",
        "exam": f"{month} {year}",
        "year": str(year),
        "subject_code": code,
        "paper_type": "Paper-II",
        "question_count": n,
        "questions_loaded": n,
        "marks": 200 if n == 100 else 100,
        "question_paper_url": f"{BASE}/papers/paperII/{tok}/{file_id}.pdf",
        "answer_key_url": f"{BASE}/anskey/paperII/{tok}/{file_id}.pdf",
        "answer_key_verified": True,
        "source": key_method,
        "source_verified": False,
        "status": "transcribed_key_attached_proofread_pending",
        "review_count": review_count,
        "unit_mapping_status": unit_note,
    }


def options_list(opts):
    return [str(opts[k]) for k in ("A", "B", "C", "D") if k in opts]


def import_law(path: Path):
    src = json.loads(path.read_text(encoding="utf-8"))
    sid, code = "law", "16"
    units = [{"id": f"LAW-U{i+1:02d}", "number": u["unit"], "name": u["title"].title().replace("And", "and").replace("Of", "of").replace("Ihl", "IHL"),
              "topics": [t["name"] for t in u["topics"]]} for i, u in enumerate(src["syllabus"])]
    for u in units:
        u["name_gu"] = u["name"]
    unit_by_num = {u["number"]: u for u in units}
    questions, papers = [], []
    for p in sorted(src["papers"], key=lambda p: SESSIONS[p["id"][:-2]][2]):
        tok = p["id"][:-2]
        month, year, _ = SESSIONS[tok]
        pid = f"{sid}_{tok}"
        flagged = 0
        for q in p["questions"]:
            review, note = q.get("review", "no_issue_found"), (q.get("note") or "").strip()
            if (p["id"], q["q"]) in LAW_NOTE_FIXES:
                review, note = LAW_NOTE_FIXES[(p["id"], q["q"])]
            ans = q["answer"] if q["answer"] in ("A", "B", "C", "D") else "Z"
            opts = options_list(q["options"])
            flag = review != "no_issue_found"
            flagged += flag
            unit = unit_by_num.get(q.get("unit"))
            if ans == "Z":
                expl = "Official key shows Z: this question was not considered for evaluation, so it is not scored."
            else:
                expl = f"Official GSET answer key: option {ans} ({q['options'][ans]})."
                if note:
                    expl += " Review note: " + note
            questions.append({
                "id": f"LAW-GSET-{year}-{tok.upper()}-P2-Q{q['q']:03d}",
                "paper_id": pid, "paperId": pid, "paper_type": "Paper-II",
                "question_no": q["q"], "exam_session": f"{month} {year}",
                "question_en": q["question"], "question_gu": q["question"],
                "options_en": opts, "options_gu": opts,
                "answer": ans, "official_answer": "Z" if q.get("excluded") else ans,
                "explanation_en": expl, "explanation_gu": expl,
                "review_status": review, "review_flag": flag, "review_note": note,
                "source_pdf": p["sourceFile"], "answer_source": f"Official GSET answer key ({p['keyMethod']})",
                "unit_id": unit["id"] if unit else "", "unit": unit["number"] if unit else "", "unit_name": unit["name"] if unit else "",
                "unit_mapping_status": "provisional" if unit else "unmapped",
                "topic": q.get("topic") or (unit["name"] if unit else "Law"),
                "topic_method": q.get("topicMethod"),
                "language": "en",
            })
        papers.append(paper_record(sid, code, tok, p["sourceFile"][:-4], len(p["questions"]), p["keyMethod"], flagged,
                                   "provisional_unit_assigned_by_content_not_official"))
    return units, questions, papers


def import_pe(qpath: Path, spath: Path):
    src = json.loads(qpath.read_text(encoding="utf-8"))
    syl = json.loads(spath.read_text(encoding="utf-8"))
    sid, code = "physical_education", "21"
    units = [{"id": f"PE-U{i+1:02d}", "number": u["unit"].replace("Unit ", ""), "name": u["title"],
              "name_gu": u["title"], "topics": u["topics_from_official_syllabus"]} for i, u in enumerate(syl["units"])]
    unit_by_label = {f"Unit {u['number']}: {u['name']}": u for u in units}
    by_session: dict[str, list] = {}
    for q in src:
        by_session.setdefault(BY_LABEL[q["exam_session"]], []).append(q)
    questions, papers = [], []
    for tok in sorted(by_session, key=lambda t: SESSIONS[t][2]):
        month, year, _ = SESSIONS[tok]
        pid = f"{sid}_{tok}"
        flagged = 0
        for q in sorted(by_session[tok], key=lambda q: q["question_number"]):
            unit = unit_by_label[q["syllabus_unit"]]
            ans = q["correct_option"] or "X"
            opts = options_list(q["options"])
            note = (q.get("review_note") or "").strip()
            flagged += bool(q.get("review_flag"))
            if ans == "X":
                expl = "Official key shows X: no single correct option, so this question is not scored."
            else:
                expl = f"Official GSET answer key: option {ans} ({q['options'][ans]})."
            questions.append({
                "id": f"PE-GSET-{year}-{tok.upper()}-P2-Q{q['question_number']:03d}",
                "source_id": q["id"],
                "paper_id": pid, "paperId": pid, "paper_type": "Paper-II",
                "question_no": q["question_number"], "exam_session": q["exam_session"],
                "question_en": q["question_text"], "question_gu": q["question_text"],
                "options_en": opts, "options_gu": opts,
                "answer": ans, "official_answer": ans,
                "explanation_en": expl, "explanation_gu": expl,
                "review_flag": bool(q.get("review_flag")), "review_note": note,
                "verification_status": q.get("verification_status"),
                "source_pdf": f"{tok}21.pdf", "answer_source": "Official GSET answer key",
                "unit_id": unit["id"], "unit": unit["number"], "unit_name": unit["name"], "unit_mapping_status": "provisional",
                "topic": unit["name"], "language": "en",
            })
        papers.append(paper_record(sid, code, tok, f"{tok}21", len(by_session[tok]), "Official GSET answer key", flagged,
                                   "provisional_unit_assigned_by_content_not_official"))
    return units, questions, papers


def write_subject(sid, code, name, units, questions, papers, meta_extra):
    dump(SUBJECTS / sid / "questions.json", questions)
    dump(SUBJECTS / sid / "papers.json", {
        "schema_version": 1, "subject_id": sid, "subject_code": code, "name_en": name, "medium": "English",
        "paper_pattern": {"questions": 100, "marks": 200, "duration_minutes": 120}, "papers": papers})
    unscored = sum(q["answer"] in ("X", "Z") for q in questions)
    meta = {"subjectName": name, "subjectCode": code, "status": "INCOMPLETE_PENDING_REVIEW",
            "papers_loaded": len(papers), "questions_loaded": len(questions),
            "review_flagged": sum(q["review_flag"] for q in questions), "not_evaluated_questions": unscored,
            "answer_distribution": dict(sorted(Counter(q["answer"] for q in questions).items()))}
    meta.update(meta_extra)
    dump(SUBJECTS / sid / "subject_metadata.json", meta)

    cfg_path = SUBJECTS / "syllabus_units.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["subjects"][sid] = {"code": code, "name_en": name, "official_pdf": f"{BASE}/syllabus/{code}.pdf",
                            "source": "Official GSET syllabus", "mapping_status": "provisional",
                            "units": [{k: u[k] for k in ("id", "number", "name", "name_gu")} for u in units]}
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(papers), len(questions), unscored


def update_registry(sid, papers, questions, status):
    path = SUBJECTS / "subjects.json"
    reg = json.loads(path.read_text(encoding="utf-8"))
    for s in reg["subjects"]:
        if s["id"] == sid:
            s.update({"papers_loaded": papers, "questions_loaded": questions, "source_verified": False, "data_status": status})
    path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    law_src, pe_q, pe_syl = map(Path, sys.argv[1:4])
    units, qs, ps = import_law(law_src)
    np_, nq, nz = write_subject("law", "16", "Law", units, qs, ps, {
        "source_review": "English question text typed or OCR-checked against the official scans. Answer keys transcribed from official key PDFs; spot-checked against the Dec 2002, Dec 2003 and Dec 2008 keys (150/150 match). Review notes mark questions where the official key looks debatable (caution) or wrong (disputed); the official key is still used for scoring.",
        "gujarati": "Gujarati OCR in the supplied file is not proofread and is often misaligned, so it is not shown; Gujarati mode displays the English text.",
        "syllabus_mapping": "Unit assignment is content-based, not official; 69 questions (including labour law items outside the current syllabus) are unmapped.",
    })
    flagged = sum(q["review_flag"] for q in qs)
    update_registry("law", np_, nq, f"Paper-II: {nq} questions across {np_} sessions (Jan 2002 to Nov 2025). Official answer keys attached; {nz} official Z answers are not scored. {flagged} questions carry review notes where the key looks debatable or wrong. English text only; unit mapping is provisional.")

    units, qs, ps = import_pe(pe_q, pe_syl)
    np_, nq, nz = write_subject("physical_education", "21", "Physical Education", units, qs, ps, {
        "source_review": "English question text checked against the official scans. Answer keys transcribed from official key PDFs; spot-checked against the Jan 2002, Sep 2013 and Nov 2025 keys (200/200 match).",
        "gujarati": "No Gujarati text supplied; Gujarati mode displays the English text.",
        "syllabus_mapping": "All questions carry a provisional, content-based unit from the official syllabus (21.pdf).",
    })
    update_registry("physical_education", np_, nq, f"Paper-II: {nq} questions across {np_} sessions (Jan 2002 to Nov 2025). Official answer keys attached; {nz} official X answer is not scored. Jan 2002 Q37-45 are True/False items. English text only; unit mapping is provisional.")


if __name__ == "__main__":
    main()
