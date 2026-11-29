"""SQLite storage: schema, plain reads and inserts, and writing a claim.

Inserts do not commit; wrap them in `with conn:`. Reads return a row as a plain
dict keyed by column name, values as stored, or None.
"""

import hashlib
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


def close_run(conn: sqlite3.Connection, run_id: int, *, now: str, notes: str | None = None) -> None:
    """Stamp finished_at, and replace notes when given."""
    conn.execute(
        "UPDATE run SET finished_at = ?, notes = coalesce(?, notes) WHERE id = ?",
        (now, notes, run_id),
    )


# The fields a source states; content_hash covers exactly these.
STATED_FIELDS = (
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
)


def content_hash(claim: Mapping[str, Any]) -> str:
    stated = {name: claim[name] for name in STATED_FIELDS}
    return hashlib.sha256(json.dumps(stated, sort_keys=True).encode()).hexdigest()


class ListingLinked(Exception):
    """The (source, source_key) listing is already linked to another edition."""

    def __init__(self, edition_id: str) -> None:
        super().__init__(edition_id)
        self.edition_id = edition_id


def write_claim(
    conn: sqlite3.Connection, claim: Mapping[str, Any], *, run_id: int, now: str
) -> tuple[str, int]:
    """Write a claim in one transaction; return ("new" | "changed" | "unchanged", claim id).

    `claim` holds every key in CLAIM_FIELDS except content_hash, which is computed here.
    The edition and run must exist. Raises ListingLinked, writing nothing, if the
    listing is linked to a different edition. See "Writing a claim" in docs/design.md.
    """
    claim = {**claim, "content_hash": content_hash(claim)}
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        linked = conn.execute(
            "SELECT edition_id FROM claim WHERE source = ? AND source_key = ?"
            " AND edition_id != ? LIMIT 1",
            (claim["source"], claim["source_key"], claim["edition_id"]),
        ).fetchone()
        if linked:
            raise ListingLinked(linked["edition_id"])

        current = conn.execute(
            "SELECT id, content_hash FROM claim WHERE edition_id = ? AND source = ?"
            " AND source_key = ? AND superseded_at IS NULL",
            (claim["edition_id"], claim["source"], claim["source_key"]),
        ).fetchone()
        if current and current["content_hash"] == claim["content_hash"]:
            result, claim_id = "unchanged", current["id"]
            conn.execute(
                "UPDATE claim SET last_seen_at = ?, last_run_id = ? WHERE id = ?",
                (now, run_id, claim_id),
            )
        else:
            result = "changed" if current else "new"
            if current:
                # Before the insert, so the unique current-claim index allows it.
                conn.execute(
                    "UPDATE claim SET superseded_at = ? WHERE id = ?", (now, current["id"])
                )
            claim_id = insert_claim(conn, claim, run_id=run_id, now=now)
        conn.execute(f"UPDATE run SET {result} = {result} + 1 WHERE id = ?", (run_id,))
    return result, claim_id


# Reads for the feed and event search.


def list_editions(
    conn: sqlite3.Connection, *, tags: Sequence[str] = (), changed_since: str | None = None
) -> list[dict[str, Any]]:
    """Editions with their event: id, label, event_id, event_name, event_tags (JSON).

    `tags`: only editions whose event has any of them. `changed_since`: only editions
    with a claim, superseded or not, first seen after this timestamp.
    """
    sql = (
        "SELECT ed.id, ed.label, ev.id AS event_id, ev.name AS event_name,"
        " ev.tags AS event_tags FROM edition ed JOIN event ev ON ev.id = ed.event_id WHERE 1"
    )
    params: list[str] = []
    if tags:
        marks = ", ".join("?" * len(tags))
        sql += f" AND EXISTS (SELECT 1 FROM json_each(ev.tags) WHERE value IN ({marks}))"
        params += tags
    if changed_since:
        sql += (
            " AND EXISTS (SELECT 1 FROM claim c WHERE c.edition_id = ed.id AND c.first_seen_at > ?)"
        )
        params.append(changed_since)
    return [dict(row) for row in conn.execute(sql, params)]


def current_claims(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Every current claim (superseded_at IS NULL)."""
    return [dict(row) for row in conn.execute("SELECT * FROM claim WHERE superseded_at IS NULL")]


def source_claims(conn: sqlite3.Connection, source: str) -> list[dict[str, Any]]:
    """One source's current claims, by source_key."""
    rows = conn.execute(
        "SELECT * FROM claim WHERE source = ? AND superseded_at IS NULL ORDER BY source_key",
        (source,),
    )
    return [dict(row) for row in rows]


def search_events(conn: sqlite3.Connection, q: str = "") -> list[dict[str, Any]]:
    """Events whose name contains `q`, ignoring case, by name.

    Each has `editions`: [{id, label}] by label. O(events) scan; fine at this size.
    """
    # casefold in Python: SQLite's lower() only folds ASCII ("Fête").
    rows = conn.execute("SELECT id, name, description, tags FROM event ORDER BY name, id")
    events = [dict(row) for row in rows if q.casefold() in row["name"].casefold()]
    for event in events:
        rows = conn.execute(
            "SELECT id, label FROM edition WHERE event_id = ? ORDER BY label", (event["id"],)
        )
        event["editions"] = [dict(row) for row in rows]
    return events
