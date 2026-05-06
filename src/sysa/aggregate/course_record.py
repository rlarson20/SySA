"""Build a ``CourseRecord`` from a landing page + linked syllabus documents.

A ``CourseRecord`` is one row in the SQLite ``course_records`` table — a
landing page's text plus the parsed text of any directly-linked PDF/DOCX on
the same domain. This is the unit of input to the Phase 4 vectorizer.
"""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from sysa.db import connect
from sysa.fetch.downloader import _fetch_one  # internal but stable for our needs
from sysa.fetch.downloader import HostLimiterRegistry, RobotsCache, USER_AGENT
from sysa.parsing.dispatcher import extract

logger = logging.getLogger(__name__)


@dataclass
class CourseRecord:
    university: str
    landing_url: str
    landing_text: str = ""
    title: str | None = None
    linked_doc_paths: list[str] = field(default_factory=list)
    combined_text: str = ""


def build_record_from_landing(
    university: str,
    landing_url: str,
    landing_path: Path,
    landing_content_type: str | None,
) -> CourseRecord:
    """Synchronous helper: parse a landing HTML, return a record without linked docs.

    Use :func:`fetch_and_build_record` for the full async flow that downloads
    linked PDFs/DOCXs.
    """
    parsed = extract(landing_path, landing_content_type, base_url=landing_url)
    return CourseRecord(
        university=university,
        landing_url=landing_url,
        landing_text=parsed.text,
        title=parsed.title,
        linked_doc_paths=[],
        combined_text=parsed.text,
    )


async def fetch_and_build_record(
    university: str,
    landing_url: str,
    landing_path: Path,
    landing_content_type: str | None,
    *,
    client,
    limiters: HostLimiterRegistry,
    robots: RobotsCache,
    max_linked: int = 5,
) -> CourseRecord:
    """Parse a landing page, download up to ``max_linked`` same-domain syllabus
    docs, and return the combined record.
    """
    parsed = extract(landing_path, landing_content_type, base_url=landing_url)
    landing_host = urlparse(landing_url).netloc.lower()

    syllabus_links: list[str] = []
    for link in parsed.links:
        if not link.lower().endswith((".pdf", ".docx", ".doc")):
            continue
        if urlparse(link).netloc.lower() != landing_host:
            continue
        if link not in syllabus_links:
            syllabus_links.append(link)
        if len(syllabus_links) >= max_linked:
            break

    linked_paths: list[str] = []
    linked_texts: list[str] = []
    if syllabus_links:
        results = await asyncio.gather(
            *(_fetch_one(u, university, client, limiters, robots) for u in syllabus_links),
            return_exceptions=True,
        )
        for r in results:
            if isinstance(r, BaseException) or r.error or r.raw_path is None:
                continue
            linked_paths.append(str(r.raw_path))
            doc = extract(r.raw_path, r.content_type, base_url=landing_url)
            if doc.text:
                linked_texts.append(doc.text)

    combined = "\n\n".join(t for t in [parsed.text, *linked_texts] if t)
    return CourseRecord(
        university=university,
        landing_url=landing_url,
        landing_text=parsed.text,
        title=parsed.title,
        linked_doc_paths=linked_paths,
        combined_text=combined,
    )


def upsert_course_record(conn, record: CourseRecord) -> int:
    cursor = conn.execute(
        """
        INSERT INTO course_records (
            university, landing_url, landing_text, linked_doc_paths,
            combined_text, title
        ) VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(landing_url) DO UPDATE SET
            university = excluded.university,
            landing_text = excluded.landing_text,
            linked_doc_paths = excluded.linked_doc_paths,
            combined_text = excluded.combined_text,
            title = excluded.title
        """,
        (
            record.university,
            record.landing_url,
            record.landing_text,
            json.dumps(record.linked_doc_paths),
            record.combined_text,
            record.title,
        ),
    )
    return cursor.lastrowid or 0
