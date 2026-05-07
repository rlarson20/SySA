"""URL-level heuristics for picking course/syllabus candidates out of a wide pool.

Source of truth for both the sitemap path (``scripts/02_filter_urls.py``) and
the fallback Scrapy crawl (``src/sysa/scraper/spiders/syllabus_spider.py``) so
both producers agree on what counts as a hit.

Keyword set is seeded from ``MVP/Exploring some html.ipynb`` (cell 13);
extension set comes from the original stub spider.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

KEYWORDS: tuple[str, ...] = (
    "syllabus",
    "syllabi",
    "course",
    "courses",
    "catalog",
    "curriculum",
    "academics",
    "departments",
    "programs",
    "majors",
    "minors",
    "undergraduate",
    "graduate",
    "schedule",
    "subject",
    "semester",
    "term",
    "credit",
    "units",
    "college",
    "school",
    "division",
)

DOCUMENT_EXTENSIONS: tuple[str, ...] = (".pdf", ".docx", ".doc", ".html", ".htm")
SYLLABUS_EXTENSIONS: tuple[str, ...] = (".pdf", ".docx", ".doc")

# Course-code detector: 2-5 letters followed by 3-4 digits in the same path
# segment (optional ``-`` or ``_`` separator). Cross-segment matches like
# ``news/2023`` are rejected by excluding ``/`` from the separator class.
COURSE_CODE_RE = re.compile(r"(?<![a-z\d])[a-z]{2,5}[\-_]?\d{3,4}(?![a-z\d])", re.IGNORECASE)

# Path segments worth boosting (beyond bare keyword match).
PATH_BOOSTS: tuple[str, ...] = (
    "/syllabus",
    "/syllabi",
    "/courses/",
    "/catalog/",
    "/academics/",
    "/departments/",
    "/programs/",
    "/curriculum",
)


def is_candidate_url(url: str) -> tuple[bool, str]:
    """Return ``(is_match, reason)`` for a URL.

    Reasons in priority order: ``extension`` > ``course_code`` > ``path_boost``
    > ``keyword`` > ``none``.
    """
    if not url:
        return False, "none"
    parsed = urlparse(url.lower())
    path = parsed.path or ""

    for ext in DOCUMENT_EXTENSIONS:
        if path.endswith(ext):
            if any(kw in path for kw in ("syllabus", "syllabi", "course", "outline")):
                return True, "extension"
            if ext in SYLLABUS_EXTENSIONS:
                return True, "extension"

    if COURSE_CODE_RE.search(path):
        return True, "course_code"

    if any(seg in path for seg in PATH_BOOSTS):
        return True, "path_boost"

    if any(kw in path for kw in KEYWORDS):
        return True, "keyword"

    return False, "none"
