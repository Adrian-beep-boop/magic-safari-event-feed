import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from event_feed import db
from event_feed.api.app import app

NOW = "2026-11-28T10:00:00.000000Z"


@pytest.fixture
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "data" / "feed.db"
    monkeypatch.setenv("DATABASE_PATH", str(path))
    return path


def test_startup_creates_database(db_path: Path) -> None:
    with TestClient(app):
        assert db_path.is_file()

    with closing(db.connect()) as conn:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        assert {row["name"] for row in rows} == {"event", "edition", "run", "claim"}


def test_round_trip(db_path: Path) -> None:
    db.init_db()
    claim = {
        "edition_id": "fynarts-2027",
        "source": "seed",
        "source_key": "https://example.test/fynarts",
        "source_url": "https://example.test/fynarts",
        "ticket_url": None,
        "title": "FynArts 2027",
        "venue": None,
        "town": "Hermanus",
        "start": "2027-06-24",
        "end": "2027-07-04",
        "precision": "day",
        "repeat": None,
        "when_text": "24 June to 4 July",
        "estimated": 0,
        "cancelled": 0,
        "content_hash": "abc",
    }

    with closing(db.connect()) as conn, conn:
        db.insert_event(conn, "fynarts", "FynArts", now=NOW, tags=["arts"])
        db.insert_edition(conn, "fynarts-2027", "fynarts", "2027", now=NOW)
        run_id = db.insert_run(conn, "v1", now=NOW, sources=["seed"])
        claim_id = db.insert_claim(conn, claim, run_id=run_id, now=NOW)

    # A second connection proves the rows were committed.
    with closing(db.connect()) as conn:
        assert db.get_event(conn, "fynarts") == {
            "id": "fynarts",
            "name": "FynArts",
            "description": None,
            "tags": '["arts"]',
            "created_at": NOW,
        }
        assert db.get_edition(conn, "fynarts-2027") == {
            "id": "fynarts-2027",
            "event_id": "fynarts",
            "label": "2027",
            "created_at": NOW,
        }
        assert db.get_run(conn, run_id) == {
            "id": run_id,
            "started_at": NOW,
            "finished_at": None,
            "runbook_version": "v1",
            "sources": '["seed"]',
            "notes": None,
            "new": 0,
            "changed": 0,
            "unchanged": 0,
        }
        assert db.get_claim(conn, claim_id) == claim | {
            "id": claim_id,
            "first_seen_at": NOW,
            "last_seen_at": NOW,
            "superseded_at": None,
            "first_run_id": run_id,
            "last_run_id": run_id,
        }
        assert db.get_event(conn, "missing") is None


def test_every_connection_enforces_foreign_keys(db_path: Path) -> None:
    db.init_db()
    with closing(db.connect()) as conn, pytest.raises(sqlite3.IntegrityError):
        db.insert_edition(conn, "nope-2027", "nope", "2027", now=NOW)
