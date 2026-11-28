# Claims are append-only, in one table, marked superseded

Planners come back months later and ask "what changed since I last looked?", and they forward what they see under their own brand, so every date must trace to a source and a time. We store what sources say as **Claims** in a single table that is only ever inserted into: an unchanged re-sighting bumps `last_seen_at`, a changed one inserts a new row and stamps the old row's `superseded_at`. Current claims are `WHERE superseded_at IS NULL`; the history *is* the change log, so there is no separate change table, and no event or edition is ever stored twice.

## Considered options

- **Overwrite a single row per event.** Loses history and silently picks one source's dates. Rejected.
- **Current table + history table** (overwrite current, move the old row to history). Same information, simpler current read, but two tables with identical columns, a move on every change, and "changed since" has to query both. Rejected for more code, not for being wrong.
- **Store the status on the edition.** "Past" goes stale nightly without a scheduled job. Rejected; status is derived at read time.

## Consequences

- Rows grow with real changes, not with runs: about events × sources × (1 + changes).
- Nothing updates or deletes a claim's content through the API. A wrong claim is corrected by a newer claim from the same source.
