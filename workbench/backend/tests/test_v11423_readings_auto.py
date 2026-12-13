"""V1.14.23: the export uses reviewed_text/<code>_gu_readings.txt directly (English by the automation,
second language as read from the official page) - no separate build step on the user's PC."""
from pathlib import Path

import gset_text_review as review

READ = ("NOV2025|1|કોણ ?|ક|ખ|ગ|ઘ\n# NOV2025 Q2: exception\nSEP2013|3|પ્રશ્ન ?|a|b|c|d\nJUL2004|5|x|1|2|3|4\n")


def test_readings_become_entries_by_id(tmp_path: Path):
    (tmp_path / "11_gu_readings.txt").write_text(READ, encoding="utf-8")
    base = {"GSET-POLI11-JUL2004-Q005": {"status": "exception"},
            "GSET-POLI11-SEP2013-Q003": {"status": "match", "question_en": "Q ?", "options_en": list("ABCD")}}
    out = review.with_readings(base, "11", "POLI11", tmp_path)
    assert out["GSET-POLI11-NOV2025-Q001"] == {"status": "gu_only", "question_gu": "કોણ ?",
                                               "options_gu": ["ક", "ખ", "ગ", "ઘ"]}
    assert "GSET-POLI11-NOV2025-Q002" not in out                 # '#' line = exception, nothing written
    assert out["GSET-POLI11-JUL2004-Q005"] == {"status": "exception"}   # exception verdict never changed
    s = out["GSET-POLI11-SEP2013-Q003"]
    assert s["status"] == "match" and s["question_en"] == "Q ?" and s["question_gu"] == "પ્રશ્ન ?"


def test_no_readings_file_changes_nothing(tmp_path: Path):
    assert review.with_readings({"a": {"status": "exception"}}, "04", "LIFE04", tmp_path) == {"a": {"status": "exception"}}


def test_the_real_readings_file_parses():
    f = Path(review.__file__).parent / "reviewed_text" / "11_gu_readings.txt"
    lines = review.gu_lines(f.read_text(encoding="utf-8"), "GSET-POLI11")
    ids = [ln.split(" GU|")[0] for ln in lines]
    assert len(ids) == len(set(ids)) >= 1290
