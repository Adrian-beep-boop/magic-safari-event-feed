# Decision brief: Hermanus event feed (draft for the pen-and-paper pass)

Status: research done, design **not** decided. This file is input to the paper design, not the design itself.
Sources: [domain report](../reports/Hermanus%20event%20feed%20domain.md), [technical research](research/technical-apis-and-classification.md), [tracer checks](research/tracer-checks.md).

## What the problem actually is
Not "scrape events". It is **keeping trustworthy, dated claims about events current over months**. A planner looks at Hermanus 12 months out, then again 3 months out, and sends what they see under their own brand. So the feed has to:
- handle six shapes: one-off, multi-day (with sessions), recurring, long-running, season (months only), TBC/projected
- show provenance and confidence, and show conflicts between sources rather than hiding them (FynArts 2027: 24 Jun–4 Jul official vs 6–14 Jun aggregator)
- answer "what changed since I last looked?"
- filter by relevance (date window, distance, traveller interests), not only list events

## Findings that shape the design
1. **There is no API to lean on.** Eventbrite search has been dead since 2019. Quicket, TicketBee, Howler, Webtickets and Computicket have no public search API. Ticketmaster and PredictHQ South Africa coverage is unverified.
2. **Coverage comes from messy sources.** The Overstrand weekly diary and monthly PDF, AllEvents.in and Xplorio need LLM extraction.
3. **Quicket has structured data, but it isn't relevant as fetched.** Its JSON-LD has 20 events, and **0 are in Hermanus** because the `q=` filter is ignored ([tracer check](research/tracer-checks.md)). So it is demoted unless a Hermanus-scoped page works (open question 1).
4. **Flagship events and seasons are few and stable.** FynArts, Whale Festival, Kalfiefees, Country Market and whale season are better hand-seeded than scraped.
5. **The model cost is cents.** Haiku 5.5 is $0.10 / $0.50 per MTok, verified on the pricing page; prompts over 100k tokens cost 5x, so do one page per call. Of an estimated ~$1.2–1.8 per weekly run, nearly all is the orchestrating agent. That figure is a guess, and the tracer bullet should measure it.

## Jev vs Haiku: recommendation
Assuming "Jev" means **TypeSafe AI's classifier** (`jev-1.13.0`, correct me if not):
- Jev only **classifies**, with no reasoning. The hard model work here is **extraction**: dates, "every first Friday", "June–Nov", TBC. Jev can't do that, so we need an LLM anyway.
- Jev would save about 1–4¢ a week on classification and add a second vendor, key and failure mode.
- **Recommend: rules first, then Haiku 5.5 for whatever is left**, using one closed label list and JSON output. Mention Jev in the write-up as considered and rejected, with this reasoning.

## Data model: the crux to decide on paper
Candidate: separate three things.
- **Event**: the thing itself (FynArts; Hermanus Country Market; whale season). It holds its shape: `one_off | recurring | ongoing | season`.
- **Edition / occurrence**: a dated instance (FynArts 2027). It has a `date_status` of `confirmed | projected | tbc`, plus either a date range or a month range for seasons. Recurring events use an RRULE.
- **Claim / observation**: what source X said about an edition, and when it was seen. Provenance, conflicts and "what changed since" all come from here, so **no separate change-log table** is needed.

Worked example, FynArts 2027:

| | Under the three-part model | Under a flat model (one row per event) |
|---|---|---|
| Stored | 1 event, 1 edition (24 Jun–4 Jul, confirmed), 2 claims (official, aggregator 6–14 Jun) | 1 row with one of the two date ranges, picked silently |
| Planner sees | official dates, plus a flag that one source disagrees | whichever dates won, with no warning |
| Next month, if the aggregator corrects itself | a new claim, and the conflict clears; "changed since" shows it | the row is overwritten and the history is lost |

Seasons (months only) don't fit RRULE well. Use `month_start`/`month_end` on the edition.

## Proposed lean scope (cut surface)
- **One agent interface.** Use either MCP tools or REST with an OpenAPI spec, not both. About 5 tools: `search_events`, `get_event`, `upsert_claim` (idempotent, with a dry-run option), `list_sources`, `changes_since`.
- SQLite, single process. Python is suggested.
- Defer `taxonomy.yaml`, `rules.yaml` and the tags table until the first run shows which labels matter.
- A weekly run means one Claude agent with a runbook prompt, working only through the API.

## Tracer bullet (hand-worked expected result)
The agent reads the Overstrand weekly diary plus the Webtickets Carols page and writes claims through the API. Then a query for "What's on in Hermanus 10–20 Dec 2026?" **must return Hermanus Carols, 15 Dec 2026**, with:
- its source URL(s) and seen-at time
- one event, not two, even though two sources list it

Also record the real token usage of that run, to replace the cost guess.

## Open questions (these would change the design)
1. **Quicket:** is there a Hermanus-scoped page that works? The "Everything HERMANUS Events" organiser page is a candidate. If not, Quicket is out of v1.
2. **Relevance radius:** Overstrand only, or Cape Town day trips too (rugby, big concerts)?
3. **Who reads the feed:** a planner UI, or only agents and an API? This decides whether "changes since" is a first-class view.
4. **Traveller-interest tags:** what is the minimum useful set (family, food & wine, arts, sport, nature, music)?
5. **Opportunity vs disruption:** should crowds, road closures and accommodation pressure (Whale Festival weekend) be modelled in v1?
6. **Jev:** confirm it's TypeSafe's classifier.
