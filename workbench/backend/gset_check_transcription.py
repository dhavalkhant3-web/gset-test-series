"""V1.14.7: check an outside transcription (e.g. files_23.zip, questions_review_pending.json) of ANY subject against
the official keys and question papers already processed in this workbench. Nothing in the database is changed.
Subject and paper come from each record (subject_code, paper_type or a paper_id like 'LIFE04-P2-...' / '-P3-'),
or from --subject / --paper.

A transcribed question is ACCEPTED only when all of these hold:
  * the official key of that session (read by this workbench from the official key PDF) gives exactly one answer
    for that question number, and it is the same as the transcription's answer;
  * the transcription has no review flag, a question text and four non-empty options;
  * this workbench extracted a question with the same number from the official question paper, and its text
    is recognisably the same question (word overlap), so the number really belongs to this question.
Everything else is listed as an exception with the reason. Nothing is guessed.

Output (in --out): transcription_accepted.json (app records), transcription_exceptions.json, TRANSCRIPTION_CHECK.md

usage: python gset_check_transcription.py --data data --input files_23.zip --out transcription_check
"""
from __future__ import annotations

import argparse
import json
import re
import zipfile
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import gset_export_app as ex
import workbench_core as core

MONTHS = {"JAN": "January", "FEB": "February", "MAR": "March", "APR": "April", "MAY": "May", "JUN": "June",
          "JUL": "July", "AUG": "August", "SEP": "September", "OCT": "October", "NOV": "November", "DEC": "December"}
MIN_OVERLAP = 0.5          # share of the workbench's words that must appear in the transcribed question


def load_transcription(path: Path) -> list:
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            name = next((n for n in z.namelist() if n.endswith("questions_review_pending.json")), None)
            if not name:
                raise SystemExit("questions_review_pending.json not found in the zip")
            return json.loads(z.read(name).decode("utf-8"))
    return json.loads(path.read_text(encoding="utf-8"))


def session_name(code: str) -> str:
    m = re.fullmatch(r"([A-Z]{3})(\d{4})", code or "")
    return f"{MONTHS[m.group(1)]} {m.group(2)}" if m and m.group(1) in MONTHS else ""


def _words(s: str) -> set:
    return set(re.findall(r"[a-z]{4,}", (s or "").lower()))


def overlap(workbench_text: str, transcribed_text: str) -> float:
    w = _words(workbench_text)
    return len(w & _words(transcribed_text)) / len(w) if w else 0.0


def similarity(a: str, b: str) -> float:
    n = lambda s: re.sub(r"\s+", " ", (s or "").replace("–", "-").replace("—", "-")).strip().lower()
    return SequenceMatcher(None, n(a), n(b)).ratio()


_EYE = {}


def eye_entry(code: str, session: str, pt: str):
    """The reviewed_keys/<code>.json entry for one paper, or None."""
    eye_key(code, session, pt, "1")
    return _EYE.get(code, {}).get(f"{session}-{'P3' if pt == 'Paper-III' else 'P2'}")


def eye_key(code: str, session: str, pt: str, qno: str):
    """reviewed_keys/<code>.json: {"keys": {"OCT2011-P2": {"file": ..., "answers": "BACB..."}}}; letters A-D,
    any other letter (Z, -) = no single answer. Read by eye from the official key PDF."""
    if code not in _EYE:
        f = Path(__file__).resolve().parent / "reviewed_keys" / f"{code}.json"
        _EYE[code] = json.loads(f.read_text(encoding="utf-8")).get("keys", {}) if f.exists() else {}
    e = _EYE[code].get(f"{session}-{'P3' if pt == 'Paper-III' else 'P2'}")
    if not e or not str(qno).isdigit() or int(qno) > len(e["answers"]):
        return None
    a = e["answers"][int(qno) - 1].upper()
    return a if a in "ABCD" else None


def paper_of(it: dict, default: str = "") -> str:
    pt = str(it.get("paper_type") or it.get("paper") or "").replace(" ", "-")
    if pt in ("Paper-II", "Paper-III"):
        return pt
    pid = str(it.get("paper_id") or "").upper()
    if re.search(r"(^|[-_])P3([-_]|$)|PAPER-?III", pid):
        return "Paper-III"
    if re.search(r"(^|[-_])P2([-_]|$)|PAPER-?II", pid):
        return "Paper-II"
    return default


def subject_of(it: dict, default: str = "") -> str:
    code = str(it.get("subject_code") or default or "").strip()
    return code.zfill(2) if code.isdigit() else ""


def check(wb, items: list, subject_code: str = "", paper_type: str = "") -> dict:
    """{accepted: [...app records...], exceptions: [...], keys: {...}} - see the module docstring."""
    ws = {}
    for code in {subject_of(it, subject_code) for it in items} - {""}:
        for w in wb.list_workspaces(code):
            ws[(code, w["exam_session"], w["paper_type"])] = w
    keys, wbq = {}, {}
    accepted, exceptions = [], []
    seen = set()
    for it in items:
        sess = session_name(it.get("session", ""))
        qno = str(it.get("question_number", "")).lstrip("0")
        rid = it.get("id") or f"{it.get('session')}-Q{qno}"
        why = None
        opts = it.get("options") or {}
        code = subject_of(it, subject_code)
        pt = paper_of(it, paper_type)
        w = ws.get((code, sess, pt))
        if rid in seen:
            why = "duplicate id in the transcription"
        elif it.get("review_flag"):
            why = "review flag in the transcription: " + str(it.get("review_note") or "")
        elif not (it.get("question_text") or "").strip() or any(not str(opts.get(k, "")).strip() for k in "ABCD"):
            why = "question text or one of the four options is empty"
        elif code not in ex.APP_IDS:
            why = "subject code missing or unknown (give --subject)"
        elif not pt:
            why = "paper (Paper-II / Paper-III) not stated (give --paper)"
        elif not w:
            # V1.14.17: a reading of the official page itself, whose official key page was read by eye, needs no
            # workspace in this workbench (the paper may be processed on another computer only)
            e = eye_entry(code, it.get("session", ""), pt)
            if it.get("read_from") == "official_pdf" and e:
                w = {"id": f"eye:{code}:{sess}:{pt}"}
                keys.setdefault(w["id"], {"answers": {}, "status": "OK", "file": e.get("file", "")})
                wbq.setdefault(w["id"], {})
            else:
                why = f"no {pt} workspace for subject {code} {sess or it.get('session')} in this workbench"
        seen.add(rid)
        if not why:
            pid = w["id"]
            if pid not in keys:
                keys[pid] = wb.official_key_answers(pid)
                with wb.connect() as c:
                    wbq[pid] = {str(r["qno"]).lstrip("0"): dict(r) for r in
                                c.execute("SELECT * FROM questions WHERE paper_id=?", (pid,))}
            k = keys[pid]
            kans = k["answers"].get(qno)
            # V1.14.17: an official key page read by eye (reviewed_keys/<code>.json) fills a number the automatic
            # key reading could not give; it never overrides the automatic reading, and a difference is refused
            eye = eye_key(code, it.get("session", ""), pt, qno)
            if eye and kans and eye != kans:
                kans = "CONFLICT"
            elif eye and not kans:
                kans = eye
                if k["status"] != "OK" and k.get("file"):
                    k = dict(k, status="OK")
            own = it.get("read_from") == "official_pdf"
            if own and not it.get("official_answer") and kans in ("A", "B", "C", "D"):
                it = dict(it, official_answer=kans)
            q = wbq[pid].get(qno)
            text_t = it["question_text"] + " " + " ".join(str(opts[x]) for x in "ABCD")
            if k["status"] != "OK":
                why = f"official key of {sess} not usable ({k['status']})"
            elif kans == "CONFLICT":
                why = "the key read by eye differs from the automatic key reading"
            elif kans is None:
                why = "official key has no single answer for this number (missing, deleted or several)"
            elif kans != it.get("official_answer"):
                why = f"answer {it.get('official_answer')} differs from the official key ({kans})"
            elif not q and not own:
                why = "the workbench found no question with this number in the official paper"
            elif not q:
                q = {"source_file": it.get("source_pdf") or "", "source_page": it.get("source_page")}
            elif not own:   # a reading of the official page itself shows its own printed number
                text_w = " ".join(q.get(x) or "" for x in ("question", "option_a", "option_b", "option_c", "option_d"))
                ov = overlap(text_w, text_t)
                if ov < MIN_OVERLAP:
                    why = f"text does not match the question the workbench read for this number (overlap {ov:.2f})"
        if why:
            exceptions.append({"id": rid, "subject_code": code, "paper_type": pt, "session": it.get("session"),
                               "question_number": qno, "reason": why})
            continue
        sim = similarity(" ".join(q.get(x) or "" for x in ("question", "option_a", "option_b", "option_c",
                                                           "option_d")), text_t)
        # same ids and paper ids as gset_export_app, so the records replace / join the exported ones
        sid = ex.APP_IDS[code]
        from subject_catalog import BY_CODE
        name = BY_CODE.get(code, {}).get("name", sid)
        tag = re.sub(r"[^A-Z]", "", name.upper())[:4] + code
        mon = sess.split()[0][:3].lower()
        yy = sess.split()[1][-2:]
        p3 = pt == "Paper-III"
        paper_id = f"{sid}_{mon}{yy}" + ("_p3" if p3 else "")
        o = [str(opts[x]) for x in "ABCD"]
        ogu = it.get("options_gu") or {}
        o_gu = [str(ogu[x]) for x in "ABCD"] if all(str(ogu.get(x, "")).strip() for x in "ABCD") else o
        accepted.append({
            "id": f"GSET-{tag}-{sess.split()[0][:3].upper()}{sess.split()[1]}" + ("-P3" if p3 else "")
                  + f"-Q{int(qno):03d}",
            "subject_code": code, "subject_id": sid,
            "paper_id": paper_id, "paperId": paper_id, "paper_type": pt,
            "question_no": int(qno), "question_en": it["question_text"],
            "question_gu": it.get("question_text_gu") or it["question_text"],
            "options_en": o, "options_gu": o_gu, "answer": kans, "official_answer": kans,
            "answer_source": {"file": keys[w["id"]]["file"], "status": "OFFICIAL_KEY"},
            "source_pdf": (q.get("source_file") or ""), "source_pdf_page": q.get("source_page"),
            "text_source": ("read from the official question paper page; answer from the official key" if own else
                            "outside transcription, number and answer checked against the official paper and key"),
            "similarity_to_workbench_text": round(sim, 2),
        })
    return {"accepted": accepted, "exceptions": exceptions,
            "keys": {pid: {"status": k["status"], "file": k["file"]} for pid, k in keys.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True)
    ap.add_argument("--input", required=True, help="files_23.zip or questions_review_pending.json")
    ap.add_argument("--out", default="transcription_check")
    ap.add_argument("--subject", default="", help="subject code (e.g. 04) when the records do not state it")
    ap.add_argument("--paper", default="", choices=["", "Paper-II", "Paper-III"],
                    help="paper when the records do not state it")
    a = ap.parse_args(argv)
    items = load_transcription(Path(a.input))
    wb = core.Workbench(Path(a.data), autonomous=False)
    r = check(wb, items, a.subject, a.paper)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "transcription_accepted.json").write_text(json.dumps(r["accepted"], ensure_ascii=False, indent=1),
                                                     encoding="utf-8")
    (out / "transcription_exceptions.json").write_text(json.dumps(r["exceptions"], ensure_ascii=False, indent=1),
                                                       encoding="utf-8")
    per = defaultdict(Counter)
    for x in r["accepted"]:
        per[f"{x['subject_code']} {x['paper_type']} {x['id'].split('-')[2]}"]["accepted"] += 1
    for x in r["exceptions"]:
        per[f"{x['subject_code']} {x['paper_type']} {x['session']}"]["exception"] += 1
    reasons = Counter(re.sub(r"\(.*?\)|: .*$|[A-D] differs", "", x["reason"]).strip() for x in r["exceptions"])
    lines = [f"# Transcription check (GSET Workbench {core.APP_VERSION})", "",
             f"Transcribed questions: {len(items)}  |  accepted: {len(r['accepted'])}  |  "
             f"exceptions: {len(r['exceptions'])}", "", "| Subject / paper / session | accepted | exceptions |", "|---|---:|---:|"]
    lines += [f"| {s} | {v['accepted']} | {v['exception']} |" for s, v in sorted(per.items())]
    lines += ["", "## Exception reasons", ""] + [f"* {n} x {k}" for k, n in reasons.most_common()]
    lines += ["", "## Keys used", ""] + [f"* {pid}: {v['status']} {v['file'] or ''}" for pid, v in r["keys"].items()]
    (out / "TRANSCRIPTION_CHECK.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:4 + len(per) + 2]))
    print(f"\nWritten to {out.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
