"""V1.14.7: an outside transcription is accepted only where the official key (read by this workbench) gives the
same answer and the workbench read the same question under that number. Everything else is an exception."""
import json

import pytest

import gset_check_transcription as gt
import messy_set as ms
import workbench_core as core

pytest.importorskip("fitz")

MON = {v: k for k, v in gt.MONTHS.items()}


@pytest.fixture(scope="module")
def wb(tmp_path_factory):
    d = tmp_path_factory.mktemp("tr")
    names = ms.build(str(d / "src"))
    w = core.Workbench(d / "data", autonomous=True)
    w.ingest([(n, open(d / "src" / n, "rb")) for n in names], "04", "Life Sciences")
    w.run_complete_processing("04", "Life Sciences")
    return w


def _keyed(wb):
    """(session code, workbench question) pairs with a single official key answer."""
    out = []
    for w in wb.list_workspaces("04"):
        if w["paper_type"] != "Paper-II" or not core.SESSION_RE.match(w["exam_session"] or ""):
            continue
        k = wb.official_key_answers(w["id"])
        if k["status"] != "OK":
            continue
        code = MON[w["exam_session"].split()[0]] + w["exam_session"].split()[1]
        with wb.connect() as c:
            for q in c.execute("SELECT * FROM questions WHERE paper_id=?", (w["id"],)):
                qno = str(q["qno"]).lstrip("0")
                if k["answers"].get(qno) and all(q[x] for x in ("question", "option_a", "option_b", "option_c",
                                                                "option_d")):
                    out.append((code, dict(q), k["answers"][qno]))
    return out


def _item(code, q, ans, **kw):
    it = {"id": f"T-{code}-{q['qno']}", "session": code, "question_number": int(q["qno"]),
          "question_text": q["question"], "options": {x: q["option_" + x.lower()] for x in "ABCD"},
          "official_answer": ans, "review_flag": False, "subject_code": "04", "paper_id": f"LIFE04-P2-{code}"}
    it.update(kw)
    return it


def test_key_reading_is_read_only(wb):
    with wb.connect() as c:
        before = [tuple(r) for r in c.execute("SELECT id, official_answer, answer_status FROM questions ORDER BY id")]
    assert _keyed(wb)
    with wb.connect() as c:
        after = [tuple(r) for r in c.execute("SELECT id, official_answer, answer_status FROM questions ORDER BY id")]
    assert before == after


def test_accepts_only_what_key_and_paper_confirm(wb):
    rows = _keyed(wb)
    assert len(rows) >= 4
    (c1, q1, a1), (c2, q2, a2), (c3, q3, a3), (c4, q4, a4) = rows[:4]
    other = next(x for x in "ABCD" if x != a2)
    items = [_item(c1, q1, a1),                                            # good
             _item(c2, q2, other),                                         # answer differs from the key
             _item(c3, q3, a3, review_flag=True, review_note="odd key"),   # flagged in the transcription
             _item(c4, q4, a4, question_text="Completely unrelated sentence about rivers and mountains",
                   options={"A": "Ganga", "B": "Narmada", "C": "Tapi", "D": "Sabarmati"}),   # wrong question
             _item(c1, q1, a1, id="dup", question_number=999)]             # number the paper does not have
    r = gt.check(wb, items)
    assert [x["question_no"] for x in r["accepted"]] == [int(q1["qno"])]
    acc = r["accepted"][0]
    assert acc["answer"] == a1 and len(acc["options_en"]) == 4 and acc["paper_type"] == "Paper-II"
    reasons = {x["id"]: x["reason"] for x in r["exceptions"]}
    assert "differs from the official key" in reasons[f"T-{c2}-{q2['qno']}"]
    assert "review flag" in reasons[f"T-{c3}-{q3['qno']}"]
    assert "does not match" in reasons[f"T-{c4}-{q4['qno']}"]
    assert "official key has no single answer" in reasons["dup"] or "no question" in reasons["dup"]


def test_unknown_session_and_empty_option_are_exceptions(wb):
    code, q, a = _keyed(wb)[0]
    r = gt.check(wb, [_item("JAN1990", q, a), _item(code, q, a, options={"A": "x", "B": "", "C": "y", "D": "z"})])
    assert not r["accepted"] and len(r["exceptions"]) == 2


def test_cli_reads_a_zip(wb, tmp_path):
    import zipfile
    code, q, a = _keyed(wb)[0]
    z = tmp_path / "files_23.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("questions_review_pending.json", json.dumps([_item(code, q, a)]))
    out = tmp_path / "out"
    assert gt.main(["--data", str(wb.data), "--input", str(z), "--out", str(out)]) == 0
    assert len(json.loads((out / "transcription_accepted.json").read_text(encoding="utf-8"))) == 1
    assert "accepted: 1" in (out / "TRANSCRIPTION_CHECK.md").read_text(encoding="utf-8")


def test_subject_and_paper_come_from_the_record_or_the_options(wb):
    code, q, a = _keyed(wb)[0]
    bare = _item(code, q, a)
    del bare["subject_code"], bare["paper_id"]
    r = gt.check(wb, [bare])
    assert not r["accepted"] and "subject code" in r["exceptions"][0]["reason"]
    r = gt.check(wb, [bare], subject_code="04")
    assert not r["accepted"] and "paper" in r["exceptions"][0]["reason"]
    r = gt.check(wb, [bare], subject_code="04", paper_type="Paper-II")
    assert len(r["accepted"]) == 1
    assert r["accepted"][0]["id"].startswith("GSET-LIFE04-") and r["accepted"][0]["subject_id"] == "life_sciences"
    p3 = _item(code, q, a, paper_id=f"LIFE04-P3-{code}")
    r = gt.check(wb, [p3])                     # checked against the Paper-III workspace, never the Paper-II one
    assert all(x["paper_type"] == "Paper-III" and x["paper_id"].endswith("_p3") and "-P3-" in x["id"]
               for x in r["accepted"]) and all(x["paper_type"] == "Paper-III" for x in r["exceptions"])


def test_paper_and_subject_parsing():
    assert gt.paper_of({"paper_id": "HIST08-P3-DEC2019"}) == "Paper-III"
    assert gt.paper_of({"paper_id": "LIFE04-P2-NOV2025"}) == "Paper-II"
    assert gt.paper_of({"paper_type": "Paper III"}) == "Paper-III"
    assert gt.paper_of({}, "Paper-II") == "Paper-II"
    assert gt.subject_of({"subject_code": "4"}) == "04" and gt.subject_of({}, "8") == "08"


def _own(code, qno, **kw):
    it = {"id": f"OWN-{code}-{qno}", "session": code, "question_number": qno, "subject_code": "04",
          "paper_type": "Paper-II", "question_text": "Which of the following is a reading of the page ?",
          "options": {"A": "one", "B": "two", "C": "three", "D": "four"}, "official_answer": None,
          "read_from": "official_pdf", "review_flag": False}
    it.update(kw)
    return it


def test_eye_key_without_workspace(wb, monkeypatch):
    """V1.14.17: a reading of the official page whose key page was read by eye needs no workspace; a key letter
    other than A-D stays an exception, and an outside transcription still needs the workspace."""
    monkeypatch.setitem(gt._EYE, "04", {"JAN1990-P2": {"file": "jan9004 (1).pdf", "answers": "BZ"}})
    r = gt.check(wb, [_own("JAN1990", 1), _own("JAN1990", 2), _own("JAN1990", 3),
                      _own("JAN1990", 1, id="outside", read_from="")])
    assert [(x["question_no"], x["answer"]) for x in r["accepted"]] == [(1, "B")]
    assert r["accepted"][0]["answer_source"] == {"file": "jan9004 (1).pdf", "status": "OFFICIAL_KEY"}
    reasons = {x["id"]: x["reason"] for x in r["exceptions"]}
    assert "no single answer" in reasons["OWN-JAN1990-2"] and "no single answer" in reasons["OWN-JAN1990-3"]
    assert "no Paper-II workspace" in reasons["outside"]


def test_eye_key_never_overrides_the_automatic_key(wb, monkeypatch):
    code, q, a = _keyed(wb)[0]
    other = next(x for x in "ABCD" if x != a)
    n = int(q["qno"])
    monkeypatch.setitem(gt._EYE, "04", {f"{code}-P2": {"file": "k.pdf", "answers": "A" * (n - 1) + other}})
    r = gt.check(wb, [_own(code, n)])
    assert not r["accepted"] and "differs from the automatic key" in r["exceptions"][0]["reason"]
