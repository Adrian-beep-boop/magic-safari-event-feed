# Hermanus Event Feed

A feed of what is on in Hermanus, South Africa (festivals, concerts, matches, markets, long-running shows and seasons like whale season) for travel planners and the agents that help them.

Design: [docs/design.md](docs/design.md) · glossary: [CONTEXT.md](CONTEXT.md) · build plan: [docs/plan-draft.md](docs/plan-draft.md).

## Live

https://api-production-49f98883.up.railway.app

| Path | What |
|---|---|
| `/` | Planner page: pick trip dates, tags and "changed since" |
| `/editions` | The same feed as JSON, for agents |
| `/events?q=` | Search events by name |
| `/docs` | OpenAPI document: every endpoint and field |

Reads are open. Writes need `Authorization: Bearer $EVENT_FEED_TOKEN`.

## Stack

Python 3.12, FastAPI, SQLite, [uv](https://docs.astral.sh/uv/). Deployed on Railway from `main`; infrastructure in `.railway/railway.py`. PRs reviewed by Greptile.

## Storage and secrets

- The database is one SQLite file at `DATABASE_PATH` (default `./data/feed.db`). On Railway it is `/data/feed.db`, on a volume mounted at `/data`, so it survives deploys.
- `EVENT_FEED_TOKEN` is the write token. On Railway it is a sealed variable. Locally keep it in `.env`, which git ignores. Never commit or print it. Without it the service refuses all writes.

## Run locally

```bash
uv sync
uv run uvicorn event_feed.api.app:app --reload
curl localhost:8000/health
```

Tests and lint: `uv run pytest` and `uv run ruff check . && uv run ruff format .`

## Run the agents

The agents are Claude Code runbooks. They write to whichever API `EVENT_FEED_URL` points at.

1. Put `EVENT_FEED_URL` and `EVENT_FEED_TOKEN` in `.env`.
2. Load it into the shell, then open Claude Code in the repo root:
   ```bash
   set -a; source .env; set +a; claude
   ```
3. Ask it to follow `agents/orchestrator.md`. It opens a run, calls the Haiku extractors in `.claude/agents/`, posts claims and reports the counts.

## Layout

| Path | What |
|---|---|
| `src/event_feed/` | Application code |
| `tests/` | Tests |
| `agents/` | Runbooks for the orchestrator, extractors, classifier and seed records |
| `.claude/agents/` | Sub-agent definitions (Haiku) that point at the runbooks |
| `docs/` | Design, ADRs, build plan, UI style, research |
| `CONTEXT.md` | Domain glossary |
| `reports/`, `research_notes/` | Background domain research |
| `CLAUDE.md` | Directives for coding agents, including the PR review workflow |
