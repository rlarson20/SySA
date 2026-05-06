"""DOCX text extraction via python-docx."""
from __future__ import annotations

import logging
from pathlib import Path

import docx  # python-docx

logger = logging.getLogger(__name__)


def extract_text_from_docx(file_path: Path) -> str | None:
    if not file_path.is_file() or file_path.suffix.lower() != ".docx":
        logger.error("Invalid docx file: %s", file_path)
        return None
    try:
        document = docx.Document(str(file_path))
    except Exception as e:
        logger.error("Failed to open docx %s: %s", file_path, e)
        return None
    parts: list[str] = []
    for para in document.paragraphs:
        if para.text:
            parts.append(para.text)
    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                parts.append(row_text)
    return "\n".join(parts)
