import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import automation_quality as q

def test_audit_flags_missing_options_source_answer_and_approval():
    report = q.audit_question_records([{
        "id":"q1","qno":"1","question":"What is physics?",
        "option_a":"A","option_b":"","option_c":"C","option_d":"D",
        "source_file":"paper.pdf","source_page":1,"official_answer":"",
        "review_flag":1,"approved":0
    }])
    codes = report["issue_counts"]
    assert report["questions_checked"] == 1
    assert codes["MISSING_OPTION_B"] == 1
    assert codes["ANSWER_NOT_RECONCILED"] == 1
    assert codes["NOT_APPROVED"] == 1

def test_audit_flags_duplicate_question_numbers():
    rows = [{"id":"a","qno":"01","question":"A","option_a":"a","option_b":"b","option_c":"c","option_d":"d","source_file":"x","source_page":1,"official_answer":"A","approved":1,"review_flag":0},
            {"id":"b","qno":"1","question":"B","option_a":"a","option_b":"b","option_c":"c","option_d":"d","source_file":"x","source_page":2,"official_answer":"B","approved":1,"review_flag":0}]
    report=q.audit_question_records(rows)
    assert report["issue_counts"]["DUPLICATE_QUESTION_NUMBER"] == 2

def test_medium_check_is_review_signal_only():
    report=q.audit_question_records([{"id":"q","qno":"1","question":"Only English text","option_a":"A","option_b":"B","option_c":"C","option_d":"D","source_file":"x","source_page":1,"official_answer":"A","approved":0,"review_flag":1}], "Gujarati")
    assert "EXPECTED_GUJARATI_NOT_DETECTED" in report["issue_counts"]

def test_syllabus_suggestions_are_transparent_keyword_overlap():
    candidates=q.syllabus_candidates("cell biology membrane transport",[
        {"id":"u1","unit_name":"Cell Biology","description":"membrane transport"},
        {"id":"u2","unit_name":"Ecology","description":"population"}
    ])
    assert candidates and candidates[0]["unit_id"]=="u1"
    assert "matched_terms" in candidates[0]
