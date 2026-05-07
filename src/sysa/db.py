"""SQLite system-of-record for the SySA pipeline.

Single connection helper plus idempotent DDL for every table the pipeline
writes. Importing this module ensures the schema is in place; callers use
:func:`connect` to get a row-factory connection.

Schema names deliberately mirror the eventual Postgres schema in
``docs/database_schema.sql`` so the Phase-5 migration is mechanical.
"""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = REPO_ROOT / "data" / "sysa.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS sitemap_status (
    university         TEXT PRIMARY KEY,
    status             TEXT NOT NULL,
    final_sitemap_url  TEXT,
    url_count          INTEGER NOT NULL DEFAULT 0,
    error              TEXT,
    fetched_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sitemap_urls (
    university  TEXT NOT NULL,
    url         TEXT NOT NULL,
    PRIMARY KEY (university, url)
);
CREATE INDEX IF NOT EXISTS idx_sitemap_urls_university ON sitemap_urls(university);

CREATE TABLE IF NOT EXISTS candidate_urls (
    university  TEXT NOT NULL,
    url         TEXT NOT NULL,
    reason      TEXT NOT NULL,
    source      TEXT NOT NULL DEFAULT 'sitemap',  -- 'sitemap' or 'crawl'
    PRIMARY KEY (university, url)
);
CREATE INDEX IF NOT EXISTS idx_candidate_urls_university ON candidate_urls(university);
CREATE INDEX IF NOT EXISTS idx_candidate_urls_reason ON candidate_urls(reason);

CREATE TABLE IF NOT EXISTS documents (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    university     TEXT NOT NULL,
    source_url     TEXT NOT NULL UNIQUE,
    content_sha    TEXT,
    content_type   TEXT,
    byte_size      INTEGER,
    raw_path       TEXT,
    fetched_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    parser_status  TEXT NOT NULL DEFAULT 'PENDING',
    parser_error   TEXT
);
CREATE INDEX IF NOT EXISTS idx_documents_university ON documents(university);
CREATE INDEX IF NOT EXISTS idx_documents_parser_status ON documents(parser_status);
CREATE INDEX IF NOT EXISTS idx_documents_content_sha ON documents(content_sha);

CREATE TABLE IF NOT EXISTS course_records (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    university         TEXT NOT NULL,
    landing_url        TEXT NOT NULL UNIQUE,
    landing_text       TEXT,
    linked_doc_paths   TEXT,  -- JSON array of paths
    combined_text      TEXT,
    title              TEXT,
    created_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_course_records_university ON course_records(university);

CREATE TABLE IF NOT EXISTS top_n_similar (
    source_id       INTEGER NOT NULL,
    target_id       INTEGER NOT NULL,
    rank            INTEGER NOT NULL CHECK (rank > 0),
    score           REAL NOT NULL,
    metric_name     TEXT NOT NULL,
    calculated_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (source_id, metric_name, rank),
    CHECK (source_id != target_id)
);
CREATE INDEX IF NOT EXISTS idx_top_n_similar_target ON top_n_similar(target_id);
CREATE INDEX IF NOT EXISTS idx_top_n_similar_metric ON top_n_similar(metric_name);
"""


def db_path() -> Path:
    env = os.environ.get("SYSA_DB_PATH")
    if env:
        p = Path(env).expanduser()
        return p if p.is_absolute() else REPO_ROOT / p
    return DEFAULT_DB_PATH


def connect(path: Path | None = None) -> sqlite3.Connection:
    target = path or db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA)
    return conn


@contextmanager
def cursor(path: Path | None = None) -> Iterator[sqlite3.Cursor]:
    conn = connect(path)
    try:
        yield conn.cursor()
    finally:
        conn.close()
