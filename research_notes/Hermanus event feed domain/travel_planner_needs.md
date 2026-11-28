# What luxury travel planners (Africa / South Africa specialists) need from a Hermanus destination event feed

Research caveat: the web sources found are mostly operator marketing blogs and vendor pages. I found NO published survey or trade study of how luxury planners consume event data, so Questions 2-4 rest largely on inference from adjacent sources and are labelled as such.

## 1. Who Magic Safari is, its customers and principles

### Takeaway
Magic Safari is a B2B DMC plus software platform: its customers are travel designers/agents who sell safari trips to their own clients, so the feed's consumer is the planner (and their proposal tool), not the end traveller. Its AI handbook stresses human accountability and verifying ground truth, which implies the feed should carry provenance and confidence rather than unverified AI output.

### Cited Findings
- Magic Safari is a DMC with a software platform; customers are travel designers/agents who sell to their own clients; offers content, rates and live availability for 5,000+ lodges, itinerary builder and proposal tool, optional consultant-built trips under the agent's brand, payment collection, import of trips from other planning software; no licence fee, earns margin on bookings; Southern Africa is core focus, sample proposal covers Cape Town, Sabi Sand, Victoria Falls; page does not mention Hermanus or events; claims "inventory changes reflected automatically" in a structured record of safari travel — [magicsafari.com](https://magicsafari.com)
- Handbook positions it as "Luxury safari planning across Africa. Handpicked lodges, expert-led itineraries"; lists 10 countries incl. South Africa. Handbook sections: Company, People, How we work (incl. "AI & automation", "Tools we use"), Craft ("Our tech stack", "How we do design") — [magicsafari.com/handbook](https://magicsafari.com/handbook)
- AI & automation principles (paraphrased from page): (1) question manual work from first principles; (2) value more than cost cuts; (3) "own what you ship" — a human is accountable for any output sent under their name; (4) avoid "meat proxies" who relay AI output without reading/understanding/checking it; (5) manage agents like a trusted team member but verify ground truth yourself, go deep where errors are costly or hard to reverse; (6) understand before accelerating, avoid cargo-culting — [magicsafari.com/handbook/ai-and-automation](https://magicsafari.com/handbook/ai-and-automation) (URL was fetched successfully by guessed path; not linked from the index text I saw)

### Inferences
- Because agents send proposals under their own brand, a wrong or stale event fact becomes the agent's error in front of a luxury client; the feed needs source URLs, last-verified timestamps and an explicit confidence value so a human can verify before sending (matches "own what you ship" / "verify ground truth").
- Output should be machine-structured (fits "structured record", inventory-changes-reflected-automatically idea), so a changed event can propagate into saved trips/proposals.

### Gaps
- Did not read other handbook pages (Tools we use, How we prioritise, Our story); customer segment details (client age, budgets) are not published on pages read.

## 2. Planning timeline: what event info matters at booking vs refinement

### Takeaway
Luxury safari/South Africa trips are booked roughly 9-18 months out, with the most exclusive properties and peak/holiday periods needing the longest lead; so event info at booking time is mainly "is a major event likely to affect these dates and availability", and exact programme/ticket details matter later.

### Cited Findings
- Rhino Africa: most African safaris 9-12 months ahead; South Africa 9-12 months, Cape Town peak (Dec-Jan) hard to book at shorter notice; Botswana 12-18; drivers: specificity of dates/lodges, group size, small camp supply, peak seasons, headline events (the Migration), permits — [Rhino Africa blog, Jul 2026](https://blog.rhinoafrica.com/2026/07/23/how-far-in-advance-should-i-book-my-african-safari/)
- Another operator: 12-18 months for specific dates in SA peak season (June-Oct) and school holidays; 6-12 months if flexible; most exclusive properties fill fastest; last-minute openings occasionally appear — via search summary of operator sites (see [Rhino Africa 2025](https://blog.rhinoafrica.com/2025/07/22/why-africa-waits-for-no-one-why-you-should-book-your-safari-early/) and [Discover Africa](https://www.discoverafrica.com/blog/planning-an-african-safari-how-far-in-advance-should-you-book/) among results; exact wording not individually verified)
- Honeymoon guide: peak 12-18 months, shoulder 6-9 months, last-minute (<3 months) possible esp. green season / larger-capacity SA private reserves — [Africa Geographic](https://travel.africageographic.com/experiences/honeymoon-safaris/honeymoon-safari-booking-timeline)
- Hermanus Whale Festival 2026: 2-4 Oct 2026 (Fri-Sun) per several listings; fun run Sat 3 Oct 07:00 at Old Harbour; family walk Sun 4 Oct; conflicting/out-of-date dates exist (a travel article suggested 28 Sep-1 Oct "peak migration finale"; old post 30 Sep-2 Oct; a 2025 listing 3-5 Oct 2025) — [allevents.in](https://allevents.in/hermanus/hermanus-whale-festival-2026/200030153845900), [Carnifest](https://www.carnifest.com/hermanus-whale-festival-2026/); an earlier-found listing said 2026 dates were still "to be confirmed" ([sa-venues](https://www.sa-venues.com/events/westerncape/hermanus-whale-festival/)). The festival's own accommodation page shows "2026" but no dates — [hermanuswhalefestival.co.za](https://hermanuswhalefestival.co.za/accommodation-in-hermanus-travel/)
- Note today is 28 Nov 2026: the 2026 festival has passed; the planner-relevant edition is 2027, whose dates I did not find.

### Inferences
- Booking-time needs (9-18 months out): year-level/month-level "typical window" for recurring events, status (TBC / provisional / confirmed), whether the event historically drives accommodation scarcity or price spikes, and expected announcement date for confirmed dates. A feed should model "typical window (e.g. late Sep/early Oct)" separately from "confirmed dates".
- Refinement-time needs (0-6 months): confirmed dates and times, venue/precinct, ticket on-sale date and sell-out status, programme highlights, road-closure/traffic notes, cancellations/changes, what to book (restaurant/guide) and by when.
- A date-status lifecycle is needed because sources visibly conflict on dates (above): e.g. tentative > provisional > confirmed > changed > cancelled > past, each with source and verified-at.

### Gaps
- No source found on how agents treat "date TBC" events, ticket on-sale dates, or sell-outs in luxury safari planning; the Virtuoso/advisor search returned only generic "event access" marketing (no ticket-timing mechanics).
- Whale Festival 2027 dates not found.

## 3. Relevance vs risk: opportunity or hazard

### Takeaway
For luxury clients the same event can be either a feature (access, authenticity, food/wine/nature) or a hazard (crowds, price spikes, scarce rooms), so each event needs both an "opportunity" and a "disruption" assessment rather than one rating.

### Cited Findings
- Hermanus Whale Festival: a local accommodation guide claims the festival triples prices and advises booking a year ahead or skipping that week; cliff-facing rooms best booked ~3 months ahead (single unverified source); ~100,000 visitors over the weekend claimed by a promotional blog (approximate); staying a week or two outside the festival weekend may be cheaper — per search summaries of [pilotplans](https://www.pilotplans.com/blog/hermanus-whale-festival) and [sa-venues](https://www.sa-venues.com/events/westerncape/hermanus-whale-festival/) (figures not independently verified; treat as indicative only)
- Festival's own page: book accommodation early; cliff path for front-row whale viewing, town centre for restaurants/markets; options include luxury hotels, boutique guesthouses, self-catering; covers Kleinmond, Stanford, Gansbaai as alternatives; gives no price or crowd statements — [hermanuswhalefestival.co.za](https://hermanuswhalefestival.co.za/accommodation-in-hermanus-travel/)
- Whale season (southern right whales, Walker Bay): roughly June to late Nov/early Dec, calving Aug-Sep, peak sources differ (Aug-Oct, late Sep/early Oct, Sep-Nov); land-based viewing from shore, only 5 boat licences for whale interaction in Walker Bay; bay-view properties (e.g. Birkenhead House) promoted; weekends and school holidays fill quickly — [Getaway](https://www.getaway.co.za/?p=15444165), [Royal Portfolio](https://theroyalportfolio.com/blog/whales-of-hermanus), [Scott Dunn](https://www.scottdunn.com/us/south-africa/guides/whale-watching) (peak timing is contested across sources)
- Luxury advisors market "access" to high-demand events and VIP experiences (Grand Prix, Art Basel, etc.) as core value — [Virtuoso advisor profiles](https://www.virtuoso.com/travel/advisors/18048699/paul-balanoff), [TBO Academy](https://www.tboacademy.com/en/business-courses/luxury-travel-specialist/start-course), [Spear's](https://spearswms.com/luxury/travel/best-travel-advisers-luxury/)
- Rhino Africa lists "headline events" (e.g. the Migration) as demand drivers that lengthen lead times — [Rhino Africa](https://blog.rhinoafrica.com/2026/07/23/how-far-in-advance-should-i-book-my-african-safari/)

### Inferences (not directly sourced)
- Suggested relevance attributes: scale/crowd level (intimate vs mass), ticketing (free/public vs invite/limited), price tier, family-friendliness/age suitability, interest tags (food & wine, art, sport, nature/marine, music, community/heritage), setting (indoor/outdoor, weather exposure), exclusivity/quality signal (curated, producer-led, small-capacity), and a "travel-disruption" flag (road closures, parking, accommodation squeeze, price uplift, noise).
- Mass events (Whale Festival, Fun Run, markets with 10k+ attendance) likely score high on risk for a quiet-luxury client but can be an opportunity for families or those wanting atmosphere; the feed should expose attributes and let the planner decide, plus offer "avoid-dates" and "block-the-weekend" views.
- Whale-season natural phenomena (not events) should perhaps be a separate "seasonal context" layer with ranges, not dated events.

### Gaps
- No luxury-segment source found on crowd aversion thresholds or planners' own event exclusion criteria.
- Price-spike evidence for Hermanus is a single local blog claim; no hotel rate data located.

## 4. How planners consume this info today and which fields they need

### Takeaway
Planners work in itinerary tools (Wetu etc.) and trade channels (DMC contacts, tourism-board trade newsletters, trade shows); there is no evidence of a standard event-feed format, so a feed must slot into proposal/itinerary workflows and be simple to verify and cite.

### Cited Findings
- Wetu: itinerary builder with personal itineraries (client names/dates) and sample itineraries, stepwise build with accommodation and a Route Builder; Discovery itinerary output with interactive map and travel times; Theme Customiser for branding; TravelKey app for offline itinerary; contact manager; API noted on Capterra; account structure includes Showcase Solutions (supplier profiles/brochures) alongside Trip Solutions; Capterra rates it most used by travel designers, safari consultants and reservations specialists (4.8 from 18 reviews, small sample) — [Wetu help](https://wetu.helpscoutdocs.com/article/246-how-to-build-a-basic-itinerary-in-wetu), [Capterra](https://www.capterra.com/p/149603/Wetu), [Wetu operators](https://wetu.com/operators)
- South African Tourism trade comms: "Tourism Tuesdays" monthly newsletter (last Tuesday of month; was weekly), Partner Platform for uploading deals; Africa's Travel Indaba (Durban, May 2026; start date reported inconsistently 11 vs 15 May); WTM Africa in Cape Town; ILTM as a luxury-agent gatekeeping event — [SATSA](https://www.satsa.com/news/tourism-tuesdays-latest-updates-sat-2), [southafrica.net trade](https://www.southafrica.net/uk/en/trade), [Afar](https://www.afar.com/magazine/opening-the-doors-of-luxury-travel)
- Found no Tourism Update events calendar or DMC-specific events newsletter in search results.

### Inferences (proposed minimum fields, not sourced)
- Identity: stable event ID, series ID (recurring edition vs series), name, organiser.
- Time: start/end dates and times, timezone, status (tentative/provisional/confirmed/postponed/cancelled), "typical window" for unconfirmed editions, announcement-expected date, year/edition.
- Place: venue, area/neighbourhood, lat/long, distance/drive time from Hermanus centre and from Cape Town, indoor/outdoor, weather dependency.
- Access: ticket link, price band (not just exact price), on-sale date, capacity or scarcity signal, sold-out flag, booking lead-time hint (days), age restrictions/family-friendly, dress/accessibility.
- Luxury-fit: category/interest tags, scale/crowd band, exclusivity level, private-access/hosted-option available, suggested companions (nearby lodges/restaurants).
- Risk: traffic/road closure notes, accommodation pressure level, price-uplift note, backup alternatives.
- Provenance: source URL(s), first-seen, last-verified, confidence (e.g. confirmed-by-organiser vs aggregator-listed), who verified.
- Output formats likely useful: JSON/iCal plus short copy-ready blurb for proposals (Wetu-like itineraries are narrative/branded); a printable "what's on during your dates" view.

### Gaps
- No Wetu documentation found about event content, or whether Wetu/Tourplan ingest events at all; Tourplan not researched; Travel Weekly, Skift, Travel Agent Central coverage not found on this specific point.
- Magic Safari's own tooling for events not published.

## 5. Change over time: what planners need to know on revisit

### Takeaway
Planners revisit proposals months apart and need a "what changed since you last looked" view tied to specific dates and saved trips; the evidence base is thin, but conflicting dates across listings (found for the Whale Festival) show why.

### Cited Findings
- Date conflicts across public sources for the same event are real: 2026 festival dates appeared as 2-4 Oct (multiple listings), 28 Sep-1 Oct (one article), 30 Sep-2 Oct (older post), and 2026 dates marked TBC on one listing — [allevents.in](https://allevents.in/hermanus/hermanus-whale-festival-2026/200030153845900), [sa-venues](https://www.sa-venues.com/events/westerncape/hermanus-whale-festival/), [Xplorio](https://xplorio.com/hermanus/en/blog/community/97258/have-a-whale-of-a-time-in-hermanus)
- Magic Safari states inventory changes are reflected automatically in its structured record — [magicsafari.com](https://magicsafari.com)

### Inferences (unsourced design implications)
- Keep an append-only change log per event: field changed, old value, new value, timestamp, source; with change types such as dates-confirmed, date-moved, cancelled, ticket-on-sale-opened, sold-out, venue-changed, new-event-added, price-band-changed.
- Support a query like "changes since <date>" and per-trip watch: planner supplies travel dates + interests, feed returns only relevant changes (new events, status changes) in that window.
- Past editions kept as history so a planner can see "last year ran 3-5 Oct, announced in X month".
- Mark severity: material (affects dates/bookings) vs cosmetic.
- Avoid silent overwrites: show superseded values; flag when sources disagree rather than choosing one.

### Gaps
- No source on how planners are notified of changes today (email alerts, DMC calls); no data on notification preferences.
