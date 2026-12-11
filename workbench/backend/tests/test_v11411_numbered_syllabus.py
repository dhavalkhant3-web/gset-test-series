"""V1.14.11: numbered unit headings with the number on its own line, after a contents list (all subjects)."""
import autonomous as a

NAMES = ["Molecules of life", "Cellular organization", "Fundamental processes", "Cell signaling",
         "Developmental biology", "Plant physiology"]


def _pages():
    toc = "\n".join(f"{i}.\n{n}" for i, n in enumerate(NAMES, 1))
    body = []
    for i, n in enumerate(NAMES, 1):
        head = f"{i}.\n{n.upper()}" if i % 2 else f"{i}. {n}"
        body.append(head + "\nA. topic words about " + n + " in detail, enzymes and membranes.\n"
                    "1. first sub item text\n2. second sub item text")
    return [(1, "GSET SYLLABUS\n" + toc, 1), (2, "\n".join(body), 1)]


def test_units_read_from_section_headings_not_contents():
    u = a.parse_numbered_units(_pages())
    assert [x["unit_no"] for x in u] == [str(i) for i in range(1, 7)]
    assert all(x["page"] == 2 and "topic words" in x["description"] for x in u)
    assert u[0]["unit_name"] == "Molecules Of Life" and u[1]["unit_name"] == "Cellular organization"
    assert a.syllabus_units_trustworthy(u)[0]


def test_sub_lists_are_not_units():
    u = a.parse_numbered_units(_pages())
    assert "first sub item" in u[2]["description"]


def test_untrusted_old_units_are_replaced_once(tmp_path):
    import sqlite3
    import gset_classifier as gc
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE pdf_files(sha256, stored_name, doc_type, subject_code)")
    c.execute("CREATE TABLE syllabus_units(id PRIMARY KEY, paper_id, unit_name, description, subject_code, "
              "source_sha256, source_page, unit_no, status, created_at)")
    (tmp_path / "s.pdf").write_bytes(b"%PDF")
    c.execute("INSERT INTO pdf_files VALUES('abc', 's.pdf', ?, '04')", (gc.SYLLABUS,))
    for i, n in enumerate(("5", "8", "10"), 1):          # what the old reader kept
        c.execute("INSERT INTO syllabus_units VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (f"abc-u{i}", None, f"Old {n}", "t" * 3000, "04", "abc", 1, n, "AUTO_EXTRACTED", ""))

    class WB:
        uploads = tmp_path
        audits = []

        def _pages_with_ocr(self, path, sha, code):
            return _pages(), 99, False

        def audit(self, c, who, what, kind, ref, data):
            self.audits.append(what)

    wb, replaced = WB(), set()
    assert a._retry_syllabus_units(wb, c, "04", replaced) == 6 and replaced == {"04"}
    rows = c.execute("SELECT unit_no FROM syllabus_units ORDER BY source_page, id").fetchall()
    assert len(rows) == 6 and "syllabus_units_reread" in wb.audits
    assert a._retry_syllabus_units(wb, c, "04", set()) == 0          # trusted now: not read again
