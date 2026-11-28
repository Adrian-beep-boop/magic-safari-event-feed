# Hermanus Event Feed — agent directives

An event feed for Hermanus, South Africa, used by travel planners and their agents to see what is on while a traveller is there. Design is **not decided yet**: read `docs/plan-draft.md` before proposing anything.

## Layout

- `src/event_feed/` — the Python package. `api/app.py` is the FastAPI app (only `/health` today).
- `tests/` — pytest.
- `agents/` — runbook prompts for the agents that process data through the API (empty for now).
- `docs/` — plan and design write-ups; `docs/research/` holds verified research and tracer checks.
- `reports/`, `research_notes/` — background domain research. Read-only inputs.

## Commands

```bash
uv sync                     # install
uv run uvicorn event_feed.api.app:app --reload   # run locally
uv run pytest               # tests
uv run ruff check . && uv run ruff format .     # lint + format
```

## Principles

- Simplicity and small surface area beat completeness. Don't add a dependency, table, endpoint or abstraction the current step does not need.
- Every claim about an external source must be checked against the real source (tracer check) before code depends on it.
- Agents work through the API only, never directly on the database.

## Deployment

Railway deploys `main` automatically (Infrastructure as Code in `.railway/railway.py`; preview with `uv run railway config plan`, apply with `uv run railway config apply`. The service must bind `$PORT` and serve `/health`). Don't deploy from a feature branch.

## Pull requests and Greptile review — one review per PR

Greptile reviews cost credits and there are very few left. Each PR gets **exactly one** automatic review, when it is opened. Config is in `.greptile/config.json` (`autoReview: ["open"]`, `effort: "base"`). Do not change that file without the user asking.

1. Finish the work on a branch first: tests and ruff pass locally. Then open the PR **as ready for review, not draft**, with `gh pr create`.
2. **Never trigger another review.** That means never:
   - write `@greptile` or `@greptileai` anywhere (PR body, comments, replies, commit messages);
   - close and reopen the PR, convert it to draft and back, or add review-trigger labels;
   - open a throwaway or duplicate PR.
3. Wait for the Greptile review to land, then read all of it:
   ```bash
   gh pr view <n> --comments
   gh api repos/{owner}/{repo}/pulls/<n>/reviews
   gh api repos/{owner}/{repo}/pulls/<n>/comments
   ```
4. **Apply the fixes yourself.** For each finding: fix it if it's valid; if not, say why. Push the fixes to the same branch (pushes don't trigger a new review). Reply to each review comment saying what was done, without tagging the bot.
5. Summarise for the user: what Greptile found, what you fixed, what you rejected and why. The user merges.

## Git

- Branch from `main`; never push to `main` directly unless the user says so.
- Never commit the homework brief PDF, `.env`, or `.claude/settings.local.json`.
