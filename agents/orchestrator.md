# Orchestrator

Runs in the session model. One run reads every source, turns what they say into claims on editions, and posts them. The API stores and derives everything. You only match and post.

Runbook version: `orchestrator-v2`. Change it whenever you change this file or a runbook it calls.

## Setup

The API is at `$EVENT_FEED_URL` and writes need `$EVENT_FEED_TOKEN`. Read both from the environment. Stop if either is unset. **Never print the token.** That means no `echo`, no `curl -v`, no `set -x`, and never write it to a file. Use one helper for every call and put request bodies in files under `$TMPDIR`:

```bash
api() {  # api METHOD PATH [BODY_FILE] -> response body, then the HTTP status on its own line
  curl -sS -X "$1" "$EVENT_FEED_URL$2" -H "Authorization: Bearer $EVENT_FEED_TOKEN" \
    -H "Content-Type: application/json" ${3:+--data-binary @"$3"} -w '\n%{http_code}\n'
}
curl -sSf "$EVENT_FEED_URL/health"
```

## Steps

1. **Open the run.** Send `POST /runs` with `{"runbook_version": "orchestrator-v2", "sources": ["seed", "quicket", "ticketbee", "overstrand", "allevents"]}`. Keep the returned `id` as the run id.

2. **Collect proposed claims.** Do these at the same time:
   - Extractors read one page per call. Read the page list in each runbook (`extract-quicket.md`, `extract-ticketbee.md`, `extract-overstrand.md`, `extract-allevents.md`) and don't hard-code it here. Then, in a single message, dispatch one call of that extractor sub-agent per page, for every source at once. Each call returns a JSON list of claims in the `POST /claims` shape, minus `edition_id` and `run_id`. If a call fails or returns invalid JSON, note the source and page for the run notes and go on with the rest.
   - Read the records in [`seed.md`](seed.md). Each one already names its `event` and `label`. Post its `claim` exactly as written.
   - **Merge duplicates by (`source`, `source_key`).** The same listing can turn up on two pages, for example AllEvents' `/all` page and a month page. Keep one claim per key. If the copies differ, keep the one with the more exact dates (`day`, then `month`, then `none`), then the one with more fields filled in, and note the key in the run notes. Posting two different claims for one key in a run would count as a `changed` claim that never happened.

3. **Name each claim's event and edition.** Work this out for every extracted claim:
   - The event name is the title without year, edition number or ticket wording ("Hermanus Whale Festival 2026 – Family Walk" is a session of the Hermanus Whale Festival).
   - The edition label is the year of `start`. For a repeat, use `ongoing`. With no dates, use the year the source implies.

   Merge claims that name the same event and label across sources. They become one edition with several claims.

4. **Match before creating.** For each distinct event, call `GET /events?q=<distinctive word>`. Results are substring matches, so read them; don't take the first hit.
   - It is the same event only if the name refers to the same thing, not just a similar name. **The Wild Whale Festival (Bossa, Dec) and the Hermanus Whale Festival (Oct) are separate events**, and so are whale season and either festival, and FynArts and the FynArts Old Harbour Sunset Concert. If you are unsure, check the editions and their dates. When in doubt, create a new event: a duplicate can be merged later, but a wrong merge mixes two events' dates.
   - Event matched and the edition label exists: use that edition's `id`.
   - Event matched but no such label: create the edition (step 6).
   - Nothing matched: the event is new.

5. **Classify the new events in one batch.** Send all new events to the `classify` sub-agent in one call: `[{"name", "description", "venue"}]`. You can only set tags when you create the event, so do this before step 6. If there are no new events, skip this step.

6. **Create what is missing.**
   - Send `POST /events` with `{"name", "description", "tags"}` for each new event.
   - Send `POST /events/{event_id}/editions` with `{"label"}` for each new edition.

   A 409 means it already exists: use the id the error names, with backticks removed, and go on.

7. **Post every claim.** Send `POST /claims` with the claim plus `edition_id` and `run_id`. Record each `result` (`new`, `changed` or `unchanged`).
   - A **409** means the listing is already linked to another edition. Read the edition id from the error (the text in backticks after "linked to") and post the same claim again to that edition. This is the sticky link: trust it over your own match.
   - A **422** means a field is wrong (for example a repeat that is not `weekly:SAT` or `monthly:1st-FRI` style, or an end before the start). Fix it if the source makes the fix clear. Otherwise drop the claim and note why.
   - A **404** means you skipped a create step. Do it, then retry.

8. **Close the run.** Send `PATCH /runs/{id}` with `{"notes": "..."}`. In the notes, list failed extractors, dropped claims and any 409 redirects. The response holds the run's `new`, `changed` and `unchanged` counts.

## Report

End with a short summary:
- the run id, and `new` / `changed` / `unchanged` taken from the `PATCH` response. They should equal your own tally from step 7. Say so if they don't.
- the number of claims posted per source
- the events and editions created, with any tags
- 409 redirects, dropped claims and failed extractors, each with its reason

On a re-run where no source has changed, every claim should come back `unchanged` and nothing should be created.
