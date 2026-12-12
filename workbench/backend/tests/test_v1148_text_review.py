"""V1.14.18: page-text review (reviewed_text/<code>.json) - generic for every subject."""
import json

import pytest

import gset_export_app as ex
import gset_text_review as tr


def _subject(tmp_path):
    d = tmp_path / "subj"
    d.mkdir()
    recs = [{"id": "S-Q1", "paper_id": "p1", "question_no": "1", "question_en": "Waht is DNA",
             "options_en": ["a", "b", "c", "d"], "question_gu": "Waht is DNA",
             "options_gu": ["a", "b", "c", "d"], "tip_en": "old", "tip_gu": "", "source_verified": False},
            {"id": "S-Q2", "paper_id": "p1", "question_no": "2", "question_en": "Same text ?",
             "options_en": ["w", "x", "y", "z"], "source_verified": False},
            {"id": "S-Q3", "paper_id": "p1", "question_no": "3", "question_en": "Unclear",
             "options_en": ["1", "2", "3", "4"], "source_verified": False}]
    (d / "questions.json").write_text(json.dumps(recs))
    return d, recs


def test_parse_verdicts():
    v = tr.parse_verdicts("A OK\nB FIX|q :|1|2|3|4\nC EXC smudged\n\n# note\n")
    assert v["A"] == {"status": "match"}
    assert v["B"] == {"status": "corrected", "question_en": "q :", "options_en": ["1", "2", "3", "4"]}
    assert v["C"] == {"status": "exception", "note": "smudged"}
    with pytest.raises(ValueError):
        tr.parse_verdicts("B FIX|q|1|2")


def test_build_and_reviewed_text(tmp_path):
    d, _ = _subject(tmp_path)
    out = tmp_path / "rt"
    tr.build(tr.parse_verdicts("S-Q1 FIX|What is DNA ?|a|b|c|d\nS-Q2 OK\nS-Q3 EXC page torn"), d, "99",
             out_dir=out)
    data = json.loads((out / "99.json").read_text())
    assert data["subject_code"] == "99"
    t = data["texts"]
    assert t["S-Q1"]["status"] == "corrected" and t["S-Q1"]["question_en"] == "What is DNA ?"
    assert t["S-Q2"]["status"] == "match" and t["S-Q2"]["question_en"] == "Same text ?"
    assert t["S-Q3"]["status"] == "exception"
    rt = tr.reviewed_text("99", out)
    assert set(rt) == {"S-Q1", "S-Q2", "S-Q3"}
    with pytest.raises(ValueError):
        tr.build(tr.parse_verdicts("NOPE OK"), d, "99", out_dir=out)
    # a later run merges, it does not drop earlier entries
    tr.build(tr.parse_verdicts("S-Q2 OK"), d, "99", out_dir=out)
    assert len(json.loads((out / "99.json").read_text())["texts"]) == 3


def test_apply_page_text(tmp_path):
    d, recs = _subject(tmp_path)
    r1, r2, r3 = recs
    ex._apply_page_text(r1, {"status": "corrected", "question_en": "What is DNA ?",
                             "options_en": ["a", "b", "c", "d"]})
    assert r1["question_en"] == "What is DNA ?" and r1["question_gu"] == "What is DNA ?"
    assert r1["source_verified"] is True and r1["verification_status"] == "verified_page_match"
    ex._apply_page_text(r2, {"status": "match", "question_en": "Same text ?", "options_en": ["w", "x", "y", "z"]})
    assert r2["source_verified"] is True
    ex._apply_page_text(r3, {"status": "exception", "note": "torn"})
    assert r3["source_verified"] is False and r3["question_en"] == "Unclear"
    fig = {"id": "F", "question_en": "x", "options_en": list("abcd"), "has_figure": True, "source_verified": False}
    ex._apply_page_text(fig, {"status": "match", "question_en": "x", "options_en": list("abcd")})
    assert fig["source_verified"] is False
