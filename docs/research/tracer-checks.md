# Tracer checks (hand-run, 2026-11-28)

Quick curl checks to verify research-agent claims. The fetch tool used by agents strips `<script>` tags, so "no JSON-LD seen" was unverified.

| Source | URL | HTTP | schema.org Event JSON-LD? | Finding |
|---|---|---|---|---|
| Quicket search | `quicket.co.za/events/?q=Hermanus` | 200 | **Yes — 20 `Event` objects** (name, startDate UTC, location.name, addressLocality) | **But the `q=Hermanus` filter is ignored server-side**: all 20 are national (Johannesburg, Gqeberha, Bela-Bela…), zero in Hermanus. Structured ≠ relevant. Need a location-filtered endpoint or per-event pages, and must filter on `addressLocality`/geo ourselves. Also returns stale events (2023, 2025 startDates). |
| AllEvents.in | `allevents.in/hermanus/all` | 200 | No Event JSON-LD — only `FAQPage` + `BreadcrumbList` | FAQ answer text lists events in prose; otherwise HTML parse / LLM extraction. |
| Webtickets | `webtickets.co.za/Hermanusrotary` | 200 | None | HTML parse / LLM extraction. |

## Implications
- A "structured source" still needs a relevance filter (locality / distance from Hermanus) and a date filter (drop past events).
- Don't trust a source's own search filter — verify results against the target location.
- Remaining check: Quicket location filter (lat/lng or city slug) and individual event pages for JSON-LD.

## Pricing check (platform.claude.com/docs/en/about-claude/pricing, fetched 2026-11-28)
- Haiku 5.5: **$0.10 in / $0.50 out per MTok** for prompts ≤100k tokens — confirmed. **Prompts >100k tokens jump 5x** ($0.50 / $2.50). Keep each extraction request under 100k tokens (one page per call).
- Batch: Haiku 5.5 $0.05 / $0.25. Sonnet 5.5: $2 / $10.
- Agent claim verified. Jev (TypeSafe AI) pricing from typesafe.ai only — not independently checked.

## Correction (user-supplied URLs, verified 2026-11-28)
- **Quicket `?search=` works, `?q=` doesn't.** `quicket.co.za/events/south-africa?search=%20hermanus` → 20 Event JSON-LD objects, **all Overstrand** (Hermanus, Onrusrivier, Bot River): Pride Market 5 Dec, Hidden Gems Wine Festival 20 Dec, Sonnet Nationals 26–29 Dec, BizNews Conference 8–12 Mar 2027, etc. Exactly 20 → likely paginated; check for more pages.
- **TicketBee event pages carry Event JSON-LD.** `ticketbee.co.za/events/198799159153659904` → "Wild Whale Festival 2026", Bossa Hermanus, 28 Dec 2026–1 Jan 2027, addressLocality Hermanus. The earlier "nothing on TicketBee" was wrong — the agent's search URL 404'd, not the platform. Discovery route still open (sitemap.xml is allowed by robots).
- Note: "Wild Whale Festival" (Bossa, Dec) ≠ "Hermanus Whale Festival" (Oct). Good dedupe test case: similar names must NOT merge.

## Quicket and TicketBee extractors (2026-11-28)

### Source facts
- Quicket `?search=%20hermanus` listed 20 events, `&page=2` 7, `&page=3` none. Each page holds one JSON-LD block: an array of `Event` objects. Three of the 27 are false matches (Berea, Knysna, Cape Town "Muneeb Hermans"), all on page 2.
- Quicket's `rel="next"` link (`/events/south-africa/2/`) drops the search term; `&page=2` keeps it.
- **JSON-LD times are UTC; the pages show South African time (+2).** Sonnet Nationals is `2026-12-26T22:00Z` to `29T22:00Z`, which the page shows as 27 Dec 00:00 to 30 Dec 00:00 ("27 - 30 December" in its description). **Check 1 in `design.md` says 26–29 Dec: those are the UTC dates.** Date rule (settled 2026-11-28): convert to Africa/Johannesburg; a 00:00 local time is a date-only entry, so take its date as given and never subtract a day. Both extractors were rerun on Haiku after the rule was written in: same 25 claims.
- Quicket spells towns several ways: `Onrus` and `Onrusrivier`; `Sand Bay` for Sandbaai.
- The TicketBee sitemap listed 4 event pages, 1 in the Overstrand. The others are in Nature's Valley (2) and Stellenbosch (1). Each page has an `Organization` block as well as the `Event`.

### Extractor runs
Each ran alone on Haiku: `claude -p --agent extract-<source>` from the repo root (a session already open does not pick up new agent definitions).

| Extractor | Claims | Haiku cost |
|---|---|---|
| `extract-quicket` | 24 (18 Hermanus, 2 Onrus, 1 each Sandbaai, Stanford, Kleinmond, Bot River) | $0.009 |
| `extract-ticketbee` | 1 | $0.004 |

- The first version had Haiku paste the Python script into the shell. Both runs failed: Claude Code's permission check refused the command, and the TicketBee run also tried loops and rewrites. The runbooks now pipe the script out of their own file with `sed`.
- Headless runs need `sed`, `python3 -I -`, and for TicketBee `curl` and `grep`, allowed for Bash.
- Both outputs validated against `ClaimIn` (with placeholder `edition_id` and `run_id`) in a one-off script, and matched the script's own output field for field, so Haiku altered nothing.

### Hand checks against the live pages
- **Quicket, all 24 claims:** compared start and end dates and venue with the visible text of each event page (not its JSON-LD). All matched. Town comes from the listing's `addressLocality`; the pages' visible text was not used to confirm it. Examples: Hidden Gems Wine Festival, 20 Dec, Bartho Eksteen Wine Estate; Sonnet Nationals, 27–30 Dec, Hermanus Yacht Cub (source's spelling); BizNews Conference, 8–12 Mar 2027, Hermanus Municipal Auditorium.
- **TicketBee, its only Overstrand event:** Wild Whale Festival 2026, Bossa Hermanus, starts 28 Dec 19:00, "28 December – 1 January"; the last night runs 31 Dec to 02:00. Claim: 28 Dec to 1 Jan. Matched.
- Not exercised by today's data: merging once-per-day listings, cancelled or postponed events, and past listings (none were listed).

### Events checked (all matched)
Start | End | Town | Title | URL

```
2026-11-28 | 2026-11-29 | Hermanus | Grip Gymnastics and Dance Concert 2026 | https://www.quicket.co.za/events/380987-grip-gymnastics-and-dance-concert-2026/
2026-12-03 |  | Hermanus | JINGLE BELL ROCK with The Family Band at Hermanus Golf Club | https://www.quicket.co.za/events/371790-jingle-bell-rock-with-the-family-band-at-hermanus-golf-club/
2026-12-04 |  | Hermanus | Creedence - A Clearwater Revival at Hermanus Golf Club 4 Decemeber 2026 | https://www.quicket.co.za/events/370308-creedence-a-clearwater-revival-at-hermanus-golf-club-4-decemeber-2026/
2026-12-05 |  | Hermanus | Hermanus Pride Market - Saturday 5 December at Only Specials Lifestyle Hub | https://www.quicket.co.za/events/401497-hermanus-pride-market-saturday-5-december-at-only-specials-lifestyle-hub/
2026-12-05 |  | Hermanus | Hermanus Pride Party | https://www.quicket.co.za/events/406758-hermanus-pride-party/
2026-12-05 |  | Hermanus | Nádine live in Hermanus | https://www.quicket.co.za/events/400158-ndine-live-in-hermanus/
2026-12-06 |  | Hermanus | Joshua na die Reen | https://www.quicket.co.za/events/362915-joshua-na-die-reen/
2026-12-07 |  | Hermanus | Mount Pleasant Primary Pop-Up Cinema | https://www.quicket.co.za/events/408123-mount-pleasant-primary-pop-up-cinema/
2026-12-11 |  | Hermanus | Rumours of Fleetwood Mac Tribute at Hermanus Golf Club 11 Dec 2026 | https://www.quicket.co.za/events/370243-rumours-of-fleetwood-mac-tribute-at-hermanus-golf-club-11-dec-2026/
2026-12-12 |  | Onrus | The Festive Pop-Up Series: Onrus (NG Kerk/Dutch Reformed Church Onrusrivier) | https://www.quicket.co.za/events/409458-the-festive-pop-up-series-onrus-ng-kerkdutch-reformed-church-onrusrivier/
2026-12-19 | 2026-12-30 | Bot River | Sip & Solve: Blind Wine & Whisky Tasting | https://www.quicket.co.za/events/408111-sip-solve-blind-wine-whisky-tasting/
2026-12-20 |  | Hermanus | Hidden Gems Wine Festival | https://www.quicket.co.za/events/401916-hidden-gems-wine-festival/
2026-12-20 |  | Hermanus | Somos | https://www.quicket.co.za/events/401463-somos/
2026-12-21 |  | Hermanus | Hermanus | Solstice | Secret Sunset | https://www.quicket.co.za/events/403226-hermanus-solstice-secret-sunset/
2026-12-22 |  | Hermanus | The Gecko , Hermanus | https://www.quicket.co.za/events/408974-the-gecko-hermanus/
2026-12-26 |  | Hermanus | Jambo Core Throwdown 2.0 | https://www.quicket.co.za/events/398964-jambo-core-throwdown-20/
2026-12-27 | 2026-12-30 | Hermanus | Sonnet Nationals 2026 | https://www.quicket.co.za/events/407768-sonnet-nationals-2026/
2027-01-09 |  | Hermanus | Andrew Young Live @ Benguela Cove | https://www.quicket.co.za/events/389570-andrew-young-live-benguela-cove/
2027-02-18 |  | Hermanus | Andrew Young Live @ Hermanus Golf Club | https://www.quicket.co.za/events/408245-andrew-young-live-hermanus-golf-club/
2027-03-08 | 2027-03-12 | Hermanus | BNC#10 - The 2027 BizNews Conference in Hermanus | https://www.quicket.co.za/events/405764-bnc10-the-2027-biznews-conference-in-hermanus/
2026-11-28 |  | Kleinmond | Rosoberry Harvest Fest 2026 | https://www.quicket.co.za/events/395886-rosoberry-harvest-fest-2026/
2026-12-12 |  | Onrus | A TRIP DOWN MEMORY LANE | https://www.quicket.co.za/events/407660-a-trip-down-memory-lane/
2026-12-21 |  | Stanford | Watershed LIVE at Stanford Hills | https://www.quicket.co.za/events/406446-watershed-live-at-stanford-hills/
2026-12-28 |  | Sandbaai | Qden Blaauw piano recital | https://www.quicket.co.za/events/408812-qden-blaauw-piano-recital/
2026-12-28 | 2027-01-01 | Hermanus | Wild Whale Festival 2026 | https://ticketbee.co.za/events/198799159153659904
```
