"""Read endpoints, checked against the worked cases in docs/design.md, "How it is checked".

Fixtures are seeded through the write endpoints. The clock starts at NOW (2026-11-28).
"""

from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from event_feed import db


def add_edition(client: TestClient, event: str, label: str, tags: list[str] = ()) -> str:
    """Create an event and one edition of it; return the edition id."""
    created = client.post("/events", json={"name": event, "tags": list(tags)})
    assert created.status_code == 201
    edition = client.post(f"/events/{created.json()['id']}/editions", json={"label": label})
    assert edition.status_code == 201
    return edition.json()["id"]


def post_claim(client: TestClient, edition_id: str, source: str, run_id: int = 1, **fields):
    body = {
        "edition_id": edition_id,
        "run_id": run_id,
        "source": source,
        "source_key": f"https://{source}.example/{edition_id}",
        "source_url": f"https://{source}.example/{edition_id}",
        "title": edition_id,
        "precision": "day",
    } | fields
    response = client.post("/claims", json=body)
    assert response.status_code in (200, 201), response.text
    return response.json()


def open_run(client: TestClient) -> int:
    response = client.post("/runs", json={"runbook_version": "v1"})
    assert response.status_code == 201
    return response.json()["id"]


def feed(client: TestClient, **params) -> list[dict]:
    response = client.get("/editions", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def claim_count() -> int:
    with closing(db.connect()) as conn:
        return conn.execute("SELECT count(*) FROM claim").fetchone()[0]


def by_id(items: list[dict]) -> dict[str, dict]:
    return {item["edition_id"]: item for item in items}


@pytest.fixture
def run(client: TestClient) -> TestClient:
    """A client with run 1 open."""
    assert open_run(client) == 1
    return client


# Check 1: Dec trip


@pytest.fixture
def december(run: TestClient) -> TestClient:
    c = run
    e = add_edition(c, "Hidden Gems Wine Festival", "2026", ["food & wine"])
    post_claim(c, e, "quicket", start="2026-12-20", ticket_url="https://quicket.example/gems")
    e = add_edition(c, "Sonnet Nationals", "2026", ["sport"])
    post_claim(c, e, "quicket", start="2026-12-26", end="2026-12-29")
    e = add_edition(c, "Wild Whale Festival", "2026", ["music"])
    post_claim(c, e, "ticketbee", start="2026-12-28", end="2027-01-01")
    e = add_edition(c, "Hermanus Country Market", "ongoing", ["food & wine", "family"])
    post_claim(c, e, "seed", start="2026-01-03", repeat="weekly:SAT", when_text="Saturdays")
    e = add_edition(c, "Whale season", "2026", ["nature"])
    post_claim(c, e, "seed", start="2026-06-01", end="2026-11-30", precision="month")
    return c


def test_dec_trip(december: TestClient) -> None:
    items = feed(december, **{"from": "2026-12-20", "to": "2026-12-28"})

    assert [i["edition_id"] for i in items] == [
        "hidden-gems-wine-festival-2026",
        "hermanus-country-market-ongoing",
        "sonnet-nationals-2026",
        "wild-whale-festival-2026",
    ]
    market = by_id(items)["hermanus-country-market-ongoing"]
    assert market["when"]["occurrences"] == ["2026-12-26"]
    assert market["source"] == "seed"
    assert market["event_name"] == "Hermanus Country Market"
    assert market["event_tags"] == ["food & wine", "family"]
    for item in items:
        assert item["status"] == "confirmed"
        assert item["source_url"].startswith("https://")
        assert item["last_checked"] == "2026-11-28T10:00:00.000000Z"
    gems = by_id(items)["hidden-gems-wine-festival-2026"]
    assert gems["ticket_url"] == "https://quicket.example/gems"
    assert gems["when"]["start"] == "2026-12-20"
    assert gems["edition_label"] == "2026"
    assert gems["event_id"] == "hidden-gems-wine-festival"


def test_whale_season_shows_in_its_months(december: TestClient) -> None:
    items = feed(december, **{"from": "2026-11-15", "to": "2026-11-20"})
    assert "whale-season-2026" in by_id(items)


# Check 3: ranking


def test_official_source_wins_and_others_are_kept(run: TestClient) -> None:
    e = add_edition(run, "FynArts", "2027", ["arts"])
    post_claim(run, e, "seed", start="2027-06-24", end="2027-07-04")
    post_claim(run, e, "allevents", start="2027-06-06", end="2027-06-14")

    (item,) = feed(run, **{"from": "2027-06-01", "to": "2027-07-31"})
    assert item["source"] == "seed"
    assert (item["when"]["start"], item["when"]["end"]) == ("2027-06-24", "2027-07-04")
    (other,) = item["other_claims"]
    assert other["source"] == "allevents"
    assert (other["start"], other["end"]) == ("2027-06-06", "2027-06-14")


# Checks 6 and 7: estimated, then confirmation beats estimate


def test_estimated_then_confirmed(run: TestClient) -> None:
    e = add_edition(run, "Hermanus Whale Festival", "2027", ["nature"])
    post_claim(
        run, e, "seed", start="2027-10-01", end="2027-10-31", precision="month", estimated=True
    )
    window = {"from": "2027-10-01", "to": "2027-10-31"}

    (item,) = feed(run, **window)
    assert item["status"] == "estimated"
    assert item["when"]["precision"] == "month"

    post_claim(run, e, "quicket", start="2027-10-01", end="2027-10-03")
    (item,) = feed(run, **window)
    assert item["status"] == "confirmed"
    assert item["source"] == "quicket"
    assert (item["when"]["start"], item["when"]["end"]) == ("2027-10-01", "2027-10-03")
    assert [o["source"] for o in item["other_claims"]] == ["seed"]


# Check 9: announced and ended


def test_announced_is_last_in_any_window(december: TestClient) -> None:
    e = add_edition(december, "Aardvark Fair", "2027")
    post_claim(december, e, "seed", precision="none", when_text="dates to come")

    for window in ({}, {"from": "2026-12-20", "to": "2026-12-28"}, {"from": "2030-01-01"}):
        items = feed(december, **window)
        assert items[-1]["edition_id"] == "aardvark-fair-2027"
        assert items[-1]["status"] == "announced"
        assert items[-1]["when"]["start"] is None


def test_ended_edition_is_absent_without_from(run: TestClient) -> None:
    e = add_edition(run, "Spring Fair", "2026")
    post_claim(run, e, "seed", start="2026-09-12", end="2026-09-13")

    assert feed(run) == []
    (item,) = feed(run, **{"from": "2026-09-01", "to": "2026-09-30"})
    assert item["status"] == "confirmed"


def test_today_comes_from_the_server_clock(december: TestClient, clock) -> None:
    assert "sonnet-nationals-2026" in by_id(feed(december))
    clock("2027-01-10T10:00:00.000000Z")
    assert "sonnet-nationals-2026" not in by_id(feed(december))


def test_today_is_the_date_in_hermanus(december: TestClient, clock) -> None:
    e = add_edition(december, "Year End Concert", "2026")
    post_claim(december, e, "seed", start="2026-12-30")
    clock("2026-12-30T22:30:00.000000Z")  # 00:30 on 31 Dec SAST
    assert e not in by_id(feed(december))


# Check 10: dates win, and a cancellation shows


def test_dates_beat_a_dateless_official_claim(run: TestClient) -> None:
    e = add_edition(run, "Kalfiefees", "2027", ["arts"])
    post_claim(run, e, "seed", precision="none", source_key="seed-kalfie")
    post_claim(run, e, "quicket", start="2027-08-05", end="2027-08-10")

    (item,) = feed(run, **{"from": "2027-08-01", "to": "2027-08-31"})
    assert item["status"] == "confirmed"
    assert item["source"] == "quicket"
    assert item["when"]["start"] == "2027-08-05"

    post_claim(run, e, "seed", precision="none", source_key="seed-kalfie", cancelled=True)
    (item,) = feed(run, **{"from": "2027-08-01", "to": "2027-08-31"})
    assert item["status"] == "cancelled"
    assert item["source"] == "seed"
    # The superseded seed claim is history, not a competing claim.
    assert [o["source"] for o in item["other_claims"]] == ["quicket"]


# Filters: tags, and check 4 (re-run) with changed_since


def test_tags_match_any(december: TestClient) -> None:
    items = feed(december, tags=["sport", "music"])
    assert [i["edition_id"] for i in items] == [
        "sonnet-nationals-2026",
        "wild-whale-festival-2026",
    ]
    assert feed(december, tags=["arts"]) == []


def test_rerun_changes_nothing_since_run_one(run: TestClient, clock) -> None:
    dated = add_edition(run, "Sonnet Nationals", "2026", ["sport"])
    dateless = add_edition(run, "Aardvark Fair", "2027")

    def post_all(run_id: int, **dated_fields) -> None:
        post_claim(run, dated, "quicket", run_id, start="2026-12-26", **dated_fields)
        post_claim(run, dateless, "seed", run_id, precision="none")

    post_all(1)
    run_one = "2026-11-28T10:00:00.000000Z"
    assert len(feed(run)) == 2

    clock("2026-12-05T10:00:00.000000Z")
    run_two = open_run(run)
    post_all(run_two)
    assert claim_count() == 2
    counts = run.patch(f"/runs/{run_two}", json={}).json()
    assert (counts["new"], counts["changed"], counts["unchanged"]) == (0, 0, 2)
    assert feed(run, changed_since=run_one) == []

    clock("2026-12-12T10:00:00.000000Z")
    post_claim(run, dated, "quicket", run_two, start="2026-12-27")
    post_claim(run, dateless, "allevents", run_two, precision="none")
    changed = feed(run, changed_since=run_one)
    assert [i["edition_id"] for i in changed] == ["sonnet-nationals-2026", "aardvark-fair-2027"]
    assert feed(run, changed_since="2026-12-12T10:00:00.000000Z") == []
    # Any UTC offset is accepted: 11:00+02:00 is 09:00Z, before the change.
    assert len(feed(run, changed_since="2026-12-12T11:00:00+02:00")) == 2


# Check 2: similar names, and event search


def test_event_search_keeps_similar_names_apart(run: TestClient) -> None:
    add_edition(run, "Wild Whale Festival", "2026", ["music"])
    add_edition(run, "Hermanus Whale Festival", "2026", ["nature"])
    assert run.post("/events/hermanus-whale-festival/editions", json={"label": "2027"}).is_success
    add_edition(run, "FynArts", "2027", ["arts"])
    del run.headers["Authorization"]  # Reads are open.

    response = run.get("/events", params={"q": "WHALE"})
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "hermanus-whale-festival",
            "name": "Hermanus Whale Festival",
            "description": None,
            "tags": ["nature"],
            "editions": [
                {"id": "hermanus-whale-festival-2026", "label": "2026"},
                {"id": "hermanus-whale-festival-2027", "label": "2027"},
            ],
        },
        {
            "id": "wild-whale-festival",
            "name": "Wild Whale Festival",
            "description": None,
            "tags": ["music"],
            "editions": [{"id": "wild-whale-festival-2026", "label": "2026"}],
        },
    ]
    assert [e["id"] for e in run.get("/events").json()] == [
        "fynarts",
        "hermanus-whale-festival",
        "wild-whale-festival",
    ]
    assert run.get("/events", params={"q": "nothing"}).json() == []
    assert run.get("/editions").status_code == 200


def test_no_tags_param_means_no_tag_filter(december: TestClient) -> None:
    e = add_edition(december, "Untagged Fair", "2026")
    post_claim(december, e, "seed", start="2026-12-21")

    untagged = by_id(feed(december))[e]
    assert untagged["event_tags"] == []
    assert e not in by_id(feed(december, tags=["music"]))


# Current claims of one source


def test_current_claims_of_one_source(run: TestClient) -> None:
    market = add_edition(run, "Country Market", "ongoing")
    gems = add_edition(run, "Wine Festival", "2026")
    post_claim(run, gems, "quicket", source_key="b", start="2026-12-19")
    post_claim(run, gems, "quicket", source_key="b", start="2026-12-20")  # supersedes
    post_claim(run, market, "quicket", source_key="a", precision="none")
    post_claim(run, gems, "ticketbee", start="2026-12-20")
    del run.headers["Authorization"]  # Reads are open.

    response = run.get("/claims", params={"source": "quicket"})
    assert response.status_code == 200
    same = {
        "ticket_url": None,
        "venue": None,
        "town": None,
        "end": None,
        "repeat": None,
        "when_text": None,
        "estimated": False,
        "cancelled": False,
        "last_seen_at": "2026-11-28T10:00:00.000000Z",
    }
    assert response.json() == [
        same
        | {
            "edition_id": "country-market-ongoing",
            "source_key": "a",
            "source_url": "https://quicket.example/country-market-ongoing",
            "title": "country-market-ongoing",
            "start": None,
            "precision": "none",
        },
        same
        | {
            "edition_id": "wine-festival-2026",
            "source_key": "b",
            "source_url": "https://quicket.example/wine-festival-2026",
            "title": "wine-festival-2026",
            "start": "2026-12-20",
            "precision": "day",
        },
    ]
    assert run.get("/claims", params={"source": "nowhere"}).status_code == 422
    assert run.get("/claims").status_code == 422
