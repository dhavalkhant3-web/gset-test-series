#!/usr/bin/env python3
"""Rebuild the subject matrix and JSON status from the banks and reports/official_source_check.json."""
import csv, json, re, subprocess
from collections import defaultdict
from pathlib import Path

from mapping_state import mapping

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "assets/subjects"
load = lambda p: json.loads(p.read_text(encoding="utf-8"))


checks = defaultdict(list)
for p in load(ROOT / "reports/official_source_check.json")["papers"]:
    checks[p["code"]].append(p)
OWNER = {c: o["answers_matching"] for c, o in load(ROOT / "reports/audit/owner_supplied_banks.json").items()}
rows, total = [], defaultdict(int)
for s in load(S / "subjects.json")["subjects"]:
    f = S / s["id"] / "questions.json"
    row = {"code": s["code"], "subject": s["name_en"], "medium": s["medium"]}
    if not f.exists():
        row.update(status="BLOCKED: official papers and keys needed", total=0)
        rows.append(row)
        continue
    bank = load(f) + (load(S / s["id"] / "questions_sep16_p2.json") if s["code"] == "03" else [])
    c = checks[s["code"]]
    units = [mapping(q) for q in bank]
    flagged = sum(q.get("review_flag") is True for q in bank)
    bilingual = ("Gujarati" in s["medium"] and s["medium"] != "Gujarati") or (bool(c) and all(p.get("gujarati_printed") for p in c))
    has_gu = lambda q: any("\u0a80" <= ch <= "\u0aff" for ch in str(q.get("question_gu") or "")) if s["medium"] == "English" else bool(str(q.get("question_gu") or "").strip())
    row.update(
        papers=len({q.get("paper_id") or q.get("paperId") for q in bank}), total=len(bank), active=len(bank) - flagged, review_only=flagged,
        source_marked_verified=sum(q.get("source_verified") is True for q in bank),
        text_machine_matched=sum(p.get("text_matched", 0) for p in c) if any("text_matched" in p for p in c) else "not compared",
        official_key_matched=sum(p["answers_matching"] for p in c) or OWNER.get(s["code"], 0), no_official_key=len(bank) - sum(p["answers_in_official_key"] for p in c) if c else 0, key_not_rechecked=0 if c or s["code"] in OWNER else len(bank),
        not_evaluated=sum((q.get("answer") or "Z") in "ZX" for q in bank),
        options_incomplete=sum(not any(isinstance(q.get(k), list) and len(q[k]) in (2, 4) and all(str(o or "").strip() for o in q[k]) for k in ("options_en", "options_gu")) for q in bank),
        mapping_confirmed=units.count("confirmed"), mapping_content_reviewed=units.count("content_reviewed"), mapping_provisional=units.count("provisional"), mapping_pending=units.count("pending"), mapping_outside_syllabus=units.count("outside"),
        gujarati_text_missing=sum(not has_gu(q) and (q.get("paper_id") or q.get("paperId")) not in ("hindu_studies_dec24", "hindu_studies_nov23") for q in bank) if bilingual else "n/a")
    row["status"] = "DONE" if row["review_only"] == 0 and row["mapping_content_reviewed"] + row["mapping_provisional"] + row["mapping_pending"] + row["key_not_rechecked"] == 0 and row["source_marked_verified"] == len(bank) and not (bilingual and row["gujarati_text_missing"]) else "REVIEW_REQUIRED"
    rows.append(row)
    for k, v in row.items():
        if isinstance(v, int):
            total[k] += v
fields = ["code", "subject", "medium", "status", "papers", "total", "active", "review_only", "source_marked_verified", "text_machine_matched", "official_key_matched",
          "key_not_rechecked", "no_official_key", "not_evaluated", "options_incomplete", "mapping_confirmed", "mapping_content_reviewed", "mapping_provisional", "mapping_pending", "mapping_outside_syllabus", "gujarati_text_missing"]
with open(ROOT / "reports/subject_verification_matrix.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fields)
    w.writeheader()
    w.writerows(rows)
    w.writerow({"subject": "TOTAL", **{k: v for k, v in total.items() if k in fields}})
sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
path = ROOT / "reports/final_execution_status.json"
old = load(path) if path.exists() else {}
old.update(data_commit=sha, subjects_with_banks=sum(r["total"] > 0 for r in rows), totals=dict(total), subjects=rows)
path.write_text(json.dumps(old, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(dict(total)))
