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


def test_claim_text_is_escaped_and_only_web_links_are_links(run: TestClient) -> None:  # noqa: F811
    e = add_edition(run, "<script>alert(1)</script> Fair", "2026")
    post_claim(
        run,
        e,
        "quicket",
        start="2026-12-21",
        source_url="javascript:alert(2)",
        ticket_url="javascript:alert(3)",
    )
    post_claim(
        run, e, "allevents", start="2026-12-22", repeat="weekly:TUE", when_text="<b>Tuesdays</b>"
    )

    html = page(run, **DEC_TRIP)

    assert "&lt;script&gt;alert(1)&lt;/script&gt; Fair" in html
    assert "<script>alert(1)" not in html
    assert "javascript:" not in html
    assert "&lt;b&gt;Tuesdays&lt;/b&gt;" in html


def test_other_sources_show_only_what_differs_from_the_winner(run: TestClient) -> None:  # noqa: F811
    e = add_edition(run, "Harold Porter Art Exhibition", "2026")
    dates = {"start": "2026-12-21", "end": "2026-12-25"}
    for key in ("diary", "pdf"):
        post_claim(run, e, "overstrand", source_key=key, **dates)

    assert "other source" not in page(run, **DEC_TRIP)

    post_claim(run, e, "allevents", start="2026-12-22", end="2026-12-24")
    html = page(run, **DEC_TRIP)

    assert "<summary>1 other source</summary>" in html
    assert "says Tue 22 Dec – Thu 24 Dec 2026</li>" in html


def test_other_sources_show_only_when_they_disagree_and_only_once(run: TestClient) -> None:  # noqa: F811
    e = add_edition(run, "Grip Gymnastics and Dance Concert", "2026")
    post_claim(run, e, "quicket", start="2026-12-21", end="2026-12-22")
    post_claim(run, e, "allevents", start="2026-12-21", end="2026-12-22")

    assert "other source" not in page(run, **DEC_TRIP)

    for key in ("diary", "pdf"):
        post_claim(run, e, "overstrand", source_key=key, start="2026-12-21", end="2026-12-23")
    html = page(run, **DEC_TRIP)

    assert "<summary>1 other source</summary>" in html
    assert html.count("says Mon 21 Dec – Wed 23 Dec 2026</li>") == 1


def test_filters_work_as_a_plain_get_form(december: TestClient) -> None:  # noqa: F811
    e = add_edition(december, "Onrus Gallery Open Day", "2026")
    post_claim(december, e, "overstrand", start="2026-12-22")

    # A blank form: every field sent empty, no tags ticked. Every event shows, untagged too.
    html = page(december, **{"from": "", "to": "", "changed_since": "", "view": ""})
    assert "Onrus Gallery Open Day" in html
    assert "Sonnet Nationals" in html

    html = page(december, **DEC_TRIP, tags=["sport", "music"])
    assert "Sonnet Nationals" in html
    assert "Wild Whale Festival" in html
    assert "Onrus Gallery Open Day" not in html
    assert "Hidden Gems Wine Festival" not in html
    assert '<input type="date" id="from" name="from" value="2026-12-20">' in html
    assert 'name="tags" value="sport" checked' in html
    assert 'name="tags" value="arts">' in html
    assert "2 events" in html


def test_changed_since_takes_a_date(december: TestClient, clock) -> None:  # noqa: F811
    clock("2026-12-05T08:00:00Z")
    e = add_edition(december, "Onrus Gallery Open Day", "2026")
    post_claim(december, e, "overstrand", start="2026-12-22")

    html = page(december, **DEC_TRIP, changed_since="2026-12-01")

    assert "Onrus Gallery Open Day" in html
    assert "Sonnet Nationals" not in html
    assert 'name="changed_since" value="2026-12-01"' in html


def test_by_day_view_has_a_block_per_trip_day(december: TestClient) -> None:  # noqa: F811
    e = add_edition(december, "Holiday Craft Market", "2026")
    post_claim(december, e, "overstrand", start="2026-12-01", end="2026-12-31", precision="month")

    html = page(december, **DEC_TRIP, view="day")

    assert 'name="view" value="day" checked' in html
    blocks = html.split('<section class="day')[1:]
    assert len(blocks) == 1 + 9  # "Any day", then 20 to 28 Dec
    assert "Any day" in blocks[0] and "Holiday Craft Market" in blocks[0]
    sun_20, *_, sat_26, sun_27, mon_28 = blocks[1:]
    assert "Sun</span>20 Dec" in sun_20 and "Hidden Gems Wine Festival" in sun_20
    assert "Hermanus Country Market" in sat_26 and "Sonnet Nationals" in sat_26
    assert "Sonnet Nationals</span> continues" in sun_27
    assert "Wild Whale Festival" in mon_28


def test_by_day_needs_both_trip_dates(december: TestClient) -> None:  # noqa: F811
    html = page(december, **{"from": "2026-12-20"}, view="day")

    assert "needs both trip dates" in html
    assert '<ol class="list">' in html
    assert '<section class="day' not in html


def test_list_is_the_default_view(december: TestClient) -> None:  # noqa: F811
    html = page(december, **DEC_TRIP)

    assert 'name="view" value="list" checked' in html
    assert '<section class="day' not in html


def test_each_event_shows_its_tags(run: TestClient) -> None:  # noqa: F811
    tagged = add_edition(run, "Hermanus Wine and Food Fair", "2026", ["food & wine", "music"])
    post_claim(run, tagged, "quicket", start="2026-12-21")
    untagged = add_edition(run, "Onrus Gallery Open Day", "2026")
    post_claim(run, untagged, "overstrand", start="2026-12-22")

    html = page(run, **DEC_TRIP)

    assert '<span class="tag">food &amp; wine</span><span class="tag">music</span>' in html
    assert html.count('class="tag"') == 2
