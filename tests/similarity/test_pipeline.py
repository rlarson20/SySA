"""End-to-end test: course_records -> TF-IDF -> top-N cosine."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from sysa.db import connect
from sysa.similarity.cosine import compute_top_n, top_n_for
from sysa.vectorize.tfidf import build_vectors


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    """Point SQLite + vectors at a tmp directory."""
    db_path = tmp_path / "sysa.db"
    monkeypatch.setenv("SYSA_DB_PATH", str(db_path))
    # Redirect VECTORS_DIR by monkey-patching the module attribute.
    from sysa.vectorize import tfidf as tfidf_mod

    monkeypatch.setattr(tfidf_mod, "VECTORS_DIR", tmp_path / "vectors")
    yield


def _seed(course_texts: list[tuple[str, str, str]]) -> dict[str, int]:
    """Insert (university, title, text) rows; return title -> id."""
    conn = connect()
    ids: dict[str, int] = {}
    for uni, title, text in course_texts:
        cur = conn.execute(
            "INSERT INTO course_records (university, landing_url, landing_text, "
            "linked_doc_paths, combined_text, title) VALUES (?, ?, ?, '[]', ?, ?)",
            (uni, f"http://t/{title.replace(' ', '_')}", text, text, title),
        )
        ids[title] = cur.lastrowid
    conn.close()
    return ids


def test_pipeline_groups_similar_courses(tmp_db):
    ids = _seed([
        ("MIT", "Intro to Probability",
         "probability random variables expectation distribution variance bayes"),
        ("MIT", "Statistical Inference",
         "probability random variables hypothesis testing estimation distribution"),
        ("MIT", "Algorithms",
         "sorting graph trees dynamic programming greedy hashing"),
        ("MIT", "Data Structures",
         "graph trees hashing arrays linked lists dynamic programming"),
        ("MIT", "Renaissance Art",
         "painting florence medici sculpture michelangelo botticelli"),
    ])
    build_vectors(min_df=1, max_df=1.0)
    n_rows = compute_top_n(n=2)
    assert n_rows == 5 * 2  # five courses, n=2 each

    # Probability and Stat Inference should be each other's #1.
    prob_neighbours = top_n_for(ids["Intro to Probability"], n=2)
    assert prob_neighbours[0]["target_id"] == ids["Statistical Inference"]

    algo_neighbours = top_n_for(ids["Algorithms"], n=2)
    assert algo_neighbours[0]["target_id"] == ids["Data Structures"]

    art_neighbours = top_n_for(ids["Renaissance Art"], n=2)
    art_titles = {r["title"] for r in art_neighbours}
    # Art should NOT have probability or algorithms as a confident #1
    # (no shared vocabulary), but we just check it doesn't crash and returns 2 rows.
    assert len(art_neighbours) == 2
