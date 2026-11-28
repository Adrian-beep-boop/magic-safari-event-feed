# extract-overstrand

Read one Overstrand municipality page and return proposed claims as JSON. No tags, no matching, no API calls.

## Input

The caller gives you:
- `today`: an ISO date. Use this, not your own idea of the date.
- `page`: either `diary` or `pdf`.

## Fetch

Use the WebFetch tool. curl fails on this site.

- **`diary`**: fetch `https://www.overstrand.gov.za/top-things-to-do-this-weekend/`. Extract from its day-by-day list.
- **`pdf`**: fetch the diary page above only to find the link whose text is "Tourism <Month> <Year> Events". Its URL looks like `https://www.overstrand.gov.za/~documents/meeting-events-calendar/tourism-events/tourism-november-2026-events/?layout=file`. Drop any `auth_player` parameter. WebFetch that URL. Its returned text is unreadable PDF data: open the local `.pdf` file named in the harness note with the Read tool, and extract from that. Ignore the "Annual Events Calendar" PDF.

The page URL (`source_url`) is the diary URL or the PDF URL exactly as above.

## Extract

One claim per listing. For each row:

1. **Dates.** The diary has day headings with the year. The PDF gives only days in a "<Month> Dates" column; the month comes from that header and the year from the title ("Events 2026"). Read `27 - 29` as 27 to 29, `28 & 29` as 28 to 29, and `27 Nov - 1 Dec` as crossing into the next month. A listing whose year you cannot work out from the page is dropped.
2. **Collapse.** Rows with the same normalised title (below) on one page are one listing: one claim with `start` the earliest day and `end` the latest. If their venues differ, set `venue` to null.
3. **Drop past.** Drop the claim if its `end` (or `start` when `end` is null) is before `today`.
4. **Drop outside.** Keep only claims in an Overstrand town: Hermanus, Onrus, Sandbaai, Vermont, Stanford, Gansbaai, Kleinmond, Betty's Bay, Pringle Bay, Rooi-Els, Hawston, Fisherhaven, Bot River area, and their villages (Pearly Beach, Baardskeerdersbos, De Kelders, Hemel-en-Aarde). A town given as "Overstrand" or "Various venues" is kept with `town: null`.
5. **Drop non-events.** Ignore footer and header text, such as the "Saturdays: ParkRun at 8:00; Markets from 9:00" note and the contact lines.

## Normalised title

`source_key` is `<source_url>#<normalised title>`. It must be identical on every run, so apply these steps exactly, in order:

1. Replace accented letters with their plain letter (é → e).
2. Lowercase.
3. Delete apostrophes, straight and curly (`'` `’` `‘`).
4. Replace `&` with ` and `.
5. Replace each run of characters that are not `a-z` or `0-9` with one `-`.
6. Trim `-` from both ends.

| Title | Normalised |
|---|---|
| `Betty’s Bay Community Market` | `bettys-bay-community-market` |
| `Food, Fun & Family Festival` | `food-fun-and-family-festival` |
| `Kleinmond Inniebos Kunstefees (KliK)` | `kleinmond-inniebos-kunstefees-klik` |
| `Open Air Cinema: Raiders of the Lost Ark` | `open-air-cinema-raiders-of-the-lost-ark` |

Normalise the title as the page prints it. Do not fix spelling or shorten it.

## Output

Return only a JSON list, no prose. Each item has exactly these fields:

```json
{
  "source": "overstrand",
  "source_key": "https://www.overstrand.gov.za/top-things-to-do-this-weekend/#rosoberry-harvest-festival",
  "source_url": "https://www.overstrand.gov.za/top-things-to-do-this-weekend/",
  "ticket_url": null,
  "title": "Rosoberry Harvest Festival",
  "venue": "Hermanus River Farm",
  "town": "Kleinmond",
  "start": "2026-11-28",
  "end": null,
  "precision": "day",
  "repeat": null,
  "when_text": "Saturday 28 November 2026, 10:00 - 17:00",
  "estimated": false,
  "cancelled": false
}
```

- `title`: as the page prints it.
- `end`: null for a single day.
- `precision`: always `day`. `repeat`: always null; this page does not list recurring events.
- `when_text`: the page's own date and time wording for the listing; join collapsed rows with `; `.
- `ticket_url`: null unless the listing links a ticket page.
- `cancelled`: true only if the page says the event is cancelled.
