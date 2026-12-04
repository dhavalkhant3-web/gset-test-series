from subject_catalog import SUBJECTS, BY_CODE

def test_subject_catalog_has_all_36_codes():
    assert len(SUBJECTS) == 36
    assert [s["code"] for s in SUBJECTS] == [f"{i:02d}" for i in range(1, 37)]
    assert BY_CODE["34"]["name"] == "Indian Culture"
    assert BY_CODE["36"]["name"] == "Statistics"

def test_subject_name_fallback_uses_official_catalog(tmp_path):
    from workbench_core import Workbench
    wb = Workbench(tmp_path / "data")
    wb.migrate()
    with wb.connect() as c:
        assert wb._subject_name(c, "04", None) == "Life Sciences"
        assert wb._subject_name(c, "36", None) == "Statistics"
