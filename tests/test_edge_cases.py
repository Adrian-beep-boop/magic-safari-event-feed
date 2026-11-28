"""Edge cases found in review of PR 1."""

import re

from fastapi.testclient import TestClient
from test_reads import add_edition, feed, open_run, post_claim

from event_feed import db
from event_feed.api import app as app_module


def test_now_keeps_sub_second_precision() -> None:
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z", app_module.now())


def test_changed_since_keeps_writes_in_the_same_second(client: TestClient, clock) -> None:
    edition = add_edition(client, "Sonnet Nationals", "2026")
    run_id = open_run(client)
    clock("2026-12-01T10:00:00.250000Z")
    post_claim(client, edition, "quicket", run_id, start="2026-12-27", end="2026-12-30")
    changed = feed(client, changed_since="2026-12-01T10:00:00.100Z")
    assert [item["edition_id"] for item in changed] == [edition]


def test_concurrent_create_returns_409_not_500(client: TestClient, monkeypatch) -> None:
    assert client.post("/events", json={"name": "FynArts"}).status_code == 201
    assert client.post("/events/fynarts/editions", json={"label": "2027"}).status_code == 201
    # A second request that passed the existence check before the first one inserted.
    real_get_event, real_get_edition = db.get_event, db.get_edition
    monkeypatch.setattr(db, "get_event", lambda conn, i: None)
    assert client.post("/events", json={"name": "FynArts"}).status_code == 409
    monkeypatch.setattr(db, "get_event", real_get_event)
    monkeypatch.setattr(db, "get_edition", lambda conn, i: None)
    assert client.post("/events/fynarts/editions", json={"label": "2027"}).status_code == 409
    monkeypatch.setattr(db, "get_edition", real_get_edition)


def test_edition_id_clash_with_another_event_is_not_reused(client: TestClient) -> None:
    add_edition(client, "Fair", "Winter 2027")  # fair-winter-2027
    assert client.post("/events", json={"name": "Fair Winter"}).status_code == 201
    response = client.post("/events/fair-winter/editions", json={"label": "2027"})
    assert response.status_code == 409
    detail = response.json()["detail"]
    assert "`fair`" in detail and "use it" not in detail


def test_search_matches_accented_names_in_any_case(client: TestClient) -> None:
    assert client.post("/events", json={"name": "Wild Whale Fête"}).status_code == 201
    found = client.get("/events", params={"q": "FÊTE"}).json()
    assert [event["id"] for event in found] == ["wild-whale-fete"]


def test_far_future_window_with_open_ended_repeat(client: TestClient) -> None:
    edition = add_edition(client, "Country Market", "ongoing")
    run_id = open_run(client)
    post_claim(client, edition, "seed", run_id, start="2026-01-03", repeat="weekly:SAT")
    post_claim(
        client,
        add_edition(client, "First Fridays", "ongoing"),
        "seed",
        run_id,
        start="2026-01-02",
        repeat="monthly:1st-FRI",
    )
    response = client.get("/editions", params={"from": "9999-12-01", "to": "9999-12-31"})
    assert response.status_code == 200
