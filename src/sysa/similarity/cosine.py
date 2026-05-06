"""Top-N cosine similarity over the persisted TF-IDF matrix.

Writes results to the SQLite ``top_n_similar`` table whose schema deliberately
mirrors ``syllabus_similarity_topn`` in ``docs/database_schema.sql`` so the
Phase-5 Postgres migration is mechanical.
"""
from __future__ import annotations

import logging

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from sysa.db import connect
from sysa.vectorize.tfidf import DEFAULT_NAME, load_vectors

logger = logging.getLogger(__name__)


def compute_top_n(*, n: int = 10, metric_name: str = DEFAULT_NAME) -> int:
    """Compute and persist top-N cosine neighbours for every course.

    Returns the number of (source, target) rows written.
    """
    course_ids, vectors_list = load_vectors(metric_name)
    if not course_ids:
        return 0
    vectors = np.array(vectors_list, dtype="float32")
    sim = cosine_similarity(vectors)
    np.fill_diagonal(sim, -1.0)

    n = min(n, len(course_ids) - 1)
    if n <= 0:
        return 0
    top_idx = np.argsort(-sim, axis=1)[:, :n]

    rows: list[tuple[int, int, int, float, str]] = []
    for source_pos, source_id in enumerate(course_ids):
        for rank, target_pos in enumerate(top_idx[source_pos], start=1):
            rows.append(
                (
                    int(source_id),
                    int(course_ids[target_pos]),
                    rank,
                    float(sim[source_pos, target_pos]),
                    metric_name,
                )
            )

    conn = connect()
    try:
        conn.execute("DELETE FROM top_n_similar WHERE metric_name = ?", (metric_name,))
        conn.executemany(
            "INSERT INTO top_n_similar (source_id, target_id, rank, score, metric_name) "
            "VALUES (?, ?, ?, ?, ?)",
            rows,
        )
    finally:
        conn.close()
    logger.info("wrote %d similarity rows for %s", len(rows), metric_name)
    return len(rows)


def top_n_for(course_id: int, *, n: int = 10, metric_name: str = DEFAULT_NAME) -> list[dict]:
    """Look up the previously-computed top-N for a course."""
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT t.rank, t.score, c.id AS target_id, c.title, c.university, c.landing_url
            FROM top_n_similar t
            JOIN course_records c ON c.id = t.target_id
            WHERE t.source_id = ? AND t.metric_name = ?
            ORDER BY t.rank
            LIMIT ?
            """,
            (course_id, metric_name, n),
        ).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]
