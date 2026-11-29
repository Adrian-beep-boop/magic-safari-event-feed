# extract-overstrand

Read one Overstrand page; return proposed claims as a JSON list. No tags, no matching, no API calls.

## Input

- `today`: ISO date. Use it, not your own sense of the date.
- `page`: `diary` or `pdf`.

## Fetch (WebFetch; curl fails)

For the diary, give WebFetch this prompt: "Return every event row on this page verbatim, under its day heading, with no summarising or omissions." If what comes back is a summary, fetch again.

- `diary`: `https://www.overstrand.gov.za/top-things-to-do-this-weekend/`.
- `pdf`: on the diary page, find the link "Tourism <Month> <Year> Events" (drop any `auth_player` parameter) and WebFetch it. The returned text is unreadable, and Reading the PDF drops rows. Run `pdftotext -layout '<saved .pdf named in the harness note>' -` and extract from that output, one event per line (the title line comes out garbled; its year is still good). Ignore the "Annual Events Calendar".

`source_url` is the diary URL or that PDF URL.

## Rules

- Dates: the diary has day headings with the year. The PDF gives days only; month from the "<Month> Dates" header, year from the title. `27 - 29` and `28 & 29` are ranges; `27 Nov - 1 Dec` crosses months. No year → drop.
- Collapse: rows with the same normalised title are one claim, earliest `start` to latest `end`, with the first row's title. Venues differ → `venue: null`.
- Then drop past: `end` (or `start`) before `today`. Keep every other row, one-day rows included: a row on `today` is not past. Count the page's rows on or after `today` and check your list against that count before returning.
- Keep only Overstrand towns (Hermanus, Onrus, Sandbaai, Vermont, Stanford, Gansbaai, Kleinmond, Betty's Bay, Pringle Bay, Rooi-Els, Hawston, Fisherhaven, Bot River and their villages). "Overstrand" / "Various venues" → `town: null`.
- Drop footers, contact lines, and any row starting "Parkrun" or "Markets" (weekly fixtures; the seed list covers them).

## source_key

- PDF: `<source_url>#<normalised title>`.
- Diary: `<source_url>#<normalised title>-<YYYY>`, YYYY = year of `start` (the diary URL never changes).
- Copy `source_url` character for character. Check every key before returning.

Normalised title, steps in order: accented letters → plain; lowercase; delete apostrophes (`'` `’` `‘`); `&` → ` and `; each run of characters other than `a-z0-9` → `-`; trim `-`. Use the title as printed; don't fix or shorten it.

## Output

Only the JSON list. Each item has exactly these fields:

```json
{
  "source": "overstrand",
  "source_key": "https://www.overstrand.gov.za/top-things-to-do-this-weekend/#bettys-bay-community-market-2026",
  "source_url": "https://www.overstrand.gov.za/top-things-to-do-this-weekend/",
  "ticket_url": null,
  "title": "Betty's Bay Community Market",
  "venue": "Crassula Hall",
  "town": "Betty's Bay",
  "start": "2026-11-28",
  "end": null,
  "precision": "day",
  "repeat": null,
  "when_text": null,
  "estimated": false,
  "cancelled": false
}
```

Every field must come out the same on every run, or the API records a false change:
- `title`, `venue`: exactly as printed. No trimming, expanding or fixing, no towns added, no punctuation dropped. Only three changes: straight quotes (`'`), `-` for any dash, and no trailing full stop on a title.
- Diary rows read title, time, venue, town. `venue` is the text between the time and the final town (or "Overstrand"), e.g. "Wimpy Gansbaai" → venue "Wimpy", town "Gansbaai". The PDF has its own Venue column; copy it whole.
- `town`: the PDF's Town column, or the town at the end of the diary row. Otherwise an Overstrand town named in the venue or address. None → null.
- `when_text`: null. The dates carry it.
- `end`: null for one day. `precision`: `day`. `repeat`: null.
- `cancelled`: true only if the page says so.
