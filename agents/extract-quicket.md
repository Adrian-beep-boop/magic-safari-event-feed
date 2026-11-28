# Extract: Quicket

Source `quicket`. Return the Overstrand events Quicket lists today as proposed claims. No tags, no matching, no POSTs.

## Pages

1. `https://www.quicket.co.za/events/south-africa?search=%20hermanus`
2. `https://www.quicket.co.za/events/south-africa?search=%20hermanus&page=2`
3. `&page=3` and on, only while the previous page listed 20 events.

Use `search=` (`q=` is ignored). Fetch with the command below: web fetch tools strip the JSON-LD.

## Run, once per page

From the repository root, run this as its own command, changing only the URL. No loops, no `cd`, no joining commands, no copying the script: it is read from this file.

```bash
sed '1,/^```python$/d;/^```$/,$d' agents/extract-quicket.md | python3 -I - 'https://www.quicket.co.za/events/south-africa?search=%20hermanus'
```

## Date rules

- Convert the JSON-LD times (UTC) to Africa/Johannesburg before taking dates.
- A 00:00 local time is a date-only entry: take its date as given. Never subtract a day.
- Under 24 hours and ending after 00:00 the next day is one day: the start date.

## Then check

The command already applies the date rules, keeps only Overstrand towns, drops past events and merges identically titled consecutive days. Check what it cannot:

- A skipped locality that is clearly in the Overstrand (a new spelling, a Bot River area farm) is an error: name it, don't invent a claim.
- One multi-day event listed once per day, across pages or with the day in each title: merge into one claim. Keep the earliest `source_key` and set `end` to the last day.
- A page that fails twice, or page 1 listing 0 events, is an error.

## Answer

Only a JSON list: every claim from every page, copied character for character, merged as above. No prose, no code fence. If anything is an error, answer instead with one line starting `ERROR:`.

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
if not blocks: sys.exit("ERROR: no JSON-LD on the page")
events = [e for b in blocks for e in (b if isinstance(b, list) else [b]) if e.get("@type") == "Event"]
clean = lambda s: " ".join(html.unescape(s or "").split()) or None
local = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(ZONE)
claims, skipped = [], []
for e in sorted(events, key=lambda e: e.get("startDate") or ""):
    place = e.get("location") or {}
    locality = (place.get("address") or {}).get("addressLocality") or ""
    town = TOWNS.get(key(locality))
    if not town or not e.get("startDate"):
        skipped.append(f"{e.get('name')} (locality: {locality}, start: {e.get('startDate')})")
        continue
    first = local(e["startDate"])
    last = local(e.get("endDate") or e["startDate"])
    start, end = first.date(), last.date()
    if last.time() > time(0) and last - first < timedelta(days=1): end = start  # a night out
    status = e.get("eventStatus", "")
    offers = e.get("offers") or {}
    offer = offers[0] if isinstance(offers, list) else offers
    c = {"source": "quicket", "source_key": e["url"], "source_url": e["url"],
         "ticket_url": offer.get("url") or e["url"], "title": clean(e["name"]),
         "venue": clean(place.get("name")), "town": town, "start": str(start),
         "end": str(end) if end > start else None, "precision": "day", "repeat": None,
         "when_text": f"{e['startDate']} to {e.get('endDate')}", "estimated": False,
         "cancelled": status.endswith("Cancelled")}
    if status.endswith("Postponed"): c |= {"start": None, "end": None, "precision": "none"}
    day_before = str(start - timedelta(days=1))
    same = next((p for p in claims if (p["title"], p["venue"]) == (c["title"], c["venue"])
                 and (p["end"] or p["start"]) == day_before), None)
    if same: same["end"] = str(end)
    else: claims.append(c)
claims = [c for c in claims if not c["start"] or (c["end"] or c["start"]) >= str(TODAY)]
print(f"listed={len(events)} kept={len(claims)} today={TODAY}")
print("skipped (outside the Overstrand or undated):", *skipped, sep="\n  ")
print(json.dumps(claims, ensure_ascii=False))
```
