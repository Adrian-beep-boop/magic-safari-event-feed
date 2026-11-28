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
