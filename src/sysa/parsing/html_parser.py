"""HTML text + outbound-link extraction.

``extract_html`` strips boilerplate using ``readability-lxml`` and falls back
to a permissive ``bs4`` pass when readability fails. Returns both the cleaned
text and the list of outbound links so :mod:`sysa.aggregate.course_record`
can find linked PDFs/DOCXs without a second parse.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from readability import Document

logger = logging.getLogger(__name__)


@dataclass
class ParsedHTML:
    text: str
    title: str | None = None
    links: list[str] = field(default_factory=list)


def _extract_text(soup: BeautifulSoup) -> str:
    for bad in soup(["script", "style", "noscript"]):
        bad.decompose()
    return soup.get_text(separator="\n", strip=True)


def extract_html(html: str | bytes, base_url: str | None = None) -> ParsedHTML:
    if isinstance(html, bytes):
        try:
            html = html.decode("utf-8")
        except UnicodeDecodeError:
            html = html.decode("latin1", "replace")

    title: str | None = None
    main_text = ""
    try:
        doc = Document(html)
        main_html = doc.summary(html_partial=True)
        title = (doc.short_title() or "").strip() or None
        main_text = _extract_text(BeautifulSoup(main_html, "lxml"))
    except Exception as e:
        logger.debug("readability failed: %s", e)

    full_soup = BeautifulSoup(html, "lxml")
    if not main_text:
        main_text = _extract_text(full_soup)

    if not title:
        t = full_soup.find("title")
        if t and t.string:
            title = t.string.strip()

    links: list[str] = []
    seen: set[str] = set()
    for a in full_soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "javascript:", "mailto:")):
            continue
        absolute = urljoin(base_url, href) if base_url else href
        if absolute not in seen:
            seen.add(absolute)
            links.append(absolute)

    return ParsedHTML(text=main_text, title=title, links=links)


def extract_html_file(path: Path, base_url: str | None = None) -> ParsedHTML:
    return extract_html(path.read_bytes(), base_url=base_url)
