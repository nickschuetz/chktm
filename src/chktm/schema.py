# SPDX-License-Identifier: Apache-2.0
"""SQLite schema definition, initialization, and text normalization."""
from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA_VERSION = 1

# Status codes in the 600–699 range are abandoned; 900+ are expired/cancelled.
# Everything else is considered live. This is a range-based heuristic — the
# definitive mapping should come from the official status codes table (Phase 2
# open question).
_DEAD_RANGES = [(600, 699), (900, 999)]


def is_live(status_code: str | None) -> bool:
    """Return True if the status code indicates a live (non-dead) mark."""
    if not status_code or not status_code.isdigit():
        return True  # default to live when unknown
    code = int(status_code)
    return not any(lo <= code <= hi for lo, hi in _DEAD_RANGES)


_NORMALIZE_RE = re.compile(r"[\s\-]+")


def normalize(text: str) -> str:
    """Lowercase, strip whitespace/hyphens for search matching."""
    return _NORMALIZE_RE.sub("", text).lower()


_CREATE_SQL = """\
CREATE TABLE IF NOT EXISTS marks (
    serial_number       TEXT PRIMARY KEY,
    registration_number TEXT,
    wordmark            TEXT NOT NULL,
    wordmark_normalized TEXT NOT NULL,
    status_code         TEXT,
    is_live             INTEGER NOT NULL,
    filing_date         TEXT,
    registration_date   TEXT,
    mark_drawing_code   TEXT,
    owner_name          TEXT,
    goods_services      TEXT
);

CREATE TABLE IF NOT EXISTS mark_classes (
    serial_number TEXT NOT NULL,
    intl_class    INTEGER NOT NULL,
    PRIMARY KEY (serial_number, intl_class),
    FOREIGN KEY (serial_number) REFERENCES marks(serial_number)
);

CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE INDEX IF NOT EXISTS idx_marks_normalized      ON marks(wordmark_normalized);
CREATE INDEX IF NOT EXISTS idx_marks_live             ON marks(is_live);
CREATE INDEX IF NOT EXISTS idx_marks_live_normalized  ON marks(is_live, wordmark_normalized);
CREATE INDEX IF NOT EXISTS idx_classes_class          ON mark_classes(intl_class);
"""


def init_db(db_path: Path) -> sqlite3.Connection:
    """Create (or open) the SQLite database and ensure the schema exists."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    # Wait up to 30 seconds for locks to clear instead of failing immediately.
    conn.execute("PRAGMA busy_timeout=30000")
    conn.executescript(_CREATE_SQL)
    # Store schema version for future migrations
    conn.execute(
        "INSERT OR IGNORE INTO meta(key, value) VALUES (?, ?)",
        ("schema_version", str(SCHEMA_VERSION)),
    )
    conn.commit()
    return conn


@contextmanager
def bulk_ingest_mode(conn: sqlite3.Connection) -> Iterator[None]:
    """Temporarily tune SQLite for high-throughput bulk writes.

    Sets synchronous=NORMAL (safe with WAL) and increases the page cache.
    Restores defaults on exit.
    """
    # Commit any open transaction — PRAGMAs cannot be changed mid-transaction.
    conn.commit()
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=-64000")  # 64 MB
    try:
        yield
    finally:
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("PRAGMA cache_size=-2000")  # default ~2 MB


def parse_date(raw: str | None) -> str | None:
    """Convert YYYYMMDD to YYYY-MM-DD, or return None for empty/zero values."""
    if not raw or raw.strip("0") == "":
        return None
    raw = raw.strip()
    if len(raw) == 8:
        return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"
    return raw


def parse_registration_number(raw: str | None) -> str | None:
    """Return None for zero-filled or empty registration numbers."""
    if not raw or raw.strip("0") == "":
        return None
    return raw
