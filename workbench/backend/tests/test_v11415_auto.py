"""V1.14.15: one-click run - folder checks and remembered settings."""
import json

import gset_auto as ga


def _repo(root):
    (root / "assets" / "subjects").mkdir(parents=True)
    (root / "pubspec.yaml").write_text("flutter:\n", encoding="utf-8")
    (root / "assets" / "subjects" / "subjects.json").write_text("{}", encoding="utf-8")
    return root


def test_backup_or_wrong_folder_is_refused(tmp_path):
    assert ga.repo_problem(tmp_path) .startswith("pubspec.yaml not found")
    assert ga.repo_problem(_repo(tmp_path / "gset-test-series")) == ""
    assert "backup" in ga.repo_problem(_repo(tmp_path / "gset-test-series" / "_workbench_backup_1"))
    assert "backup" in ga.repo_problem(_repo(tmp_path / "gset_app_backups" / "x"))


def test_folders_asked_once_and_remembered(tmp_path, monkeypatch):
    repo, pdfs = _repo(tmp_path / "app"), tmp_path / "pdfs"
    pdfs.mkdir()
    monkeypatch.setattr(ga, "SETTINGS", tmp_path / "auto_settings.json")
    answers = iter([str(pdfs), str(tmp_path / "app" / "_workbench_backup_x"), str(repo)])
    monkeypatch.setattr(ga, "_ask", lambda prompt: next(answers))
    _repo(tmp_path / "app" / "_workbench_backup_x")
    s = ga.settings([])
    assert s == {"pdfs": str(pdfs), "repo": str(repo)}
    monkeypatch.setattr(ga, "_ask", lambda prompt: (_ for _ in ()).throw(AssertionError("asked again")))
    assert ga.settings([]) == s
    assert json.loads((tmp_path / "auto_settings.json").read_text(encoding="utf-8")) == s
