# Hermanus Event Feed: technical research (sources, data model, API, classification, cost)

Research date: 2026-11-28. Every claim has a URL. Anything I could not confirm from a primary source is marked **UNVERIFIED**.

## TL;DR

- **No ticketing platform offers a usable public "events near X" API for South Africa.**
  - Eventbrite's public search was shut down on 2019-12-12.
  - Quicket has a key-gated API described as a "limited subset" of functions. The docs I could reach don't show a public event search (UNVERIFIED).
  - Howler, Webtickets, Computicket and TicketBee: no public API found (UNVERIFIED).
  - Ticketmaster Discovery is global, but South Africa is not named in its coverage list (UNVERIFIED).
  - PredictHQ has a good location API and a free trial, but SA coverage is unconfirmed.
- **Quicket is the best structured source.** Its listing page serves schema.org `Event` JSON-LD (20 events on the page I fetched), and its robots.txt does not block normal crawlers. TicketBee and Computicket home pages have no `Event` JSON-LD. Howler and Webtickets home pages have no JSON-LD at all. Event detail pages were not checked.
- **The feed is mostly curated sources, not APIs.** Realistic inputs are local sites (Hermanus tourism, venue pages, market pages), Quicket JSON-LD, and optionally SerpApi `google_events` (free tier 250 searches/month). An LLM turns messy pages into a structured record.
- **"Jev" is real.** It is TypeSafe AI's hosted classifier model (`jev-1.13.0`). It returns calibrated probabilities for choice, yes/no and score questions. Priced at $42 per billion input tokens, about $0.01 per weekly run. No reasoning, so it is no use for extraction.
- **Recommended classifier is Claude Haiku 5.5** (`claude-haiku-5-5`, $0.10 in / $0.50 out per MTok, 50% off via Batch). Classifying about 400 events costs about **$0.03 to $0.05**. Rules and keywords should handle the obvious cases first.
- **Weekly run estimate is about $1 to $2**, nearly all of it the orchestrating agent (Sonnet 5.5). Classification and extraction are cents. Math is in section 4.
- **Stack:** TypeScript or Python, SQLite, a small REST API with OpenAPI, plus a thin MCP wrapper over the same functions (about 6 tools). Model recurrence as an RRULE plus a materialised occurrences table.

---

## 1. Source access

Legend: JSON-LD means schema.org `Event` markup found on the page I fetched. I fetched list or home pages only, not event detail pages.

| Source | Public API? | Auth | Rate limits | Scraping terms / robots | Event JSON-LD | Location filter | Cost |
|---|---|---|---|---|---|---|---|
| **Quicket** | Yes, but a "limited subset of functions". No public event search confirmed (UNVERIFIED). [help](https://help.quicket.com/portal/en/kb/articles/api), [dev portal](https://developer.quicket.co.za/) | API key from the dev portal registration ([portal](https://developer.quicket.co.za/)). Help says the subscriber key is under My Account > API Keys ([help](https://help.quicket.com/portal/en/kb/articles/api)) | UNVERIFIED (docs.quicket.com page was blank to my fetcher) | robots.txt blocks a list of named bots (email harvesters, site downloaders, `Python-urllib`, `Wget`, SEO bots) with `Disallow: /`; the `*` rule did not block everything ([robots](https://www.quicket.co.za/robots.txt)). Site terms URL not found (UNVERIFIED). Use a descriptive User-Agent, not a blocked one | **Yes.** `/events/` returned 20 `Event` JSON-LD blocks with name, startDate, endDate, location (Place + PostalAddress), url ([page](https://www.quicket.co.za/events/)) | Page URL accepts `?q=` and redirects to `/events/south-africa?q=hermanus`. My static fetch returned unfiltered results (Cape Town, Johannesburg, ...), so the filter looks JS-driven. Filter by `addressLocality` or region yourself | Free |
| **TicketBee** | No public API found (UNVERIFIED) | n/a | n/a | robots.txt: `User-agent: *` / `Allow: /`, sitemap at `/sitemap.xml` ([robots](https://www.ticketbee.co.za/robots.txt)). Site terms UNVERIFIED | Home page has only `Organization` and `PostalAddress` JSON-LD ([home](https://ticketbee.co.za/)). Event pages UNVERIFIED | None found. Use the sitemap, then filter | Free |
| **Webtickets** | No public API found (UNVERIFIED) | n/a | n/a | robots.txt disallows only `/eventmanager/` and `/v2/category.aspx/eventmanager/` ([robots](https://www.webtickets.co.za/robots.txt)) | No JSON-LD on home page ([home](https://www.webtickets.co.za/)). Event pages UNVERIFIED | None found | Free |
| **Computicket** | No public API found (UNVERIFIED) | n/a | n/a | `/robots.txt` returned 404 ([robots](https://computicket.com/robots.txt)). Terms UNVERIFIED | Home page has `Organization` and `WebSite` only ([home](https://computicket.com/)) | None found | Free |
| **Howler** | No public API found. Developer page gave no API info ([site](https://developers.howler.co.za)) (UNVERIFIED) | n/a | n/a | robots.txt blocks a long list of named bots, including `Python-urllib`, `Wget`, SemrushBot and offline site downloaders ([robots](https://www.howler.co.za/robots.txt)). I could not confirm whether other crawlers are allowed (UNVERIFIED) | No JSON-LD on home page ([home](https://www.howler.co.za/)) | None found | Free |
| **Eventbrite API v3** | Management API only. **`GET /events/search/` was shut down 11:59 pm PT, 2019-12-12.** Remaining reads: event by ID, events by organization, venue or series ([API ref](https://www.eventbrite.com/platform/api)) | Token (details not in the fetched page; UNVERIFIED) | UNVERIFIED | UNVERIFIED | Not checked | No public geo search. Listing is per organisation or venue, so you need known IDs | Free |
| **PredictHQ** | Yes. `GET https://api.predicthq.com/v1/events/` ([docs](https://docs.predicthq.com/api/events/search-events)) | Bearer token ([docs](https://docs.predicthq.com/api/events/search-events)) | UNVERIFIED | n/a | n/a (API, not a scrape) | `within` (e.g. `2.5mi@lat,lon`), `place.scope`/`place.exact`, `country`; results outside the plan's location or date coverage are silently omitted ([docs](https://docs.predicthq.com/api/events/search-events)). Docs recommend syncing into your own store | Free trial, no card ([pricing](https://www.predicthq.com/pricing)). Paid prices not published. **SA coverage UNVERIFIED**: site says "global" with 19 categories ([pricing](https://www.predicthq.com/pricing)). Long-running events are handled with predicted end times ([docs](https://docs.predicthq.com/llms-full.txt)) |
| **Ticketmaster Discovery API** | Yes, Open API ([getting started](https://developer.ticketmaster.com/products-and-docs/apis/getting-started/)) | `apikey` query param ([getting started](https://developer.ticketmaster.com/products-and-docs/apis/getting-started/)) | 5,000 calls/day and 5 req/s default ([getting started](https://developer.ticketmaster.com/products-and-docs/apis/getting-started/)) | API terms apply; not reviewed | n/a | `latlong` (deprecated), `geoPoint`, `radius`, `unit` ([Discovery v2](https://developer.ticketmaster.com/products-and-docs/apis/discovery-api/v2/)) | Free. "Event coverage is global", but the named countries do not include South Africa ([Discovery v2](https://developer.ticketmaster.com/products-and-docs/apis/discovery-api/v2/)). **SA coverage UNVERIFIED**; test with `countryCode=ZA` |
| **Google Events via SerpApi** | Yes, engine `google_events` ([docs](https://serpapi.com/google-events-api)) | `api_key` | Free plan: 250 searches/month, 50/hour ([pricing](https://serpapi.com/pricing.md)). Cached searches are free | Scraping Google is SerpApi's business. The "Legal Shield" is a paid feature ([pricing](https://serpapi.com/pricing.md)). Your own legal exposure is UNVERIFIED | Returns its own JSON: title, date.start_date, date.when, address, venue, ticket_info, event_token ([docs](https://serpapi.com/google-events-api)) | Query text, e.g. "Events in Hermanus"; `location` param ([docs](https://serpapi.com/google-events-api)) | Free 250/mo; Starter $25 for 1,000 ([pricing](https://serpapi.com/pricing.md)) |

**What this means.** The ticketing sites mostly cover concerts and festivals. They will not list the Saturday market, the whale season, or community events. Plan on:

1. Quicket JSON-LD, filtered to Western Cape and Overstrand towns (Hermanus, Onrus, Stanford, Gansbaai, Kleinmond, Betty's Bay).
2. About 15 curated local pages (tourism office, venues, markets, FynArts and similar) fetched by the agent.
3. Optional: SerpApi `google_events` with 2 to 4 queries per week, which fits the free tier.
4. A PredictHQ or Ticketmaster trial, only if a quick `ZA` and `within` test returns Hermanus-area events.

---

## 2. Structured-data concepts worth borrowing

**schema.org Event**

- `startDate`, `endDate`, `location`, `name`, `offers`, `organizer`, `eventStatus`, `eventAttendanceMode`, `subEvent`/`superEvent`, `eventSchedule` ([Event](https://schema.org/Event)).
- `eventSchedule` takes a `Schedule`. An Event that uses it should not also carry `startDate`/`endDate`; those live in the Schedule ([Event](https://schema.org/Event)).
- `Schedule` has `byDay`, `byMonth`, `byMonthDay`, `byMonthWeek`, `repeatFrequency`, `repeatCount`, `startDate`, `endDate`, `startTime`, `endTime`, `exceptDate`, `scheduleTimezone`, `duration` ([Schedule](https://schema.org/Schedule)).
- `byDay` may use iCal syntax such as `"2MO"` for the second Monday ([Schedule](https://schema.org/Schedule)).
- `eventStatus` values supported by Google: `EventScheduled` (default), `EventCancelled`, `EventPostponed`, `EventRescheduled`. `previousStartDate` is allowed with `EventRescheduled`. Required properties: `name`, `startDate`, `location` ([Google](https://developers.google.com/search/docs/appearance/structured-data/event)).
- Google's page says nothing about recurring events or `eventSchedule` (UNVERIFIED whether Google uses it). It tells you to publish a separate `Event` per performance ([Google](https://developers.google.com/search/docs/appearance/structured-data/event)).

**iCalendar RFC 5545 RRULE** ([RFC 5545 s3.3.10](https://www.rfc-editor.org/rfc/rfc5545#section-3.3.10))

- `FREQ` is required. `INTERVAL` defaults to 1.
- `COUNT` and `UNTIL` are mutually exclusive.
- `BYDAY` takes `SA`, `1MO`, `-1MO` and similar.
- `BYMONTH` selects months.
- `RDATE` and `EXDATE` add or remove dates ([RFC 5545](https://www.rfc-editor.org/rfc/rfc5545#section-3.3.10)).
- Saturday market example: `FREQ=WEEKLY;BYDAY=SA`. This is my own derivation; the fetched excerpt did not include it.

**Borrow these**

| Concept | Why |
|---|---|
| `kind` enum of 4 values: `one_off`, `recurring`, `ongoing` (long-running window), `season` (undated or approximate) | Directly covers the five cases in the brief. Not a schema.org term; our own |
| `rrule` text column plus `exdates`/`rdates`, with `dtstart`, `until`, `tz` (`Africa/Johannesburg`) | Industry standard, parseable in every language (`rrule` library). "81 dates" becomes `RDATE` or occurrence rows |
| Materialised `occurrences(event_id, start, end)` table, expanded for about 24 months ahead | Lets agents and agents' agents query "what is on 3 to 10 June" with a plain range query. FynArts 2027 is just a far-future row |
| `status`: `scheduled`/`cancelled`/`postponed`/`rescheduled` plus `previous_start` | Maps to schema.org and Google |
| `date_precision`: `day`/`month`/`season` plus `season_start_month`/`season_end_month` (whales June to Nov) | For events with no dates. schema.org has no equivalent; keep it simple |
| `superEvent`/`subEvent` as nullable `parent_id` | Festival with many shows |
| `url`, `location` (name, locality, lat/lon), `offers` (price text, ticket URL) | Match what Quicket JSON-LD already provides |

Skip `Schedule.repeatFrequency` as a separate form. RRULE already covers it.

---

## 3. Agent-friendly API design

Anthropic's "Writing tools for agents" ([article](https://www.anthropic.com/engineering/writing-tools-for-agents)):

- Build a few tools for high-impact workflows, not one per endpoint. More tools do not always help.
- Consolidate chained steps into one tool (its example: a `schedule_event` tool that checks availability and creates the event).
- Namespace tools, e.g. `events_search`.
- Return meaningful names rather than raw UUIDs, and offer a `response_format` (concise/detailed).
- Paginate, filter and truncate by default, and tell the agent how to narrow if truncated.
- Write actionable error messages.
- Write descriptions as for a new teammate; use unambiguous parameter names.

MCP's tool spec ([MCP tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)): tools have `name`, `description`, `inputSchema`, optional `outputSchema` and `annotations`; results can carry `structuredContent`; business errors return `isError: true` so the model sees them. A human-in-the-loop SHOULD exist for tool calls. The excerpt I read did not show specific annotation names such as `idempotentHint` (UNVERIFIED here; check the MCP schema if you want them).

**Plain REST + OpenAPI vs MCP.** Claude Code and Codex can already call REST via `curl` or a CLI. MCP adds a typed, discoverable wrapper. For a homework project with one agent, build **REST + OpenAPI as the contract** and add a **thin MCP server that calls the same service functions**, so both clients work. This is my judgement, not a sourced claim.

**Proposed tool surface (about 6)**

1. `events_search`: `from`, `to`, `near`/`town`, `categories[]`, `q`, `format=concise|detailed`, `cursor`. Returns occurrences within the window.
2. `events_get`: by id, with source list and history.
3. `events_upsert`: one or a batch. Keyed by `dedupe_key` (see below). Returns `created`/`updated`/`unchanged` plus conflicts.
4. `events_find_duplicates`: candidate matches for a draft record, to resolve before upsert.
5. `sources_list` and `sources_record_run`: what to fetch this week, and log the result (fetch time, content hash, counts).
6. `events_set_status`: cancel, postpone, or mark stale.

**Design rules**

- **Idempotent upsert.** `dedupe_key` = hash of normalised (title, venue/town, first date or RRULE). Same input twice yields `unchanged`. A weekly rerun is then safe.
- **Provenance on every record and field:** `source_id`, `source_url`, `fetched_at`, `content_hash`, `extracted_by` (model id, prompt version), `confidence`. Never overwrite a human-edited field without a flag.
- **Stable readable ids** (`hermanus-country-market`), not UUIDs. This follows the Anthropic note on meaningful names.
- **Dry-run flag** on upsert so the agent can preview.
- **Small, truncated responses** with a hint like "42 more; narrow with `town` or `to`".
- **Validation errors that teach**, e.g. "kind=recurring requires rrule; example: FREQ=WEEKLY;BYDAY=SA".

---

## 4. Classification: "Jev", Haiku, or rules

### What "Jev" is

**Found:** Jev is TypeSafe AI's hosted classification model ("System One Model"), which returns typed decisions with calibrated probabilities ([typesafe.ai](https://typesafe.ai)). Docs at [docs.typesafe.ai](https://docs.typesafe.ai/introduction) (not fetched) and a console at [console.typesafe.ai](https://console.typesafe.ai/).

- API at `https://api.typesafe.ai`, key in `TYPESAFE_API_KEY`. Model id `jev-1.13.0` (pinned) or `jev-latest`.
- Methods: `ask`, `yes_no`, `choice` (up to 255 options), `score`. Typical answer about 0.1 s. Source: [Pipecat docs](https://docs.pipecat.ai/api-reference/server/classifiers/jev.md).
- Price: **$42 per billion input tokens** ([typesafe.ai](https://typesafe.ai)). Output pricing and whether this is promotional: not stated (UNVERIFIED).
- I did not find an independent evaluation of its accuracy on event text. A third-party post argues it is "essentially a text classifier" ([Raschka](https://magazine.sebastianraschka.com/p/classifier-history-and-jev)); I only saw a search snippet of it, so treat as secondary.

**Caveat:** the user said "Jev" and this matches the spelling and domain (classification). It is the most likely candidate, but ask whether they meant it. A typo or mishearing of something else is still possible (UNVERIFIED).

**Verdict on Jev:** it fits the pure labelling step only. It cannot read an 8k-token page and extract dates or recurrence. Using it means a second vendor and API key for savings of about 1 to 4 cents per week.

### Claude Haiku (current)

- Latest Haiku: **Claude Haiku 5.5**, API id `claude-haiku-5-5`, 1M context, "for high-volume, latency-sensitive tasks such as classification, extraction, and routing". Source: [models overview](https://platform.claude.com/docs/en/models/overview).
- Price: **$0.10 / MTok input, $0.50 / MTok output** for prompts up to 100k tokens (higher above 100k). Cache read $0.01, 5-min cache write $0.125. Batch API 50% off: $0.05 in / $0.25 out. Source: [pricing](https://platform.claude.com/docs/en/about-claude/pricing).
- Batch API: 50% discount; most batches finish within an hour; `claude-haiku-5-5` is supported ([batch docs](https://platform.claude.com/docs/en/build-with-claude/batch-processing)). Batch and caching discounts stack ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)).
- Older fallback: Haiku 4.5 at $1 / $5 per MTok ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)). Models from 4.7 up use a tokenizer producing about 30% more tokens than earlier ones ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)). I apply a +30% buffer to the totals below.

### Cost math (weekly)

Assumptions (the brief's, plus mine, marked *):

- Classification: 400 events (range 200 to 500) x (600 in + 150 out).
- Extraction: 20 pages x 8,000 in = 160k in; *about 1,500 out per page = 30k out.
- *Orchestrating agent (Sonnet 5.5, $2 / $10 per MTok, cache read $0.10; [pricing](https://platform.claude.com/docs/en/about-claude/pricing)): about 300k fresh input, 1.5M cache-read input, 40k output across about 40 tool calls. This is a guess; real usage depends on how chatty the loop is.

| Line | Tokens | Price | Cost |
|---|---|---|---|
| Classify, Haiku 5.5 sync | 240k in, 60k out | 0.24 x $0.10 + 0.06 x $0.50 | **$0.054** |
| Classify, Haiku 5.5 Batch | same | half | **$0.027** (200 events: $0.014; 500: $0.034) |
| Classify, Haiku 4.5 sync (fallback) | same | 0.24 x $1 + 0.06 x $5 | $0.54 |
| Classify, Jev (input only) | 240k in | 0.24M x $0.042 | $0.010 |
| Extract 20 pages, Haiku 5.5 | 160k in, 30k out | 0.16 x $0.10 + 0.03 x $0.50 | **$0.031** |
| Extract 20 pages, Sonnet 5.5 | 160k in, 30k out | 0.16 x $2 + 0.03 x $10 | $0.62 |
| Orchestrator, Sonnet 5.5 | 300k in, 1.5M cached, 40k out | 0.3 x $2 + 1.5 x $0.10 + 0.04 x $10 | $0.60 + $0.15 + $0.40 = **$1.15** |

**Weekly totals**

- **Lean (Haiku 5.5 extracts and classifies, Sonnet orchestrates):** $1.15 + $0.031 + $0.054 = about **$1.24**. With +30% token buffer on the Haiku lines: about **$1.3**.
- **Cheaper (batch classification):** about $1.2.
- **Safer extraction (Sonnet extracts the hard pages):** $1.15 + $0.62 + $0.054 = about **$1.8**.
- **If the whole job is a scripted pipeline with no orchestrating agent** (Python calls Haiku directly): about **$0.09** per week (0.031 + 0.054).
- Monthly (4.3 weeks): about **$5 to $8** for an agent-driven run.

Add-ons: SerpApi within free tier ($0); Claude web search would be $10 per 1,000 searches ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)), so 20 searches = $0.20 if used. If the weekly run goes through Claude Code on a subscription rather than the API, marginal cash cost differs (UNVERIFIED).

### Is an LLM needed for classification?

Mostly not for the labelling. A suggested split (my judgement):

1. **Rules first.** Keyword and venue maps cover most cases: "market", "marathon", "choir", "whale", "wine", "kids", known venue to category. Free, deterministic, testable.
2. **Haiku 5.5 for the leftovers and for tags rules can't see** (audience: family/adult, indoor/outdoor, price tier, a 1-line summary). About 3 cents a week, so there is little reason to avoid it. Use a closed label list with a JSON schema so output is constrained.
3. **LLM is genuinely needed for extraction**, not classification: turning a venue page into dates, RRULE, season windows and "81 shows".

---

## 5. Recommended stack and repo layout

**Pick TypeScript or Python; I'd choose Python** if the interviewer is open (the `rrule`/`dateutil` libraries are mature, the Anthropic SDK is first-class). TypeScript is fine if the team lives in it; the design is the same. Not sourced; judgement.

- **Storage:** SQLite (single file, no ops, trivially backed up). Tables: `events`, `occurrences`, `sources`, `source_runs`, `event_sources` (provenance), `tags`.
- **API:** FastAPI (or Hono in TS) giving REST plus auto OpenAPI. Thin MCP server (official SDK) over the same service layer.
- **Agent:** Claude Code or the Agent SDK running a weekly prompt against the API. No agent framework needed.
- **Schedule:** cron, GitHub Actions, or Claude Code's scheduled tasks. One run per week.
- **Classification:** `rules.yaml` first, then Haiku 5.5 with JSON output.

```
event-feed/
  README.md
  docs/research/                 # this file
  docs/data-model.md
  data/events.sqlite             # gitignored
  config/
    sources.yaml                 # url, type (jsonld|html|api), parser hints, cadence
    taxonomy.yaml                # categories, tags
    rules.yaml                   # keyword / venue -> category
  src/
    db/schema.sql
    model.py                     # Event, Occurrence, Source (pydantic)
    recurrence.py                # RRULE expansion -> occurrences
    dedupe.py                    # dedupe_key, fuzzy match
    service.py                   # upsert, search, set_status (business logic)
    api.py                       # REST + OpenAPI
    mcp_server.py                # ~6 tools calling service.py
    fetch/quicket_jsonld.py      # deterministic parser, no LLM
    classify.py                  # rules then Haiku fallback
  agent/
    weekly_ingest.md             # the prompt / runbook the agent follows
  tests/                         # dedupe, recurrence, upsert idempotency
```

**Weekly flow**

1. Agent calls `sources_list`.
2. Deterministic fetchers handle JSON-LD sources (Quicket) with no LLM.
3. For free-text pages the agent reads the page and drafts events, which are validated on `events_upsert` (dry-run first).
4. `classify.py` fills categories and tags.
5. `sources_record_run` logs counts.
6. Agent expires or flags events that vanished from their source.

**Risks to name in the write-up**

- Scraping terms were not found for most sites. Respect robots.txt, use a descriptive User-Agent, low request rates, and link back to the source.
- Coverage is the real hard part, not tech.
- Date extraction errors (timezones, "every 2nd Saturday") need tests and a `confidence` field.

---

## Source list (primary)

- Quicket: https://developer.quicket.co.za/ , https://help.quicket.com/portal/en/kb/articles/api , https://www.quicket.co.za/events/ , https://www.quicket.co.za/robots.txt
- TicketBee: https://www.ticketbee.co.za/robots.txt , https://ticketbee.co.za/
- Webtickets: https://www.webtickets.co.za/robots.txt
- Computicket: https://computicket.com/
- Howler: https://www.howler.co.za/robots.txt
- Eventbrite: https://www.eventbrite.com/platform/api
- PredictHQ: https://docs.predicthq.com/api/events/search-events , https://www.predicthq.com/pricing , https://docs.predicthq.com/llms-full.txt
- Ticketmaster: https://developer.ticketmaster.com/products-and-docs/apis/getting-started/ , https://developer.ticketmaster.com/products-and-docs/apis/discovery-api/v2/
- SerpApi: https://serpapi.com/google-events-api , https://serpapi.com/pricing.md
- schema.org: https://schema.org/Event , https://schema.org/Schedule ; Google: https://developers.google.com/search/docs/appearance/structured-data/event
- RFC 5545: https://www.rfc-editor.org/rfc/rfc5545#section-3.3.10
- Anthropic: https://www.anthropic.com/engineering/writing-tools-for-agents , https://platform.claude.com/docs/en/about-claude/pricing , https://platform.claude.com/docs/en/models/overview , https://platform.claude.com/docs/en/build-with-claude/batch-processing
- MCP: https://modelcontextprotocol.io/specification/2025-06-18/server/tools
- Jev: https://typesafe.ai , https://docs.pipecat.ai/api-reference/server/classifiers/jev.md
