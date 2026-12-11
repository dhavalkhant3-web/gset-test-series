"""V1.14.10: questions are mapped automatically only to a syllabus whose units were read completely."""
import autonomous as auto


def _u(n, text="x" * 200, name=None):
    return {"unit_no": n, "unit_name": name or f"Unit {n}", "description": text}


def test_complete_syllabus_is_trusted():
    ok, why = auto.syllabus_units_trustworthy([_u(str(i)) for i in range(1, 14)])
    assert ok and not why
    ok, _ = auto.syllabus_units_trustworthy([_u(r) for r in ("I", "II", "III", "IV", "V", "VI")])
    assert ok


def test_missed_headings_are_not_trusted():
    # Life Sciences run 560658a5: only units 5, 8, 10 read, the others ran into them
    ok, why = auto.syllabus_units_trustworthy([_u("5"), _u("8"), _u("10")])
    assert not ok and "only 3" in why
    units = [_u(str(i)) for i in range(1, 14) if i not in (6, 7)]
    ok, why = auto.syllabus_units_trustworthy(units)
    assert not ok and "without gaps" in why
    units = [_u(str(i)) for i in range(1, 11)]
    units[4]["description"] = "y" * 5000            # one unit swallowed the text of the next ones
    ok, why = auto.syllabus_units_trustworthy(units)
    assert not ok and "far more text" in why
    ok, why = auto.syllabus_units_trustworthy([_u("1"), _u("2"), _u("x"), _u("4"), _u("5")])
    assert not ok
