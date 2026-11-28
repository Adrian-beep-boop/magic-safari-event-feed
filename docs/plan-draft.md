# Build plan

You are building the Hermanus Event Feed from a settled design. Your job is the build, not the design: [`docs/design.md`](design.md) is the spec, [`CONTEXT.md`](../CONTEXT.md) is the vocabulary, and [`docs/adr/`](adr/) holds the decisions you build on. Keep it simple: less code is better. When the spec is silent or wrong, stop and ask the user. Record the answer in `design.md` before writing code that depends on it.

The work is three PRs, ordered by risk. Each PR gets one Greptile review, so finish each PR completely before opening it (see `CLAUDE.md`). Build test-first: each step's completion criterion is a test or check that goes **green**.

## PR 1: core API (highest risk: the derivation rules)

1. **Derivation rules.** Put them in `src/event_feed/derive.py`, with no database and no FastAPI, behind one public function (see Code layout in `design.md`). It covers:
   - winning claim
   - status (`estimated`, `announced`, `confirmed`, `cancelled`)
   - overlap with a window, including the window defaults and dateless editions
   - repeat expansion (`weekly:SAT`, `monthly:1st-FRI`)

   *Done when* unit tests cover every rule under "Derivation rules" in `design.md`, plus checks 3, 6, 7, 9 and 10 and the whale-season exclusion from check 1, all built from in-memory claims, and all are green.
2. **Schema and storage.** `src/event_feed/db.py` uses stdlib `sqlite3`. It holds the four tables from `design.md`, the indexes listed under Scale (including the unique Current claim index), and a `DATABASE_PATH` env var (default `./data/feed.db`). *Done when* a fresh database is created on startup and a test round-trips one row through each table.
3. **Write endpoints.**
   - `POST /runs`, `PATCH /runs/{id}`
   - `POST /events`, `POST /events/{id}/editions`
   - `POST /claims`, implementing the four cases under "Writing a claim" in `db.py`

   All of them are behind `EVENT_FEED_TOKEN`. *Done when* API tests show:
   - an identical claim is unchanged and leaves the row count the same
   - a changed claim supersedes the old one
   - a `(source, source_key)` linked to a different edition returns 409 with an error naming that edition, and two claims from one list page both post (check 8)
   - a missing token returns 401
   - run counts match
4. **Read endpoints.** `GET /editions?from&to&tags&changed_since` and `GET /events?q=`. `GET /editions` goes through the one feed query function in `app.py` and returns a single list. *Done when* API tests reproduce checks 1–4, 6, 7, 9 and 10 from `design.md` using seeded fixtures, and `/docs` shows every endpoint with field descriptions an agent can act on.

Open PR 1 once `uv run pytest` and ruff are green.

## PR 2: planner page and deploy

5. **Planner page** at `GET /`. It is one server-rendered HTML response built on the same query as `GET /editions`, with:
   - trip dates, tags and "changed since" filters
   - a status badge on each row
   - a source link, a ticket link, and the last-checked time

   Follow [`ui-style.md`](ui-style.md). *Done when* you have viewed the page in the browser pane against magicsafari.com at desktop and phone width, and a test asserts that the page lists the check-1 editions.
6. **Railway.** Add a volume mounted at `/data` and set `DATABASE_PATH=/data/feed.db` and `EVENT_FEED_TOKEN` in `.railway/railway.py`. Preview with `uv run railway config plan` and show the user the plan before applying. *Done when* `/health` and `/` respond on the Railway URL after the user merges.

## PR 3: agents and the first real runs

7. **Runbooks** in `agents/`, as specified in the Agents section of `design.md`:
   - `orchestrator.md`
   - `extract-quicket.md`, `extract-ticketbee.md`, `extract-overstrand.md`, `extract-allevents.md`
   - `classify.md`
   - `seed.md`

   Add thin sub-agent definitions in `.claude/agents/` that pin the extractors and classifier to Haiku and point to their runbooks. Each extractor returns proposed claims as JSON in exactly the `POST /claims` shape, minus `edition_id` and `run_id`. *Done when* each extractor, run alone, returns valid JSON for its source, and you have checked its output by hand against the live page for at least three events.
8. **Run 1** against the deployed API. *Done when* checks 1, 2 and 5 hold on real data. Write down any listing that is wrong and why.
9. **Run 2**, with no runbook changes. *Done when* check 4 holds on real data: no new claim rows, and every claim is counted as unchanged.
10. **Write-up.** Update `design.md`:
    - the runs' actual numbers (new, changed and unchanged counts, events per source)
    - what went wrong and what you changed
    - the measured cost of a run

    *Done when* a reader new to the project could explain the system from `design.md` alone.

## Known facts from tracer checks

Use these rather than re-deriving them (details in `design.md` and `research/tracer-checks.md`):
- Quicket filters on `search=`, not `q=`. Page 2 has false matches, so the extractor must filter on `addressLocality`.
- The TicketBee sitemap lists about 4 events, 1 of them in Hermanus. Its search URL returns 404.
- Overstrand fails with curl. Fetch it with the agent's web tool.
- AllEvents has no JSON-LD.
- The traps extractors must handle (once-per-day listings, missing years, stale listings) are listed under Agents in `design.md`.
