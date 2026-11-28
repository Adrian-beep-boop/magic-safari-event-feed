# Seed records

Organiser-confirmed records, entered by hand. The orchestrator posts them in every run with `source: seed`, the highest-ranked source. The JSON values are posted exactly as written. Changing any value in a record (even `when_text`) makes the next run report it as `changed`, so edit a record only when the organiser's page changes.

Each record holds `event` (the event name, without year) and `label` (the edition label), which the orchestrator uses for matching, plus `claim`, the `POST /claims` body without `edition_id` and `run_id`. `source_key` is `{source_url}#{edition id}` (for example `…#fynarts-2027`). Two records from the same page never share a key, and next year's record gets a new key: a reused key is linked to the old edition and would post there.

Checked against the organiser pages on 2026-11-28. Never invent a date. Each record is one of three kinds:
- **Confirmed**: the organiser's own page gives the dates. Cite the URL.
- **Announced**: the organiser says it is happening but gives no dates. Use `precision: "none"`, a null `start` and `end`, and `estimated: false`.
- **Estimated**: nothing is announced for this edition. Use `estimated: true`. Dates are allowed only as a projection of a documented past edition, and the evidence goes in `when_text`. If there is no documented pattern, leave the dates null.

Current records: four confirmed (Country Market, FynArts 2027, the Sunset Concert, whale season) and one estimated (Hermanus Whale Festival 2027).

## Hermanus Country Market

Source: <https://www.hermanuscountrymarket.co.za/>. The page says it is open every Saturday all year, 9am to 2pm, at the Hermanus Cricket Club. `start` is fixed at the Saturday the page was checked, so the claim does not change from one run to the next. The summer night markets (Dec–Jan, Wed/Fri evenings) are left out.

```json
{"event": "Hermanus Country Market", "label": "ongoing", "claim": {
  "source": "seed",
  "source_key": "https://www.hermanuscountrymarket.co.za/#hermanus-country-market-ongoing",
  "source_url": "https://www.hermanuscountrymarket.co.za/",
  "title": "Hermanus Country Market",
  "venue": "Hermanus Cricket Club, cnr Fairways Ave & Jose Burman Dr",
  "town": "Hermanus",
  "start": "2026-11-28", "end": null, "precision": "day", "repeat": "weekly:SAT",
  "when_text": "Every Saturday, year round, 9am to 2pm",
  "estimated": false, "cancelled": false}}
```

## FynArts 2027

Source: <https://www.hermanusfynarts.co.za/>. Under "Save the Dates" the page gives the FynArts Festival as 24 June 2027 to 4 July 2027.

```json
{"event": "FynArts", "label": "2027", "claim": {
  "source": "seed",
  "source_key": "https://www.hermanusfynarts.co.za/#fynarts-2027",
  "source_url": "https://www.hermanusfynarts.co.za/",
  "title": "FynArts Festival",
  "venue": null,
  "town": "Hermanus",
  "start": "2027-06-24", "end": "2027-07-04", "precision": "day", "repeat": null,
  "when_text": "24 June 2027 – 4 July 2027",
  "estimated": false, "cancelled": false}}
```

## FynArts Old Harbour Sunset Concert 2027

Source: <https://www.hermanusfynarts.co.za/>, the same "Save the Dates" list: 6 March 2027. This is a separate event from the FynArts festival. Don't match it to `fynarts`.

```json
{"event": "FynArts Old Harbour Sunset Concert", "label": "2027", "claim": {
  "source": "seed",
  "source_key": "https://www.hermanusfynarts.co.za/#fynarts-old-harbour-sunset-concert-2027",
  "source_url": "https://www.hermanusfynarts.co.za/",
  "title": "FynArts Old Harbour Sunset Concert",
  "venue": "Old Harbour",
  "town": "Hermanus",
  "start": "2027-03-06", "end": null, "precision": "day", "repeat": null,
  "when_text": "6 March 2027",
  "estimated": false, "cancelled": false}}
```

## Whale season 2027

Source: <https://hermanus.co.za/popular-activities/whale-watching/index.html> (Hermanus Tourism). The page says Southern Right whales are in Walker Bay "from June to November". Another page on the same site (<https://hermanus.co.za/nature/whales/index.html>) says June to October. We use the whale-watching page. The season is the same every year, so it is not estimated.

```json
{"event": "Whale season", "label": "2027", "claim": {
  "source": "seed",
  "source_key": "https://hermanus.co.za/popular-activities/whale-watching/index.html#whale-season-2027",
  "source_url": "https://hermanus.co.za/popular-activities/whale-watching/index.html",
  "title": "Southern Right whale season",
  "venue": "Walker Bay",
  "town": "Hermanus",
  "start": "2027-06-01", "end": "2027-11-30", "precision": "month", "repeat": null,
  "when_text": "from June to November",
  "estimated": false, "cancelled": false}}
```

## Hermanus Whale Festival 2027 (estimated)

Source: <https://hermanuswhalefestival.co.za/>. **Estimated: not confirmed by the organiser.** On 2026-11-28 the page gives only the 2026 festival (2–4 October 2026) and says nothing about 2027. The only documented pattern is that the festival is held in October, so the dates are a month-precision projection to October 2027, with the evidence in `when_text`. Our research notes give 3–5 Oct for 2025, but that came from a search summary and was not checked against the organiser, so the record does not rely on it. Replace this record when the organiser announces 2027. `whalefestival.co.za`, without "hermanus", is an unrelated site. This is not the Wild Whale Festival (Bossa, December), which is a separate event.

```json
{"event": "Hermanus Whale Festival", "label": "2027", "claim": {
  "source": "seed",
  "source_key": "https://hermanuswhalefestival.co.za/#hermanus-whale-festival-2027",
  "source_url": "https://hermanuswhalefestival.co.za/",
  "title": "Hermanus Whale Festival 2027",
  "venue": null,
  "town": "Hermanus",
  "start": "2027-10-01", "end": "2027-10-31", "precision": "month", "repeat": null,
  "when_text": "Held 2–4 Oct 2026 (hermanuswhalefestival.co.za); 2027 not announced",
  "estimated": true, "cancelled": false}}
```
