"""Phase 2 driver: filter sitemap URLs into candidate course/syllabus URLs."""
from __future__ import annotations

import argparse
import logging

from tqdm import tqdm

from sysa.config.logging_config import setup_logging
from sysa.db import connect
from sysa.discovery.filters import is_candidate_url

logger = logging.getLogger(__name__)


def main() -> int:
    setup_logging()
    parser = argparse.ArgumentParser(description="Phase 2: candidate-URL filter")
    parser.add_argument("--only", default=None, help="Only filter for this university")
    parser.add_argument(
        "--reset", action="store_true", help="Clear candidate_urls before filtering"
    )
    args = parser.parse_args()

    conn = connect()
    try:
        if args.reset:
            if args.only:
                conn.execute("DELETE FROM candidate_urls WHERE university = ?", (args.only,))
            else:
                conn.execute("DELETE FROM candidate_urls")

        if args.only:
            cur = conn.execute(
                "SELECT university, url FROM sitemap_urls WHERE university = ?",
                (args.only,),
            )
        else:
            cur = conn.execute("SELECT university, url FROM sitemap_urls")

        batch: list[tuple[str, str, str, str]] = []
        for row in tqdm(cur.fetchall(), desc="filtering"):
            uni, url = row["university"], row["url"]
            matched, reason = is_candidate_url(url)
            if matched:
                batch.append((uni, url, reason, "sitemap"))
            if len(batch) >= 1000:
                conn.executemany(
                    "INSERT OR IGNORE INTO candidate_urls (university, url, reason, source) "
                    "VALUES (?, ?, ?, ?)",
                    batch,
                )
                batch.clear()
        if batch:
            conn.executemany(
                "INSERT OR IGNORE INTO candidate_urls (university, url, reason, source) "
                "VALUES (?, ?, ?, ?)",
                batch,
            )

        rows = conn.execute(
            "SELECT reason, count(*) c FROM candidate_urls GROUP BY reason ORDER BY c DESC"
        ).fetchall()
        for r in rows:
            logger.info("reason=%s count=%d", r["reason"], r["c"])
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
