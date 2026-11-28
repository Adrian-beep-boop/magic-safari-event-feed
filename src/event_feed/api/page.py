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


def _details(item: dict) -> str:
    """Title, badge, shown dates and the other sources: the middle of a row."""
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
    return f"""<div class="head"><h3 class="title">{escape(item["event_name"])}</h3>
      <span class="badge {status}">{status}</span></div>
    <div class="when">{escape(_shown_when(item))}</div>
    {occ}{others_html}"""


def _links(item: dict) -> str:
    """Ticket link, source link and last-checked time."""
    status = item["status"]
    tickets = ""
    if status != "cancelled":
        tickets = _link(item["ticket_url"], "Buy tickets →", "tix") or (
            '<span class="muted">No ticket link</span>'
        )
    source = _link(item["source_url"]) or escape(item["source"])
    checked = escape(item["last_checked"])
    return (
        f'{tickets}<span>Source: {source}</span><span class="muted tiny" title="{checked}">'
        f"Checked {checked[:16].replace('T', ' ')} UTC</span>"
    )


def _row(item: dict) -> str:
    first = item["when"]["occurrences"][0] if item["when"]["repeat"] else item["when"]["start"]
    if first:
        d = date.fromisoformat(first)
        prefix = "from " if item["when"]["precision"] == "month" else ""
        date_cell = f'<div class="d">{d.day}</div><div class="m">{prefix}{d:%b}</div>'
    else:
        date_cell = '<div class="nodate">TBA</div>'
    return f"""<li class="row {item["status"]}">
  <div class="date">{date_cell}</div>
  <div>{_details(item)}</div>
  <div class="side">{_links(item)}</div>
</li>"""


def _list_view(items: list[dict]) -> str:
    rows = []
    for item in items:
        if item["when"]["precision"] == "none" and not any("divider" in r for r in rows):
            rows.append('<li class="divider">Dates not set yet</li>')
        rows.append(_row(item))
    return f'<ol class="list">{"".join(rows)}</ol>'


def _is_on(item: dict, day: date) -> bool:
    when = item["when"]
    if when["repeat"]:
        return day.isoformat() in when["occurrences"]
    return when["start"] <= day.isoformat() <= (when["end"] or when["start"])


def _day_view(items: list[dict], trip_from: date, trip_to: date) -> str:
    """One block per trip day; month-precision and dateless editions in an "Any day" block."""

    def item_html(item: dict) -> str:
        return f'<div class="item {item["status"]}">{_details(item)}<div class="meta">{_links(item)}</div></div>'

    def block(head: str, body: str) -> str:
        body = body or '<div class="muted tiny">Nothing listed</div>'
        return f'<section class="day"><div class="dayhead">{head}</div><div>{body}</div></section>'

    by_day = [i for i in items if i["when"]["precision"] == "day"]
    any_day = [i for i in items if i["when"]["precision"] != "day"]
    blocks = [block('<span class="dow">Whole trip</span>Any day', "".join(map(item_html, any_day)))]
    for n in range((trip_to - trip_from).days + 1):
        day = date.fromordinal(trip_from.toordinal() + n)
        html = ""
        for item in by_day:
            if not _is_on(item, day):
                continue
            starts = (
                item["when"]["repeat"]
                or day == trip_from
                or item["when"]["start"] == day.isoformat()
            )
            html += (
                item_html(item)
                if starts
                else (
                    f'<div class="item cont muted tiny"><span class="title">{escape(item["event_name"])}</span> continues</div>'
                )
            )
        blocks.append(block(f'<span class="dow">{day:%a}</span>{day.day} {day:%b}', html))
    return f'<div class="days">{"".join(blocks)}</div>'


def _checkbox(tag: str, ticked: bool) -> str:
    checked = " checked" if ticked else ""
    return (
        f'<label><input type="checkbox" name="tags" value="{escape(tag)}"{checked}>'
        f" {escape(tag)}</label>"
    )


def render(
    items: list[dict],
    trip_from: date | None,
    trip_to: date | None,
    tags: list[str],
    changed_since: date | None,
    view: str,
    all_tags: tuple[str, ...],
) -> str:
    def value(d: date | None) -> str:
        return d.isoformat() if d else ""

    if not items:
        listing = '<p class="muted">Nothing on for these dates and tags.</p>'
    elif view != "day":
        listing = _list_view(items)
    elif trip_from and trip_to:
        listing = _day_view(items, trip_from, trip_to)
    else:
        listing = '<p class="muted">By day needs both trip dates. Showing the list.</p>'
        listing += _list_view(items)
    views = "".join(
        f'<label><input type="radio" form="filters" name="view" value="{v}"'
        f"{' checked' if (view == 'day') == (v == 'day') else ''}> {label}</label>"
        for v, label in (("list", "List"), ("day", "By day"))
    )
    count = f"{len(items)} event{'s' * (len(items) != 1)}"
    trip = f"{_day(value(trip_from)) if trip_from else 'Today'} – "
    trip += f"{_day(value(trip_to))} {trip_to.year}" if trip_to else "onwards"
    if changed_since:
        trip += f" · changed since {_day(value(changed_since))}"
    checkboxes = "".join(_checkbox(t, t in tags) for t in all_tags)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>What's on in Hermanus</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Crimson+Text:wght@400;700&family=Montserrat:wght@400;600&display=swap">
<style>{CSS}</style>
</head>
<body>
<header class="site"><div class="wrap"><span class="brand">MagicSafari · Event feed</span></div></header>
<div class="wrap intro">
  <h1>What's on in Hermanus</h1>
  <p>Festivals, markets and races in the Overstrand during your traveller's stay.
  Each row shows where the dates came from and when we last checked.</p>
</div>
<section class="filters"><div class="wrap">
  <form method="get" id="filters">
    <div class="field"><label for="from">Trip from</label><input type="date" id="from" name="from" value="{value(trip_from)}"></div>
    <div class="field"><label for="to">Trip to</label><input type="date" id="to" name="to" value="{value(trip_to)}"></div>
    <div class="field since"><label for="changed_since">Changed since</label><input type="date" id="changed_since" name="changed_since" value="{value(changed_since)}"></div>
    <fieldset class="field tagset"><legend>Tags</legend><div class="tags">{checkboxes}</div></fieldset>
    <noscript><button type="submit">Show events</button></noscript>
  </form>
</div></section>
<main class="wrap">
  <div class="summary"><span><strong>{count}</strong> · {trip}</span>
    <div class="views" role="radiogroup" aria-label="View">{views}</div></div>
  {listing}
</main>
<script>
// Update on change. Date fields wait a second: typing a date fires change on each valid step.
const form = document.getElementById("filters");
let timer;
document.addEventListener("change", (e) => {{
  if (e.target.form !== form) return;
  clearTimeout(timer);
  timer = setTimeout(() => form.requestSubmit(), e.target.type === "date" ? 1000 : 0);
}});
</script>
</body>
</html>"""


CSS = """
:root {
  --color-text: #001e01; --color-body-text: #44543d; --color-muted-text: #444;
  --color-primary: #47a54c; --color-background: #fff; --color-tinted-section: #f6f8f5;
  --color-sand-tint: #f5f3ef; --color-hover-bg: #fafaf8; --color-border: #d3dccd;
  --color-divider-tint: #e0ddd5; --color-fresh-mint: #e5fdc8; --color-error-text: #c44;
  --sans: Montserrat, system-ui, sans-serif;
}
* { box-sizing: border-box; border-radius: 0; }
body { margin: 0; background: var(--color-background); color: var(--color-text);
  font: 400 16px/1.55 var(--sans); letter-spacing: -0.024px; }
h1, h3 { font-family: "Crimson Text", Georgia, serif; font-weight: 700; margin: 0; }
h1 { font-size: 38px; letter-spacing: -0.76px; line-height: 1.1; }
h3 { font-size: 22px; line-height: 1.2; }
a { color: var(--color-primary); font-weight: 600; text-decoration: none; overflow-wrap: anywhere; }
a:hover { text-decoration: underline; }
.wrap { max-width: 860px; margin: 0 auto; padding: 0 20px; }
.muted { color: var(--color-body-text); }
.tiny { font-size: 13px; }
header.site { border-bottom: 1px solid var(--color-border); padding: 18px 0; }
.brand { font: 600 14px var(--sans); text-transform: uppercase; letter-spacing: 1px;
  color: var(--color-primary); }
.intro { padding-block: 36px 28px; }
.intro p { color: var(--color-body-text); margin: 10px 0 0; max-width: 60ch; }
.filters { background: var(--color-tinted-section); border-block: 1px solid var(--color-border);
  padding: 22px 0; }
.filters form { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px 20px; }
.field label, .field legend { display: block; font: 600 14px var(--sans); margin-bottom: 6px; }
.field input[type=date] { width: 100%; min-width: 0; font: 400 16px var(--sans); padding: 9px 10px;
  border: 1px solid var(--color-border); background: #fff; color: var(--color-text); }
.tagset { border: 0; padding: 0; margin: 0; grid-column: 1 / -1; }
.tags { display: flex; flex-wrap: wrap; gap: 8px; }
.tags label { display: inline-flex; align-items: center; gap: 6px; font: 400 14px var(--sans);
  border: 1px solid var(--color-border); background: #fff; padding: 6px 10px; margin: 0; }
.tags input { accent-color: var(--color-primary); margin: 0; }
button { font: 600 14px var(--sans); background: var(--color-primary); color: #fff; border: 0;
  padding: 11px 22px; cursor: pointer; }
.summary { padding: 20px 0 8px; color: var(--color-body-text); font-size: 14px; display: flex;
  justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
.summary strong { color: var(--color-text); }
.badge { display: inline-block; font: 600 12px var(--sans); text-transform: uppercase;
  letter-spacing: 0.6px; padding: 3px 8px; vertical-align: middle; border: 1px solid transparent; }
.badge.confirmed { background: var(--color-fresh-mint); color: var(--color-text); }
.badge.announced { background: var(--color-tinted-section); color: var(--color-muted-text);
  border-color: var(--color-border); }
.badge.estimated { background: var(--color-sand-tint); color: var(--color-body-text);
  border-color: var(--color-divider-tint); }
.badge.cancelled { background: var(--color-background); color: var(--color-error-text);
  border-color: var(--color-error-text); }
.row.cancelled .title { text-decoration: line-through; text-decoration-color: var(--color-error-text); }
.occ { font-size: 14px; color: var(--color-body-text); }
.occ b { color: var(--color-text); font-weight: 600; }
details.others { margin-top: 8px; font-size: 13px; color: var(--color-body-text); }
details.others summary { cursor: pointer; }
details.others ul { margin: 6px 0 0; padding: 0 0 0 12px; list-style: none;
  border-left: 2px solid var(--color-divider-tint); }
.list { list-style: none; margin: 0 0 80px; padding: 0; border-top: 1px solid var(--color-border); }
.row { display: grid; grid-template-columns: 92px minmax(0, 1fr) 250px; gap: 20px; padding: 20px 0;
  border-bottom: 1px solid var(--color-border); }
.row:hover { background: var(--color-hover-bg); }
.date { font-family: "Crimson Text", Georgia, serif; line-height: 1; }
.date .d { font-size: 34px; font-weight: 700; }
.date .m, .date .nodate, .divider { font: 600 13px var(--sans); text-transform: uppercase;
  letter-spacing: 1px; color: var(--color-body-text); }
.date .m { margin-top: 4px; }
.head { display: flex; gap: 10px; align-items: baseline; flex-wrap: wrap; }
.when { margin-top: 4px; }
.side { font-size: 14px; display: flex; flex-direction: column; gap: 4px; text-align: right; }
.divider { padding: 26px 0 8px; border-bottom: 1px solid var(--color-border); }
.views { display: inline-flex; border: 1px solid var(--color-border); }
.views label { font: 600 14px var(--sans); padding: 7px 16px; cursor: pointer;
  color: var(--color-body-text); background: #fff; }
.views label + label { border-left: 1px solid var(--color-border); }
.views input { position: absolute; opacity: 0; pointer-events: none; }
.views label:has(input:checked) { background: var(--color-primary); color: #fff; }
.views label:has(input:focus-visible) { outline: 2px solid var(--color-text); outline-offset: -2px; }
.days { margin-bottom: 80px; }
.day { border-top: 1px solid var(--color-border); padding: 16px 0 6px; display: grid;
  grid-template-columns: 130px minmax(0, 1fr); gap: 20px; }
.day:first-child { background: var(--color-tinted-section); }
.dayhead { font-family: "Crimson Text", Georgia, serif; font-size: 22px; font-weight: 700;
  padding-left: 8px; }
.dow { display: block; font: 600 12px var(--sans); text-transform: uppercase; letter-spacing: 1px;
  color: var(--color-body-text); }
.item { padding: 0 8px 14px 0; }
.item h3 { font: 600 16px var(--sans); }
.item .when, .item .meta { font-size: 13px; color: var(--color-body-text); }
.item .meta { display: flex; flex-wrap: wrap; gap: 4px 12px; }
@media (max-width: 640px) {
  h1 { font-size: 30px; }
  .wrap { padding: 0 16px; }
  .intro { padding-block: 24px 20px; }
  .filters form { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .filters .since { grid-column: 1 / -1; }
  .row { grid-template-columns: 64px minmax(0, 1fr); gap: 14px; }
  .date .d { font-size: 28px; }
  .day { grid-template-columns: 1fr; gap: 8px; }
  .item { padding-left: 8px; }
  .side { grid-column: 2; text-align: left; flex-direction: row; flex-wrap: wrap; gap: 4px 14px; }
}
"""
