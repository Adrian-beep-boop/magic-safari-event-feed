# Design

The source of truth for what we are building. Terms are defined in [`CONTEXT.md`](../CONTEXT.md); the why behind hard-to-reverse choices is in [`adr/`](adr/). Background research: [domain report](../reports/Hermanus%20event%20feed%20domain.md), [technical research](research/technical-apis-and-classification.md), [tracer checks](research/tracer-checks.md).

## Summary

The problem is **keeping dated, sourced claims about Overstrand events current over months**, for planners who look again later and forward what they see under their own brand. Agents read five sources each week and write **Claims** through a small REST API. The API stores them append-only, ranks sources, and derives each **Edition**'s dates and **Status** at read time. Planners read one HTML page; agents read the same data as JSON.

## Principles

Each is a rule, and what we accept by choosing it.

1. **Claims are append-only** ([ADR 0001](adr/0001-append-only-claims.md)). *Accept:* reads pick "current" with `superseded_at IS NULL`; no claim is ever edited.
2. **Derive, don't store.** Status, shown dates and "changed since" are computed per request from claims; today's date only decides which editions have ended. *Accept:* a little work on every read, no scheduled jobs, nothing goes stale.
3. **The official source wins.** Ranked sources replace a "sources disagree" label. *Accept:* a planner never sees the aggregator's competing dates; agents still get them as `other_claims`.
4. **The service never fetches; agents ingest** ([ADR 0002](adr/0002-agents-do-all-ingestion.md)). *Accept:* agents do mechanical JSON-LD reading too.
5. **Agents judge, the database guarantees.** Matching a new listing to an event is the agent's call; once a source URL is linked to an edition the link sticks, and an identical claim is a no-op. *Accept:* the first sighting of a listing needs judgement; every later run is deterministic.

## Code layout

Two modules and the app. Add a file only when one of these gets hard to read.

| File | Holds |
|---|---|
| `src/event_feed/derive.py` | The derivation rules. No database, no FastAPI. One public function: an edition's current claims and a window in, what the planner sees out (or nothing, if outside the window) |
| `src/event_feed/db.py` | Schema, plain reads and inserts, and writing a claim (the four cases below) |
| `src/event_feed/api/app.py` | Routes and token check, plus the one feed query that `GET /editions` and `GET /` both call |

No classes or repository layer unless a step needs them. `derive.py` is tested with in-memory claims; everything else is tested through HTTP against a temporary database file.

### Contracts between the modules

- **A claim** passed between `db.py` and `derive.py` is a plain `dict` keyed by the `claim` table's column names, values as stored: ISO date strings, `0`/`1` flags, `None`. `dict(sqlite3.Row)` gives exactly this.
- **`derive.py`'s public function** takes an edition's current claims, `from`, `to` (either may be `None`) and `today`, and returns what the planner sees, or `None` if the edition is outside the window. `today` is always passed in, never read from the clock.
- **Source ranks** are a constant in `derive.py`. The schema's `CHECK (source IN …)` list must match it.
- **`content_hash`** is computed by the server in `db.py`, from every field the source states (`source_url`, `ticket_url`, `title`, `venue`, `town`, `start`, `end`, `precision`, `repeat`, `when_text`, `estimated`, `cancelled`). Clients never send it.
- **Timestamps** (`first_seen_at`, `last_seen_at`, `superseded_at`, run times) are set by the server, to the microsecond. `db.py` functions that stamp them take `now` as a parameter so tests can control time.

### Decisions on points the spec left open

- **A null `end`** on a claim without a repeat means a single day: the event is on `start` only. A null `end` means open-ended only on a repeat.
- **Ids** are derived by the server: an event's id is its slugified name, an edition's id is `{event_id}-{slugified label}`. Creating one that exists returns 409 naming the existing id.
- **Repeats** are `weekly:{MON..SUN}` or `monthly:{1st|2nd|3rd|4th}-{MON..SUN}`. Anything else is rejected with 422.
- **Writes without a configured `EVENT_FEED_TOKEN`** are refused (401). The service fails closed.
- **A 409 on `POST /claims`** changes no run counts.
- **`tags`** on `GET /editions` is repeatable (`tags=arts&tags=music`); an edition matches if its event has any of them. With no `tags`, there is no tag filter: every edition shows.
- **Sort order** of the feed: by the first shown date (the first occurrence for a repeat), then name; dateless editions last.

## Data model

SQLite through the stdlib `sqlite3` module, raw SQL, no ORM. Ids are readable slugs (`fynarts`, `fynarts-2027`), not UUIDs.

| Table | Columns | Notes |
|---|---|---|
| `event` | `id`, `name`, `description`, `tags` (JSON list), `created_at` | Tags from the fixed set: family, food & wine, arts, sport, nature, music. |
| `edition` | `id`, `event_id`, `label` (e.g. "2027"), `created_at` | Holds no dates. Its dates come from its claims. |
| `claim` | `id`, `edition_id`, `source`, `source_key`, `source_url`, `ticket_url`, `title`, `venue`, `town`, `start`, `end`, `precision` (`day`/`month`/`none`), `repeat`, `when_text`, `estimated`, `cancelled`, `content_hash`, `first_seen_at`, `last_seen_at`, `superseded_at`, `first_run_id`, `last_run_id` | `content_hash` covers every field a source states. `source_key` identifies the listing within its source: the URL for one-page-per-event sources (Quicket, TicketBee, AllEvents event links), URL + normalised title for list pages (Overstrand PDF, seed). The Overstrand weekly diary keeps one URL across weeks and years, so its key also carries the start year: `{url}#{normalised-title}-{YYYY}`. |
| `run` | `id`, `started_at`, `finished_at`, `runbook_version`, `sources` (JSON list), `notes`, `new`, `changed`, `unchanged` | Counts are kept up to date by `POST /claims`. |

**Sources** are a constant in code, not a table. Highest rank first:

| Rank | Source id | Kind | How the agent reads it |
|---|---|---|---|
| 1 | `seed` | Official (organiser-confirmed, hand-entered) | `agents/seed.md`, about 5 records |
| 2 | `quicket` | Official (ticketing) | JSON-LD from `quicket.co.za/events/south-africa?search=%20hermanus` and `&page=2` |
| 2 | `ticketbee` | Official (ticketing) | `ticketbee.co.za/sitemap.xml`, then `/events/{id}`, which carry JSON-LD |
| 3 | `overstrand` | Municipality | Model extraction from the weekly diary page and the monthly PDF, fetched with the agent's web tool (curl fails) |
| 4 | `allevents` | Aggregator | Model extraction from `allevents.in/hermanus/all`. The agent's web fetch shows only the first 25 of about 45 events; the rest are accepted as missed |

**Month precision** stores `start` as the first day of the first month and `end` as the last day of the last month (whale season 2027: 2027-06-01 to 2027-11-30). **None precision** leaves both null.

**The When repeat** is either `weekly:SAT` or `monthly:1st-FRI`, bounded by the claim's `start` and `end`. An open `end` means the repeat continues indefinitely.

### Derivation rules (pure functions, the riskiest code)

- **Current claims**: the claims for an edition where `superseded_at IS NULL`, one per (source, source_key). A unique index on (edition, source, source_key) over these rows enforces it.
- **Winning claim**: a non-estimated claim beats an estimated one; then one with dates beats one without (this applies between estimated claims too), except that a dateless cancelled claim counts as having dates; then the best source rank; if still tied, the one with the latest `first_seen_at` wins. The shown When, the ticket link, the source link and "last checked" (`last_seen_at`) all come from this claim. The other current claims are returned as `other_claims`. If the winner has no `ticket_url`, the ticket link falls back to the best-ranked `ticket_url` among the other current claims; between equal ranks, the one with the latest `last_seen_at`.
- **Status**, checked in this order:
  1. `cancelled`, if the winning claim is cancelled.
  2. `estimated`, if the winning claim is `estimated`: it happened last year and nothing is announced for this one. Its dates are a guess, or absent.
  3. `announced`, if the precision is `none`: confirmed to be happening, no dates yet.
  4. `confirmed` otherwise: happening, with dates, to the day or the month (whale season).

  Tickets play no part in status. A ticket link is shown whenever there is one. There is no "past" status: an ended edition keeps its status and drops out of the feed (below).
- **Overlap with a trip window**: a day-precision claim overlaps when its date range intersects the window. A month-precision claim overlaps when the window touches any of its months. A repeat overlaps if at least one occurrence falls inside the window, and the response lists those occurrence dates.
- **Window defaults**: without `from`, the window starts today, so ended editions drop out. Without `to`, it has no end, and a repeat lists only its next occurrence.
- **Editions without dates** (precision `none`) overlap every window. They are in the same list as the rest, sorted last.
- `tags` and `changed_since` filter the whole list, dated or not.
- **Changed since T**: an edition has changed if any of its claims has `first_seen_at > T`. Brand-new editions count as changed.

### Writing a claim (`POST /claims`)

1. If `(source, source_key)` is already linked to a different edition, return 409 and name that edition. This is the sticky link.
2. If the current claim for this (edition, source, source_key) has the same `content_hash`, bump `last_seen_at` and `last_run_id`, and count the claim as unchanged.
3. If the hash differs, insert the new row, stamp `superseded_at` on the old one, and count it as changed.
4. If there is no current claim for this (edition, source, source_key), insert one and count it as new.

## API

The contract is the OpenAPI document at `/docs`. Writes need `Authorization: Bearer $EVENT_FEED_TOKEN`; reads are open.

| Endpoint | Purpose |
|---|---|
| `GET /editions?from&to&tags&changed_since` | The feed, one list. Each item has the edition, event, status, shown When (with occurrences), source link, ticket link, last checked and `other_claims` |
| `GET /events?q=` | Search by name, used for matching |
| `POST /events` · `POST /events/{id}/editions` | Create an event or an edition |
| `POST /claims` | Idempotent claim write (above) |
| `GET /claims?source=` | Current claims of one source, so agents can compare a new extraction before posting |
| `POST /runs` · `PATCH /runs/{id}` | Open and close a run |
| `GET /` | Planner page: trip dates, tag and "changed since" filters, and a ticket link on each row. Style: [`ui-style.md`](ui-style.md) |
| `GET /health` | Railway health check |

Agent-friendly conventions, from Anthropic's *Writing tools for agents*:
- Error messages say what to do next, for example "this TicketBee listing is already linked to `wild-whale-festival-2026`; post the claim to that edition".
- Responses are compact by default.
- Every field name is unambiguous.

## Agents

Runbooks live in `agents/`. They run by hand in Claude Code, on the subscription.

| Agent | Model | Does | Returns |
|---|---|---|---|
| `orchestrator` | Session model | Opens a run, dispatches the extractors in parallel, sends new events to the classifier, matches every claim to an edition (searching first, creating only if nothing matches), POSTs, then closes the run | Run summary |
| `extract-<source>` ×4 | Haiku | Fetches one source and reads its JSON-LD or extracts from the page, one page per call. Drops anything outside the Overstrand towns (Hermanus, Onrus, Sandbaai, Vermont, Stanford, Gansbaai, Kleinmond, Betty's Bay, Pringle Bay, Rooi-Els, Hawston, Fisherhaven, Bot River area) and anything already past | Proposed claims as JSON. No tags, no matching |
| `classify` | Haiku | Tags all new events in one batch, using keyword rules first and judgement for whatever is left | Tags per event |

Extractors must handle these known traps:
- Multi-day events are sometimes listed once per day. Collapse them into one claim.
- Some listings have no year. Infer it from context, or drop the listing.
- Stale listings from past years stay online. Drop anything that is past.
- Sources disagree. For example, Kalfiefees 2026 is 5–10 Aug in one source and 1–10 Aug in another. Post both claims and let the ranking decide.

Seed claims (`agents/seed.md`) are posted by the orchestrator with `source: seed`.

## How it is checked

These cases are worked by hand. They become tests against the API, plus a check on the first real run.

1. **Dec trip.** `GET /editions?from=2026-12-20&to=2026-12-28` returns at least:
   - Hidden Gems Wine Festival, 20 Dec (Quicket)
   - Sonnet Nationals, 27–30 Dec (Quicket)
   - Wild Whale Festival, 28 Dec–1 Jan (TicketBee)
   - the Country Market, with occurrences 26 Dec, plus any other Saturday in the window (seed)

   Every item has a source link and a last-checked time. Whale season (Jun–Nov) is **not** in the results.
2. **Similar names.** The Wild Whale Festival and the Hermanus Whale Festival are separate events.
3. **Ranking.** FynArts 2027 has a seed claim for 24 Jun–4 Jul and an AllEvents claim for 6–14 Jun. The feed shows 24 Jun–4 Jul, with AllEvents in `other_claims`.
4. **Re-run.** A second run with no source changes leaves the claim row count the same, records only unchanged claims, and reports nothing under `changed_since` = the time of run 1.
5. **False match.** "Muneeb Hermans" in Cape Town, on Quicket page 2, is never posted.
6. **Estimated.** The Hermanus Whale Festival 2027 has only a seed claim, month-precision Oct 2027 and estimated. It shows as `estimated` in an Oct 2027 window.
7. **Confirmation beats estimate.** Quicket then posts confirmed dates for the same edition. The feed shows `confirmed` with Quicket's dates, even though `seed` outranks Quicket.
8. **List pages.** Two events taken from the same Overstrand diary page both post without a 409.
9. **Announced and ended.** An edition with only a dateless, non-estimated claim shows as `announced` at the end of the list for any window. An edition that ended before today is absent without `from`, and present, still `confirmed`, in a window covering its dates.
10. **Dates win.** `seed` posts a dateless, non-estimated claim and Quicket posts dates for the same edition: the feed shows `confirmed` with Quicket's dates. If the `seed` claim is cancelled, the feed shows `cancelled`.

## Scale

| Part | Cost | At much larger scale |
|---|---|---|
| Claim rows | About events × sources × (1 + real changes) | All of South Africa comes to about 200k rows, which SQLite handles easily |
| Current-claim lookup and `POST /claims` | O(log N), using the unique index on (edition, source, source_key) where `superseded_at IS NULL`, and an index on (source, source_key) for the sticky link | — |
| Feed and "changed since" | O(current claims): each request loads every current claim and derives in Python. "Changed since" uses the index on `first_seen_at` | Filter by the current claim's dates in SQL (index `ix_claim_current_dates`) at about 10k editions |
| `GET /events?q=` | O(E) scan | Switch to SQLite FTS5 at about 10k events |
| Agent run | O(pages read). This is the real cost | Skip extraction for pages whose hash hasn't changed. Run one region per run |

## Cost

The build and first runs used the Claude subscription, so the marginal cost was $0.

A weekly production run on the API would cost about $1–2, nearly all of it the orchestrator. Haiku 5.5 is priced at $0.10 / $0.50 per MTok; prompts over 100k tokens cost 5×, so we send one page per call. Haiku extraction and classification together come to about 1–2¢. JSON-LD sources need no extraction at all. Jev (TypeSafe's classifier) was considered and rejected: it only labels, and the hard part is extraction.

## What we learned building it

The build ran in three PRs: the core API (PR 1), the planner page and Railway deploy (PR 2), and the agents (PR 3). From step 3 on, each code step was written test-first, a failing test committed before the code; steps 1 and 2 predate that rule. Details are in [tracer checks](research/tracer-checks.md) and the git history.

### The runs

Both runs went against the live API on Railway, with the orchestrator in the session model and the extractors on Haiku.

| | Run 1 | Run 2 |
|---|---|---|
| `new` / `changed` / `unchanged` | 81 / 0 / 0 | 0 / 3 / 67 |
| Claims per source (seed, quicket, ticketbee, overstrand, allevents) | 5, 23, 1, 29, 23 | 5, 23, 1, 18, 23 |
| Events and editions created | 61 / 61 | 0 / 0 |
| Wall clock | about 6 min | about 3 min |
| Haiku tokens (extractors and classify) | about 151k | about 115k |
| Measured cost | about 2–3¢ of Haiku, plus the orchestrator's session-model tokens, which dominate and weren't metered | same |

Run 2 started about 16 minutes after run 1's fetches, so every page was read fresh, not from the WebFetch cache.

**Checks on real data.** Checks 1, 2 and 5 pass. Check 1's December window returns 15 editions, including Hidden Gems (20 Dec), Sonnet Nationals (27–30 Dec), the Wild Whale Festival (28 Dec–1 Jan) and the Country Market (26 Dec), and leaves out whale season. **Check 4 fails.**
- **Seed, Quicket and TicketBee were identical across both runs** (29 of 29 unchanged).
- **3 claims came back `changed` without any change at the source:**
  - one PDF venue ("Various Venues accross" became "… accross Kleinmond"), the venue drift the user chose to accept;
  - one AllEvents `town` (null, then "Stanford");
  - one AllEvents title that lost a trailing full stop.
- **11 claims were not extracted at all.** The PDF returned 4 rows instead of 14 (it kept only the multi-day rows), and the diary dropped one row. Missing claims add no rows. They stay current with an old `last_seen_at`, so a planner can't tell a listing that left the page from one the extractor missed.

So the deterministic sources are stable, and the WebFetch + Haiku sources are not: their fields drift and rows go missing.

**The fix: the orchestrator checks Haiku (`orchestrator-v3`).** Before posting, a review step compares each WebFetch source's output with `GET /claims?source=` and the page itself:
- **A field differs:** if the page still shows the old value, post the current claim, and it stays unchanged. Only a value the page now shows becomes a `changed` claim.
- **A current claim is missing:** if the listing is still on the page, re-dispatch the extractor once; if it is still missing, write the claim from the page.
- **An output under half the expected size** counts as a failed call.

The extractors also now copy title, venue and town exactly as printed.

| | Run 3 (v3) | Run 4 (v3, no changes) |
|---|---|---|
| `new` / `changed` / `unchanged` | 0 / 6 / 75 | **0 / 0 / 81** |
| Review corrections | 4 | 14 (10 missing PDF rows, 3 diary venues, 1 title) |
| Re-dispatches | 0 | 1 (PDF) |
| Wall clock | about 4 min | about 4 min |
| Haiku tokens (extractors + page checks) | about 190k | about 200k |

- **Run 3's 6 changes** are real, one-time venue changes from the stricter copying rule, each confirmed on the page.
- **Check 4 holds in run 4:** nothing new, nothing changed, nothing missing, and `changed_since` set to run 4's start returns no editions.
- **It holds because of the review step.** Without it, run 4 would have had 4 false changes and 10 missing PDF claims.
- **The PDF extractor was the weak point.** It dropped the same 10 single-day rows in run 2, run 4 and run 4's re-dispatch. It now converts the PDF with `pdftotext -layout` before reading, and in three test runs it returned all 14 rows, identical each time. The review step stays as a backstop.
- **Quicket, TicketBee and the seed** were identical across all four runs.

**Wrong or doubtful listings after run 1:**
- *Not traveller events, but posted:* first-aid training, a rugby TV screening, a mall late night, a business conference. No runbook rule filters them.
- *Spans that are probably sessions:* Sip & Solve shows as one 19–30 Dec event, and The Gift Market as 11 Dec–3 Jan.
- *Possible duplicate:* Hermanus Solstice "Secret Sunset" (Quicket) and "Secret Sunrise" (AllEvents), both on 21 Dec at Grotto Beach. Kept apart under "when in doubt, create".
- *Truncated PDF venues* ("Various Venues accross"), and *AllEvents `town` left null* where the place is plain.
- *Tags:* 16 of 61 events got no tag, and Grip Gymnastics and Dance Concert got only `music`.

### Spec decisions made during the build

The spec left these open. Each is now a rule, recorded above where it applies.

- A null `end` means a single day. It means open-ended only on a repeat.
- The server derives ids as slugs from the name and label. Clients never choose them.
- Dated beats dateless between estimated claims too, not only between non-estimated ones.
- When the ticket link falls back to another claim and two sources tie on rank, the one with the latest `last_seen_at` wins.
- `tags` matches an edition if its event has any of them. No `tags` means no filter.
- Timestamps keep microseconds (a Greptile finding, below).
- The feed loads every current claim and derives in Python. That is fine at this size (see Scale).

### Source facts found in tracer checks

Each was checked against the live source before code relied on it.

- **Quicket's JSON-LD times are UTC; its pages show South African time.** An event at 00:00 SAST appears in Quicket's JSON-LD as 22:00Z the day before. The rule: convert to Africa/Johannesburg, and treat 00:00 local as a date-only entry. That is why Sonnet Nationals is 27–30 Dec, not 26–29.
- **The Overstrand weekly diary never changes its URL.** A key of URL + title would link next year's event to this year's edition. So its `source_key` also carries the start year.
- **AllEvents shows only 25 of about 45 events** through the agent's web fetch. The month pages reach the rest but drop end dates. The user accepted the gap.
- **The agent's web fetch caches each URL for 15 minutes.** A rerun inside 15 minutes reads the same copy of each page. It still tests extraction and the idempotent write, but it cannot see updates at the source.

### What Haiku got wrong, and how the runbooks handle it

- **It summarised instead of listing every row.** One diary fetch returned 14 rows and renamed an event. The runbook now asks the web fetch for the page verbatim, every row.
- **It mistyped URLs inside keys** (`top-training-…` for the diary). The runbook says to copy `source_url` exactly into the key and check the keys.
- **It dropped or kept the wrong events.** It once kept Parkrun and a generic "Markets" line, and dropped a real event (Ertjiesvlei Plaaskuier) in 2 of 6 AllEvents runs. The runbooks now name what to drop. The dropped event was kept in both final runs, though no rule targets it.
- **`when_text` drifted between runs.** It was reworded every time, so every claim would look `changed`. It is now null for the page sources, and quotes, dashes and towns follow fixed rules. Diary and AllEvents output now repeats exactly.
- **PDF venues still drift** on a few claims ("Wimpy" vs "Wimpy Gansbaai"). The user chose to keep the venue rather than drop it. Run 2 measures what that costs in false changes.

### Greptile findings and fixes

PR 1, core API (5):
- `changed_since` could miss a write in the same second as the cursor. Timestamps now keep microseconds.
- Two agents creating the same event or edition at once got a 500. It is now a 409.
- An edition id already used by another event's edition pointed at that edition. It is now refused, asking for a different label.
- Event search missed accented names, because SQLite folds case for ASCII only. It now folds case in Python.
- Repeat expansion crashed on far-future windows. It now stops at the last valid date.

PR 2, planner page (4):
- A malformed or host-less scraped URL crashed the page. It now shows as plain text.
- A very long window made a huge day view. The day view is capped at 92 days; longer windows show the list.
- A month range across a year showed one year. It now shows both.
- The day loop could step past 9999-12-31. It now stops there.

## Open decisions

- **Crowds and disruption.** Out of scope for v1.
