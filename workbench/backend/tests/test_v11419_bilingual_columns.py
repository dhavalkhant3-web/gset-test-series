"""V1.14.19: subjects printed in two languages side by side (e.g. Political Science, English & Gujarati)."""
import autonomous as auto
import scan_layout
import workbench_core as core

ENG = """5. Which statement is NOT true of Marshall's idea of social citizenship ?
(A) Citizenship is a social status.
(B) Citizens have to enjoy freedom
(C) Citizenship and class are opposing
(D) Classes ought to be the basis
6. Which of the following statements are true of postmodernism ?
(A) a, c and d (B) a, b and c
(C) b, c and d (D) a, b and d
"""
GUJ = """5. ટી.એચ. માર્શલનાં સામાજિક નાગરીકતાનાં સંદર્ભમાં કયું વિધાન સાચું નથી ?
(A) નાગરીકતા આખરે એક સામાજિક હોદ્દો છે.
(B) નાગરીકોએ ગરીબી માંથી આઝાદી મેળવવી જોઈએ
(C) નાગરીકતા અને સામાજિક વર્ગ વિરોધાભાસી છે
(D) સામાજિક વર્ગીકરણ નાગરીકતા એ આધાર
6. અનુઆધુનિકતાવાદના સંદર્ભમાં નીચેનામાંથી કયા વિધાનો સાચા છે ?
(A) a, c અને d (B) a, b અને c
(C) b, c અને d (D) a, b અને d
"""


def test_columns_read_one_after_the_other_are_merged_by_number():
    qs = core.parse_candidates_from_pages([(5, ENG + GUJ, 0)])
    assert [q["qno"] for q in qs] == ["5", "6"]
    q5 = qs[0]
    assert q5["bilingual_merged"]
    assert q5["question"].startswith("Which statement") and "માર્શલનાં" in q5["question"]
    assert q5["option_a"] == "Citizenship is a social status. / નાગરીકતા આખરે એક સામાજિક હોદ્દો છે."
    assert qs[1]["option_d"] == "a, b and d"          # V1.14.20: a code option is the same in both languages


def test_same_number_far_away_is_not_merged():
    far = core.parse_candidates_from_pages([(5, ENG, 0), (9, GUJ, 0)])
    assert not any(q.get("bilingual_merged") for q in far)


def test_interleaved_full_page_reading_is_recognised():
    rows = [f"{i}. Which of the following is true {i} ? {i}. નીચેનામાંથી કયું વિધાન સાચું છે ?" for i in range(1, 12)]
    assert core.Workbench.interleaved_bilingual("\n".join(rows))
    assert not core.Workbench.interleaved_bilingual(ENG + GUJ)        # stacked / column-wise text


def test_latin_column_detection():
    assert scan_layout.latin_column(ENG)
    assert not scan_layout.latin_column(GUJ)


def test_one_language_record_is_reread_for_bilingual_subject(monkeypatch):
    monkeypatch.setattr(core, "SECOND_LANGUAGE_FROM_REVIEW", False)     # V1.14.22 default: Gujarati from review
    base = {"approved": 0, "human_edited": 0, "incomplete": 0, "ocr_flag": 0, "question": "Who said this ?",
            "option_a": "Plato", "option_b": "Hobbes", "option_c": "Mill", "option_d": "Pope"}
    assert auto._failing(dict(base, subject_code="11"))                     # English & Gujarati: Gujarati missing
    assert not auto._failing(dict(base, subject_code="04"))                 # English only
    both = dict(base, subject_code="11", question="Who said this ?\nઆ કોણે કહ્યું ?")
    assert not auto._failing(both)


def test_english_text_layer_is_not_suspect_for_two_language_subject(tmp_path, monkeypatch):
    # V1.14.19: Political Science answer key (English text layer) was OCRed because it had no Gujarati letters;
    # the OCR reading lost 43 of 100 answers
    wb = core.Workbench(tmp_path)
    pages = [(1, "GSET FINAL ANSWER KEY PAPER-II 1 B 2 C 3 A " * 3, 0)]
    monkeypatch.setattr(core, "pdf_pages", lambda path: pages)
    monkeypatch.setattr(core.Workbench, "legacy_font_pages", staticmethod(lambda path: set()))
    called = []

    class Svc:
        available = True
        def prefetch(self, *a, **k): called.append(a)
        def get(self, *a, **k): return None
        def lang_for(self, wanted): return "+".join(wanted)
    monkeypatch.setattr(core.Workbench, "ocr_service", lambda self: Svc())
    wb.use_ocr = True
    out, conf, _still = wb._pages_with_ocr(tmp_path / "k.pdf", "sha", "11")
    assert out == pages and not conf
    assert not called or not called[0][0][0][2]          # no page sent to OCR
