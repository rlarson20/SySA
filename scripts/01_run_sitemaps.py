"""Phase 1 driver: walk every university's sitemap and persist to SQLite."""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import httpx
from tqdm import tqdm

from sysa.config.logging_config import setup_logging
from sysa.db import REPO_ROOT, connect
from sysa.discovery.sitemaps import (
    DEFAULT_TIMEOUT,
    SitemapResult,
    fetch_sitemap,
)

logger = logging.getLogger(__name__)


def to_default_sitemap(homepage: str) -> str:
    base = homepage.rstrip("/")
    return f"{base}/sitemap.xml"


def load_universities(path: Path) -> list[tuple[str, str]]:
    """Returns (name, sitemap_url) for each entry in school-links.json."""
    raw = json.loads(path.read_text())
    out: list[tuple[str, str]] = []
    for _, value in raw.items():
        name, homepage, *rest = value
        sitemap_url: str | None = None
        if rest and isinstance(rest[-1], dict) and rest[-1].get("sitemap"):
            sitemap_url = rest[-1]["sitemap"]
        if not sitemap_url:
            sitemap_url = to_default_sitemap(homepage)
        out.append((name, sitemap_url))
    return out


def load_overrides(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    raw = json.loads(path.read_text())
    return {k: v for k, v in raw.items() if not k.startswith("_") and isinstance(v, str)}


def upsert_result(conn, result: SitemapResult) -> None:
    conn.execute(
        """
        INSERT INTO sitemap_status (university, status, final_sitemap_url, url_count, error)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(university) DO UPDATE SET
            status = excluded.status,
            final_sitemap_url = excluded.final_sitemap_url,
            url_count = excluded.url_count,
            error = excluded.error,
            fetched_at = CURRENT_TIMESTAMP
        """,
        (
            result.university,
            result.status,
            result.final_sitemap_url,
            len(result.urls),
            result.error,
        ),
    )
    conn.execute("DELETE FROM sitemap_urls WHERE university = ?", (result.university,))
    if result.urls:
        conn.executemany(
            "INSERT OR IGNORE INTO sitemap_urls (university, url) VALUES (?, ?)",
            [(result.university, u) for u in result.urls],
        )


def main() -> int:
    setup_logging()
    parser = argparse.ArgumentParser(description="Phase 1: sitemap discovery")
    parser.add_argument(
        "--universities",
        default=str(REPO_ROOT / "data" / "universities.json"),
    )
    parser.add_argument(
        "--overrides",
        default=str(REPO_ROOT / "data" / "sitemap_overrides.json"),
    )
    parser.add_argument("--limit", type=int, default=None, help="Cap how many to process")
    parser.add_argument("--only", default=None, help="Only run for this university name")
    args = parser.parse_args()

    unis = load_universities(Path(args.universities))
    overrides = load_overrides(Path(args.overrides))
    if args.only:
        unis = [u for u in unis if u[0] == args.only]
    if args.limit:
        unis = unis[: args.limit]
    logger.info("Processing %d universities", len(unis))

    conn = connect()
    client = httpx.Client(
        follow_redirects=True,
        timeout=DEFAULT_TIMEOUT,
        headers={"User-Agent": "sysa-sitemap-bot/0.1 (+research)"},
    )
    try:
        for name, sm_url in tqdm(unis, desc="sitemaps"):
            target = overrides.get(name, sm_url)
            try:
                result = fetch_sitemap(name, target, client=client)
            except Exception as e:  # pragma: no cover - last-ditch safety net
                logger.exception("unhandled error on %s", name)
                result = SitemapResult(
                    university=name, status="other", final_sitemap_url=target, error=str(e)
                )
            upsert_result(conn, result)
            logger.info(
                "%s -> %s (%d urls)", name, result.status, len(result.urls)
            )
    finally:
        client.close()
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
