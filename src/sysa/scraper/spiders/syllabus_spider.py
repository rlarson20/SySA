"""Fallback Scrapy spider for unis whose sitemap path failed.

The sitemap-based path (``scripts/02_filter_urls.py``) is the primary producer
of ``candidate_urls``. This spider runs only for universities whose
``sitemap_status`` is ``not_found`` / ``blocked`` / ``other``.

The match logic delegates to :func:`sysa.discovery.filters.is_candidate_url`
so both producers agree on what counts as a hit.
"""
from __future__ import annotations

import logging
from urllib.parse import urlparse

import scrapy

from sysa.config.logging_config import setup_logging
from sysa.db import connect
from sysa.discovery.filters import is_candidate_url

setup_logging()
logger = logging.getLogger(__name__)


class SyllabusSpider(scrapy.Spider):
    """Crawl a single university's homepage looking for course/syllabus URLs."""

    name = "syllabus_spider"

    custom_settings = {
        "ROBOTSTXT_OBEY": True,
        "DEPTH_LIMIT": 3,
        "AUTOTHROTTLE_ENABLED": True,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 1.0,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
        "USER_AGENT": "sysa-fallback-bot/0.1 (+research)",
    }

    def __init__(self, university: str, start_url: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.university = university
        self.start_urls = [start_url]
        self.allowed_domains = [urlparse(start_url).netloc]
        self._conn = connect()
        logger.info(
            "SyllabusSpider for %s starting at %s (allowed=%s)",
            university,
            start_url,
            self.allowed_domains,
        )

    def parse(self, response):
        from scrapy.http import Response

        if not isinstance(response, Response):
            return
        ctype = response.headers.get("Content-Type", b"").decode("latin1", "replace").lower()
        # Only follow links from HTML pages.
        if "html" not in ctype and not response.url.lower().endswith((".htm", ".html", "/")):
            return

        for raw in response.css("a::attr(href)").getall():
            absolute = response.urljoin(raw)
            domain = urlparse(absolute).netloc
            if domain and domain not in self.allowed_domains:
                continue

            matched, reason = is_candidate_url(absolute)
            if matched:
                self._conn.execute(
                    "INSERT OR IGNORE INTO candidate_urls (university, url, reason, source) "
                    "VALUES (?, ?, ?, ?)",
                    (self.university, absolute, reason, "crawl"),
                )
                # Don't recurse into binary documents.
                if absolute.lower().endswith((".pdf", ".doc", ".docx")):
                    continue

            if absolute.startswith(("http://", "https://")):
                yield scrapy.Request(absolute, callback=self.parse)

    def closed(self, reason):
        self._conn.close()
        logger.info("SyllabusSpider for %s closed: %s", self.university, reason)
