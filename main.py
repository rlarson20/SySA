"""SySA CLI — entry point for the per-phase scripts and the similar-course query.

Examples:
    python main.py phase1 [--only "MIT"]
    python main.py phase2
    python main.py phase3 [--only "MIT" --limit 200]
    python main.py vectorize
    python main.py compute-similarity [--n 10]
    python main.py load-ocw
    python main.py similar <course_id> [--n 10]
    python main.py similar-by-title "Probability"
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from sysa.config.logging_config import setup_logging
from sysa.db import connect


def _phase1(args) -> int:
    sys.argv = ["01_run_sitemaps.py"]
    if args.only:
        sys.argv += ["--only", args.only]
    if args.limit:
        sys.argv += ["--limit", str(args.limit)]
    sys.path.insert(0, str(Path(__file__).parent / "scripts"))
    import importlib

    mod = importlib.import_module("01_run_sitemaps")
    return mod.main()


def _phase2(args) -> int:
    sys.argv = ["02_filter_urls.py"]
    if args.only:
        sys.argv += ["--only", args.only]
    if args.reset:
        sys.argv.append("--reset")
    sys.path.insert(0, str(Path(__file__).parent / "scripts"))
    import importlib

    mod = importlib.import_module("02_filter_urls")
    return mod.main()


def _phase3(args) -> int:
    sys.argv = ["03_download_and_aggregate.py"]
    if args.only:
        sys.argv += ["--only", args.only]
    if args.limit:
        sys.argv += ["--limit", str(args.limit)]
    sys.argv += ["--rate", str(args.rate), "--concurrency", str(args.concurrency)]
    sys.path.insert(0, str(Path(__file__).parent / "scripts"))
    import importlib

    mod = importlib.import_module("03_download_and_aggregate")
    return mod.main()


def _vectorize(args) -> int:
    from sysa.vectorize.tfidf import build_vectors

    build_vectors()
    return 0


def _compute_similarity(args) -> int:
    from sysa.similarity.cosine import compute_top_n

    compute_top_n(n=args.n)
    return 0


def _load_ocw(args) -> int:
    from sysa.eval.ocw import load_ocw_into_db

    load_ocw_into_db(limit=args.limit)
    return 0


def _similar(args) -> int:
    from sysa.similarity.cosine import top_n_for

    rows = top_n_for(args.course_id, n=args.n)
    if not rows:
        print(f"no neighbours for course_id={args.course_id} (run vectorize + compute-similarity?)")
        return 1
    for r in rows:
        title = r["title"] or "(no title)"
        print(f"  {r['rank']:>2}. score={r['score']:.3f}  [{r['university']}]  {title}")
        print(f"      {r['landing_url']}")
    return 0


def _similar_by_title(args) -> int:
    from sysa.similarity.cosine import top_n_for

    conn = connect()
    try:
        row = conn.execute(
            "SELECT id, title FROM course_records WHERE title LIKE ? LIMIT 1",
            (f"%{args.query}%",),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        print(f"no course matches title contains '{args.query}'")
        return 1
    print(f"seed: id={row['id']} title={row['title']!r}")
    rows = top_n_for(row["id"], n=args.n)
    for r in rows:
        title = r["title"] or "(no title)"
        print(f"  {r['rank']:>2}. score={r['score']:.3f}  [{r['university']}]  {title}")
    return 0


def main() -> int:
    setup_logging()
    parser = argparse.ArgumentParser(description="SySA pipeline CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("phase1", help="Run sitemap discovery")
    p1.add_argument("--only", default=None)
    p1.add_argument("--limit", type=int, default=None)
    p1.set_defaults(func=_phase1)

    p2 = sub.add_parser("phase2", help="Filter sitemap URLs into candidates")
    p2.add_argument("--only", default=None)
    p2.add_argument("--reset", action="store_true")
    p2.set_defaults(func=_phase2)

    p3 = sub.add_parser("phase3", help="Download + aggregate course records")
    p3.add_argument("--only", default=None)
    p3.add_argument("--limit", type=int, default=None)
    p3.add_argument("--rate", type=int, default=1)
    p3.add_argument("--concurrency", type=int, default=8)
    p3.set_defaults(func=_phase3)

    pv = sub.add_parser("vectorize", help="Build TF-IDF vectors")
    pv.set_defaults(func=_vectorize)

    pc = sub.add_parser("compute-similarity", help="Compute top-N cosine similarity")
    pc.add_argument("--n", type=int, default=10)
    pc.set_defaults(func=_compute_similarity)

    pl = sub.add_parser("load-ocw", help="Ingest the local MIT OCW corpus")
    pl.add_argument("--limit", type=int, default=None)
    pl.set_defaults(func=_load_ocw)

    ps = sub.add_parser("similar", help="Show top-N neighbours for a course id")
    ps.add_argument("course_id", type=int)
    ps.add_argument("--n", type=int, default=10)
    ps.set_defaults(func=_similar)

    pst = sub.add_parser("similar-by-title", help="Find a course by title substring, then show neighbours")
    pst.add_argument("query")
    pst.add_argument("--n", type=int, default=10)
    pst.set_defaults(func=_similar_by_title)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
