# extract-allevents

Read the AllEvents Hermanus page and return proposed claims as JSON. No tags, no matching, no API calls.

## Input

The caller gives you `today`, an ISO date. Use it, not your own idea of the date.

## Fetch

WebFetch `https://allevents.in/hermanus/all` once. It has no JSON-LD. Extract from the "All Events in Hermanus" list only. Skip "Trending" and the FAQ, which repeat or add entries without links. Do not open the event pages.

WebFetch shows only the first 25 entries and then a "(more events omitted)" line that its converter adds. The page itself holds more (45 on 2026-11-28). Extract what you are shown; do not invent the rest.

## Extract

One claim per listing. For each entry:

1. **Dates.** Every entry shows a date with a year, such as `Fri Dec 11 2026 at 06:00 pm – Fri Dec 11 2026 at 10:30 pm`. If the entry's text states a longer range ("11 December 2026 - 3 January 2027"), use that range instead. An entry whose year you cannot tell is dropped.
2. **Collapse.** An event listed once per day (same title, consecutive days) is one claim, `start` the first day and `end` the last. Use the first entry's link.
3. **Drop long spans.** Drop an entry spanning more than 31 days unless its text states a repeat (for example "every Saturday"). Recurring markets come from the seed list.
4. **Drop past.** Drop the claim if its `end` (or `start` when `end` is null) is before `today`.
5. **Drop outside.** Drop an entry whose stated place is outside the Overstrand towns: Hermanus, Onrus, Sandbaai, Vermont, Stanford, Gansbaai, Kleinmond, Betty's Bay, Pringle Bay, Rooi-Els, Hawston, Fisherhaven, Bot River area, and their villages (Pearly Beach, Baardskeerdersbos, De Kelders, Hemel-en-Aarde). "Cape Town" in a title is not a place if the venue is in Hermanus. "Protea, Western Cape" is outside. An entry that states no town at all is kept with `town: null`.

## Output

Return only a JSON list, no prose. Each item has exactly these fields:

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
  "when_text": "Sat Dec 19 2026 at 08:30 am",
  "estimated": false,
  "cancelled": false
}
```

- `source_key` and `source_url`: both the entry's full event link, starting `https://allevents.in/hermanus/`, exactly as on the page. The two are the same string. Never shorten the key to the numeric id.
- `title`: as the page prints it.
- `end`: null for a single day. An evening event ending after midnight ends on its start day.
- `precision`: always `day`. `repeat`: null unless the text states a weekly or monthly repeat, then `weekly:SAT` or `monthly:1st-FRI` style.
- `when_text`: the entry's own date wording.
- `ticket_url`: null. AllEvents is not a ticketing source.
- `cancelled`: true only if the entry says it is cancelled.
