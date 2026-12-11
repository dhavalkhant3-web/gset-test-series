"""V1.14: export straight into the GSET Test Series app format; sessions already in the app repository are
kept and not exported again; --apply writes into the repository with backups."""
import json

import pytest

import gset_export_app as ex
import messy_set as ms
import workbench_core as core

pytest.importorskip("fitz")


@pytest.fixture(scope="module")
def processed(tmp_path_factory):
    d = tmp_path_factory.mktemp("appx")
    names = ms.build(str(d / "src"))
    w = core.Workbench(d / "data", autonomous=True)
    w.ingest([(n, open(d / "src" / n, "rb")) for n in names], "04", "Life Sciences")
    w.run_complete_processing("04", "Life Sciences")
    return d


def _fake_repo(root, papers=()):
    sub = root / "assets" / "subjects" / "life_sciences"
    sub.mkdir(parents=True)
    (sub / "papers.json").write_text(json.dumps({"papers": list(papers)}), encoding="utf-8")
    (sub / "questions.json").write_text(json.dumps([{"id": "KEEP-ME", "paper_id": p["paper_id"]} for p in papers]),
                                        encoding="utf-8")
    (root / "assets" / "subjects" / "subjects.json").write_text(json.dumps(
        {"subjects": [{"code": "04", "id": "life_sciences", "papers_loaded": 0, "questions_loaded": 0}]}), encoding="utf-8")
    (root / "pubspec.yaml").write_text("flutter:\n  assets:\n    - assets/subjects/\n", encoding="utf-8")
    return root


def test_export_matches_the_app_schema(processed, tmp_path):
    out = tmp_path / "out"
    assert ex.main(["--data", str(processed / "data"), "--out", str(out)]) == 0
    q = json.loads((out / "assets/subjects/life_sciences/questions.json").read_text(encoding="utf-8"))
    assert q and all(set(x["options_en"]) and len(x["options_en"]) == 4 for x in q)
    for x in q:
        assert x["answer"] in ("A", "B", "C", "D", "Z") and x["paper_id"].startswith("life_sciences_")
        assert x["review_flag"] is False                       # default export: verified records only
        assert x["source_verified"] is (x["verification_status"] == "auto_verified_text_layer")
        if x["image_asset"]:
            assert (out / x["image_asset"]).exists()
    ids = [x["id"] for x in q]
    assert len(ids) == len(set(ids))
    papers = json.loads((out / "assets/subjects/life_sciences/papers.json").read_text(encoding="utf-8"))["papers"]
    assert {p["paper_id"] for p in papers} >= {x["paper_id"] for x in q}
    assert "assets/subjects/life_sciences/" in (out / "pubspec_assets_to_add.txt").read_text()


def test_sessions_already_in_the_repository_are_not_exported_again(processed, tmp_path):
    repo = _fake_repo(tmp_path / "repo", [{"paper_id": "life_sciences_dec15", "exam": "December 2015"}])
    out = tmp_path / "out"
    ex.main(["--data", str(processed / "data"), "--out", str(out), "--repo", str(repo)])
    q = json.loads((out / "assets/subjects/life_sciences/questions.json").read_text(encoding="utf-8"))
    assert q[0]["id"] == "KEEP-ME"                              # repository record kept as it was
    assert not any(x.get("paper_id") == "life_sciences_dec15" and x["id"] != "KEEP-ME" for x in q)
    meta = json.loads((out / "assets/subjects/life_sciences/subject_metadata.json").read_text(encoding="utf-8"))
    assert "December 2015 Paper-II" in meta["sessions_already_in_repository_not_exported"]


def test_apply_writes_into_repo_with_backup(processed, tmp_path):
    repo = _fake_repo(tmp_path / "repo")
    before = (repo / "assets/subjects/life_sciences/questions.json").read_text(encoding="utf-8")
    ex.main(["--data", str(processed / "data"), "--out", str(tmp_path / "out"), "--repo", str(repo), "--apply"])
    after = json.loads((repo / "assets/subjects/life_sciences/questions.json").read_text(encoding="utf-8"))
    assert len(after) > 0
    backups = list((repo.parent / "gset_app_backups").glob(repo.name + "_*"))
    assert backups and (backups[0] / "assets/subjects/life_sciences/questions.json").read_text(encoding="utf-8") == before
    s = json.loads((repo / "assets/subjects/subjects.json").read_text(encoding="utf-8"))["subjects"][0]
    assert s["questions_loaded"] == len(after)
    assert "assets/subjects/life_sciences/" in (repo / "pubspec.yaml").read_text()


def test_text_only_by_default_images_on_request(processed, tmp_path):
    """V1.14.6: no picture of the printed question (it repeats the text) unless --with-images; real figures stay."""
    out = tmp_path / "plain"
    ex.main(["--data", str(processed / "data"), "--out", str(out)])
    q = json.loads((out / "assets/subjects/life_sciences/questions.json").read_text(encoding="utf-8"))
    assert q and all(bool(x["image_asset"]) == x["has_figure"] for x in q)   # only real figures, no question pictures
    if not any(x["has_figure"] for x in q):
        assert not (out / "assets/subjects/life_sciences/figures").exists()
        assert "figures" not in (out / "pubspec_assets_to_add.txt").read_text()
    papers = json.loads((out / "assets/subjects/life_sciences/papers.json").read_text(encoding="utf-8"))["papers"]
    p3f = out / "assets/subjects/life_sciences/questions_paper_iii_archive.json"
    allq = q + (json.loads(p3f.read_text(encoding="utf-8")) if p3f.exists() else [])
    for p in papers:
        nos = [int(x["question_no"]) for x in allq if x["paper_id"] == p["paper_id"]]
        assert p["question_count"] == max(nos)
    out2 = tmp_path / "img"
    ex.main(["--data", str(processed / "data"), "--out", str(out2), "--with-images"])
    q2 = json.loads((out2 / "assets/subjects/life_sciences/questions.json").read_text(encoding="utf-8"))
    for x in q2:
        if x["image_asset"]:
            assert (out2 / x["image_asset"]).exists()


def test_refresh_rewrites_only_workbench_sessions(processed, tmp_path):
    """V1.14.8: --refresh writes again what this workbench exported earlier (so better text and syllabus units
    reach the app); sessions from elsewhere stay as they are; nothing is duplicated or deleted."""
    foreign = {"paper_id": "life_sciences_dec99", "exam": "December 1999", "source": "manual"}
    repo = _fake_repo(tmp_path / "repo", [foreign])
    out = tmp_path / "o1"
    assert ex.main(["--data", str(processed / "data"), "--out", str(out), "--repo", str(repo), "--apply"]) == 0
    sub = repo / "assets/subjects/life_sciences"
    q1 = json.loads((sub / "questions.json").read_text(encoding="utf-8"))
    p1 = json.loads((sub / "papers.json").read_text(encoding="utf-8"))["papers"]
    mine = [x for x in q1 if x["id"] != "KEEP-ME"]
    assert mine
    # simulate an old text in the app, then refresh
    for x in q1:
        if x["id"] == mine[0]["id"]:
            x["question_en"] = "OLD OCR TEXT"
    (sub / "questions.json").write_text(json.dumps(q1), encoding="utf-8")
    ex.main(["--data", str(processed / "data"), "--out", str(tmp_path / "o2"), "--repo", str(repo), "--apply"])
    q2 = json.loads((sub / "questions.json").read_text(encoding="utf-8"))
    assert any(x.get("question_en") == "OLD OCR TEXT" for x in q2)            # without --refresh: kept
    ex.main(["--data", str(processed / "data"), "--out", str(tmp_path / "o3"), "--repo", str(repo), "--apply",
             "--refresh"])
    q3 = json.loads((sub / "questions.json").read_text(encoding="utf-8"))
    p3 = json.loads((sub / "papers.json").read_text(encoding="utf-8"))["papers"]
    assert not any(x.get("question_en") == "OLD OCR TEXT" for x in q3)        # with --refresh: written again
    assert sorted(x["id"] for x in q3) == sorted(x["id"] for x in q1)     # nothing duplicated or lost
    assert sorted(p["paper_id"] for p in p3) == sorted(p["paper_id"] for p in p1)
    assert [x for x in q3 if x["id"] == "KEEP-ME"] and foreign in p3       # foreign session untouched


def test_units_reach_the_app_unit_wise_test(processed, tmp_path):
    """V1.14.14: questions carry unit_id/unit, and syllabus_units.json gets the subject's units when the app
    has none for it; units already in the app are never changed."""
    import shutil
    import workbench_core as core
    data = tmp_path / "data"
    shutil.copytree(processed / "data", data)
    wb = core.Workbench(data)
    names = ["Molecules", "Cells", "Processes", "Signaling", "Development"]
    with wb.connect() as c:
        c.execute("DELETE FROM syllabus_units WHERE subject_code='04'")
        for i, n in enumerate(names, 1):
            c.execute("INSERT INTO syllabus_units(id,unit_name,description,subject_code,unit_no,status,created_at) "
                      "VALUES(?,?,?,?,?,?,?)", (f"t-u{i}", n, "words " * 30, "04", str(i), "AUTO_EXTRACTED", ""))
        c.execute("UPDATE questions SET syllabus_unit='Signaling', syllabus_unit_source='AUTO_MAPPED' "
                  "WHERE paper_id IN (SELECT id FROM papers WHERE subject_code='04')")
    repo = _fake_repo(tmp_path / "repo")
    su = repo / "assets/subjects/syllabus_units.json"
    su.write_text(json.dumps({"schema_version": 1, "subjects": {"english": {"units": [{"id": "unit_1"}]}}}),
                  encoding="utf-8")
    assert ex.main(["--data", str(data), "--out", str(tmp_path / "o"), "--repo", str(repo), "--apply"]) == 0
    q = json.loads((repo / "assets/subjects/life_sciences/questions.json").read_text(encoding="utf-8"))
    hit = [x for x in q if x.get("unit")]
    assert hit and all(x["unit_id"] == "unit_4" and x["unit"] == "Signaling" for x in hit)
    doc = json.loads(su.read_text(encoding="utf-8"))
    assert [u["name"] for u in doc["subjects"]["life_sciences"]["units"]] == names
    assert doc["subjects"]["english"] == {"units": [{"id": "unit_1"}]}


def test_app_data_check_blocks_bad_records(processed, tmp_path):
    """V1.14.15: nothing reaches the app while the check finds a problem."""
    out = tmp_path / "o"
    out.mkdir()
    result = ex.build(processed / "data", False, False)
    r = next(v for v in result.values() if v.get("new"))
    assert ex.check_app_data(result, out) == []
    rec = next(x for x in r["questions"] if not x.get("review_flag"))
    rec["answer"] = "Z"
    rec["image_asset"] = "assets/subjects/x/figures/q.png"
    rec["has_figure"] = False
    rec["unit_id"] = "unit_99"
    probs = ex.check_app_data(result, out)
    assert any("not A-D" in p for p in probs) and any("printed question" in p for p in probs)
    assert any("unit_99" in p for p in probs)


def test_reviewed_mapping_overrides_auto(processed, tmp_path, monkeypatch):
    """V1.14.16: reviewed_mappings/<code>.json gives the unit for listed questions (any subject); a unit number
    the official syllabus does not have is ignored."""
    import shutil
    import workbench_core as core
    data = tmp_path / "data"
    shutil.copytree(processed / "data", data)
    wb = core.Workbench(data)
    names = ["Molecules", "Cells", "Processes", "Signaling", "Development"]
    with wb.connect() as c:
        c.execute("DELETE FROM syllabus_units WHERE subject_code='04'")
        for i, n in enumerate(names, 1):
            c.execute("INSERT INTO syllabus_units(id,unit_name,description,subject_code,unit_no,status,created_at) "
                      "VALUES(?,?,?,?,?,?,?)", (f"t-u{i}", n, "words " * 30, "04", str(i), "AUTO_EXTRACTED", ""))
    first = ex.build(data, False, False)
    ids = [x["id"] for r in first.values() for x in r["questions"]]
    assert len(ids) >= 2
    rd = tmp_path / "rm"
    rd.mkdir()
    (rd / "04.json").write_text(json.dumps({"mappings": {ids[0]: 2, ids[1]: 99}}), encoding="utf-8")
    monkeypatch.setattr(ex, "REVIEWED_DIR", rd)
    result = ex.build(data, False, False)
    recs = {x["id"]: x for r in result.values() for x in r["questions"]}
    a, b = recs[ids[0]], recs[ids[1]]
    assert (a["unit_id"], a["unit"], a["unit_mapping_status"]) == ("unit_2", "Cells", "reviewed")
    assert b["unit_mapping_status"] != "reviewed"
    out = tmp_path / "o"
    out.mkdir()
    assert ex.check_app_data(result, out) == []


def test_tip_cleaning():
    """V1.14.16: no PRELIMINARY mark on a verified question, no provisional syllabus guess, no empty Gujarati tip."""
    t = "PRELIMINARY (verify against the source page): Key clue: 'x'. Syllabus area: Ecology."
    assert ex.clean_tip(t, True) == "Key clue: 'x'."
    assert ex.clean_tip(t, False).startswith("PRELIMINARY")
    rec = {"tip_en": "Key clue: 'x'.", "tip_gu": "", "unit": "Cells"}
    ex._finish_tip(rec, None)
    assert rec["tip_en"].endswith("Syllabus unit: Cells.") and rec["tip_gu"] == rec["tip_en"]
    rec = {"tip_en": "a", "tip_gu": "", "unit": ""}
    ex._finish_tip(rec, {"en": "Written tip", "gu": "લખેલી ટીપ"})
    assert (rec["tip_en"], rec["tip_gu"]) == ("Written tip", "લખેલી ટીપ")


def test_checked_readings_fill_a_session_processed_elsewhere(processed, tmp_path, monkeypatch):
    """V1.14.17: --refresh adds checked readings to a workbench session that this run does not export again
    (processed on another computer); the questions already in the app stay as they are."""
    pid = "life_sciences_jan90"
    paper = {"paper_id": pid, "exam": "January 1990", "paper_type": "Paper-II", "source": ex.WORKBENCH_SOURCE,
             "questions_loaded": 1}
    repo = _fake_repo(tmp_path / "repo", [paper])
    sub = repo / "assets/subjects/life_sciences"
    old = {"id": "GSET-LIFE04-JAN1990-Q001", "paper_id": pid, "question_no": 1, "question_en": "Old question here ?",
           "options_en": ["a", "b", "c", "d"], "answer": "A", "official_answer": "A", "review_flag": False}
    (sub / "questions.json").write_text(json.dumps([old]), encoding="utf-8")
    new = {"id": "GSET-LIFE04-JAN1990-Q002", "paper_id": pid, "paper_type": "Paper-II", "question_no": 2,
           "question_en": "A second question read from the page ?", "options_en": ["w", "x", "y", "z"],
           "answer": "C", "answer_source": {"file": "jan9004 (1).pdf", "status": "OFFICIAL_KEY"}}
    monkeypatch.setattr(ex, "reviewed_questions", lambda code: {pid: {new["id"]: new}} if code == "04" else {})
    assert ex.main(["--data", str(processed / "data"), "--out", str(tmp_path / "o"), "--repo", str(repo), "--apply",
                    "--refresh"]) == 0
    q = {x["id"]: x for x in json.loads((sub / "questions.json").read_text(encoding="utf-8"))}
    assert q[old["id"]]["question_en"] == "Old question here ?"
    assert q[new["id"]]["answer"] == "C" and q[new["id"]]["verification_status"] == "verified_second_reading"
    p = next(x for x in json.loads((sub / "papers.json").read_text(encoding="utf-8"))["papers"] if x["paper_id"] == pid)
    assert p["questions_loaded"] == 2
