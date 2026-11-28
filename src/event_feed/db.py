"""SQLite storage: schema, plain reads and inserts.

Inserts do not commit; wrap them in `with conn:`. Reads return a row as a plain
dict keyed by column name, values as stored, or None.
"""

import json
import os
import sqlite3
from collections.abc import Mapping, Sequence
from contextlib import closing
from pathlib import Path
from typing import Any

SCHEMA = Path(__file__).with_name("schema.sql")

# The claim columns the caller supplies; insert_claim sets the rest.
CLAIM_FIELDS = (
    "edition_id",
    "source",
    "source_key",
    "source_url",
    "ticket_url",
    "title",
    "venue",
    "town",
    "start",
    "end",
    "precision",
    "repeat",
    "when_text",
    "estimated",
    "cancelled",
    "content_hash",
)


def connect() -> sqlite3.Connection:
    """Open the database at DATABASE_PATH, creating its directory. The caller closes it."""
    path = Path(os.environ.get("DATABASE_PATH", "./data/feed.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create any missing tables, indexes and triggers."""
    with closing(connect()) as conn:
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))


def _insert(conn: sqlite3.Connection, table: str, values: Mapping[str, Any]) -> int:
    columns = ", ".join(f'"{name}"' for name in values)
    params = ", ".join(f":{name}" for name in values)
    cursor = conn.execute(f"INSERT INTO {table} ({columns}) VALUES ({params})", values)
    return cursor.lastrowid


def _get(conn: sqlite3.Connection, table: str, row_id: str | int) -> dict[str, Any] | None:
    row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (row_id,)).fetchone()
    return None if row is None else dict(row)


def insert_event(
    conn: sqlite3.Connection,
    event_id: str,
    name: str,
    *,
    now: str,
    description: str | None = None,
    tags: Sequence[str] = (),
) -> None:
    _insert(
        conn,
        "event",
        {
            "id": event_id,
            "name": name,
            "description": description,
            "tags": json.dumps(list(tags)),
            "created_at": now,
        },
    )


def get_event(conn: sqlite3.Connection, event_id: str) -> dict[str, Any] | None:
    return _get(conn, "event", event_id)


def insert_edition(
    conn: sqlite3.Connection, edition_id: str, event_id: str, label: str, *, now: str
) -> None:
    _insert(
        conn,
        "edition",
        {"id": edition_id, "event_id": event_id, "label": label, "created_at": now},
    )


def get_edition(conn: sqlite3.Connection, edition_id: str) -> dict[str, Any] | None:
    return _get(conn, "edition", edition_id)


def insert_run(
    conn: sqlite3.Connection,
    runbook_version: str,
    *,
    now: str,
    sources: Sequence[str] = (),
    notes: str | None = None,
) -> int:
    """Insert an open run with zero counts and return its id."""
    return _insert(
        conn,
        "run",
        {
            "started_at": now,
            "runbook_version": runbook_version,
            "sources": json.dumps(list(sources)),
            "notes": notes,
        },
    )


def get_run(conn: sqlite3.Connection, run_id: int) -> dict[str, Any] | None:
    return _get(conn, "run", run_id)


def insert_claim(
    conn: sqlite3.Connection, claim: Mapping[str, Any], *, run_id: int, now: str
) -> int:
    """Insert a current claim, first and last seen by this run, and return its id.

    `claim` must hold every key in CLAIM_FIELDS; other keys are ignored.
    """
    values = {name: claim[name] for name in CLAIM_FIELDS}
    values |= {
        "first_seen_at": now,
        "last_seen_at": now,
        "first_run_id": run_id,
        "last_run_id": run_id,
    }
    return _insert(conn, "claim", values)


def get_claim(conn: sqlite3.Connection, claim_id: int) -> dict[str, Any] | None:
    return _get(conn, "claim", claim_id)
