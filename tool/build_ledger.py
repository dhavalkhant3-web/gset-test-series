#!/usr/bin/env python3
"""Write the open-items ledger: one line for every question that still needs a decision or evidence.

Output: reports/audit/completion_ledger.jsonl, completion_summary.json and gujarati_missing_sources.json.
"""
import json, re
from collections import Counter, defaultdict
from pathlib import Path

from mapping_state import mapping

ROOT = Path(__file__).resolve().parents[1]
S, OUT = ROOT / "assets/subjects", ROOT / "reports/audit"
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
corrected = defaultdict(int)
for x in load(OUT / "text_corrections.json")["items"]:
    corrected[x["id"]] += 1
text = load(OUT / "text_match_classes.json")["items"]
source = load(ROOT / "reports/official_source_check.json")["papers"]
urls = {p["paper_id"]: p.get("paper_url") or str(p.get("key_url") or "").replace("/anskey/", "/papers/") for p in source}

ACTION = {
    "no_official_answer": "Official answer from GSET, or approval by a subject expert",
    "not_evaluated_by_official_key": "None: the official key itself drops the question",
    "scan_text_unclear": "Read the printed paper",
    "official_key_doubtful": "Subject expert reads the question; the official key stays",
    "independent_review_pending": "Second reader checks content and syllabus unit",
    "gujarati_differs_or_unclear": "Gujarati reader compares both languages with the print",
    "print_or_scan_problem": "Read the printed paper",
    "dated_answer": "Decide whether to keep a question whose answer has changed since the exam",
    "other_note": "Read the review note",
}


def flag_reason(q):
    note = str(q.get("review_note") or "")
    if q.get("official_key_status") == "not_available":
        return "no_official_answer"
    if "Scan text unclear" in note:
        return "scan_text_unclear"
    if (q.get("answer") or "Z") in "ZX":
        return "not_evaluated_by_official_key"
    if re.search(r"exam date|as on the exam", note, re.I):
        return "dated_answer"
    if re.search(r"review remains independent|mapping/content|mapping remains|separate review gate|content review|mapping verified|remapping", note, re.I):
        return "independent_review_pending"
    if re.search(r"clipped|cut at|misprint|printed|scan|spelling|same text|identical|छपा|છપાયો", note, re.I) and not re.search(r"Official (final )?key is", note):
        return "gujarati_differs_or_unclear" if "Gujarati" in note else "print_or_scan_problem"
    if re.search(r"official (final )?key|key says|key (gives|looks)|key conflicts|usually|generally|official answer|कुंजी", note, re.I):
        return "official_key_doubtful"
    return "gujarati_differs_or_unclear" if "Gujarati" in note else "other_note"


def runs(numbers):
    out, numbers = [], sorted(numbers)
    for n in numbers:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(f"Q{a}" if a == b else f"Q{a}-Q{b}" for a, b in out)


def main():
    rows, summary, gujarati = [], {}, []
    # Papers compared with the print page by page, by eye, on 28 December 2026: an unread machine match is no longer open there.
    seen = {p["paper"] for p in load(OUT / "print_verification.json")["papers"]}
    seen_ids = set(load(OUT / "text_read_on_page.json")["items"])
    # Papers in which the official-source check read Gujarati script, whatever medium the catalogue names (History).
    printed = {p["paper_id"] for p in load(ROOT / "reports/official_source_check.json")["papers"] if p.get("gujarati_printed")}
    for s in load(S / "subjects.json")["subjects"]:
        f = S / s["id"] / "questions.json"
        if not f.exists():
            continue
        bank = load(f) + (load(S / s["id"] / "questions_sep16_p2.json") if s["code"] == "03" else [])
        count, missing = Counter(), defaultdict(lambda: [[], 0, ""])
        for q in bank:
            pid = str(q.get("paper_id") or q.get("paperId"))
            number = int(re.search(r"\d+", str(q.get("question_number") or q.get("question_no") or q.get("source_question_number") or re.search(r"(\d+)$", q["id"])[1]))[0])
            issues = []
            if q.get("review_flag") is True:
                r = flag_reason(q)
                issues.append({"type": "review_flag", "reason": r, "needs": ACTION[r]})
            m = mapping(q)
            if m != "confirmed":
                issues.append({"type": "syllabus_unit", "state": m, "unit": q.get("unit_id") or q.get("unit_number"),
                               "needs": {"content_reviewed": "Subject expert confirms", "provisional": "Someone reads the question against the official unit list",
                                         "pending": "Choose a unit", "outside": "Decide: keep as extra practice or not"}[m]})
            if q["id"] in text and pid not in seen and q["id"] not in seen_ids:
                issues.append({"type": "text_not_machine_matched", "class": text[q["id"]][0], "stem_read_percent": round(text[q["id"]][1]), "needs": "Compare with the printed paper by eye"})
            bilingual = ("Gujarati" in s["medium"] and s["medium"] != "Gujarati") or pid in printed
            # Hindu Studies December 2024: the notes record an English-medium paper and the 2024 official bulletin. November 2023: seen in the official PDF on 29 December 2026, no question is printed in Gujarati.
            english_only = pid in ("hindu_studies_dec24", "hindu_studies_nov23")
            if bilingual and not english_only and not (str(q.get("question_gu") or "").strip() and not (s["medium"] == "English" and not re.search("[\u0a80-\u0aff]", q["question_gu"]))):
                missing[pid][0].append(number)
                missing[pid][2] = q.get("exam") or q.get("exam_session") or pid
                issues.append({"type": "gujarati_text_missing", "needs": "Official bilingual paper"})
            if bilingual:
                missing[pid][1] += 1
            if q.get("source_verified") is not True:
                issues.append({"type": "text_not_proofread_by_eye", "needs": "Compare with the printed paper by eye"})
            for i in issues:
                count[i["type"] + (":" + (i.get("reason") or i.get("state") or i.get("class")) if i.get("reason") or i.get("state") or i.get("class") else "")] += 1
            if issues or corrected[q["id"]]:
                rows.append({"id": q["id"], "code": s["code"], "paper": pid, "q": number, "text_corrections": corrected[q["id"]], "open": issues})
        summary[s["code"]] = {"subject": s["name_en"], "questions": len(bank), "without_open_items": len(bank) - sum(r["code"] == s["code"] and bool(r["open"]) for r in rows), "open": dict(sorted(count.items()))}
        for pid, (numbers, size, exam) in missing.items():
            if numbers:
                gujarati.append({"code": s["code"], "subject": s["name_en"], "paper": pid, "exam": exam, "missing": len(numbers), "questions_in_paper": size,
                                 "question_numbers": runs(numbers), "official_paper": urls.get(pid, ""),
                                 "current_status": "English shown in Gujarati mode" if s["medium"] == "English" else "English shown, with a notice in Gujarati mode"})
    with open(OUT / "completion_ledger.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    total = Counter()
    for s in summary.values():
        total.update(s["open"])
    (OUT / "completion_summary.json").write_text(json.dumps({"questions": sum(s["questions"] for s in summary.values()), "without_open_items": sum(s["without_open_items"] for s in summary.values()), "open": dict(sorted(total.items())), "subjects": summary}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (OUT / "gujarati_missing_sources.json").write_text(json.dumps({"questions": sum(g["missing"] for g in gujarati), "papers": gujarati}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(rows), "ledger lines;", dict(sorted(total.items())), "Gujarati", sum(g["missing"] for g in gujarati), "in", len(gujarati), "papers")


if __name__ == "__main__":
    main()
