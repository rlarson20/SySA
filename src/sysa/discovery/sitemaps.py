"""Phase 1: per-university sitemap discovery.

Walks ``/sitemap.xml`` for each university (with overrides for the awkward
ones), follows redirects, recursively expands ``<sitemapindex>`` entries down
to leaf URLs, and emits a structured :class:`SitemapResult`.

Lifted from MVP notebook patterns:
- The httpx + curl-UA fallback comes from ``MVP/sitemap initial.ipynb`` (cell 2).
- Redirect handling continues the work started in ``MVP/sitemap correction.ipynb``
  (which only stored the Location header without re-fetching).
"""
from __future__ import annotations

import logging
from typing import Literal
from urllib.parse import urljoin, urlparse

import httpx
from lxml import etree
from pydantic import BaseModel

logger = logging.getLogger(__name__)

CURL_UA = "curl/8.7.1"
DEFAULT_TIMEOUT = httpx.Timeout(15.0, connect=10.0)
SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"

DEFAULT_DEPTH_CAP = 5
DEFAULT_URL_CAP = 200_000

SitemapStatus = Literal["found", "redirected_found", "not_found", "blocked", "other"]


class SitemapResult(BaseModel):
    university: str
    status: SitemapStatus
    final_sitemap_url: str | None = None
    urls: list[str] = []
    error: str | None = None


def _http_get(url: str, client: httpx.Client) -> httpx.Response | None:
    """GET with a curl-UA fallback (some uni servers 403 on 'python-httpx')."""
    try:
        resp = client.get(url)
        if resp.status_code == 403:
            resp = client.get(url, headers={"User-Agent": CURL_UA})
        return resp
    except httpx.HTTPError as e:
        logger.debug("GET %s failed: %s", url, e)
        return None


def _parse_sitemap_xml(content: bytes) -> tuple[list[str], list[str]]:
    """Return ``(child_sitemap_urls, leaf_urls)`` from a sitemap document.

    Uses a recovering parser so partially-malformed XML still yields what it can.
    """
    parser = etree.XMLParser(recover=True, huge_tree=True)
    try:
        root = etree.fromstring(content, parser=parser)
    except etree.XMLSyntaxError as e:
        logger.debug("XML parse failed: %s", e)
        return [], []
    if root is None:
        return [], []

    children: list[str] = []
    leaves: list[str] = []
    tag = etree.QName(root).localname if root.tag else ""
    if tag == "sitemapindex":
        for sm in root.findall(f"{SITEMAP_NS}sitemap"):
            loc = sm.findtext(f"{SITEMAP_NS}loc")
            if loc:
                children.append(loc.strip())
    elif tag == "urlset":
        for u in root.findall(f"{SITEMAP_NS}url"):
            loc = u.findtext(f"{SITEMAP_NS}loc")
            if loc:
                leaves.append(loc.strip())
    return children, leaves


def fetch_sitemap(
    university: str,
    sitemap_url: str,
    *,
    depth_cap: int = DEFAULT_DEPTH_CAP,
    url_cap: int = DEFAULT_URL_CAP,
    client: httpx.Client | None = None,
) -> SitemapResult:
    """Resolve and recursively expand a sitemap into a flat URL list."""
    owns_client = client is None
    client = client or httpx.Client(
        follow_redirects=True,
        timeout=DEFAULT_TIMEOUT,
        headers={"User-Agent": "sysa-sitemap-bot/0.1 (+research)"},
    )
    try:
        seen: set[str] = set()
        leaves: list[str] = []
        # BFS over sitemap-index nodes; (url, depth)
        stack: list[tuple[str, int]] = [(sitemap_url, 0)]
        final_url: str | None = None
        redirected = False

        while stack:
            cur, depth = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            if depth > depth_cap:
                logger.warning("%s: depth cap hit at %s", university, cur)
                continue
            resp = _http_get(cur, client)
            if resp is None:
                if final_url is None:
                    return SitemapResult(
                        university=university,
                        status="other",
                        final_sitemap_url=cur,
                        error="network_error",
                    )
                continue

            if final_url is None:
                final_url = str(resp.url)
                if str(resp.url) != sitemap_url:
                    redirected = True

            if resp.status_code == 404:
                if final_url == cur:
                    return SitemapResult(
                        university=university,
                        status="not_found",
                        final_sitemap_url=str(resp.url),
                    )
                continue
            if resp.status_code in (401, 403):
                if final_url == cur:
                    return SitemapResult(
                        university=university,
                        status="blocked",
                        final_sitemap_url=str(resp.url),
                        error=f"http_{resp.status_code}",
                    )
                continue
            if resp.status_code >= 400:
                if final_url == cur:
                    return SitemapResult(
                        university=university,
                        status="other",
                        final_sitemap_url=str(resp.url),
                        error=f"http_{resp.status_code}",
                    )
                continue

            children, page_leaves = _parse_sitemap_xml(resp.content)
            for c in children:
                stack.append((urljoin(str(resp.url), c), depth + 1))
            for l in page_leaves:
                leaves.append(l)
                if len(leaves) >= url_cap:
                    logger.warning("%s: URL cap %d hit", university, url_cap)
                    stack.clear()
                    break

        if not leaves and final_url is None:
            return SitemapResult(university=university, status="other", error="no_response")

        # Deduplicate while preserving order.
        deduped: list[str] = []
        seen_leaves: set[str] = set()
        for u in leaves:
            if u not in seen_leaves:
                seen_leaves.add(u)
                deduped.append(u)

        if not deduped:
            return SitemapResult(
                university=university,
                status="not_found" if final_url is None else "other",
                final_sitemap_url=final_url,
                error="empty_sitemap",
            )

        return SitemapResult(
            university=university,
            status="redirected_found" if redirected else "found",
            final_sitemap_url=final_url,
            urls=deduped,
        )
    finally:
        if owns_client:
            client.close()


def domain_of(url: str) -> str:
    return urlparse(url).netloc
