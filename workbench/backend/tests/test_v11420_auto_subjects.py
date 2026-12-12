"""V1.14.20: AUTO_GSET writes only the subjects of the PDF folder given now (a Political Science run must not
rewrite Life Sciences); a code option is the same in both languages; misread list labels follow the English."""
import sqlite3

import gset_auto
import scan_layout
import workbench_core as core


def test_folder_subjects(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    con = sqlite3.connect(str(data / "workbench.sqlite3"))
    con.execute("CREATE TABLE pdf_files(original_name TEXT, subject_code TEXT)")
    con.executemany("INSERT INTO pdf_files VALUES(?,?)", [("nov2511.pdf", "11"), ("nov2511 (1).pdf", "11"),
                                                          ("nov2504.pdf", "04"), ("11g.pdf", None)])
    con.commit()
    con.close()
    folder = tmp_path / "pdfs"
    folder.mkdir()
    for n in ("nov2511.pdf", "nov2511 (1).pdf", "11g.pdf"):
        (folder / n).write_bytes(b"%PDF")
    monkeypatch.setattr(gset_auto, "DATA", data)
    assert gset_auto.folder_subjects(folder) == ["11"]


def test_labels_of_indic_column_follow_english_column():
    eng = "6. Which are true ?\na. One.\nb. Two.\nc. Three.\n(A) a and b (B) b and c\n7. Next ?\n"
    guj = "6. કયાં સાચાં છે ?\nથ. એક.\n9. બે.\n૦. ત્રણ.\n(A) a અને b (B) b અને c\n7. આગળ ?\n"
    out = scan_layout.align_indic_column(eng, guj)
    assert "\na. એક.\nb. બે.\nc. ત્રણ.\n" in out and out.endswith("7. આગળ ?")
    # counts differ: nothing changed
    assert scan_layout.align_indic_column(eng, guj.replace("૦. ત્રણ.\n", "")) == guj.replace("૦. ત્રણ.\n", "").rstrip("\n")


def test_code_option():
    assert core._code_only("a, c and d") and core._code_only("i ii iv iii") and not core._code_only("Plato")
