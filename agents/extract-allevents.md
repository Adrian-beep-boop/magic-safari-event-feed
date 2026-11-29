# extract-allevents

Read the AllEvents Hermanus page; return proposed claims as a JSON list. No tags, no matching, no API calls.

## Input

- `today`: ISO date. Use it, not your own sense of the date.

## Fetch

WebFetch `https://allevents.in/hermanus/all` once (no JSON-LD), with the prompt "Return every event entry verbatim: title, date text, venue, link, and any date range in its description." Use the main event list only; skip "Trending" and the FAQ. Don't open event pages.

Known gap: WebFetch shows only the first 25 entries, then "(more events omitted)". The page held 45 on 2026-11-28. Extract what you see; don't invent the rest.

## Rules

- Dates come with a year. If the entry text states a longer range ("11 December 2026 - 3 January 2027"), use it. No year → drop.
- Same title on consecutive days → one claim, first to last day, first entry's link.
- Spans over 31 days with no stated repeat → drop (recurring markets come from the seed list).
- Drop past: `end` (or `start`) before `today`.
- Drop a stated place outside the Overstrand towns (Hermanus, Onrus, Sandbaai, Vermont, Stanford, Gansbaai, Kleinmond, Betty's Bay, Pringle Bay, Rooi-Els, Hawston, Fisherhaven, Bot River and their villages, Hemel-en-Aarde). "Cape Town" in a title is not a place. No town stated → keep, `town: null`.

## Output

Only the JSON list. Each item has exactly these fields:

```json
{
  "source": "allevents",
  "source_key": "https://allevents.in/hermanus/onrus-open/200031025167146",
  "source_url": "https://allevents.in/hermanus/onrus-open/200031025167146",
  "ticket_url": null,
  "title": "Onrus Open",
  "venue": "Onrus beach",
  "town": "Onrus",
  "start": "2026-12-19",
  "end": null,
  "precision": "day",
  "repeat": null,
  "when_text": null,
  "estimated": false,
  "cancelled": false
}
```

Every field must come out the same on every run, or the API records a false change:
- `source_key` = `source_url` = the entry's full event link, never just the numeric id.
- `title`, `venue`: exactly as printed. No trimming, expanding or fixing, no towns added, no punctuation dropped. Only three changes: straight quotes (`'`), `-` for any dash, and no trailing full stop on a title.
- `town`: whenever the venue or address names an Overstrand town, that town (e.g. "Stanford Hills Estate" → Stanford). Else null.
- `when_text`: null. The dates carry it.
- `end`: null for one day, including events that run past midnight.
- `precision`: `day`. `repeat`: `weekly:SAT` / `monthly:1st-FRI` style only if stated, else null.
- `ticket_url`: null. `cancelled`: true only if the entry says so.
