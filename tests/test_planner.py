"""The planner page at GET /: one HTML page over the same feed as GET /editions."""

from fastapi.testclient import TestClient

# Reuse the check-1 fixture. Fixture arguments named like these imports need `noqa: F811`.
from test_reads import add_edition, december, post_claim, run  # noqa: F401

DEC_TRIP = {"from": "2026-12-20", "to": "2026-12-28"}


def page(client: TestClient, **params) -> str:
    response = client.get("/", params=params)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/html")
    return response.text


def test_page_lists_the_check_1_editions(december: TestClient) -> None:  # noqa: F811
    html = page(december, **DEC_TRIP)

    names = [
        "Hidden Gems Wine Festival",
        "Hermanus Country Market",
        "Sonnet Nationals",
        "Wild Whale Festival",
    ]
    positions = [html.index(name) for name in names]
    assert positions == sorted(positions)
    assert "Whale season" not in html
    assert html.count('class="badge confirmed"') == 4
    assert '<a href="https://quicket.example/gems"' in html
    assert ">quicket.example</a>" in html
    assert ">seed.example</a>" in html
    assert "Checked" in html
