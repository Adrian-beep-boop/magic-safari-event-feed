from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from event_feed.api import app as app_module

TOKEN = "test-token"
NOW = "2026-11-28T10:00:00.000000Z"


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    """Fix the server clock at NOW; call the fixture with a timestamp to move it."""

    def set_now(timestamp: str) -> None:
        monkeypatch.setattr(app_module, "now", lambda: timestamp)

    set_now(NOW)
    return set_now


@pytest.fixture
def client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, clock: Callable[[str], None]
) -> Iterator[TestClient]:
    """A client on a fresh temporary database that sends the write token."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "feed.db"))
    monkeypatch.setenv("EVENT_FEED_TOKEN", TOKEN)
    with TestClient(app_module.app, headers={"Authorization": f"Bearer {TOKEN}"}) as c:
        yield c
