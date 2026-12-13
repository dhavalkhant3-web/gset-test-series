"""
Export the Workbench results straight into the GSET Test Series app format
(assets/subjects/<subject_id>/questions.json, papers.json, subject_metadata.json, figures/).

  python gset_export_app.py --data <workbench data folder> [--out app_export]
                            [--repo <gset-test-series folder>] [--apply] [--include-review]

* Paper-II -> questions.json; Paper-III -> questions_paper_iii_archive.json (+ papers in papers.json).
* --repo: sessions the repository ALREADY has for a subject are kept as they are and NOT exported again
  (completed work is never redone); only new sessions are added to the existing records.
* --apply: write the result into the repository folder (replaced files are backed up first to
  ../gset_app_backups/<repo>_<time>/ next to the repository), add new figure folders to pubspec.yaml, update counts in subjects.json.
  Commit / push yourself afterwards (e.g. GitHub Desktop).
* Default export = VERIFIED records only. --include-review adds the others with review_flag=true,
  answer 'Z' when no official answer exists (the app does not score 'Z').
* source_verified=true only for records whose text came from the PDF's own text layer. Records read by OCR
  (scans) are verified against the official key by two agreeing OCR readings and carry the printed question
  as image_asset; their source_verified stays false (pass --ocr-as-verified to change that).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# subject code -> app subject id (assets/subjects/subjects.json of the app)
APP_IDS = {"01": "mathematical_sciences", "02": "physical_sciences", "03": "chemical_sciences", "04": "life_sciences",
           "05": "hindi", "06": "gujarati", "07": "sanskrit", "08": "history", "09": "sociology", "10": "economics",
           "11": "political_science", "12": "english", "13": "education", "14": "psychology",
           "15": "library_information_science", "16": "law", "17": "commerce", "18": "management",
           "19": "computer_science_applications", "20": "earth_sciences", "21": "physical_education",
           "22": "philosophy", "23": "home_science", "24": "geography", "25": "social_work",
           "26": "environmental_sciences", "27": "forensic_science", "28": "hindu_studies",
           "29": "indian_knowledge_system", "30": "music", "31": "performing_art_dance_drama_theatre",
           "32": "public_administration", "33": "visual_art", "34": "indian_culture", "35": "yoga",
           "36": "statistics"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
_GUJ = re.compile(r"[઀-૿]")
_DEVA = re.compile(r"[ऀ-ॿ]")
_LAT = re.compile(r"[A-Za-z]")


def _script(t: str) -> str:
    g, d, l = len(_GUJ.findall(t or "")), len(_DEVA.findall(t or "")), len(_LAT.findall(t or ""))
    return "gu" if g > max(d, l) else "hi" if d > max(g, l) else "en"


def _lang(medium: str) -> str:
    return {"Hindi": "hi", "Gujarati": "gu", "Sanskrit": "sa"}.get(medium, "en+gu" if "Gujarati" in medium else "en")


def _split_bilingual(text: str) -> tuple:
    """'English line\\nગુજરાતી લીટી' -> (english, gujarati); an option 'eng / ગુજ' -> (eng, ગુજ)."""
    text = text or ""
    if " / " in text and "\n" not in text:
        a, b = text.split(" / ", 1)
        if _script(b) == "gu" and _script(a) != "gu":
            return a.strip(), b.strip()
    en = [ln for ln in text.splitlines() if _script(ln) != "gu"]
    gu = [ln for ln in text.splitlines() if _script(ln) == "gu"]
    return " ".join(en).strip() or text.strip(), " ".join(gu).strip() or text.strip()


def _session_key(session: str):
    m = re.match(r"([A-Za-z]+)\s+(\d{4})", session or "")
    return (int(m.group(2)), MONTHS.index(m.group(1).title()) + 1) if m and m.group(1).title() in MONTHS else None


def _repo_sessions(papers: list) -> set:
    """(year, month or None, paper) the app repository already has."""
    out = set()
    for p in papers:
        pid = str(p.get("paper_id", "")).lower()
        txt = f"{p.get('exam', '')} {pid}"
        year = None
        m = re.search(r"(19|20)\d{2}", txt)
        if m:
            year = int(m.group(0))
        else:
            m2 = re.search(r"_([a-z]{3,4})(\d{2})(?:_|$)", pid)
            if m2:
                year = 2000 + int(m2.group(2))
        month = None
        for i, mo in enumerate(MONTHS, 1):
            if re.search(rf"\b{mo[:3].lower()}", txt.lower()) or re.search(rf"_{mo[:3].lower()}t?\d", pid):
                month = i
        paper = "Paper-III" if re.search(r"p3|paper[-_ ]?iii", txt.lower()) else "Paper-II"
        if year:
            out.add((year, month, paper))
    return out


def _already(repo_sessions: set, key, paper: str) -> bool:
    if not key:
        return False
    y, m = key
    return (y, m, paper) in repo_sessions or (y, None, paper) in repo_sessions


WORKBENCH_SOURCE = "GSET Workbench automatic processing"


def build(data: Path, include_review: bool, ocr_as_verified: bool, repo: Path = None,
          with_images: bool = False, refresh: bool = False) -> dict:
    import workbench_core as core
    from subject_catalog import BY_CODE
    wb = core.Workbench(data)
    wb.migrate()
    with wb.connect() as c:
        codes = sorted({r[0] for r in c.execute(
            "SELECT DISTINCT p.subject_code FROM papers p JOIN questions q ON q.paper_id=p.id "
            "WHERE p.merged_into IS NULL AND COALESCE(p.archived,0)=0") if r[0] in APP_IDS})
    result = {}
    for code in codes:
        sid, info = APP_IDS[code], BY_CODE.get(code, {})
        medium = info.get("medium", "English")
        name = info.get("name", sid)
        tag = re.sub(r"[^A-Z]", "", name.upper())[:4] + code
        repo_dir = (repo / "assets" / "subjects" / sid) if repo else None
        repo_papers, repo_q, repo_p3 = [], [], []
        if repo_dir and (repo_dir / "papers.json").exists():
            pj = json.loads((repo_dir / "papers.json").read_text(encoding="utf-8"))
            repo_papers = pj["papers"] if isinstance(pj, dict) else pj
        if repo_dir and (repo_dir / "questions.json").exists():
            qj = json.loads((repo_dir / "questions.json").read_text(encoding="utf-8"))
            repo_q = qj if isinstance(qj, list) else next((v for v in qj.values() if isinstance(v, list)), [])
        if repo_dir and (repo_dir / "questions_paper_iii_archive.json").exists():
            repo_p3 = json.loads((repo_dir / "questions_paper_iii_archive.json").read_text(encoding="utf-8"))
        have = _repo_sessions(repo_papers)
        units = _trusted_units(c_units(wb, code))
        unit_no = {u["name"]: u["number"] for u in units}
        reviewed = reviewed_mappings(code, units)
        reviewed_tip = reviewed_tips(code)
        reviewed_q = reviewed_questions(code)
        import gset_text_review
        page_text = gset_text_review.reviewed_text(code, REVIEWED_DIR.parent / "reviewed_text")
        # V1.14.23: the second-language page readings (<code>_gu_readings.txt) are applied by id automatically
        page_text = gset_text_review.with_readings(page_text, code, tag, REVIEWED_DIR.parent / "reviewed_text")
        # V1.14.8 --refresh: sessions this workbench wrote earlier are written again (better text, syllabus units,
        # withdrawn answers reach the app). Sessions from anywhere else are never touched, and a workbench session
        # is replaced only when this export has it again - never deleted.
        owned = {str(p.get("paper_id")) for p in repo_papers if str(p.get("source", "")).startswith(WORKBENCH_SOURCE)}
        # V1.14.16: workbench sessions that this run does not export again still get the reviewed units and tips
        if refresh:
            for x in list(repo_q) + (repo_p3 if isinstance(repo_p3, list) else []):
                if str(x.get("paper_id")) in owned and isinstance(x.get("id"), str):
                    x["tip_en"] = clean_tip(x.get("tip_en") or "", not x.get("review_flag"))
                    x["tip_gu"] = clean_tip(x.get("tip_gu") or "", not x.get("review_flag"))
                    _apply_reviewed(x, reviewed, units)
                    _apply_page_text(x, page_text.get(x["id"]))
                    if x.get("unit_mapping_status") != "reviewed" and x.get("unit_id") and \
                            x.get("unit") not in unit_no:
                        x.update({"unit_id": "", "unit": ""})
                    _finish_tip(x, reviewed_tip.get(x["id"]))
        new_q = {"Paper-II": [], "Paper-III": []}
        new_papers, figures, skipped, refreshed, held = [], [], [], [], []
        for pt in ("Paper-II", "Paper-III"):
            doc = wb.export_paper(code, pt, include_review=True)
            by_session = defaultdict(list)
            for q in doc["questions"]:
                by_session[q["exam_session"]].append(q)
            for session, items in sorted(by_session.items(), key=lambda kv: _session_key(kv[0]) or (0, 0)):
                key = _session_key(session)
                mon = (session.split()[0][:3]).lower()
                yy = session.split()[-1][-2:]
                paper_id = f"{sid}_{mon}{yy}" + ("_p3" if pt == "Paper-III" else "")
                replace = refresh and paper_id in owned
                if _already(have, key, pt) and not replace:
                    skipped.append(f"{session} {pt}")
                    continue
                exported = []
                for it in sorted(items, key=lambda x: int(x["question_no"])):
                    verified = it["verification_status"] == "VERIFIED"
                    if not verified and not include_review:
                        continue
                    media = it.get("media") or {}
                    ocr = media.get("text_source") == "OCR_CONSENSUS"
                    if "Gujarati" in medium and medium != "Gujarati":
                        q_en, q_gu = _split_bilingual(it["question"])
                        opts = [_split_bilingual(it["options"][k]) for k in "ABCD"]
                        o_en, o_gu = [a for a, _b in opts], [b for _a, b in opts]
                    else:
                        q_en = q_gu = it["question"]
                        o_en = o_gu = [it["options"][k] for k in "ABCD"]
                    status = (it["answer_source"] or {}).get("status")
                    ans = it["official_answer"] if it["official_answer"] in ("A", "B", "C", "D") else "Z"
                    if status == "DELETED_OR_BONUS":
                        ans = "Z"
                    # V1.14.6: a picture of the printed question repeats the text (and some crops were incomplete):
                    # only a real figure of the question is exported; the question picture only with --with-images
                    img = ""
                    if with_images and media.get("display") == "image" and media.get("question_image"):
                        img = media["question_image"]
                    elif media.get("figures"):
                        img = media["figures"][0]
                    image_asset = ""
                    if img:
                        fname = Path(img).name
                        figures.append(fname)
                        image_asset = f"assets/subjects/{sid}/figures/{fname}"
                    sv = verified and (not ocr or ocr_as_verified)
                    tip = clean_tip(it.get("tip") or "", verified)
                    tip_lang = _script(tip)
                    rec = {
                        "id": f"GSET-{tag}-{session.split()[0][:3].upper()}{session.split()[-1]}"
                              + ("-P3" if pt == "Paper-III" else "") + f"-Q{int(it['question_no']):03d}",
                        "paper_id": paper_id, "paperId": paper_id, "paper_type": pt,
                        "question_no": int(it["question_no"]),
                        "question_en": q_en, "question_gu": q_gu, "options_en": o_en, "options_gu": o_gu,
                        "answer": ans, "official_answer": ans, "topic": it.get("syllabus_unit") or "",
                        "difficulty": "", "passage_en": "", "passage_gu": "", "explanation_en": "", "explanation_gu": "",
                        "tip_en": tip if tip_lang == "en" else "", "tip_gu": tip if tip_lang in ("gu", "hi") else "",
                        "source_verified": bool(sv),
                        "review_flag": not verified,
                        "review_note": "" if verified and not ocr else
                        ("Text read by OCR from the scanned paper (two agreeing readings); the image shows the "
                         "printed question." if verified else "; ".join(it.get("review_reasons") or [])),
                        "question_type": "single_choice",
                        "answer_source": "Official final answer key ({}{}){}".format(
                            (it["answer_source"] or {}).get("file") or "",
                            f" p.{(it['answer_source'] or {}).get('page')}" if (it["answer_source"] or {}).get("page") else "",
                            "" if ans != "Z" or status == "DELETED_OR_BONUS" else " - no official answer"),
                        "source_exam": "Gujarat State Eligibility Test (GSET)",
                        "source_pdf": (it.get("source") or {}).get("file") or "",
                        "source_pdf_page": (it.get("source") or {}).get("page"),
                        "has_figure": bool(media.get("figures")), "image_asset": image_asset,
                        "verification_status": ("auto_verified_ocr_consensus" if ocr else "auto_verified_text_layer")
                        if verified else "review_required",
                        "syllabus_unit": it.get("syllabus_unit") or "",
                        "unit_mapping_status": "auto_mapped_provisional" if it.get("syllabus_unit") else "unmapped",
                        # V1.14.14: the app's unit-wise test reads unit_id / unit
                        "unit_id": f"unit_{unit_no[it['syllabus_unit']]}" if it.get("syllabus_unit") in unit_no else "",
                        "unit": it.get("syllabus_unit") if it.get("syllabus_unit") in unit_no else "",
                        "language": _lang(medium),
                    }
                    _apply_reviewed(rec, reviewed, units)
                    _finish_tip(rec, reviewed_tip.get(rec["id"]))
                    exported.append(rec)
                exported = merge_reviewed_questions(exported, reviewed_q.get(paper_id) or {}, reviewed, units)
                for x in exported:
                    _apply_page_text(x, page_text.get(x["id"]), reviewed_tip.get(x["id"]))
                if two_language_by_review(medium):
                    # V1.14.22: two-language subject - a question goes into the app only with the second language
                    # read from the official page (GU line of the review); the rest waits for the review
                    waiting = [x for x in exported if not _has_second_language(page_text.get(x["id"]))]
                    held.extend(x["id"] for x in waiting)
                    if not include_review:
                        exported = [x for x in exported if _has_second_language(page_text.get(x["id"]))]
                if not exported:
                    continue
                if replace:
                    refreshed.append(f"{session} {pt}")
                    repo_papers = [x for x in repo_papers if str(x.get("paper_id")) != paper_id]
                    repo_q = [x for x in repo_q if str(x.get("paper_id")) != paper_id]
                    if isinstance(repo_p3, list):
                        repo_p3 = [x for x in repo_p3 if str(x.get("paper_id")) != paper_id]
                new_q[pt].extend(exported)
                nmax = max(int(x["question_no"]) for x in exported)   # V1.14.6: not review records (bad OCR numbers)
                new_papers.append({
                    "paper_id": paper_id, "exam": session, "year": session.split()[-1], "subject_code": code,
                    "paper_type": pt, "question_count": nmax, "marks": 2 * nmax,
                    "question_paper_pdf": next((x["source"]["file"] for x in items if (x.get("source") or {}).get("file")), ""),
                    "answer_key_pdf": next(((x["answer_source"] or {}).get("file") for x in items
                                            if (x["answer_source"] or {}).get("file")), ""),
                    "questions_loaded": len(exported), "questions_loaded_count": len(exported),
                    "answer_key_verified": True,
                    "question_source_verified": all(x["source_verified"] for x in exported),
                    "source_verified": all(x["source_verified"] for x in exported) and len(exported) == nmax,
                    "status": ("auto_verified" if len(exported) == nmax else "auto_verified_partial")
                    if all(not x["review_flag"] for x in exported) else "partially_verified",
                    "review_count": sum(1 for x in exported if x["review_flag"]),
                    "source": "GSET Workbench automatic processing (official question paper + official final key)"})
        # V1.14.17: a checked reading also fills a workbench session that this run does not export again (for
        # example a paper processed on another computer); questions already there are kept, only missing ones join
        if refresh:
            done = {p["paper_id"] for p in new_papers}
            for pid, rv in reviewed_q.items():
                pool = repo_p3 if pid.endswith("_p3") else repo_q
                if pid in done or pid not in owned or not isinstance(pool, list):
                    continue
                cur = [x for x in pool if str(x.get("paper_id")) == pid]
                merged = merge_reviewed_questions(cur, rv, reviewed, units)
                if len(merged) == len(cur):
                    continue
                pool[:] = [x for x in pool if str(x.get("paper_id")) != pid] + merged
                refreshed.append(f"{pid} (+{len(merged) - len(cur)} checked readings)")
                for p in repo_papers:
                    if str(p.get("paper_id")) == pid:
                        p["questions_loaded"] = p["questions_loaded_count"] = len(merged)
        if not (new_q["Paper-II"] or new_q["Paper-III"]):
            result[code] = {"sid": sid, "skipped_sessions": skipped, "new": 0}
            continue
        papers_doc = {"schema_version": 1, "subject_id": sid, "subject_code": code, "name_en": name, "medium": medium,
                      "paper_pattern": {"questions": 100, "marks": 200, "duration_minutes": 120},
                      "papers": repo_papers + new_papers}
        questions = repo_q + new_q["Paper-II"]
        p3 = (repo_p3 if isinstance(repo_p3, list) else []) + new_q["Paper-III"]
        meta = {"subjectName": name, "subjectCode": code,
                "status": "AUTO_EXPORTED_BY_WORKBENCH",
                "papers_loaded": len({x["paper_id"] for x in questions}),
                "questions_loaded": len(questions),
                "paper_iii_archive_questions": len(p3),
                "review_flagged": sum(1 for x in questions + p3 if x.get("review_flag")),
                "text_source_verified": sum(1 for x in questions + p3 if x.get("source_verified")),
                "kept_from_repository": {"questions": len(repo_q), "paper_iii": len(repo_p3) if isinstance(repo_p3, list) else 0},
                "added_by_workbench": {"Paper-II": len(new_q["Paper-II"]), "Paper-III": len(new_q["Paper-III"])},
                "sessions_already_in_repository_not_exported": skipped,
                "workbench_sessions_refreshed": refreshed,
                "waiting_for_second_language_review": len(held),
                "generated_by": f"GSET Workbench {core.APP_VERSION}",
                "generated_at": _dt.datetime.now().isoformat(timespec="seconds")}
        result[code] = {"sid": sid, "questions": questions, "p3": p3, "papers": papers_doc, "meta": meta,
                        "syllabus_units": {"code": code, "name_en": name, "units": units,
                                           "source": "official syllabus PDF, read by the GSET Workbench"}
                        if units else None,
                        "figures": sorted(set(figures)), "skipped_sessions": skipped,
                        "new": len(new_q["Paper-II"]) + len(new_q["Paper-III"])}
    return result


REVIEWED_DIR = Path(__file__).resolve().parent / "reviewed_mappings"


def reviewed_mappings(code: str, units: list) -> dict:
    """V1.14.16: question -> syllabus unit decided by a person (or a reviewed reading of every question),
    kept in reviewed_mappings/<subject code>.json as {"mappings": {"<app question id>": <unit number>}}.
    Works for every subject. It is used only when the subject's official units were read completely, and an
    entry naming a unit number that the official syllabus does not have is ignored."""
    f = REVIEWED_DIR / f"{code}.json"
    if not units or not f.exists():
        return {}
    numbers = {u["number"] for u in units}
    raw = json.loads(f.read_text(encoding="utf-8")).get("mappings") or {}
    return {k: int(v) for k, v in raw.items() if str(v).isdigit() and int(v) in numbers}


def _apply_reviewed(rec: dict, reviewed: dict, units: list) -> None:
    n = reviewed.get(rec["id"])
    if not n:
        return
    name = next(u["name"] for u in units if u["number"] == n)
    rec.update({"unit_id": f"unit_{n}", "unit": name, "syllabus_unit": name, "topic": name,
                "unit_mapping_status": "reviewed"})


_PRELIM = "PRELIMINARY (verify against the source page): "
_AREA = re.compile(r"\s*Syllabus (?:area|unit)(?: \(provisional\))?:[^.]*\.?")


def clean_tip(tip: str, verified: bool) -> str:
    """V1.14.16: the generated hint without its syllabus-area sentence (the unit is added later from the final
    mapping, so a provisional guess never reaches the app) and without the PRELIMINARY mark once the question
    itself is verified."""
    if verified and tip.startswith(_PRELIM):
        tip = tip[len(_PRELIM):]
    return _AREA.sub("", tip).strip()


def reviewed_tips(code: str) -> dict:
    """V1.14.16: tips written for a subject's questions, reviewed_tips/<code>.json {"tips": {id: {"en":..,"gu":..}}}."""
    f = REVIEWED_DIR.parent / "reviewed_tips" / f"{code}.json"
    if not f.exists():
        return {}
    return json.loads(f.read_text(encoding="utf-8")).get("tips") or {}


def _finish_tip(rec: dict, written) -> None:
    """V1.14.16: a written tip replaces the generated one; the final unit is named when it is reviewed or
    trusted; a Gujarati-mode reader sees the English tip rather than an empty line."""
    if isinstance(written, dict) and (written.get("en") or written.get("gu")):
        rec["tip_en"], rec["tip_gu"] = written.get("en") or "", written.get("gu") or ""
    elif rec.get("unit") and rec["tip_en"]:
        rec["tip_en"] = _AREA.sub("", rec["tip_en"]).strip()
        rec["tip_en"] = f"{rec['tip_en']} Syllabus unit: {rec['unit']}."
    if not rec["tip_gu"] or rec["tip_gu"] == _AREA.sub("", rec["tip_en"]).strip():
        rec["tip_gu"] = rec["tip_en"]
    if not rec["tip_en"]:
        rec["tip_en"] = rec["tip_gu"]


def reviewed_questions(code: str) -> dict:
    """V1.14.16: questions read again from the official paper (an outside or second reading) that
    gset_check_transcription.py ACCEPTED: same number in the official paper, recognisably the same question,
    and the same answer as the official key. reviewed_questions/<code>.json = that tool's accepted list.
    Returns {paper_id: {id: record}}; a record without an official-key answer A-D or four options is ignored."""
    f = REVIEWED_DIR.parent / "reviewed_questions" / f"{code}.json"
    if not f.exists():
        return {}
    out = defaultdict(dict)
    for r in json.loads(f.read_text(encoding="utf-8")):
        opts = r.get("options_en") or []
        if (r.get("answer") in ("A", "B", "C", "D") and (r.get("question_en") or "").strip() and len(opts) == 4
                and all(str(o).strip() for o in opts)
                and (r.get("answer_source") or {}).get("status") == "OFFICIAL_KEY"):
            out[r["paper_id"]][r["id"]] = r
    return out


def _reviewed_record(r: dict) -> dict:
    import tip_generator as tips
    t = tips.generate_tip({"question": r["question_en"], **{f"option_{k}": o for k, o in
                                                              zip("abcd", r["options_en"])}})
    tip = clean_tip(t.get("tip") or "", True)
    src = r.get("answer_source") or {}
    return {
        "id": r["id"], "paper_id": r["paper_id"], "paperId": r["paper_id"], "paper_type": r["paper_type"],
        "question_no": int(r["question_no"]), "question_en": r["question_en"],
        "question_gu": r.get("question_gu") or r["question_en"], "options_en": list(r["options_en"]),
        "options_gu": list(r.get("options_gu") or r["options_en"]), "answer": r["answer"],
        "official_answer": r["answer"], "topic": "", "difficulty": "", "passage_en": "", "passage_gu": "",
        "explanation_en": "", "explanation_gu": "", "tip_en": tip, "tip_gu": "", "source_verified": True,
        "review_flag": False, "review_note": "", "question_type": "single_choice",
        "answer_source": f"Official final answer key ({src.get('file') or ''})",
        "source_exam": "Gujarat State Eligibility Test (GSET)", "source_pdf": r.get("source_pdf") or "",
        "source_pdf_page": r.get("source_pdf_page"), "has_figure": False, "image_asset": "",
        "verification_status": "verified_second_reading", "syllabus_unit": "", "unit_mapping_status": "unmapped",
        "unit_id": "", "unit": "", "language": "en",
    }


def two_language_by_review(medium: str) -> bool:
    import workbench_core as core
    return bool(core.SECOND_LANGUAGE_FROM_REVIEW and medium and "&" in medium)


def _has_second_language(e) -> bool:
    return bool(e and e.get("status") in ("match", "corrected", "gu_only") and str(e.get("question_gu") or "").strip()
                and len(e.get("options_gu") or []) == 4 and all(str(o).strip() for o in e["options_gu"]))


def _apply_page_text(rec: dict, e, written=None) -> None:
    """V1.14.18: reviewed_text/<code>.json (gset_text_review.py): the question's text was compared with the
    official page by eye. match / corrected -> that text, source_verified true; exception or nothing -> unchanged."""
    if e and e.get("status") == "gu_only" and _has_second_language(e) and not rec.get("has_figure"):
        # V1.14.22: only the second language was read from the page; the English text stays as the automation
        # checked it (two agreeing readings + official key)
        rec["question_gu"], rec["options_gu"] = e["question_gu"], list(e["options_gu"])
        return
    if not e or e.get("status") not in ("match", "corrected") or rec.get("has_figure"):
        return
    changed = e["question_en"] != rec.get("question_en") or list(e["options_en"]) != list(rec.get("options_en") or [])
    if (rec.get("question_gu") or "") in ("", rec.get("question_en")):
        rec["question_gu"] = e["question_en"]
    if list(rec.get("options_gu") or []) in ([], list(rec.get("options_en") or [])):
        rec["options_gu"] = list(e["options_en"])
    if _has_second_language(e):
        # V1.14.22: the second language as printed on the official page, read in the review
        rec["question_gu"], rec["options_gu"] = e["question_gu"], list(e["options_gu"])
    rec.update({"question_en": e["question_en"], "options_en": list(e["options_en"]), "source_verified": True,
                "verification_status": "verified_page_match", "review_note": ""})
    if changed:   # the tip was written from the old OCR text
        import tip_generator as tips
        t = tips.generate_tip({"question": e["question_en"], **{f"option_{k}": o for k, o in
                                                                  zip("abcd", e["options_en"])}})
        tip = clean_tip(t.get("tip") or "", True)
        if tip:
            rec["tip_en"] = tip
            rec["tip_gu"] = ""
            _finish_tip(rec, written)


def merge_reviewed_questions(exported: list, rv: dict, reviewed_units: dict, units: list) -> list:
    """V1.14.16: a checked second reading fills the questions the automatic run could not verify, and replaces
    the OCR text of a verified question when both give the same official answer (cleaner text)."""
    if not rv:
        return exported
    by_id = {r["id"]: r for r in exported}
    for rid, r in rv.items():
        cur = by_id.get(rid)
        if cur is None:
            rec = _reviewed_record(r)
            _apply_reviewed(rec, reviewed_units, units)
            _finish_tip(rec, None)
            by_id[rid] = rec
        elif cur.get("answer") == r["answer"] and not cur.get("has_figure"):
            cur.update({"question_en": r["question_en"], "question_gu": r.get("question_gu") or r["question_en"],
                        "options_en": list(r["options_en"]), "options_gu": list(r.get("options_gu") or r["options_en"]),
                        "review_note": ""})
    return sorted(by_id.values(), key=lambda x: x["question_no"])


def c_units(wb, code) -> list:
    with wb.connect() as c:
        return [dict(r) for r in c.execute(
            """SELECT u.unit_no, u.unit_name, u.description FROM syllabus_units u LEFT JOIN papers p
               ON p.id=u.paper_id WHERE COALESCE(u.subject_code, p.subject_code)=?""", (code,))]


def _trusted_units(rows: list) -> list:
    """V1.14.14: the subject's official syllabus units for the app, only when they were read completely
    (the same check that allows automatic mapping)."""
    import autonomous
    if not rows or not autonomous.syllabus_units_trustworthy(rows)[0]:
        return []
    out = [{"id": f"unit_{autonomous._unit_number(r['unit_no'])}", "number": autonomous._unit_number(r["unit_no"]),
            "name": r["unit_name"]} for r in rows]
    return sorted(out, key=lambda u: u["number"])


def write(result: dict, data: Path, out: Path) -> list:
    lines = []
    for code, r in result.items():
        if not r.get("new"):
            continue
        d = out / "assets" / "subjects" / r["sid"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "questions.json").write_text(json.dumps(r["questions"], ensure_ascii=False, indent=1), encoding="utf-8")
        (d / "papers.json").write_text(json.dumps(r["papers"], ensure_ascii=False, indent=1), encoding="utf-8")
        (d / "subject_metadata.json").write_text(json.dumps(r["meta"], ensure_ascii=False, indent=1), encoding="utf-8")
        if r.get("syllabus_units"):
            (out / f"syllabus_units_{r['sid']}.json").write_text(json.dumps(r["syllabus_units"], ensure_ascii=False,
                                                                     indent=1), encoding="utf-8")
        if r["p3"]:
            (d / "questions_paper_iii_archive.json").write_text(json.dumps(r["p3"], ensure_ascii=False, indent=1),
                                                                encoding="utf-8")
        if r["figures"]:
            (d / "figures").mkdir(exist_ok=True)
            for f in r["figures"]:
                src = data / "figures" / f
                if src.exists():
                    shutil.copy2(src, d / "figures" / f)
        lines.append(f"    - assets/subjects/{r['sid']}/")
        if r["figures"]:
            lines.append(f"    - assets/subjects/{r['sid']}/figures/")
    (out / "pubspec_assets_to_add.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


def apply_to_repo(result: dict, out: Path, repo: Path, pub_lines: list) -> Path:
    stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    # V1.14.15: backups go NEXT TO the repository, not inside it (inside, GitHub Desktop listed them as changes
    # and a later run could be pointed at a backup folder by mistake)
    backup = repo.parent / "gset_app_backups" / f"{repo.name}_{stamp}"
    for code, r in result.items():
        if not r.get("new"):
            continue
        src = out / "assets" / "subjects" / r["sid"]
        dst = repo / "assets" / "subjects" / r["sid"]
        for f in src.rglob("*"):
            if f.is_file():
                target = dst / f.relative_to(src)
                if target.exists():
                    b = backup / target.relative_to(repo)
                    b.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(target, b)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, target)
    # pubspec.yaml: add the asset folders that are not listed yet
    pub = repo / "pubspec.yaml"
    if pub.exists():
        text = pub.read_text(encoding="utf-8")
        missing = [ln for ln in pub_lines if ln.strip() not in text]
        if missing:
            (backup).mkdir(parents=True, exist_ok=True)
            shutil.copy2(pub, backup / "pubspec.yaml")
            text = re.sub(r"(\n\s*assets:\s*\n)", lambda m: m.group(1) + "\n".join(missing) + "\n", text, count=1)
            pub.write_text(text, encoding="utf-8")
    # V1.14.14: syllabus_units.json - a subject's units are added when the app has none for it yet; units
    # already in the app (written by people) are never changed
    su = repo / "assets" / "subjects" / "syllabus_units.json"
    if su.exists():
        doc = json.loads(su.read_text(encoding="utf-8"))
        subs = doc.setdefault("subjects", {})
        add = {r["sid"]: r["syllabus_units"] for r in result.values()
               if r.get("new") and r.get("syllabus_units") and not (subs.get(r["sid"]) or {}).get("units")}
        if add:
            backup.mkdir(parents=True, exist_ok=True)
            shutil.copy2(su, backup / "syllabus_units.json")
            subs.update(add)
            su.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    # subjects.json counts
    sj = repo / "assets" / "subjects" / "subjects.json"
    if sj.exists():
        doc = json.loads(sj.read_text(encoding="utf-8"))
        backup.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sj, backup / "subjects.json")
        for s in doc.get("subjects", []):
            r = result.get(s.get("code"))
            if r and r.get("new"):
                s["papers_loaded"] = r["meta"]["papers_loaded"]
                s["questions_loaded"] = r["meta"]["questions_loaded"]
                # V1.14.18: the subject counts as source-verified only when every question's text was matched
                s["source_verified"] = r["meta"]["text_source_verified"] == (
                    r["meta"]["questions_loaded"] + r["meta"]["paper_iii_archive_questions"])
                s["data_status"] = (f"{r['meta']['questions_loaded']} Paper-II questions; "
                                    f"{r['meta']['added_by_workbench']['Paper-II']} added automatically by the GSET "
                                    f"Workbench (official question paper + official final key).")
        sj.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return backup


_LETTER = set("ABCD")


def check_app_data(result: dict, out: Path) -> list:
    """V1.14.15: every subject, before anything is written into the app repository. Returns problems
    (empty = OK). The app gets nothing while a problem is listed."""
    problems = []
    for code, r in result.items():
        if not r.get("new"):
            continue
        sid = r["sid"]
        pids = {p["paper_id"]: p for p in r["papers"]["papers"]}
        unit_ids = {u["id"] for u in ((r.get("syllabus_units") or {}).get("units") or [])}
        seen = set()
        for kind, recs in (("Paper-II", r["questions"]), ("Paper-III", r["p3"] or [])):
            for x in recs:
                if not str(pids.get(x.get("paper_id"), {}).get("source", "")).startswith(WORKBENCH_SOURCE) \
                        and x.get("paper_id") in pids:
                    continue                                           # a session from elsewhere: not ours to judge
                qid = x.get("id")
                where = f"{sid} {qid}"
                if qid in seen:
                    problems.append(f"{where}: id used twice")
                seen.add(qid)
                if x.get("paper_id") not in pids:
                    problems.append(f"{where}: paper {x.get('paper_id')} not in papers.json")
                if x.get("paper_type") and x["paper_type"] != kind:
                    problems.append(f"{where}: {x['paper_type']} record in the {kind} file")
                if not x.get("review_flag"):
                    q = (x.get("question_en") or x.get("question_gu") or "").strip()
                    opts = x.get("options_en") or x.get("options_gu") or []
                    if len(q) < 4:
                        problems.append(f"{where}: question text missing")
                    if len(opts) != 4 or any(not str(o).strip() for o in opts):
                        problems.append(f"{where}: not four options")
                    elif len({" ".join(str(o).split()) for o in opts}) < 4:   # case matters (RrDd vs RRDD)
                        problems.append(f"{where}: two options are the same")
                    if x.get("answer") not in _LETTER:
                        problems.append(f"{where}: answer {x.get('answer')!r} is not A-D")
                img = x.get("image_asset") or ""
                if img and not x.get("has_figure"):
                    problems.append(f"{where}: picture of the printed question (not a figure)")
                if img and not (out / img).exists():
                    problems.append(f"{where}: figure file {img} missing")
                if x.get("unit_id") and x["unit_id"] not in unit_ids:
                    problems.append(f"{where}: unit {x['unit_id']} not in the official syllabus units")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default=str(HERE / "app_export"))
    ap.add_argument("--repo", help="gset-test-series folder: keep its sessions, add only new ones")
    ap.add_argument("--apply", action="store_true", help="write the result into --repo (backup first)")
    ap.add_argument("--include-review", action="store_true")
    ap.add_argument("--ocr-as-verified", action="store_true")
    ap.add_argument("--refresh", action="store_true",
                    help="write again the sessions this workbench exported earlier (other sessions are kept)")
    ap.add_argument("--with-images", action="store_true",
                    help="also export the picture of the whole printed question (off by default: it repeats the text; "
                         "real figures are always exported)")
    ap.add_argument("--subjects", help="V1.14.20: only these subject codes (comma separated), e.g. 11; the app files "
                                       "of every other subject are left exactly as they are")
    a = ap.parse_args(argv)
    data, out = Path(a.data).resolve(), Path(a.out).resolve()
    repo = Path(a.repo).resolve() if a.repo else None
    if a.apply and not repo:
        print("REFUSED: --apply needs --repo")
        return 1
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    result = build(data, a.include_review, a.ocr_as_verified, repo, a.with_images, a.refresh)
    if a.subjects:
        keep = {x.strip().zfill(2) for x in a.subjects.split(",") if x.strip()}
        result = {code: r for code, r in result.items() if str(code).zfill(2) in keep}
    pub = write(result, data, out)
    rep = ["# Workbench -> app export", ""]
    for code, r in sorted(result.items()):
        m = r.get("meta") or {}
        rep.append(f"* {code} {r['sid']}: added {r.get('new', 0)} question(s)"
                   + (f"; kept from repository {m.get('kept_from_repository')}" if m else "")
                   + (f"; written again (workbench sessions): {', '.join(m['workbench_sessions_refreshed'])}"
                      if m.get("workbench_sessions_refreshed") else "")
                   + (f"; waiting for the Gujarati/Hindi reading of the page: {m['waiting_for_second_language_review']}"
                      if m.get("waiting_for_second_language_review") else "")
                   + (f"; sessions already in the repository (not exported again): {', '.join(r['skipped_sessions'])}"
                      if r["skipped_sessions"] else ""))
    (out / "EXPORT_REPORT.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep))
    problems = check_app_data(result, out)
    if problems:
        (out / "APP_DATA_PROBLEMS.txt").write_text("\n".join(problems) + "\n", encoding="utf-8")
        print(f"\nAPP DATA CHECK: {len(problems)} problem(s), see {out / 'APP_DATA_PROBLEMS.txt'}")
        for ln in problems[:20]:
            print("  " + ln)
        if a.apply:
            print("NOTHING was written into the app repository.")
            return 2
    else:
        print("\nAPP DATA CHECK: OK")
    if a.apply:
        b = apply_to_repo(result, out, repo, pub)
        print(f"\nApplied to {repo} (replaced files backed up in {b}). Check with GitHub Desktop, then commit.")
    else:
        print(f"\nExported to {out}. pubspec lines: {out / 'pubspec_assets_to_add.txt'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
