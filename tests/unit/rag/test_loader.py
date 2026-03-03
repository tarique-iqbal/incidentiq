from pathlib import Path

import pytest

from incidentiq.rag.ingestion.loader import MarkdownDocumentLoader


def test_loads_frontmatter_and_body(tmp_path: Path) -> None:
    doc_path = tmp_path / "runbook.md"
    doc_path.write_text(
        "---\ntitle: Test Runbook\ntype: runbook\n---\n# Test Runbook\nBody content.\n"
    )

    loader = MarkdownDocumentLoader(tmp_path)
    documents = loader.load_all()

    assert len(documents) == 1
    document = documents[0]
    assert document.path == "runbook.md"
    assert document.frontmatter == {"title": "Test Runbook", "type": "runbook"}
    assert document.body == "# Test Runbook\nBody content."


def test_loads_nested_directories(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "one.md").write_text("---\ntitle: One\n---\nBody one")
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "two.md").write_text("---\ntitle: Two\n---\nBody two")

    loader = MarkdownDocumentLoader(tmp_path)
    documents = loader.load_all()

    paths = {d.path for d in documents}
    assert paths == {"a/one.md", "b/two.md"}


def test_handles_missing_frontmatter(tmp_path: Path) -> None:
    doc_path = tmp_path / "plain.md"
    doc_path.write_text("Just a plain document, no frontmatter.")

    loader = MarkdownDocumentLoader(tmp_path)
    documents = loader.load_all()

    assert documents[0].frontmatter == {}
    assert documents[0].body == "Just a plain document, no frontmatter."


def test_rejects_non_mapping_frontmatter(tmp_path: Path) -> None:
    doc_path = tmp_path / "bad.md"
    doc_path.write_text("---\n- just\n- a\n- list\n---\nBody")

    loader = MarkdownDocumentLoader(tmp_path)
    with pytest.raises(ValueError, match="Frontmatter must be a YAML mapping"):
        loader.load_all()


def test_empty_directory_yields_no_documents(tmp_path: Path) -> None:
    loader = MarkdownDocumentLoader(tmp_path)
    assert loader.load_all() == []
