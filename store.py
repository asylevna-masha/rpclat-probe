"""SQLite persistence for probe runs."""

import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    endpoint TEXT NOT NULL,
    ok INTEGER NOT NULL,
    latency_ms REAL,
    block INTEGER,
    age_s REAL,
    error TEXT,
    recorded_at TEXT NOT NULL
)
"""


def connect(path):
    """Open a connection and make sure the schema exists."""
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    return connection


def save_results(connection, results, recorded_at=None):
    """Insert one row per result and return how many rows were written."""
    stamp = recorded_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = [
        (
            item["url"],
            int(bool(item["ok"])),
            item["latency_ms"],
            item["block"],
            item["age_s"],
            item["error"],
            stamp,
        )
        for item in results
    ]
    connection.executemany(
        "INSERT INTO runs (endpoint, ok, latency_ms, block, age_s, error, recorded_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    connection.commit()
    return len(rows)


def latest_runs(connection):
    """Return the most recent row for each endpoint, ordered by url."""
    rows = connection.execute(
        "SELECT endpoint AS url, ok, latency_ms, block, age_s, error, recorded_at"
        " FROM runs WHERE id IN (SELECT MAX(id) FROM runs GROUP BY endpoint)"
        " ORDER BY endpoint"
    ).fetchall()
    return [dict(row) for row in rows]


def freshness_ranking(connection):
    """Return the best observed head age per healthy endpoint."""
    rows = connection.execute(
        "SELECT endpoint AS url, MIN(age_s) AS best_age_s FROM runs"
        " WHERE ok = 1 AND age_s IS NOT NULL GROUP BY endpoint ORDER BY best_age_s ASC"
    ).fetchall()
    return [dict(row) for row in rows]
