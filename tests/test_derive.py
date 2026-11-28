"""Derivation rules (docs/design.md, "Derivation rules"), from in-memory claims."""

from datetime import date

from event_feed.derive import SOURCE_RANKS, derive_edition, sort_key

TODAY = date(2026, 11, 28)


def claim(**fields):
    """A current claim as db.py hands it over: the claim table's columns, values as stored."""
    row = {
        "id": 1,
        "edition_id": "x-2026",
        "source": "quicket",
        "source_key": "https://example.test/x",
        "source_url": "https://example.test/x",
        "ticket_url": None,
        "title": "X",
        "venue": None,
        "town": "Hermanus",
        "start": None,
        "end": None,
        "precision": "day",
        "repeat": None,
        "when_text": None,
        "estimated": 0,
        "cancelled": 0,
        "content_hash": "h",
        "first_seen_at": "2026-11-01T00:00:00Z",
        "last_seen_at": "2026-11-20T00:00:00Z",
        "superseded_at": None,
        "first_run_id": 1,
        "last_run_id": 1,
    }
    row.update(fields)
    return row


def dateless(**fields):
    return claim(precision="none", start=None, end=None, **fields)


def derive(claims, from_=None, to=None, today=TODAY):
    return derive_edition(claims, from_, to, today)


# Source ranks


def test_source_ranks_match_schema():
    assert SOURCE_RANKS == {
        "seed": 1,
        "quicket": 2,
        "ticketbee": 2,
        "overstrand": 3,
        "allevents": 4,
    }


def test_no_claims_is_none():
    assert derive([]) is None


# Winning claim


def test_check_3_best_source_rank_wins():
    seed = claim(source="seed", start="2027-06-24", end="2027-07-04", source_url="s")
    allevents = claim(source="allevents", start="2027-06-06", end="2027-06-14", source_url="a")
    item = derive([allevents, seed], date(2027, 6, 1), date(2027, 7, 31))
    assert item["when"]["start"] == "2027-06-24"
    assert item["when"]["end"] == "2027-07-04"
    assert item["source"] == "seed"
    assert item["source_url"] == "s"
    assert [c["source"] for c in item["other_claims"]] == ["allevents"]
    assert item["other_claims"][0] == {
        "source": "allevents",
        "source_url": "a",
        "ticket_url": None,
        "title": "X",
        "start": "2027-06-06",
        "end": "2027-06-14",
        "precision": "day",
        "repeat": None,
        "when_text": None,
        "estimated": False,
        "cancelled": False,
        "last_checked": "2026-11-20T00:00:00Z",
    }


def test_window_uses_only_winning_dates():
    seed = claim(source="seed", start="2027-06-24", end="2027-07-04")
    allevents = claim(source="allevents", start="2027-06-06", end="2027-06-14")
    assert derive([seed, allevents], date(2027, 6, 6), date(2027, 6, 14)) is None


def test_check_7_non_estimated_beats_estimated_whatever_the_source():
    seed = claim(
        source="seed", precision="month", start="2027-10-01", end="2027-10-31", estimated=1
    )
    quicket = claim(source="quicket", start="2027-10-01", end="2027-10-03")
    item = derive([seed, quicket], date(2027, 10, 1), date(2027, 10, 31))
    assert item["status"] == "confirmed"
    assert item["source"] == "quicket"
    assert item["when"] == {
        "start": "2027-10-01",
        "end": "2027-10-03",
        "precision": "day",
        "repeat": None,
        "when_text": None,
        "occurrences": None,
    }


def test_check_10_dates_beat_no_dates():
    seed = dateless(source="seed")
    quicket = claim(source="quicket", start="2026-12-20")
    item = derive([seed, quicket], date(2026, 12, 1), date(2026, 12, 31))
    assert item["status"] == "confirmed"
    assert item["source"] == "quicket"
    assert item["when"]["start"] == "2026-12-20"


def test_check_10_dateless_cancellation_counts_as_dated():
    seed = dateless(source="seed", cancelled=1)
    quicket = claim(source="quicket", start="2026-12-20")
    item = derive([quicket, seed], date(2027, 3, 1), date(2027, 3, 31))
    assert item["status"] == "cancelled"
    assert item["source"] == "seed"
    assert item["when"]["precision"] == "none"
    assert item["when"]["start"] is None


def test_between_estimated_claims_dates_beat_no_dates():
    seed = dateless(source="seed", estimated=1)
    allevents = claim(source="allevents", start="2027-10-10", estimated=1)
    item = derive([seed, allevents], date(2027, 10, 1), date(2027, 10, 31))
    assert item["source"] == "allevents"
    assert item["status"] == "estimated"


def test_same_rank_latest_first_seen_wins():
    older = claim(source="quicket", start="2026-12-20", first_seen_at="2026-10-01T00:00:00Z")
    newer = claim(source="ticketbee", start="2026-12-21", first_seen_at="2026-11-01T00:00:00Z")
    for claims in ([older, newer], [newer, older]):
        assert derive(claims)["source"] == "ticketbee"


def test_shown_fields_come_from_winner():
    win = claim(
        source="seed",
        start="2026-12-20",
        source_url="https://seed.test",
        ticket_url="https://tickets.seed.test",
        when_text="Sun 20 Dec",
        last_seen_at="2026-11-27T08:00:00Z",
    )
    other = claim(source="quicket", start="2026-12-21", ticket_url="https://quicket.test/t")
    item = derive([other, win])
    assert item["source_url"] == "https://seed.test"
    assert item["ticket_url"] == "https://tickets.seed.test"
    assert item["when"]["when_text"] == "Sun 20 Dec"
    assert item["last_checked"] == "2026-11-27T08:00:00Z"


def test_ticket_link_falls_back_to_best_ranked_other_claim():
    win = claim(source="seed", start="2026-12-20")
    allevents = claim(source="allevents", start="2026-12-20", ticket_url="https://ae.test/t")
    quicket = claim(source="quicket", start="2026-12-20", ticket_url="https://quicket.test/t")
    overstrand = claim(source="overstrand", start="2026-12-20")
    item = derive([win, allevents, overstrand, quicket])
    assert item["source"] == "seed"
    assert item["ticket_url"] == "https://quicket.test/t"


def test_ticket_fallback_same_rank_latest_last_seen_wins():
    win = claim(source="seed", start="2026-12-20")
    quicket = claim(
        source="quicket",
        start="2026-12-20",
        ticket_url="https://quicket.test/t",
        first_seen_at="2026-11-10T00:00:00Z",
        last_seen_at="2026-11-10T00:00:00Z",
    )
    ticketbee = claim(
        source="ticketbee",
        start="2026-12-20",
        ticket_url="https://ticketbee.test/t",
        first_seen_at="2026-11-01T00:00:00Z",
        last_seen_at="2026-11-25T00:00:00Z",
    )
    for claims in ([win, quicket, ticketbee], [win, ticketbee, quicket]):
        assert derive(claims)["ticket_url"] == "https://ticketbee.test/t"


def test_no_ticket_link_anywhere_is_none():
    assert derive([claim(start="2026-12-20")])["ticket_url"] is None


def test_other_claims_hold_the_losers_in_winning_order():
    seed = claim(source="seed", start="2026-12-20")
    overstrand = claim(source="overstrand", start="2026-12-21")
    allevents = claim(source="allevents", start="2026-12-22")
    quicket = claim(source="quicket", start="2026-12-23")
    item = derive([allevents, overstrand, quicket, seed])
    assert [c["source"] for c in item["other_claims"]] == ["quicket", "overstrand", "allevents"]
    assert derive([seed])["other_claims"] == []


# Status


def test_status_cancelled_beats_everything():
    item = derive([claim(start="2026-12-20", cancelled=1, estimated=1)])
    assert item["status"] == "cancelled"


def test_check_6_estimated_month_precision_in_window():
    seed = claim(
        source="seed", precision="month", start="2027-10-01", end="2027-10-31", estimated=1
    )
    item = derive([seed], date(2027, 10, 1), date(2027, 10, 31))
    assert item["status"] == "estimated"
    assert item["when"]["precision"] == "month"


def test_estimated_dateless():
    assert derive([dateless(estimated=1)])["status"] == "estimated"


def test_check_9_announced_dateless_any_window():
    for from_, to in [(None, None), (date(2026, 12, 20), date(2026, 12, 28)), (None, TODAY)]:
        item = derive([dateless(source="seed")], from_, to)
        assert item["status"] == "announced"
        assert item["when"]["start"] is None


def test_confirmed_day_and_month():
    assert derive([claim(start="2026-12-20")])["status"] == "confirmed"
    month = claim(precision="month", start="2027-06-01", end="2027-11-30")
    assert derive([month])["status"] == "confirmed"


# Window overlap


def test_day_range_overlaps_when_it_intersects_window():
    c = claim(start="2026-12-26", end="2026-12-29")
    assert derive([c], date(2026, 12, 20), date(2026, 12, 26)) is not None
    assert derive([c], date(2026, 12, 29), date(2027, 1, 5)) is not None
    assert derive([c], date(2026, 12, 27), date(2026, 12, 28)) is not None
    assert derive([c], date(2026, 12, 20), date(2026, 12, 25)) is None
    assert derive([c], date(2026, 12, 30), date(2027, 1, 5)) is None


def test_null_end_without_repeat_is_single_day():
    c = claim(start="2026-12-20")
    assert derive([c], date(2026, 12, 20), date(2026, 12, 20)) is not None
    assert derive([c], date(2026, 12, 21), date(2026, 12, 31)) is None


def test_month_precision_overlaps_when_window_touches_its_months():
    c = claim(precision="month", start="2027-06-01", end="2027-11-30")
    assert derive([c], date(2027, 11, 30), date(2027, 12, 5)) is not None
    assert derive([c], date(2027, 5, 20), date(2027, 6, 1)) is not None
    assert derive([c], date(2027, 12, 1), date(2027, 12, 31)) is None
    assert derive([c], date(2027, 5, 1), date(2027, 5, 31)) is None


def test_check_1_whale_season_not_in_december_trip():
    whale_2026 = claim(source="seed", precision="month", start="2026-06-01", end="2026-11-30")
    whale_2027 = claim(source="seed", precision="month", start="2027-06-01", end="2027-11-30")
    window = (date(2026, 12, 20), date(2026, 12, 28))
    assert derive([whale_2026], *window, today=date(2026, 12, 1)) is None
    assert derive([whale_2027], *window, today=date(2026, 12, 1)) is None


def test_from_defaults_to_today():
    ended = claim(start="2026-11-20", end="2026-11-27")
    ends_today = claim(start="2026-11-20", end="2026-11-28")
    assert derive([ended]) is None
    assert derive([ended], to=date(2026, 12, 31)) is None
    assert derive([ends_today]) is not None


def test_no_to_means_no_end():
    assert derive([claim(start="2030-01-01")]) is not None


def test_check_9_ended_edition_absent_without_from_present_in_covering_window():
    c = claim(start="2026-10-10", end="2026-10-12")
    assert derive([c]) is None
    item = derive([c], date(2026, 10, 1), date(2026, 10, 31))
    assert item["status"] == "confirmed"


def test_estimated_and_cancelled_editions_are_still_windowed_by_their_dates():
    est = claim(precision="month", start="2027-10-01", end="2027-10-31", estimated=1)
    assert derive([est], date(2027, 9, 1), date(2027, 9, 30)) is None
    cancelled = claim(start="2026-12-20", cancelled=1)
    assert derive([cancelled], date(2027, 1, 1), date(2027, 1, 31)) is None


# Repeats


def test_check_1_country_market_saturdays_in_december_trip():
    market = claim(source="seed", start="2020-01-04", repeat="weekly:SAT")
    item = derive([market], date(2026, 12, 20), date(2026, 12, 28))
    assert item["when"]["occurrences"] == ["2026-12-26"]
    assert item["when"]["repeat"] == "weekly:SAT"
    assert item["when"]["end"] is None


def test_weekly_lists_every_occurrence_in_window():
    market = claim(start="2020-01-04", repeat="weekly:SAT")
    item = derive([market], date(2026, 12, 5), date(2026, 12, 26))
    assert item["when"]["occurrences"] == [
        "2026-12-05",
        "2026-12-12",
        "2026-12-19",
        "2026-12-26",
    ]


def test_repeat_with_no_occurrence_in_window_is_out():
    market = claim(start="2020-01-04", repeat="weekly:SAT")
    assert derive([market], date(2026, 12, 21), date(2026, 12, 25)) is None


def test_repeat_without_to_lists_only_next_occurrence():
    market = claim(start="2020-01-04", repeat="weekly:SAT")
    assert derive([market])["when"]["occurrences"] == ["2026-11-28"]
    assert derive([market], date(2026, 12, 20))["when"]["occurrences"] == ["2026-12-26"]


def test_repeat_starts_no_earlier_than_claim_start():
    later = claim(start="2027-01-09", repeat="weekly:SAT")
    assert derive([later])["when"]["occurrences"] == ["2027-01-09"]
    assert derive([later], date(2026, 12, 1), date(2027, 1, 8)) is None


def test_repeat_stops_at_claim_end():
    bounded = claim(start="2026-12-05", end="2026-12-19", repeat="weekly:SAT")
    item = derive([bounded], date(2026, 12, 1), date(2027, 1, 31))
    assert item["when"]["occurrences"] == ["2026-12-05", "2026-12-12", "2026-12-19"]
    assert derive([bounded], date(2026, 12, 20)) is None


def test_bounded_repeat_without_to_lists_only_next_occurrence():
    bounded = claim(start="2026-12-05", end="2026-12-19", repeat="weekly:SAT")
    assert derive([bounded])["when"]["occurrences"] == ["2026-12-05"]


def test_monthly_first_friday_across_month_boundary():
    c = claim(start="2026-01-01", repeat="monthly:1st-FRI")
    item = derive([c], date(2026, 12, 5), date(2027, 2, 28))
    assert item["when"]["occurrences"] == ["2027-01-01", "2027-02-05"]


def test_monthly_fourth_sunday():
    c = claim(start="2026-01-01", repeat="monthly:4th-SUN")
    item = derive([c], date(2026, 11, 1), date(2026, 12, 31))
    assert item["when"]["occurrences"] == ["2026-11-22", "2026-12-27"]


def test_monthly_without_to_finds_next_month():
    c = claim(start="2026-01-01", repeat="monthly:1st-FRI")
    assert derive([c])["when"]["occurrences"] == ["2026-12-04"]


# Sort key


def test_sort_key_first_shown_date_then_dateless_last():
    market = derive([claim(start="2020-01-04", repeat="weekly:SAT")], date(2026, 12, 20))
    day = derive([claim(start="2026-12-21")], date(2026, 12, 20))
    month = derive([claim(precision="month", start="2026-12-01", end="2026-12-31")])
    none = derive([dateless()])
    ordered = sorted([none, market, day, month], key=sort_key)
    assert ordered == [month, day, market, none]
