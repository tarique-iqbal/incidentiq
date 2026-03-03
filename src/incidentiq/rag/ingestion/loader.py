from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from incidentiq.domain.ports.document_loader_port import DocumentLoaderPort, RawDocument

_FRONTMATTER_DELIMITER = "---"


def _split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != _FRONTMATTER_DELIMITER:
        return {}, text

    for i in range(1, len(lines)):
        if lines[i].strip() == _FRONTMATTER_DELIMITER:
            raw_frontmatter = "\n".join(lines[1:i])
            body = "\n".join(lines[i + 1 :]).strip()
            frontmatter = yaml.safe_load(raw_frontmatter) or {}
            if not isinstance(frontmatter, dict):
                raise ValueError("Frontmatter must be a YAML mapping")
            return frontmatter, body

    return {}, text


class MarkdownDocumentLoader(DocumentLoaderPort):
    """Loads markdown documents with YAML frontmatter from a directory tree."""

    def __init__(self, root: Path) -> None:
        self._root = root

    def load_all(self) -> list[RawDocument]:
        documents = []
        for path in sorted(self._root.rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            frontmatter, body = _split_frontmatter(text)
            documents.append(
                RawDocument(
                    path=str(path.relative_to(self._root)),
                    frontmatter=frontmatter,
                    body=body,
                )
            )
        return documents
