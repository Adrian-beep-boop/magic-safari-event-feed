"""Derivation rules: what a planner sees for one edition, from its current claims.

See docs/design.md, "Derivation rules". No database, no FastAPI, stdlib only.
"""

from datetime import date, timedelta
from itertools import islice, takewhile

# Highest rank first. The schema's CHECK (source IN ...) list must match.
SOURCE_RANKS = {"seed": 1, "quicket": 2, "ticketbee": 2, "overstrand": 3, "allevents": 4}

WEEKDAYS = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
ORDINALS = ["1st", "2nd", "3rd", "4th"]


def derive_edition(
    claims: list[dict], from_: date | None, to: date | None, today: date
) -> dict | None:
    """What the planner sees for one edition, or None if it is outside the window.

    `claims` are the edition's current claims as dicts keyed by the claim table's columns.
    Without `from_` the window starts `today`; without `to` it has no end.
    """
    if not claims:
        return None
    ranked = sorted(claims, key=_winning_order)
    win, others = ranked[0], ranked[1:]
    lo = from_ or today

    occurrences = None
    if win["precision"] == "none":
        pass
    elif win["repeat"]:
        occurrences = _occurrences_in(win, lo, to)
        if not occurrences:
            return None
    elif not _overlaps(win, lo, to):
        return None

    ticket_url = win["ticket_url"]
    if not ticket_url:
        with_tickets = [c for c in others if c["ticket_url"]]
        if with_tickets:
            best = min(
                with_tickets,
                key=lambda c: (SOURCE_RANKS[c["source"]], _desc(c["last_seen_at"])),
            )
            ticket_url = best["ticket_url"]

    return {
        "status": _status(win),
        "when": {
            "start": win["start"],
            "end": win["end"],
            "precision": win["precision"],
            "repeat": win["repeat"],
            "when_text": win["when_text"],
            "occurrences": occurrences,
        },
        "source": win["source"],
        "source_url": win["source_url"],
        "ticket_url": ticket_url,
        "last_checked": win["last_seen_at"],
        "other_claims": [_other_claim(c) for c in others],
    }


def _other_claim(c: dict) -> dict:
    """A losing current claim, compact, for agents that want the competing dates."""
    return {
        "source": c["source"],
        "source_url": c["source_url"],
        "ticket_url": c["ticket_url"],
        "title": c["title"],
        "start": c["start"],
        "end": c["end"],
        "precision": c["precision"],
        "repeat": c["repeat"],
        "when_text": c["when_text"],
        "estimated": bool(c["estimated"]),
        "cancelled": bool(c["cancelled"]),
        "last_checked": c["last_seen_at"],
    }


def sort_key(item: dict) -> tuple[bool, str]:
    """Feed order for a derive_edition result: first shown date, dateless last.

    Callers add the event name as the next key.
    """
    when = item["when"]
    first = when["occurrences"][0] if when["occurrences"] else when["start"]
    return (first is None, first or "")


def _winning_order(c: dict) -> tuple:
    has_dates = c["precision"] != "none" or bool(c["cancelled"])
    # Non-estimated first, then dated, then best rank, then latest first_seen_at.
    return (
        bool(c["estimated"]),
        not has_dates,
        SOURCE_RANKS[c["source"]],
        _desc(c["first_seen_at"]),
    )


def _desc(timestamp: str) -> tuple:
    # Sorts ISO timestamps newest first.
    return tuple(-ord(ch) for ch in timestamp)


def _status(win: dict) -> str:
    if win["cancelled"]:
        return "cancelled"
    if win["estimated"]:
        return "estimated"
    if win["precision"] == "none":
        return "announced"
    return "confirmed"


def _overlaps(c: dict, lo: date, hi: date | None) -> bool:
    start = date.fromisoformat(c["start"])
    end = date.fromisoformat(c["end"]) if c["end"] else start
    if c["precision"] == "month":
        # The window touches any of the claim's months.
        start, lo = start.replace(day=1), lo.replace(day=1)
        if hi:
            hi = hi.replace(day=1)
    return end >= lo and (hi is None or start <= hi)


def _occurrences_in(c: dict, lo: date, hi: date | None) -> list[str]:
    """Occurrence dates in the window. Without `hi`, only the next one."""
    days = _repeat_dates(c["repeat"], max(date.fromisoformat(c["start"]), lo))
    if c["end"]:
        end = date.fromisoformat(c["end"])
        days = takewhile(lambda d: d <= end, days)
    days = islice(days, 1) if hi is None else takewhile(lambda d: d <= hi, days)
    return [d.isoformat() for d in days]


def _repeat_dates(repeat: str, start: date):
    """Every date of `repeat` on or after `start`, up to the last date Python can hold."""
    kind, rule = repeat.split(":")
    try:
        if kind == "weekly":
            day = start + timedelta((WEEKDAYS.index(rule) - start.weekday()) % 7)
            while True:
                yield day
                day += timedelta(7)
        ordinal, weekday = rule.split("-")
        n, wd = ORDINALS.index(ordinal), WEEKDAYS.index(weekday)
        year, month = start.year, start.month
        while True:
            first = date(year, month, 1)
            day = first + timedelta((wd - first.weekday()) % 7 + 7 * n)
            if day >= start:
                yield day
            year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    except (OverflowError, ValueError):  # past 9999-12-31
        return
