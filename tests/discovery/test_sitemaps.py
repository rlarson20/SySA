"""Sitemap discovery tests using respx to mock httpx."""
from __future__ import annotations

import httpx
import pytest

from sysa.discovery.sitemaps import _parse_sitemap_xml, fetch_sitemap

URLSET = b"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://uni.edu/page1</loc></url>
  <url><loc>https://uni.edu/page2</loc></url>
</urlset>"""

INDEX = b"""<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <sitemap><loc>https://uni.edu/sm-a.xml</loc></sitemap>
  <sitemap><loc>https://uni.edu/sm-b.xml</loc></sitemap>
</sitemapindex>"""


def test_parse_urlset():
    children, leaves = _parse_sitemap_xml(URLSET)
    assert children == []
    assert leaves == ["https://uni.edu/page1", "https://uni.edu/page2"]


def test_parse_index():
    children, leaves = _parse_sitemap_xml(INDEX)
    assert children == ["https://uni.edu/sm-a.xml", "https://uni.edu/sm-b.xml"]
    assert leaves == []


def test_parse_malformed_returns_empty():
    children, leaves = _parse_sitemap_xml(b"not xml at all")
    assert children == []
    assert leaves == []


class _MockTransport(httpx.MockTransport):
    """Small wrapper that routes by URL string."""

    def __init__(self, routes: dict):
        def handler(request: httpx.Request) -> httpx.Response:
            url = str(request.url)
            if url in routes:
                payload = routes[url]
                if isinstance(payload, tuple):
                    status, body = payload
                else:
                    status, body = 200, payload
                return httpx.Response(status, content=body)
            return httpx.Response(404, content=b"not found")

        super().__init__(handler)


def _client(routes):
    return httpx.Client(transport=_MockTransport(routes), follow_redirects=True)


def test_fetch_sitemap_simple_urlset():
    routes = {"https://uni.edu/sitemap.xml": URLSET}
    with _client(routes) as c:
        r = fetch_sitemap("Uni", "https://uni.edu/sitemap.xml", client=c)
    assert r.status == "found"
    assert r.urls == ["https://uni.edu/page1", "https://uni.edu/page2"]


def test_fetch_sitemap_walks_index():
    routes = {
        "https://uni.edu/sitemap.xml": INDEX,
        "https://uni.edu/sm-a.xml": URLSET,
        "https://uni.edu/sm-b.xml": (
            b"""<?xml version="1.0"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://uni.edu/page3</loc></url>
</urlset>"""
        ),
    }
    with _client(routes) as c:
        r = fetch_sitemap("Uni", "https://uni.edu/sitemap.xml", client=c)
    assert r.status == "found"
    assert set(r.urls) == {
        "https://uni.edu/page1",
        "https://uni.edu/page2",
        "https://uni.edu/page3",
    }


def test_fetch_sitemap_404():
    with _client({}) as c:
        r = fetch_sitemap("Uni", "https://uni.edu/sitemap.xml", client=c)
    assert r.status == "not_found"
    assert r.urls == []


def test_fetch_sitemap_blocked():
    routes = {"https://uni.edu/sitemap.xml": (403, b"forbidden")}
    with _client(routes) as c:
        r = fetch_sitemap("Uni", "https://uni.edu/sitemap.xml", client=c)
    assert r.status == "blocked"


def test_fetch_sitemap_dedupes():
    repeated = b"""<?xml version="1.0"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://uni.edu/x</loc></url>
  <url><loc>https://uni.edu/x</loc></url>
</urlset>"""
    routes = {"https://uni.edu/sitemap.xml": repeated}
    with _client(routes) as c:
        r = fetch_sitemap("Uni", "https://uni.edu/sitemap.xml", client=c)
    assert r.urls == ["https://uni.edu/x"]
