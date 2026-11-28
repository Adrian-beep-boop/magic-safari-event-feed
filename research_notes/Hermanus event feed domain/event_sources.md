# Event sources for Hermanus / Overstrand (as of 2026-11-28)

Method note: WebFetch returns a markdown-converted page via a small model, with scripts stripped. "No JSON-LD seen" therefore means "not visible in the extract", not "absent". Verify with curl and view-source before building. Several sites were unreachable or client-rendered (see Gaps).

## Which local websites have a maintained, current events listing?

### Takeaway
The best local source is the Overstrand Municipality / Whale Coast tourism content: a weekly "Tourism Diary" post plus a monthly events PDF, both published 25 Nov 2026. It is current but unstructured (prose, PDF, image). The Whale Coast events-calendar page was empty when fetched. Xplorio and AllEvents are aggregators with usable Hermanus listings and current December 2026 dates. hermanustourism.info and hermanus.co.za could not be verified.

### Cited Findings
- Overstrand's "Top Things to Do This Weekend" covers Wed 25 to Sun 29 Nov 2026 for Hermanus, Gansbaai, Stanford and Kleinmond. It is bullet text grouped by day, with name, time and venue. It excludes monthly and weekly recurring events. — [Overstrand](https://www.overstrand.gov.za/top-things-to-do-this-weekend/)
- That page links a "Tourism November 2026 Events" PDF (published 25 Nov 2026) and an annual calendar PDF (published 2 Feb 2026). The page has no explicit posting date. — [Overstrand](https://www.overstrand.gov.za/top-things-to-do-this-weekend/)
- whalecoast.info/events-calendar showed zero events and "No posts were found". It is WordPress. Its menu links "Overstrand Tourism Diary 25-29 Nov 2026" (an image), "November Events" (PDF), "Annual events" and "2026 Environmental Days" (PDFs). No iCal, RSS or JSON-LD was visible. — [Whale Coast](https://whalecoast.info/events-calendar)
- Whale Coast has published monthly calendar PDFs under /wp-content/uploads/ through at least Nov 2025. — [search result](https://whalecoast.info/wp-content/uploads/2022/06/November-Events-Calendar-2025.pdf)
- Xplorio "Events in Hermanus" lists events running into Dec 2026: Benguela Cove Parkrun (Saturdays 5, 12, 19, 26 Dec), Deli Dining at Dal-Italia (Fridays), Sandbaai Market (12 Dec 2026, 9 Jan, 13 Feb 2027) and Sandbaai Christmas Market (23 Dec). It shows no November events and has no last-updated stamp. It states no 2026 dates for the Whale Festival or Hawston Sea Festival. — [Xplorio](https://xplorio.com/hermanus/en/things-to-do/events)
- hermanus.co.za has an "Annual Events" page (not fetched). /events returned 404. — [search result](https://www.hermanus.co.za/what-to-do/annual-events)
- Recurring: Hermanus Country Market and Art in the Park on the first Sunday of the month, First Friday Artwalk, Saturday markets and parkruns (search-engine summary, not verified on primary pages). FynArts info is at hermanusfynarts.co.za (not fetched). — [search summary](https://www.capetownmagazine.com/hermanus-fynarts-festival)
- The Quicket organiser page "Everything HERMANUS Events" lists 1 upcoming event: "A Trip Down Memory Lane", Sat 12 Dec 2026 18:00, De Wet Hall, price not shown. — [Quicket](https://www.quicket.co.za/organisers/48134-everything-hermanus-events)

### Inferences
- The Overstrand weekly diary is the freshest official source. It needs LLM or regex extraction from prose, and a PDF parser for the monthly list.
- Whale Festival, FynArts and Country Market are better handled as seeded or recurring entries plus their own sites than as feeds.

### Gaps
- hermanustourism.info: ECONNREFUSED on two attempts, so unverified. hermanus.co.za /events was 404 and I did not find its live events URL.
- hermanusfynarts.co.za, Whale Festival 2026 dates, Country Market page and local news calendars (Hermanus Times, Whale Coast Gazette) were not fetched.
- The contents of the November 2026 PDF were not read, so its density is unknown.
- I did not check robots.txt or terms for any local site.

## Ticketing platforms: Hermanus listing counts, filtering, markup, feeds

### Takeaway
Ticketing platforms hold only a handful of Hermanus events at a time. Webtickets and Quicket pages are server-rendered per event. Neither showed JSON-LD in the extract. I could not verify Quicket's town search, and TicketBee, Howler, Computicket and Eventbrite were not verified. Treat ticketing as a supplement, not a core source.

### Cited Findings
- Quicket search (quicket.co.za/events/?q=Hermanus) returned only the page title, so results are client-rendered or not captured. A count is not verified. — [Quicket](https://www.quicket.co.za/events/?q=Hermanus)
- Quicket current Hermanus-area event pages found: Rosoberry Harvest Fest 2026 (Sat 28 Nov 2026 10:00-17:00, Hermanus River Farm on the R44 near Kleinmond, adults R200, kids R70, 500 cap). The page also shows "FREE OPTIONS / From FREE" text that conflicts with those prices. No JSON-LD seen. — [Quicket](https://www.quicket.co.za/events/395886-rosoberry-harvest-fest-2026/)
- Quicket past-event page (Hotel California Eagles tribute, 19 Dec 2025) shows date, time and full venue address, "Event has finished", no price and no JSON-LD seen. Old events stay online, so ingestion must filter by status and date. — [Quicket](https://www.quicket.co.za/events/326935-hotel-california-the-ulimate-eagles-tribute-at-hermanus-golf-club)
- Quicket robots.txt: about 150 per-bot `Disallow: /` entries, mostly old scrapers and SEO crawlers (Wget, Python-urllib, SemrushBot, PetalBot and others) and no `User-agent: *` rule. A default Python or Wget user-agent is explicitly disallowed. I summarised the file and did not read it verbatim. Terms of use were not checked. — [Quicket robots.txt](https://www.quicket.co.za/robots.txt)
- Webtickets: Hermanus Carols 2026 by Rotary, Tue 15 Dec 2026, gates 18:00, Attie Bishop Field, R70-R350, children 6 and under free. The page is server-rendered with category tags, venue, price range and organiser. No JSON-LD was visible. Webtickets is a national platform with no Hermanus filter verified. — [Webtickets](https://webtickets.co.za/Hermanusrotary)
- TicketBee: no Hermanus event surfaced. The ticketbee.co.za/events?search= URL returned 404. Unverified. — search and fetch
- Tixsa (tickets.tixsa.co.za) hosts Hermanus events such as Ibali Lethu oral history. These appear to be past or small events. — [Tixsa](https://tickets.tixsa.co.za/event/ibali-lethu-oral-history-of-hermanus-explore-experience-engage)
- Other platforms surfaced for Hermanus: Fever candlelight concerts and Bandsintown (Hermanus city page). Neither was fetched. — [Fever](https://feverup.com/en/hermanus-south-africa/candlelight-christmas-concerts), [Bandsintown](https://www.bandsintown.com/c/hermanus-south-africa)

### Inferences
- Quicket is the likely main ticketing source because many local events use it. Use the organiser pages or individual event URLs discovered elsewhere, not the search page, and test with a browser user-agent in a proper test.
- The robots.txt (blocks named scrapers, no wildcard rule) and the terms were not fully assessed. The legal risk is moderate and needs a quick terms check before production.

### Gaps
- No counts for Quicket, TicketBee, Howler, Computicket, Eventbrite or Webtickets by town. Howler, Computicket and Eventbrite were not queried at all (call budget).
- No confirmation of schema.org Event JSON-LD, iCal, RSS or a public API for any platform. A Quicket API exists for organisers (not checked).

## Aggregator: AllEvents.in

### Takeaway
AllEvents has the densest current Hermanus coverage: 25 listings on the "all" page on 28 Nov 2026, from 28 Nov 2026 to Feb 2027. It mixes ticketed events, markets and community events. It is an aggregator with data errors and unconfirmed ToS.

### Cited Findings
- allevents.in/hermanus/all listed 25 events (and said more were omitted), including: Secret Sunrise, Grotto Beach (28 Nov, 21 Dec); Rosoberry Harvest Fest (28 Nov); Alan Committie live at Whale Coast Mall (28 Nov 19:30); Creedence tribute at Hermanus Golf Club (4 Dec); Ubumnandi Summer Picnic (5-6 Dec); Hermanus Pride Party and Pride Fun Walk (5 Dec); Christmas Market at the Overstrand Learning Hub (10-11 Dec); Fleetwood Mac tribute (11 Dec); Hermanus Carols (15 Dec); Onrus Open (19 Dec); Jeremy Loops in Stanford (23 Dec); Retreat Yourself 2027 (25 Feb 2027). — [AllEvents](https://allevents.in/hermanus/all)
- Each entry has name, description, date with +02:00 offset, event URL, venue, image and category. Only one entry (Sandbaai Market, "Free") had a price. No JSON-LD was visible in the extract. — [AllEvents](https://allevents.in/hermanus/all)
- Data-quality problems seen: Sandbaai Market date range is wrong (Jan to Dec 2027); an art exhibition shows 12:00 am with a venue of just "Protea, Western Cape"; Pride Party has no time. — [AllEvents](https://allevents.in/hermanus/all)
- Search summaries also gave category pages /hermanus/theatre, /new-year and /kids. — [AllEvents](https://allevents.in/hermanus/theatre)

### Inferences
- Of everything checked, this is the best single source for coverage and for the town filter (/hermanus/ URL). Price data is weak, so enrich from the ticket page.
- The 25-event count includes nearby towns (Kleinmond, Stanford, Sandbaai, Onrus), which matches an Overstrand scope.

### Gaps
- AllEvents robots.txt and ToS were not checked. Aggregators often forbid scraping. Verify before use.

## Recommendation: 4-6 ranked sources and what would be missed

### Takeaway
Rank: (1) Overstrand tourism diary and monthly PDF, (2) AllEvents Hermanus, (3) Quicket, (4) Webtickets, (5) Xplorio events, (6) optional: seeded recurring events (markets, FynArts, Whale Festival, Country Market).

### Cited Findings
- 1. Overstrand weekly diary and PDF: official, current as of 25 Nov 2026, covers free community events and markets that ticketing misses. Prose and PDF, so it needs LLM extraction. Low legal risk (municipal public content). — [Overstrand](https://www.overstrand.gov.za/top-things-to-do-this-weekend/)
- 2. AllEvents /hermanus/: the widest coverage, 25 listings, structured fields, with data errors. ToS unchecked. — [AllEvents](https://allevents.in/hermanus/all)
- 3. Quicket (organiser pages and event pages): reliable date, venue and price on event pages. Run a robots and ToS check first. Discover URLs via AllEvents and organiser pages because search is client-rendered. — [Quicket](https://www.quicket.co.za/events/395886-rosoberry-harvest-fest-2026/)
- 4. Webtickets: server-rendered event pages (Carols example). Few Hermanus events. — [Webtickets](https://webtickets.co.za/Hermanusrotary)
- 5. Xplorio: local aggregator with a current December listing. Sparse (4 entries). — [Xplorio](https://xplorio.com/hermanus/en/things-to-do/events)

### Inferences
- A first version should use 1, 2, 3 and 5 for coverage, plus 4 opportunistically. Dedupe across sources by name, date and venue, since the same events (Carols, Rosoberry) appear on both AllEvents and the ticket platforms.
- Likely missed: events promoted only on Facebook or Instagram, church and school events, farm and wine-estate events, Howler or Eventbrite events (not checked), FynArts and Whale Festival 2026 details, and Kalfiefees.

### Gaps
- Not verified: hermanustourism.info (unreachable), hermanus.co.za listing, TicketBee, Howler, Computicket, Eventbrite, and any iCal, RSS or API for any source. Legal and ToS status is unchecked for all sources except the Quicket robots.txt.
