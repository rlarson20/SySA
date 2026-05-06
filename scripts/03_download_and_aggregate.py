"""Phase 3 driver: download candidate landing pages, aggregate course records."""
from __future__ import annotations

import argparse
import asyncio
import logging

import httpx
from tqdm.asyncio import tqdm_asyncio

from sysa.aggregate.course_record import (
    fetch_and_build_record,
    upsert_course_record,
)
from sysa.config.logging_config import setup_logging
from sysa.db import connect
from sysa.fetch.downloader import (
    DEFAULT_RATE,
    HostLimiterRegistry,
    RobotsCache,
    USER_AGENT,
    _fetch_one,
    _record_document,
)

logger = logging.getLogger(__name__)


async def run(university: str | None, limit: int | None, rate: int, concurrency: int) -> int:
    conn = connect()
    if university:
        rows = conn.execute(
            "SELECT university, url FROM candidate_urls WHERE university = ?",
            (university,),
        ).fetchall()
    else:
        rows = conn.execute("SELECT university, url FROM candidate_urls").fetchall()
    if limit:
        rows = rows[:limit]
    logger.info("Processing %d candidates", len(rows))

    sem = asyncio.Semaphore(concurrency)
    written = 0
    async with httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client:
        limiters = HostLimiterRegistry(rate=rate)
        robots = RobotsCache(client)

        async def process(uni: str, url: str) -> None:
            nonlocal written
            async with sem:
                landing = await _fetch_one(url, uni, client, limiters, robots)
                _record_document(conn, uni, landing)
                if landing.error or landing.raw_path is None:
                    return
                record = await fetch_and_build_record(
                    uni,
                    landing.url,
                    landing.raw_path,
                    landing.content_type,
                    client=client,
                    limiters=limiters,
                    robots=robots,
                )
                if not record.combined_text.strip():
                    return
                upsert_course_record(conn, record)
                written += 1

        await tqdm_asyncio.gather(*(process(r["university"], r["url"]) for r in rows))
    conn.close()
    logger.info("course_records written: %d", written)
    return 0


def main() -> int:
    setup_logging()
    parser = argparse.ArgumentParser(description="Phase 3: download + aggregate")
    parser.add_argument("--only", default=None, help="Restrict to one university name")
    parser.add_argument("--limit", type=int, default=None, help="Cap candidates processed")
    parser.add_argument("--rate", type=int, default=DEFAULT_RATE)
    parser.add_argument("--concurrency", type=int, default=8)
    args = parser.parse_args()
    return asyncio.run(run(args.only, args.limit, args.rate, args.concurrency))


if __name__ == "__main__":
    raise SystemExit(main())
