"""Local MIT OpenCourseWare corpus loader.

The OCW data lives outside the repo (it's large). The loader walks
``$SYSA_OCW_DIR`` (default ``~/mit-ocw_courses/``) and ingests each course
into the same ``course_records`` table used by the scraper, with
``university='mit-ocw'``. This gives Phase 4 a known-clean corpus to
sanity-check against.

Expected layout (best-effort — adapts to what's there):
    <SYSA_OCW_DIR>/<course-slug>/...html
    <SYSA_OCW_DIR>/<course-slug>/...md
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from sysa.aggregate.course_record import CourseRecord, upsert_course_record
from sysa.db import connect
from sysa.parsing.html_parser import extract_html

logger = logging.getLogger(__name__)


def ocw_root() -> Path:
    raw = os.environ.get("SYSA_OCW_DIR", "~/mit-ocw_courses")
    return Path(raw).expanduser().resolve()


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        logger.debug("could not read %s: %s", path, e)
        return ""


def _course_text(course_dir: Path) -> tuple[str, str | None]:
    """Aggregate every .md and (cleaned) .html file in a course directory."""
    parts: list[str] = []
    title: str | None = None
    for md in sorted(course_dir.rglob("*.md")):
        parts.append(_read_text(md))
    for html in sorted(course_dir.rglob("*.html")):
        parsed = extract_html(_read_text(html))
        if parsed.text:
            parts.append(parsed.text)
        if title is None and parsed.title:
            title = parsed.title
    return "\n\n".join(p for p in parts if p), title


def load_ocw_into_db(*, limit: int | None = None) -> int:
    """Load every course directory under ``$SYSA_OCW_DIR`` into ``course_records``.

    Returns the number of records written (skipped courses with empty text don't count).
    """
    root = ocw_root()
    if not root.is_dir():
        raise FileNotFoundError(f"OCW corpus not found at {root}; set SYSA_OCW_DIR")

    course_dirs = sorted(p for p in root.iterdir() if p.is_dir())
    if limit:
        course_dirs = course_dirs[:limit]

    conn = connect()
    written = 0
    try:
        for course_dir in course_dirs:
            slug = course_dir.name
            text, title = _course_text(course_dir)
            if not text.strip():
                continue
            record = CourseRecord(
                university="mit-ocw",
                landing_url=f"ocw://{slug}",
                landing_text=text,
                title=title or slug,
                linked_doc_paths=[],
                combined_text=text,
            )
            upsert_course_record(conn, record)
            written += 1
    finally:
        conn.close()
    logger.info("OCW: wrote %d course records", written)
    return written
