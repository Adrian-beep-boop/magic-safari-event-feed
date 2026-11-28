from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from event_feed import db


def claim(**overrides) -> dict:
    body = {
        "edition_id": "fynarts-2027",
        "run_id": 1,
        "source": "seed",
        "source_key": "https://fynarts.example/2027",
        "source_url": "https://fynarts.example/2027",
        "title": "FynArts 2027",
        "town": "Hermanus",
        "start": "2027-06-24",
        "end": "2027-07-04",
        "precision": "day",
        "when_text": "24 June to 4 July",
    }
    return body | overrides


def claim_rows() -> list[dict]:
    with closing(db.connect()) as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM claim ORDER BY id")]


@pytest.fixture
def seeded(client: TestClient) -> TestClient:
    """One event, two editions and an open run (id 1)."""
    assert client.post("/events", json={"name": "FynArts", "tags": ["arts"]}).status_code == 201
    assert client.post("/events/fynarts/editions", json={"label": "2027"}).status_code == 201
    assert client.post("/events/fynarts/editions", json={"label": "2028"}).status_code == 201
    run = client.post("/runs", json={"runbook_version": "v1", "sources": ["seed"]})
    assert run.status_code == 201
    assert run.json()["id"] == 1
    return client


# Runs


def test_open_and_close_run(client: TestClient, clock) -> None:
    response = client.post("/runs", json={"runbook_version": "v1", "sources": ["quicket", "seed"]})
    assert response.status_code == 201
    run = response.json()
    assert run["started_at"] == "2026-11-28T10:00:00.000000Z"
    assert run["finished_at"] is None
    assert run["sources"] == ["quicket", "seed"]
    assert (run["new"], run["changed"], run["unchanged"]) == (0, 0, 0)

    clock("2026-11-28T11:00:00.000000Z")
    closed = client.patch(f"/runs/{run['id']}", json={"notes": "all sources read"})
    assert closed.status_code == 200
    assert closed.json()["finished_at"] == "2026-11-28T11:00:00.000000Z"
    assert closed.json()["notes"] == "all sources read"


def test_run_rejects_unknown_source(client: TestClient) -> None:
    response = client.post("/runs", json={"runbook_version": "v1", "sources": ["facebook"]})
    assert response.status_code == 422


def test_close_missing_run(client: TestClient) -> None:
    assert client.patch("/runs/99", json={}).status_code == 404


# Events and editions


def test_create_event_and_edition_derive_slug_ids(client: TestClient) -> None:
    event = client.post("/events", json={"name": "Wild Whale Fête!", "tags": ["family"]})
    assert event.status_code == 201
    assert event.json()["id"] == "wild-whale-fete"
    assert event.json()["tags"] == ["family"]

    edition = client.post("/events/wild-whale-fete/editions", json={"label": "Dec 2026"})
    assert edition.status_code == 201
    assert edition.json() == {
        "id": "wild-whale-fete-dec-2026",
        "event_id": "wild-whale-fete",
        "label": "Dec 2026",
        "created_at": "2026-11-28T10:00:00.000000Z",
    }


def test_duplicate_event_and_edition_return_409(client: TestClient) -> None:
    client.post("/events", json={"name": "FynArts"})
    again = client.post("/events", json={"name": "fynarts"})
    assert again.status_code == 409
    assert "fynarts" in again.json()["detail"]

    client.post("/events/fynarts/editions", json={"label": "2027"})
    again = client.post("/events/fynarts/editions", json={"label": "2027"})
    assert again.status_code == 409
    assert "fynarts-2027" in again.json()["detail"]


def test_edition_for_missing_event_is_404(client: TestClient) -> None:
    assert client.post("/events/nope/editions", json={"label": "2027"}).status_code == 404


def test_event_rejects_unknown_tag_and_empty_slug(client: TestClient) -> None:
    assert client.post("/events", json={"name": "X", "tags": ["rave"]}).status_code == 422
    assert client.post("/events", json={"name": "!!!"}).status_code == 422


# Claims


def test_new_claim(seeded: TestClient) -> None:
    response = seeded.post("/claims", json=claim())
    assert response.status_code == 201
    assert response.json() == {"result": "new", "claim_id": 1, "edition_id": "fynarts-2027"}
    (row,) = claim_rows()
    assert row["estimated"] == 0 and row["content_hash"]


def test_identical_claim_is_unchanged(seeded: TestClient, clock) -> None:
    seeded.post("/claims", json=claim())
    clock("2026-12-05T10:00:00.000000Z")
    seeded.post("/runs", json={"runbook_version": "v1"})

    response = seeded.post("/claims", json=claim(run_id=2))
    assert response.status_code == 200
    assert response.json() == {"result": "unchanged", "claim_id": 1, "edition_id": "fynarts-2027"}

    (row,) = claim_rows()
    assert row["first_seen_at"] == "2026-11-28T10:00:00.000000Z"
    assert row["last_seen_at"] == "2026-12-05T10:00:00.000000Z"
    assert (row["first_run_id"], row["last_run_id"]) == (1, 2)
    assert row["superseded_at"] is None


def test_changed_claim_supersedes_old(seeded: TestClient, clock) -> None:
    seeded.post("/claims", json=claim())
    clock("2026-12-05T10:00:00.000000Z")

    response = seeded.post("/claims", json=claim(end="2027-07-05"))
    assert response.status_code == 201
    assert response.json() == {"result": "changed", "claim_id": 2, "edition_id": "fynarts-2027"}

    old, new = claim_rows()
    assert old["superseded_at"] == "2026-12-05T10:00:00.000000Z"
    assert new["superseded_at"] is None
    assert new["end"] == "2027-07-05"
    assert old["content_hash"] != new["content_hash"]


def test_listing_linked_to_other_edition_is_409(seeded: TestClient) -> None:
    seeded.post("/claims", json=claim())
    response = seeded.post("/claims", json=claim(edition_id="fynarts-2028"))
    assert response.status_code == 409
    detail = response.json()["detail"]
    assert "fynarts-2027" in detail
    assert "post the claim to that edition" in detail
    assert len(claim_rows()) == 1


def test_two_claims_from_one_list_page_both_post(seeded: TestClient) -> None:
    """Check 8: list-page listings share a URL; source_key adds the title."""
    page = "https://www.overstrand.gov.za/diary"
    first = claim(source="overstrand", source_url=page, source_key=f"{page} fynarts")
    second = claim(
        edition_id="fynarts-2028",
        source="overstrand",
        source_url=page,
        source_key=f"{page} fynarts 2028",
    )
    assert seeded.post("/claims", json=first).json()["result"] == "new"
    assert seeded.post("/claims", json=second).json()["result"] == "new"


def test_run_counts_match(seeded: TestClient) -> None:
    seeded.post("/claims", json=claim())  # new
    seeded.post("/claims", json=claim())  # unchanged
    seeded.post("/claims", json=claim(title="FynArts"))  # changed
    seeded.post("/claims", json=claim(source="allevents", source_key="a"))  # new
    seeded.post(
        "/claims", json=claim(source="allevents", source_key="a", edition_id="fynarts-2028")
    )  # 409

    run = seeded.patch("/runs/1", json={}).json()
    assert (run["new"], run["changed"], run["unchanged"]) == (2, 1, 1)


def test_claim_for_missing_edition_or_run_is_404(seeded: TestClient) -> None:
    assert seeded.post("/claims", json=claim(edition_id="nope")).status_code == 404
    assert seeded.post("/claims", json=claim(run_id=99)).status_code == 404


@pytest.mark.parametrize(
    "overrides",
    [
        {"source": "facebook"},
        {"repeat": "daily"},
        {"repeat": "weekly:SATURDAY"},
        {"repeat": "monthly:5th-FRI"},
        {"precision": "none"},  # dates given without precision
        {"start": None},
        {"end": "2027-06-01"},
        {"repeat": "weekly:SAT", "precision": "none", "start": None, "end": None},
    ],
)
def test_invalid_claim_is_422(seeded: TestClient, overrides: dict) -> None:
    assert seeded.post("/claims", json=claim(**overrides)).status_code == 422


@pytest.mark.parametrize("repeat", ["weekly:SAT", "monthly:1st-FRI", "monthly:4th-SUN"])
def test_valid_repeats(seeded: TestClient, repeat: str) -> None:
    response = seeded.post("/claims", json=claim(repeat=repeat, end=None, source_key=repeat))
    assert response.status_code == 201


def test_dateless_claim(seeded: TestClient) -> None:
    body = claim(precision="none", start=None, end=None, estimated=True)
    assert seeded.post("/claims", json=body).status_code == 201
    assert claim_rows()[0]["estimated"] == 1


# Auth


WRITES = [
    ("post", "/runs", {"runbook_version": "v1"}),
    ("patch", "/runs/1", {}),
    ("post", "/events", {"name": "FynArts"}),
    ("post", "/events/fynarts/editions", {"label": "2027"}),
    ("post", "/claims", claim()),
]


@pytest.mark.parametrize(("method", "path", "body"), WRITES)
def test_missing_or_wrong_token_is_401(seeded: TestClient, method, path, body) -> None:
    no_auth = {"Authorization": ""}
    assert seeded.request(method, path, json=body, headers=no_auth).status_code == 401
    wrong = {"Authorization": "Bearer wrong"}
    assert seeded.request(method, path, json=body, headers=wrong).status_code == 401


def test_unset_token_refuses_writes(seeded: TestClient, monkeypatch) -> None:
    monkeypatch.delenv("EVENT_FEED_TOKEN")
    response = seeded.post("/runs", json={"runbook_version": "v1"})
    assert response.status_code == 401
    monkeypatch.setenv("EVENT_FEED_TOKEN", "")
    empty = seeded.post(
        "/runs", json={"runbook_version": "v1"}, headers={"Authorization": "Bearer "}
    )
    assert empty.status_code == 401
