# SPDX-License-Identifier: Apache-2.0
"""SQLite schema definition, initialization, and text normalization."""
from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

SCHEMA_VERSION = 3

# Official USPTO status code → is_live mapping.
# Source: Table1TrademarkStatusCodes_20250813.doc from the ODP API.
# Dead = Dead/Abandoned, Dead/Cancelled, Dead/Expired, Dead.
# Live = Live/Pending, Live/Registered, Live, Indifferent.
_DEAD_CODES: frozenset[str] = frozenset({
    "400", "401", "402", "403", "404", "405", "406",
    "411", "412", "414", "415", "416", "417",
    "600", "601", "602", "603", "604", "605", "606", "607", "608", "609",
    "610", "612", "614", "618",
    "626", "632",
    "709", "710", "711", "712", "713", "714",
    "781", "782", "783",
    "900", "901", "968",
})


def is_live(status_code: str | None) -> bool:
    """Return True if the status code indicates a live (non-dead) mark.

    Uses the official USPTO Table 1 Trademark Status Codes mapping.
    Unknown codes default to live (conservative).
    """
    if not status_code or not status_code.strip():
        return True
    return status_code.strip() not in _DEAD_CODES


_NORMALIZE_RE = re.compile(r"[\s\-]+")


def normalize(text: str) -> str:
    """Lowercase, strip whitespace/hyphens for search matching."""
    return _NORMALIZE_RE.sub("", text).lower()


def phonetic_code(text: str) -> str:
    """Generate a Soundex phonetic code for a wordmark.

    Returns a 4-character Soundex code, or empty string for empty input.
    Soundex groups similar-sounding words together (e.g., "thundercorp"
    and "thundrcorp" both produce "T536").
    """
    import jellyfish

    normalized = normalize(text)
    if not normalized:
        return ""
    return jellyfish.soundex(normalized)


_CREATE_SQL = """\
CREATE TABLE IF NOT EXISTS marks (
    serial_number       TEXT PRIMARY KEY,
    registration_number TEXT,
    wordmark            TEXT NOT NULL,
    wordmark_normalized TEXT NOT NULL,
    wordmark_soundex    TEXT NOT NULL DEFAULT '',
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
CREATE INDEX IF NOT EXISTS idx_marks_soundex         ON marks(wordmark_soundex);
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
