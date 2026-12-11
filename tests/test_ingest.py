"""TEST-1: documents become located passages (REQ-1)."""

from vsdraft.reader import read_documents


def test_broken_and_unsupported_files_are_named_and_skipped(tmp_path):
    (tmp_path / "ok.csv").write_text("a,b\n1,2\n", "utf-8")
    (tmp_path / "broken.pdf").write_bytes(b"not a pdf")
    (tmp_path / "note.docx").write_bytes(b"x")
    problems = []
    documents = read_documents(tmp_path, problems)
    assert documents == {"ok.csv": {"row 1": "a | b", "row 2": "1 | 2"}}
    assert [p.split(":")[0] for p in problems] == ["broken.pdf", "note.docx"]
