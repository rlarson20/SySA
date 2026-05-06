"""TF-IDF vectorization over ``course_records.combined_text``.

Persists the dense matrix to Parquet (``data/vectors/tfidf_v1.parquet``) and
the vocabulary to a sidecar ``tfidf_v1.vocab.json``. We persist the dense
matrix because Parquet handles fixed-length vectors well and similarity
queries over ~10K courses will fit in memory comfortably; sparse round-trips
to scipy add complexity without a payoff at this scale.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from sklearn.feature_extraction.text import TfidfVectorizer

from sysa.db import REPO_ROOT, connect

logger = logging.getLogger(__name__)

VECTORS_DIR = REPO_ROOT / "data" / "vectors"
DEFAULT_NAME = "tfidf_v1"


def build_vectors(
    *,
    name: str = DEFAULT_NAME,
    min_df: int = 2,
    max_df: float = 0.9,
    ngram_range: tuple[int, int] = (1, 2),
) -> Path:
    """Read ``course_records``, fit TF-IDF, persist matrix + vocab.

    Returns the parquet path written.
    """
    conn = connect()
    rows = conn.execute(
        "SELECT id, combined_text FROM course_records "
        "WHERE combined_text IS NOT NULL AND length(combined_text) > 0"
    ).fetchall()
    conn.close()
    if not rows:
        raise RuntimeError("No course_records to vectorize. Run Phase 3 first.")

    course_ids = [r["id"] for r in rows]
    texts = [r["combined_text"] for r in rows]

    vec = TfidfVectorizer(
        min_df=min_df,
        max_df=max_df,
        ngram_range=ngram_range,
        stop_words="english",
        sublinear_tf=True,
    )
    matrix = vec.fit_transform(texts).toarray().astype("float32")

    VECTORS_DIR.mkdir(parents=True, exist_ok=True)
    parquet_path = VECTORS_DIR / f"{name}.parquet"
    vocab_path = VECTORS_DIR / f"{name}.vocab.json"

    table = pa.table(
        {
            "course_id": pa.array(course_ids, type=pa.int64()),
            "vector": pa.array(matrix.tolist(), type=pa.list_(pa.float32())),
        }
    )
    pq.write_table(table, parquet_path)
    vocab_path.write_text(json.dumps(vec.vocabulary_))
    logger.info(
        "wrote %d vectors (dim=%d) -> %s", len(course_ids), matrix.shape[1], parquet_path
    )
    return parquet_path


def load_vectors(name: str = DEFAULT_NAME) -> tuple[list[int], list[list[float]]]:
    parquet_path = VECTORS_DIR / f"{name}.parquet"
    if not parquet_path.exists():
        raise FileNotFoundError(f"{parquet_path} not found; run build_vectors first")
    table = pq.read_table(parquet_path)
    course_ids = table.column("course_id").to_pylist()
    vectors = table.column("vector").to_pylist()
    return course_ids, vectors
