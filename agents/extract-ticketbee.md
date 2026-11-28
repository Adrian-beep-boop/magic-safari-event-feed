# Extract: TicketBee

Source `ticketbee`. Return the Overstrand events TicketBee lists today as proposed claims. No tags, no matching, no POSTs.

## Pages

TicketBee's search URL returns 404, so list the event pages from the sitemap:

```bash
curl -sSf https://ticketbee.co.za/sitemap.xml | grep -oE 'https://ticketbee\.co\.za/events/[0-9]+'
```

Then read every one of those pages with the command below: web fetch tools strip the JSON-LD.

## Run, once per event page

From the repository root, run this as its own command, changing only the URL. No loops, no `cd`, no joining commands, no copying the script: it is read from this file.

```bash
sed '1,/^```python$/d;/^```$/,$d' agents/extract-ticketbee.md | python3 -I - 'https://ticketbee.co.za/events/EVENT_ID'
```

It prints one claim, or one `skipped:` line saying why not.

## Date rules

- Convert the JSON-LD times (UTC) to Africa/Johannesburg before taking dates.
- A 00:00 local time is a date-only entry: take its date as given. Never subtract a day.
- Under 24 hours and ending after 00:00 the next day is one day: the start date.

## Then check

The command already applies the date rules, keeps only Overstrand towns and drops past events. Check what it cannot:

- A skipped locality that is clearly in the Overstrand (a new spelling, a Bot River area farm) is an error: name it, don't invent a claim.
- One multi-day event with a page per day: merge into one claim. Keep the earliest `source_key` and set `end` to the last day.
- An empty sitemap list, or a page that fails twice, is an error.

## Answer

Only a JSON list: every claim from every page, copied character for character, merged as above (`[]` if there are none). No prose, no code fence. If anything is an error, answer instead with one line starting `ERROR:`.

## Script

```python
import html, json, re, subprocess, sys
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
ZONE = ZoneInfo("Africa/Johannesburg")
TODAY = datetime.now(ZONE).date()
key = lambda s: re.sub("[^a-z]", "", s.lower())
TOWNS = {key(name): town for town, names in {
    "Hermanus": "Hermanus", "Onrus": "Onrus,Onrusrivier,Onrus River", "Sandbaai": "Sandbaai,Sand Bay",
    "Vermont": "Vermont", "Stanford": "Stanford", "Gansbaai": "Gansbaai", "Kleinmond": "Kleinmond",
    "Betty's Bay": "Betty's Bay,Bettysbaai", "Pringle Bay": "Pringle Bay,Pringlebaai",
    "Rooi-Els": "Rooi-Els", "Hawston": "Hawston", "Fisherhaven": "Fisherhaven",
    "Bot River": "Bot River,Botrivier"}.items() for name in names.split(",")}
page = subprocess.run(["curl", "-sSfL", sys.argv[1]], capture_output=True, check=True, text=True).stdout
blocks = [json.loads(b, strict=False) for b in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", page, re.S)]
events = [e for b in blocks for e in (b if isinstance(b, list) else [b]) if e.get("@type") == "Event"]
if not events: sys.exit("ERROR: no Event JSON-LD on the page")
clean = lambda s: " ".join(html.unescape(s or "").split()) or None
local = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ZONE)
for e in events:
    place = e.get("location") or {}
    locality = (place.get("address") or {}).get("addressLocality") or ""
    town = TOWNS.get(key(locality))
    if not town or not e.get("startDate"):
        print(f"skipped: {e.get('name')} (locality: {locality}, start: {e.get('startDate')})")
        continue
    first = local(e["startDate"])
    last = local(e.get("endDate") or e["startDate"])
    start, end = first.date(), last.date()
    if last.time() > time(0) and last - first < timedelta(days=1): end = start  # a night out
    status = e.get("eventStatus", "")
    offers = e.get("offers") or {}
    offer = offers[0] if isinstance(offers, list) else offers
    c = {"source": "ticketbee", "source_key": e["url"], "source_url": e["url"],
         "ticket_url": offer.get("url") or e["url"], "title": clean(e["name"]),
         "venue": clean(place.get("name")), "town": town, "start": str(start),
         "end": str(end) if end > start else None, "precision": "day", "repeat": None,
         "when_text": f"{e['startDate']} to {e.get('endDate')}", "estimated": False,
         "cancelled": status.endswith("Cancelled")}
    if status.endswith("Postponed"): c |= {"start": None, "end": None, "precision": "none"}
    if c["start"] and str(end) < str(TODAY):
        print(f"skipped: {c['title']} (past, ended {end})")
        continue
    print(json.dumps(c, ensure_ascii=False))
```
