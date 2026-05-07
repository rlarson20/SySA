"""Pick a parser by content-type, then by extension as a fallback.

Servers mis-label often enough that ``content_type`` alone is unreliable; the
file extension is the secondary signal. Returns a ``ParsedDoc`` with the
extracted text and (for HTML) the outbound links.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from sysa.parsing.docx_parser import extract_text_from_docx
from sysa.parsing.html_parser import extract_html_file
from sysa.parsing.pdf_parser import extract_text_from_pdf

logger = logging.getLogger(__name__)


@dataclass
class ParsedDoc:
    text: str
    title: str | None = None
    links: list[str] = field(default_factory=list)
    kind: str = "unknown"  # "pdf" | "html" | "docx" | "unknown"


def _kind_from(content_type: str | None, suffix: str) -> str:
    ct = (content_type or "").lower()
    if "pdf" in ct:
        return "pdf"
    if "html" in ct or "xhtml" in ct:
        return "html"
    if "wordprocessingml" in ct or "msword" in ct:
        return "docx"
    s = suffix.lower()
    if s == ".pdf":
        return "pdf"
    if s in (".html", ".htm"):
        return "html"
    if s == ".docx":
        return "docx"
    return "unknown"


def extract(path: Path, content_type: str | None = None, base_url: str | None = None) -> ParsedDoc:
    kind = _kind_from(content_type, path.suffix)
    if kind == "pdf":
        text = extract_text_from_pdf(path) or ""
        return ParsedDoc(text=text, kind="pdf")
    if kind == "html":
        parsed = extract_html_file(path, base_url=base_url)
        return ParsedDoc(text=parsed.text, title=parsed.title, links=parsed.links, kind="html")
    if kind == "docx":
        text = extract_text_from_docx(path) or ""
        return ParsedDoc(text=text, kind="docx")
    logger.warning("unknown content type for %s (ct=%s)", path, content_type)
    return ParsedDoc(text="", kind="unknown")
