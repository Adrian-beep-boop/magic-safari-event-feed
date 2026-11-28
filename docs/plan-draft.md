# Hermanus event feed: research summary and decisions

Handover for the implementation chat. Research is done and scope decisions are made; the data model still needs the pen-and-paper pass.
Detail: [domain report](../reports/Hermanus%20event%20feed%20domain.md) · [technical research](research/technical-apis-and-classification.md) · [hand checks](research/tracer-checks.md)

---

## The problem in one line
This is not about scraping events. It is about **keeping dated, sourced claims about Overstrand events current over months**, for planners who look again later and send what they see to clients under their own brand.

---

## Findings

### Who uses it
- Trips are booked **9–18 months ahead** and refined closer to the date. Planners need **"what changed since I last looked?"**
- They forward what they see under their own brand, so every event shows **where it came from, when it was last checked, and a status label**.
- Planners are not the only readers. The feed is **built for both**: people using a planner screen, and agents using the API.

### What events look like (6 shapes)
| Shape | Example |
|---|---|
| One-off | Hermanus Carols, 15 Dec 2026 |
| Multi-day | FynArts, 24 Jun–4 Jul 2027 · Sonnet Nationals, 26–29 Dec 2026 |
| Recurring | Country Market, every Saturday · First Fridays Artwalk |
| Long-running | Sculpture on the Cliffs, open all year |
| Season (months only) | Southern right whales, Jun–Nov (peak Sep–Oct) |
| Dates not yet announced | Hermanus Whale Festival 2027 |

**Messy data.**
- Sources disagree on dates:
  - FynArts 2027 is 24 Jun–4 Jul officially but 6–14 Jun on an aggregator.
  - Kalfiefees 2026 is 5–10 Aug or 1–10 Aug, depending on the source.
- Old listings stay online.
- Multi-day events are sometimes listed once per day.
- Some listings have no year.
- Similar names are different events. "Wild Whale Festival" (Bossa, Dec) is not the "Hermanus Whale Festival" (Oct).

### Sources (all verified by hand)
There is **no events API** for South Africa. Eventbrite search was shut down in 2019, and the SA ticketing sites have no public search. The ticketing sites do publish **schema.org Event JSON-LD**, though, which is clean structured data embedded in each page.

| # | Source | How | Notes |
|---|---|---|---|
| 1 | **Quicket**, `/events/south-africa?search=%20hermanus` | JSON-LD, **no model needed** | 20 events, all Overstrand: concerts, markets, wine festival, regatta, conference. Use `search=`; `q=` is ignored. Probably paginated. |
| 2 | **TicketBee** event pages | JSON-LD, no model needed | Has Hermanus events, e.g. Wild Whale Festival, 28 Dec. We still need a way to discover them; the sitemap is allowed. |
| 3 | **Overstrand municipality** weekly diary and monthly PDF | Model extraction | Freshest local source: community events and markets. Excludes weekly recurring events. |
| 4 | **AllEvents.in** `/hermanus` | Model extraction | Broadest aggregator (25 events). No prices, some errors. |
| 5 | **Hand-seeded list** | Entered by hand | FynArts, Hermanus Whale Festival, Kalfiefees, Country Market, whale season. Few and stable. |
| — | Webtickets, Xplorio | Optional | Few Hermanus events. |

**Geography:** Overstrand only (Hermanus, Onrus, Sandbaai, Stanford, Gansbaai, Kleinmond, Betty's Bay, Bot River area).

### Classification: Jev vs Haiku
- Jev (assumed to be TypeSafe AI's classifier) can only **label**. The hard model work is **extraction**: reading "every first Friday", "Jun–Nov" or "TBC" from messy pages. Jev can't do that.
- **Decision: keyword rules first, then Haiku for anything left over.** Jev is in the write-up as considered and rejected: it would save about 2¢ a week and add a second vendor.
- Start with these **interest tags**: family, food & wine, arts, sport, nature, music. Revise them once real data comes in.

### Cost
- **This build and the first runs use the Claude subscription** (Claude Code), not the API. The marginal cost is zero.
- **For the write-up**, a production weekly run on the API would cost about $1–2. Nearly all of that is the orchestrating agent; Haiku 5.5 extraction and classification cost cents.
  - Haiku 5.5 pricing was verified at $0.10 / $0.50 per MTok. Prompts over 100k tokens cost 5×, so send one page per call.
  - Quicket and TicketBee JSON-LD need no model at all, which lowers the cost further.

---

## Decisions made
| Question | Decision |
|---|---|
| Geography | **Overstrand only.** Keep it simple. |
| Audience | **Both:** a planner-facing view and an agent API. |
| Trust signal | **Status labels**, not confidence scores (see below). |
| Interest tags | The 6 tags above, revised from real data. |
| Crowds / disruption | **Out of scope for v1.** |
| Classifier | Rules, then Haiku. Not Jev. |
| Run mode | Claude subscription (Claude Code agent), no API spend. |
| Quicket | **In.** It is the best structured source. |
| TicketBee | **In.** It has JSON-LD on event pages. |

### Status labels (in place of confidence)
Proposed set, to be finalised on paper:
- **Confirmed**: dates published by the organiser or a ticketing site.
- **Expected**: dates estimated from earlier years, not yet announced.
- **To be announced**: the event is known to happen, but there are no dates.
- **Sources disagree**: two sources give different dates. Show both.
- **Changed**: dates or details changed since the last check.
- **Cancelled**
- **Past**

---

## Design crux for the paper pass
Store three separate things:
1. **Event**: what it is (FynArts; Country Market; whale season).
2. **Edition**: when it happens (FynArts 2027), with a status label. It holds either dates, a repeat rule (every Saturday), or a month range (seasons).
3. **Claim**: what one source said about an edition, and when we saw it.

**Why claims are separate.** Taking FynArts 2027 as the example:
- **Three-part model.** We store 1 event, 1 edition and 2 claims (the official dates and the aggregator's). The planner sees the official dates with a "Sources disagree" label. If the aggregator later fixes its dates, that arrives as a new claim and the label clears. "What changed since" falls out of the claims, so no separate change-log table is needed.
- **Flat model.** One row per event, with one date range picked silently. Updates overwrite it and the history is lost.

---

## Still open
1. **Discovering TicketBee events.** Use the sitemap, a search page, or organiser pages?
2. **Quicket pagination.** Are there more than 20 Hermanus results?
3. **Planner view.** What is the simplest form: a filtered list by trip dates and interests, plus a "changed since" view?
4. **Status labels.** Finalise the set above.
5. **Jev.** Confirm that it means TypeSafe's classifier. This only affects the write-up.

---

## First test run (expected result worked by hand)
1. The agent ingests Quicket, TicketBee and the Overstrand diary **through the API only**.
2. The query "What's on in Hermanus, 20–28 Dec 2026?" must return:
   - **Hidden Gems Wine Festival**, 20 Dec, Bartho Eksteen (Quicket), Confirmed
   - **Sonnet Nationals**, 26–29 Dec, Hermanus Yacht Club (Quicket), Confirmed
   - **Wild Whale Festival**, 28 Dec–1 Jan, Bossa (TicketBee), Confirmed. It must **not** merge with the Hermanus Whale Festival.
   - each with its source link and last-checked time
3. A second run with no source changes must create **no duplicates and no "Changed" labels**.
