"""Async HTTP downloader with per-host rate limiting.

Writes raw bytes to ``data/raw/<university_slug>/<sha256>.<ext>`` and a
metadata row to the SQLite ``documents`` table. Honours ``robots.txt`` via
``urllib.robotparser`` and rate-limits each host with ``aiolimiter``.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
from aiolimiter import AsyncLimiter

from sysa.db import REPO_ROOT, connect

logger = logging.getLogger(__name__)

USER_AGENT = "sysa-fetch-bot/0.1 (+research)"
RAW_ROOT = REPO_ROOT / "data" / "raw"
DEFAULT_RATE = 1  # requests per second per host


def slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", name).strip("_").lower()
    return s or "unknown"


def _ext_for(url: str, content_type: str | None) -> str:
    suffix = Path(urlparse(url).path).suffix.lower()
    if suffix in (".pdf", ".docx", ".doc", ".html", ".htm"):
        return suffix
    ct = (content_type or "").lower()
    if "pdf" in ct:
        return ".pdf"
    if "html" in ct or "xhtml" in ct:
        return ".html"
    if "wordprocessingml" in ct:
        return ".docx"
    if "msword" in ct:
        return ".doc"
    return ".bin"


@dataclass
class DownloadResult:
    url: str
    raw_path: Path | None
    content_sha: str | None
    content_type: str | None
    byte_size: int
    status_code: int
    error: str | None = None


class HostLimiterRegistry:
    def __init__(self, rate: int = DEFAULT_RATE):
        self.rate = rate
        self._limiters: dict[str, AsyncLimiter] = {}

    def get(self, host: str) -> AsyncLimiter:
        if host not in self._limiters:
            self._limiters[host] = AsyncLimiter(self.rate, 1)
        return self._limiters[host]


class RobotsCache:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        self._cache: dict[str, RobotFileParser] = {}
        self._lock = asyncio.Lock()

    async def can_fetch(self, url: str) -> bool:
        parsed = urlparse(url)
        host = parsed.netloc
        if not host:
            return False
        async with self._lock:
            if host not in self._cache:
                rp = RobotFileParser()
                robots_url = f"{parsed.scheme}://{host}/robots.txt"
                try:
                    resp = await self.client.get(robots_url, timeout=10.0)
                    if resp.status_code < 400:
                        rp.parse(resp.text.splitlines())
                    else:
                        rp.parse([])  # empty -> allow all
                except httpx.HTTPError as e:
                    logger.debug("robots fetch failed for %s: %s", host, e)
                    rp.parse([])
                self._cache[host] = rp
        return self._cache[host].can_fetch(USER_AGENT, url)


async def _fetch_one(
    url: str,
    university: str,
    client: httpx.AsyncClient,
    limiters: HostLimiterRegistry,
    robots: RobotsCache,
) -> DownloadResult:
    parsed = urlparse(url)
    host = parsed.netloc
    if not await robots.can_fetch(url):
        return DownloadResult(url, None, None, None, 0, 0, error="robots_disallow")
    async with limiters.get(host):
        try:
            resp = await client.get(url, timeout=30.0)
        except httpx.HTTPError as e:
            return DownloadResult(url, None, None, None, 0, 0, error=f"http_error:{e}")
    if resp.status_code >= 400:
        return DownloadResult(
            url, None, None, resp.headers.get("Content-Type"), 0, resp.status_code,
            error=f"http_{resp.status_code}",
        )
    body = resp.content
    sha = hashlib.sha256(body).hexdigest()
    ct = resp.headers.get("Content-Type")
    ext = _ext_for(str(resp.url), ct)
    out_dir = RAW_ROOT / slugify(university)
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / f"{sha}{ext}"
    if not raw_path.exists():
        raw_path.write_bytes(body)
    return DownloadResult(
        url=url,
        raw_path=raw_path,
        content_sha=sha,
        content_type=ct,
        byte_size=len(body),
        status_code=resp.status_code,
    )


def _record_document(conn: sqlite3.Connection, university: str, result: DownloadResult) -> None:
    conn.execute(
        """
        INSERT INTO documents (
            university, source_url, content_sha, content_type, byte_size,
            raw_path, parser_status, parser_error
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(source_url) DO UPDATE SET
            content_sha = excluded.content_sha,
            content_type = excluded.content_type,
            byte_size = excluded.byte_size,
            raw_path = excluded.raw_path,
            parser_status = excluded.parser_status,
            parser_error = excluded.parser_error,
            fetched_at = CURRENT_TIMESTAMP
        """,
        (
            university,
            result.url,
            result.content_sha,
            result.content_type,
            result.byte_size,
            str(result.raw_path) if result.raw_path else None,
            "PENDING" if result.error is None else "FAILED",
            result.error,
        ),
    )


async def download_urls(
    pairs: list[tuple[str, str]],
    *,
    rate: int = DEFAULT_RATE,
    concurrency: int = 8,
) -> list[DownloadResult]:
    """Download a list of ``(university, url)`` pairs.

    Persists each result into ``documents`` and returns them in order. Failed
    downloads are recorded with ``parser_status='FAILED'``.
    """
    conn = connect()
    sem = asyncio.Semaphore(concurrency)
    headers = {"User-Agent": USER_AGENT}
    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        limiters = HostLimiterRegistry(rate=rate)
        robots = RobotsCache(client)

        async def bound(uni: str, url: str) -> DownloadResult:
            async with sem:
                result = await _fetch_one(url, uni, client, limiters, robots)
                _record_document(conn, uni, result)
                return result

        results = await asyncio.gather(*(bound(u, url) for u, url in pairs))
    conn.close()
    return results
