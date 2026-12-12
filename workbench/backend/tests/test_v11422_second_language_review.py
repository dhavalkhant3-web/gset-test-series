"""V1.14.22 (user decision): two-language subjects - English by the automation, the Gujarati text read from the
official page in the review (GU lines); a question reaches the app only with both."""
import autonomous as auto
import gset_export_app as ex
import gset_text_review as review
import workbench_core as core


def test_checks_and_agreement_use_the_english_part():
    q = {"question": "Who wrote Leviathan ?\nલેવિયાથન કોણે લખ્યું ? ક", "option_a": "Hobbes / હોબ્સ ર",
         "option_b": "Locke / લોક", "option_c": "Mill / Wloe", "option_d": "Marx / માર્ક્સ"}
    assert auto.english_view(q)["question"] == "Who wrote Leviathan ?"
    assert auto.sanity_problems(q) == []                        # Gujarati OCR noise is not judged
    y = dict(q, question="Who wrote Leviathan ?\nબીજું વાંચન", option_a="Hobbes / કંઈક બીજું")
    assert auto._agree(q, y)
    assert not auto._one_language_only({"subject_code": "11", "question": "Who ?", "option_a": "a",
                                        "option_b": "b", "option_c": "c", "option_d": "d"})


def test_gu_verdict_lines():
    v = review.parse_verdicts("X1 OK\nX1 GU|કોણે લખ્યું ?|હોબ્સ|લોક|મિલ|માર્ક્સ\nX2 GU|q|a|b|c|d\nX2 FIX|Q ?|A|B|C|D")
    assert v["X1"] == {"status": "match", "gu": {"question_gu": "કોણે લખ્યું ?", "options_gu": ["હોબ્સ", "લોક", "મિલ", "માર્ક્સ"]}}
    assert v["X2"]["status"] == "corrected" and v["X2"]["gu"]["question_gu"] == "q"


def test_app_gets_the_question_only_with_the_page_reading():
    assert ex.two_language_by_review("English & Gujarati") and not ex.two_language_by_review("English")
    e = {"status": "match", "question_en": "Who ?", "options_en": ["a", "b", "c", "d"],
         "question_gu": "કોણ ?", "options_gu": ["ક", "ખ", "ગ", "ઘ"]}
    assert ex._has_second_language(e)
    assert not ex._has_second_language({"status": "match", "question_en": "Who ?", "options_en": list("abcd")})
    rec = {"question_en": "Who ?", "question_gu": "OCR junk", "options_en": list("abcd"), "options_gu": ["x"] * 4,
           "has_figure": False}
    ex._apply_page_text(rec, e)
    assert rec["question_gu"] == "કોણ ?" and rec["options_gu"] == ["ક", "ખ", "ગ", "ઘ"] and rec["source_verified"]


def test_gu_only_keeps_the_automatic_english(tmp_path):
    e = {"status": "gu_only", "question_gu": "કોણ ?", "options_gu": ["ક", "ખ", "ગ", "ઘ"]}
    assert ex._has_second_language(e)
    rec = {"question_en": "Who ?", "question_gu": "junk", "options_en": list("abcd"), "options_gu": ["x"] * 4,
           "has_figure": False, "source_verified": False}
    ex._apply_page_text(rec, e)
    assert rec["question_en"] == "Who ?" and rec["question_gu"] == "કોણ ?" and rec["source_verified"] is False
