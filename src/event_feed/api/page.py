"""The planner page: feed items rendered as one HTML document. Style: docs/ui-style.md."""

from datetime import date
from html import escape
from urllib.parse import urlsplit


def _day(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%a %-d %b")


def _shown_when(item: dict) -> str:
    when = item["when"]
    if when["precision"] == "none":
        return "Dates not announced yet"
    if when["repeat"]:
        return when["when_text"] or "Repeats"
    start, end = date.fromisoformat(when["start"]), when["end"] and date.fromisoformat(when["end"])
    if when["precision"] == "month":
        months = start.strftime("%b") + (f" – {end:%b}" if end and end.month != start.month else "")
        return f"{months} {(end or start).year}"
    text = _day(when["start"]) + (f" – {_day(when['end'])}" if end and end != start else "")
    text += f" {(end or start).year}"
    if item["status"] == "estimated":
        text = f"Around {text} (based on last year)"
    return text


def _link(url: str | None, text: str | None = None, cls: str = "") -> str:
    """A link to an http(s) URL, its text the domain unless given. Anything else: no link."""
    if not url or urlsplit(url).scheme not in ("http", "https"):
        return ""
    label = text or (urlsplit(url).hostname or url).removeprefix("www.")
    attr = f' class="{cls}"' if cls else ""
    return f'<a href="{escape(url)}"{attr} target="_blank" rel="noopener">{escape(label)}</a>'


def _row(item: dict) -> str:
    first = item["when"]["occurrences"][0] if item["when"]["repeat"] else item["when"]["start"]
    if first:
        d = date.fromisoformat(first)
        prefix = "from " if item["when"]["precision"] == "month" else ""
        date_cell = f'<div class="d">{d.day}</div><div class="m">{prefix}{d:%b}</div>'
    else:
        date_cell = '<div class="nodate">TBA</div>'
    status = item["status"]
    occ = ""
    if item["when"]["occurrences"]:
        occ = (
            f'<div class="occ">On: <b>{", ".join(map(_day, item["when"]["occurrences"]))}</b></div>'
        )
    others = item["other_claims"]
    others_html = ""
    if others:
        lines = "".join(
            f"<li>{_link(c['source_url']) or escape(c['source'])} says "
            f"{escape(c['when_text'] or c['start'] or 'no dates')}</li>"
            for c in others
        )
        n = len(others)
        others_html = (
            f'<details class="others"><summary>{n} other source{"s" * (n > 1)}</summary>'
            f"<ul>{lines}</ul></details>"
        )
    tickets = ""
    if status != "cancelled":
        tickets = _link(item["ticket_url"], "Buy tickets →", "tix") or (
            '<span class="muted">No ticket link</span>'
        )
    source = _link(item["source_url"]) or escape(item["source"])
    checked = escape(item["last_checked"])
    return f"""<li class="row {status}">
  <div class="date">{date_cell}</div>
  <div>
    <div class="head"><h3 class="title">{escape(item["event_name"])}</h3>
      <span class="badge {status}">{status}</span></div>
    <div class="when">{escape(_shown_when(item))}</div>
    {occ}{others_html}
  </div>
  <div class="side">{tickets}<span>Source: {source}</span>
    <span class="muted tiny" title="{checked}">Checked {checked[:16].replace("T", " ")} UTC</span></div>
</li>"""


def render(items: list[dict]) -> str:
    rows = "".join(_row(item) for item in items)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>What's on in Hermanus</title>
</head>
<body>
<main><ol class="list">{rows}</ol></main>
</body>
</html>"""
