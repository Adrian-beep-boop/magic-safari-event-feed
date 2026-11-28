# Hermanus Event Feed

A feed of what is on in Hermanus, South Africa (festivals, concerts, matches, markets, long-running shows and seasons like whale season) for travel planners and the agents that help them.

**Status:** design settled, build not started. Design: [docs/design.md](docs/design.md) · glossary: [CONTEXT.md](CONTEXT.md) · build plan: [docs/plan-draft.md](docs/plan-draft.md).

## Stack

Python 3.12, FastAPI, [uv](https://docs.astral.sh/uv/). Deployed on Railway. PRs reviewed by Greptile.

## Run locally

```bash
uv sync
uv run uvicorn event_feed.api.app:app --reload
curl localhost:8000/health
```

## Layout

| Path | What |
|---|---|
| `src/event_feed/` | Application code |
| `tests/` | Tests |
| `agents/` | Runbook prompts for the data-processing agents |
| `docs/` | Design, ADRs, build plan, UI style, research |
| `CONTEXT.md` | Domain glossary |
| `reports/`, `research_notes/` | Background domain research |
| `CLAUDE.md` | Directives for coding agents, including the PR review workflow |

## Notes

- Storage will be SQLite. On Railway that will need a volume, which is not set up yet.
