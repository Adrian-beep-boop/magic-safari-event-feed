# Hermanus Event Feed: agent directives

This is an event feed for the Overstrand (Hermanus), South Africa. Travel planners and their agents use it to see what is on while a traveller is there. Agents read sources and write **Claims** through the API, and the API derives what planners see.

## Read before working

- [`CONTEXT.md`](CONTEXT.md) is the glossary. Use its terms (Event, Edition, Claim, Source, Status, Change, Run) in code, API fields and docs.
- [`docs/design.md`](docs/design.md) is the design: data model, derivation rules, API, agents and checks. Read it before touching the model, the API or `agents/`. If code and design disagree, fix one of them in the same change.
- [`docs/adr/`](docs/adr/) records the hard-to-reverse decisions. To reverse one, write a new ADR.
- [`docs/plan-draft.md`](docs/plan-draft.md) is the build plan, step by step.
- [`docs/ui-style.md`](docs/ui-style.md) is the MagicSafari look. Read it before touching the planner page.
- `reports/`, `research_notes/` and `docs/research/` are background research. They are read-only inputs.

## Principles

- **Small surface area.** Add a dependency, table, endpoint or abstraction only when the current step needs it.
- **Tracer check** every claim about an external source against the real source before code depends on it. Record the result in `docs/research/tracer-checks.md`.
- **Claims are append-only.** Status, shown dates and "changed since" are derived at read time.
- **Agents work through the API only.** The service makes no outbound requests.
- Simple beats complicated, less code is a good thing here

## Commands

```bash
uv sync                     # install
uv run uvicorn event_feed.api.app:app --reload   # run locally
uv run pytest               # tests
uv run ruff check . && uv run ruff format .     # lint + format
```

## Deployment

Railway deploys `main` automatically. The infrastructure is defined in code in `.railway/railway.py`. Preview changes with `uv run railway config plan` and apply them with `uv run railway config apply`. The service must bind `$PORT` and serve `/health`. Deploy from `main` only.

## Pull requests and Greptile review: one review per PR

Greptile reviews cost credits and there are very few left. Each PR gets **exactly one** automatic review, when it is opened. The config is in `.greptile/config.json` (`autoReview: ["open"]`, `effort: "base"`). Change that file only when the user asks.

1. Finish the work on a branch first, with tests and ruff passing locally. Then open the PR **as ready for review, not as a draft**, with `gh pr create`.
2. The single review happens on open. Leave the PR as it was opened from then on. That means never:
   - writing `@greptile` or `@greptileai` anywhere (PR body, comments, replies, commit messages);
   - closing and reopening the PR, converting it to draft and back, or adding review-trigger labels;
   - opening a throwaway or duplicate PR.
3. Wait for the Greptile review to land, then read all of it:
   ```bash
   gh pr view <n> --comments
   gh api repos/{owner}/{repo}/pulls/<n>/reviews
   gh api repos/{owner}/{repo}/pulls/<n>/comments
   ```
4. **Apply the fixes yourself.** Fix each valid finding. For each finding you reject, say why. Push the fixes to the same branch; pushes don't trigger a new review. Reply to each review comment saying what was done, without tagging the bot.
5. Summarise for the user what Greptile found, what you fixed, what you rejected and why. The user merges.

## Git

- Branch from `main`. Push to `main` only when the user says so.
- Never commit the homework brief PDF, `.env` or `.claude/settings.local.json`.
