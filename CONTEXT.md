# Hermanus Event Feed

Dated, sourced claims about what is on in the Overstrand, kept current over the months between a trip being booked and being refined.

## Language

**Event**:
What something is, independent of when it happens: FynArts, the Country Market, whale season.
_Avoid_: activity

**Edition**:
One occurrence of an **Event** in time: FynArts 2027, whale season 2027, the Country Market (one open-ended edition). Its dates come from its **Claims**.
_Avoid_: instance, occurrence, run

**Claim**:
What one **Source** said about an **Edition**, and when we saw it. A claim is never edited: if the source says something different, that is a new claim.
_Avoid_: record, listing, observation

**Current claim**:
The latest **Claim** from a given **Listing** about a given **Edition**. Older claims from that listing are history.

**Source**:
A place we read claims from (Quicket, TicketBee, Overstrand municipality, AllEvents.in, the hand-seeded list). Sources are ranked; **Official sources** outrank aggregators.

**Listing**:
One event as it appears in one **Source**: its own page, or one entry on a list page. Once matched to an **Edition**, a listing stays matched to it.

**Official source**:
A **Source** that speaks for the organiser: the organiser itself or its ticketing page. When sources differ, the official one wins and is what the planner sees.
_Avoid_: primary source, trusted source

**When**:
The time part of a **Claim**: a start, an optional end, a precision (day, month, or none), and an optional repeat (every Saturday, first Friday of the month). Also keeps the source's own wording.
_Avoid_: date, schedule

**Estimated**:
A claim based only on earlier years: the event happened last year and nothing is announced for this one. Its dates are a guess, or absent. Any claim that is not estimated beats an estimated one, whatever its source.

**Status**:
A label on an **Edition**, worked out from its **Current claims**, never stored. One of:
- `estimated`: happened last year, nothing announced for this one.
- `announced`: confirmed to be happening, no dates yet.
- `confirmed`: happening, with dates, to the day or the month (whale season).
- `cancelled`: called off.
_Avoid_: expected, to be announced, past

**Change**:
A **Claim** that differs from the previous claim from the same **Source** about the same **Edition**. "What changed since I last looked" is the set of changes after a given time, not a status.

**Ticket link**:
Where a traveller buys tickets for an **Edition**, taken from a ticketing **Source**'s claim. Shown to planners next to the dates.

**Run**:
One pass of the agents over the **Sources**, with the runbook version it used. Each **Claim** records the run that first saw it and the run that last saw it, and each run counts its new, changed and unchanged claims, so two runs can be compared.
_Avoid_: job, sync, scrape

## Relationships

- An **Event** has one or more **Editions**.
- An **Edition** has one or more **Claims**, each from one **Source**.
- An **Edition**'s shown **When** comes from its winning **Current claim**: a claim that is not estimated beats an estimated one, then a claim with dates beats one without (a cancellation is never passed over for lacking dates), then the higher-ranked **Source** wins.

## Example dialogue

> **Planner:** "FynArts says 24 Jun–4 Jul but I saw 6–14 Jun somewhere — which is it?"
> **Domain expert:** "One **Edition**, two **Current claims**. The organiser is an **Official source**, so the planner sees 24 Jun–4 Jul. The aggregator's claim is kept, not shown as the answer."

## Flagged ambiguities

- "Changed" was proposed as a **Status**. Resolved: it depends on when the reader last looked, so it is a query over **Changes**, not a label.
- "Past" was a **Status**. Resolved: dropped; an ended **Edition** keeps its status and leaves the feed.
- "Sources disagree" was proposed as a **Status**. Resolved: dropped; the **Official source** wins.
- "Wild Whale Festival" (Bossa, Dec) and "Hermanus Whale Festival" (Oct) are different **Events** despite the similar names.
