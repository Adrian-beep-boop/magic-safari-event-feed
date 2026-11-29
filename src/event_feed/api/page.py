"""The planner page: feed items rendered as one HTML document. Style: docs/ui-style.md."""

from datetime import date, timedelta
from html import escape
from urllib.parse import urlsplit

# The day view builds one block per trip day; longer windows fall back to the list.
MAX_DAY_VIEW = 92


def _day(d: date | str) -> str:
    return (date.fromisoformat(d) if isinstance(d, str) else d).strftime("%a %-d %b")


def _link(url: str | None, text: str = "") -> str:
    """A link to an http(s) URL, its text the domain unless given. Anything else: no link."""
    try:
        parts = urlsplit(url or "")
    except ValueError:  # malformed scraped URL, e.g. an unmatched bracket
        return ""
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return ""
    text = text or parts.hostname.removeprefix("www.")
    return f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(text)}</a>'


def _dates(when: dict, estimated: bool) -> str:
    """The shown dates of a derived `when`, or of another claim."""
    start, end = when["start"], when["end"] or when["start"]
    if when["precision"] == "none":
        return "Dates not announced yet"
    if when["repeat"]:
        return when["when_text"] or when["repeat"]
    if when["precision"] == "month":
        first, last = date.fromisoformat(start), date.fromisoformat(end)
        if (first.year, first.month) == (last.year, last.month):
            return f"{last:%b %Y}"
        if first.year == last.year:
            return f"{first:%b} – {last:%b %Y}"
        return f"{first:%b %Y} – {last:%b %Y}"
    shown = _day(start) + (f" – {_day(end)}" if end != start else "") + f" {end[:4]}"
    return f"Around {shown} (based on last year)" if estimated else shown


def _entry(item: dict) -> str:
    """Title, badge, shown dates and other sources, then a side column of links."""
    when, status = item["when"], item["status"]
    shown = _dates(when, status == "estimated")
    # Another claim is listed only if its dates disagree with the winner's, once per source and dates.
    fields = ("start", "end", "precision", "repeat")
    winner = tuple(when[f] for f in fields)
    seen = set()
    others = []
    for c in item["other_claims"]:
        dates = tuple(c[f] for f in fields)
        key = (c["source"], *dates)
        if dates != winner and key not in seen:
            seen.add(key)
            others.append((c, _dates(c, c["estimated"])))
    if when["occurrences"]:
        shown += f" · On {', '.join(map(_day, when['occurrences']))}"
    if others:
        n = len(others)
        rows = "".join(
            f"<li>{_link(c['source_url']) or escape(c['source'])} says {escape(dates)}</li>"
            for c, dates in others
        )
        more = (
            f"<details><summary>{n} other source{'s' * (n > 1)}</summary><ul>{rows}</ul></details>"
        )
    else:
        more = ""
    tickets = (
        ""
        if status == "cancelled"
        else _link(item["ticket_url"], "Buy tickets →") or "No ticket link"
    )
    source = _link(item["source_url"]) or escape(item["source"])
    checked = item["last_checked"][:16].replace("T", " ")
    tags = "".join(f'<span class="tag">{escape(t)}</span>' for t in item["event_tags"])
    return f"""<div><h3>{escape(item["event_name"])}</h3> <span class="badge {status}">{status}</span>
  <div class="muted">{escape(shown)}</div>{tags}{more}</div>
<div class="side"><span>{tickets}</span><span>Source: {source}</span><span>Checked {checked} UTC</span></div>"""


def _list(items: list[dict]) -> str:
    rows = []
    for item in items:
        first = (item["when"]["occurrences"] or [item["when"]["start"]])[0]
        if first:
            d = date.fromisoformat(first)
            cell = f"<b>{d.day}</b>{'from ' * (item['when']['precision'] == 'month')}{d:%b}"
        else:
            cell = "TBA"
            if '"divider"' not in "".join(rows):
                rows.append('<li class="divider">Dates not set yet</li>')
        rows.append(
            f'<li class="row {item["status"]}"><div class="date">{cell}</div>{_entry(item)}</li>'
        )
    return f'<ol class="list">{"".join(rows)}</ol>'


def render(
    items: list[dict],
    trip_from: date | None,
    trip_to: date | None,
    tags: list[str],
    changed_since: date | None,
    view: str,
    all_tags: tuple[str, ...],
) -> str:
    if not items:
        listing = '<p class="muted">Nothing on for these dates and tags.</p>'
    elif view != "day":
        listing = _list(items)
    elif not (trip_from and trip_to) or (trip_to - trip_from).days > MAX_DAY_VIEW:
        listing = (
            f'<p class="muted">By day needs both trip dates, at most {MAX_DAY_VIEW} days apart. '
            "Showing the list.</p>" + _list(items)
        )
    else:
        # One block per trip day; month-precision and dateless editions go in "Any day" first.
        blocks = [
            (
                "<span>Whole trip</span>Any day",
                [_entry(i) for i in items if i["when"]["precision"] != "day"],
            )
        ]
        for n in range((trip_to - trip_from).days + 1):
            day = trip_from + timedelta(days=n)
            entries = []
            for i in items:
                w, iso = i["when"], day.isoformat()
                if w["precision"] != "day" or not (
                    iso in w["occurrences"]
                    if w["repeat"]
                    else w["start"] <= iso <= (w["end"] or w["start"])
                ):
                    continue
                if w["repeat"] or iso == w["start"] or day == trip_from:
                    entries.append(_entry(i))
                else:
                    entries.append(
                        f'<div class="muted"><span>{escape(i["event_name"])}</span> continues</div>'
                    )
            blocks.append((f"<span>{day:%a}</span>{day.day} {day:%b}", entries))
        listing = "".join(
            f'<section class="day"><div class="dayhead">{head}</div><div>'
            + (
                "".join(f'<div class="item">{e}</div>' for e in entries)
                or '<span class="muted">Nothing listed</span>'
            )
            + "</div></section>"
            for head, entries in blocks
        )

    def date_input(name: str, label: str, value: date | None) -> str:
        return f'<label>{label}<input type="date" id="{name}" name="{name}" value="{value or ""}"></label>'

    trip = f"{_day(trip_from) if trip_from else 'Today'} – "
    trip += f"{_day(trip_to)} {trip_to.year}" if trip_to else "onwards"
    if changed_since:
        trip += f" · changed since {_day(changed_since)}"
    checkboxes = "".join(
        f'<label><input type="checkbox" name="tags" value="{t}"{" checked" * (t in tags)}> {t}</label>'
        for t in all_tags
    )
    views = "".join(
        f'<label><input type="radio" name="view" value="{v}"{" checked" * ((view == "day") == (v == "day"))}> {label}</label>'
        for v, label in (("list", "List"), ("day", "By day"))
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>What's on in Hermanus</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Crimson+Text:wght@400;700&family=Montserrat:wght@400;600&display=swap">
<style>{CSS}</style>
</head>
<body>
<header><div class="wrap brand">MagicSafari · Event feed</div></header>
<div class="wrap intro">
  <h1>What's on in Hermanus</h1>
  <p class="muted">Festivals, markets and races in the Overstrand during your traveller's stay.
  Each row shows where the dates came from and when we last checked.</p>
</div>
<form method="get">
  <section class="filters"><div class="wrap grid">
    {date_input("from", "Trip from", trip_from)}{date_input("to", "Trip to", trip_to)}
    {date_input("changed_since", "Changed since", changed_since)}
    <fieldset><legend>Tags</legend>{checkboxes}</fieldset>
    <noscript><button>Show events</button></noscript>
  </div></section>
  <div class="wrap summary"><span><strong>{len(items)} event{"s" * (len(items) != 1)}</strong> · {trip}</span>
    <div class="views">{views}</div></div>
</form>
<main class="wrap">{listing}</main>
<script>
// Submit on change. Dates wait a second: typing a date fires change at each valid step.
const form = document.forms[0];
let timer;
form.onchange = (e) => {{
  clearTimeout(timer);
  timer = setTimeout(() => form.requestSubmit(), e.target.type === "date" ? 1000 : 0);
}};
</script>
</body>
</html>"""


CSS = """
:root {
  --color-text: #001e01; --color-body-text: #44543d; --color-muted-text: #444;
  --color-primary: #47a54c; --color-tinted-section: #f6f8f5; --color-sand-tint: #f5f3ef;
  --color-border: #d3dccd; --color-divider-tint: #e0ddd5; --color-fresh-mint: #e5fdc8;
  --color-error-text: #c44; --line: 1px solid var(--color-border);
  --label: 600 14px Montserrat, system-ui, sans-serif;
}
* { box-sizing: border-box; border-radius: 0; }
body { margin: 0; background: #fff; color: var(--color-text);
  font: 400 16px/1.55 Montserrat, system-ui, sans-serif; letter-spacing: -0.024px; }
h1, h3, .date b, .dayhead { font-family: "Crimson Text", Georgia, serif; font-weight: 700; margin: 0; }
h1 { font-size: 38px; letter-spacing: -0.76px; line-height: 1.1; }
h3 { font-size: 22px; display: inline; }
a { color: var(--color-primary); font-weight: 600; text-decoration: none; overflow-wrap: anywhere; }
.wrap { max-width: 860px; margin: 0 auto; padding: 0 20px; }
.muted, .side, details, .date, .dayhead span, .divider { color: var(--color-body-text); }
header { border-bottom: var(--line); padding: 18px 0; }
.brand, .date, .dayhead span, .divider { font: var(--label); text-transform: uppercase; letter-spacing: 1px; }
.brand { color: var(--color-primary); }
.intro { padding-block: 36px 28px; }
.filters { background: var(--color-tinted-section); border-block: var(--line); padding: 22px 0; }
.grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px 20px; }
label, legend { font: var(--label); }
.grid > label input { display: block; width: 100%; min-width: 0; margin-top: 6px; padding: 9px 10px;
  font: inherit; font-weight: 400; border: var(--line); }
fieldset { grid-column: 1 / -1; border: 0; padding: 0; margin: 0; }
fieldset label { display: inline-block; font-weight: 400; border: var(--line); background: #fff;
  padding: 6px 10px; margin: 6px 8px 0 0; }
button { font: var(--label); background: var(--color-primary); color: #fff; border: 0; padding: 11px 22px; }
.summary { padding-block: 20px 8px; font-size: 14px; display: flex; justify-content: space-between;
  align-items: center; gap: 12px; flex-wrap: wrap; }
.views { display: inline-flex; border: var(--line); }
.views label { padding: 7px 16px; cursor: pointer; }
.views input { position: absolute; opacity: 0; }
.views label:has(:checked) { background: var(--color-primary); color: #fff; }
.badge { font: 600 12px Montserrat, sans-serif; text-transform: uppercase; letter-spacing: 0.6px;
  padding: 3px 8px; vertical-align: middle; border: 1px solid transparent; }
.badge.confirmed { background: var(--color-fresh-mint); }
.badge.announced { background: var(--color-tinted-section); color: var(--color-muted-text); border-color: var(--color-border); }
.badge.estimated { background: var(--color-sand-tint); color: var(--color-body-text); border-color: var(--color-divider-tint); }
.badge.cancelled { color: var(--color-error-text); border-color: var(--color-error-text); }
.cancelled h3 { text-decoration: line-through; text-decoration-color: var(--color-error-text); }
.tag { display: inline-block; font-size: 12px; color: var(--color-body-text); border: var(--line);
  padding: 1px 8px; margin: 6px 6px 0 0; }
details { font-size: 13px; margin-top: 6px; }
.list { list-style: none; margin: 0 0 80px; padding: 0; border-top: var(--line); }
.row { display: grid; grid-template-columns: 92px minmax(0, 1fr) 250px; gap: 20px; padding: 20px 0;
  border-bottom: var(--line); }
.date b { display: block; font-size: 34px; line-height: 1; color: var(--color-text); }
.side { font-size: 14px; display: flex; flex-direction: column; gap: 4px; text-align: right; }
.divider { padding: 26px 0 8px; border-bottom: var(--line); }
main:has(.day) { margin-bottom: 80px; }
.day { border-top: var(--line); padding: 16px 8px 6px; display: grid;
  grid-template-columns: 130px minmax(0, 1fr); gap: 20px; }
.day:first-child { background: var(--color-tinted-section); }
.dayhead { font-size: 22px; }
.dayhead span { display: block; font-size: 12px; }
.item { padding-bottom: 14px; }
.item h3 { font: 600 16px Montserrat, sans-serif; }
.item .side { flex-direction: row; flex-wrap: wrap; gap: 4px 12px; text-align: left; font-size: 13px; }
@media (max-width: 640px) {
  h1 { font-size: 30px; }
  .wrap { padding: 0 16px; }
  .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .grid > label:nth-child(3) { grid-column: 1 / -1; }
  .row { grid-template-columns: 64px minmax(0, 1fr); gap: 14px; }
  .side { grid-column: 2; text-align: left; flex-direction: row; flex-wrap: wrap; gap: 4px 14px; }
  .day { grid-template-columns: 1fr; gap: 8px; }
}
"""
