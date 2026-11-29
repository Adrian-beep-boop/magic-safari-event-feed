import json
import os
import re
import secrets
import sqlite3
import unicodedata
from collections import defaultdict
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager, closing
from datetime import UTC, date, datetime, time, timedelta, timezone
from typing import Annotated, Literal, Self, get_args

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Response
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, model_validator

from event_feed import db
from event_feed.api import page
from event_feed.derive import ORDINALS, SOURCE_RANKS, WEEKDAYS, derive_edition, sort_key


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    db.init_db()
    yield


app = FastAPI(title="Hermanus Event Feed", version="0.1.0", lifespan=lifespan)


# Microseconds, so a changed_since cursor never lands in the same tick as a write.
TIMESTAMP = "%Y-%m-%dT%H:%M:%S.%fZ"


def now() -> str:
    """The server clock, as a UTC timestamp. Tests patch this."""
    return datetime.now(UTC).strftime(TIMESTAMP)


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if not slug:
        raise HTTPException(422, f"{text!r} has no letters or digits to make an id from")
    return slug


_bearer = HTTPBearer(auto_error=False)


def require_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> None:
    """Writes need `Authorization: Bearer $EVENT_FEED_TOKEN`. Unset token: refuse all writes."""
    token = os.environ.get("EVENT_FEED_TOKEN")
    if (
        not token
        or credentials is None
        or not secrets.compare_digest(credentials.credentials.encode(), token.encode())
    ):
        raise HTTPException(401, "send Authorization: Bearer <EVENT_FEED_TOKEN> to write")


writes = APIRouter(dependencies=[Depends(require_token)])


# Models

Source = Literal[tuple(SOURCE_RANKS)]
Tag = Literal["family", "food & wine", "arts", "sport", "nature", "music"]
REPEAT_PATTERN = (
    rf"^(weekly:({'|'.join(WEEKDAYS)})|monthly:({'|'.join(ORDINALS)})-({'|'.join(WEEKDAYS)}))$"
)


class RunIn(BaseModel):
    runbook_version: str = Field(description="Version of the runbook this run follows.")
    sources: list[Source] = Field(default=[], description="Source ids this run will read.")
    notes: str | None = Field(default=None, description="Free-text notes about the run.")


class RunClose(BaseModel):
    notes: str | None = Field(
        default=None, description="Notes on how the run went. Replaces earlier notes if given."
    )


class RunOut(BaseModel):
    id: int = Field(description="Run id. Send it as `run_id` with every claim of this run.")
    started_at: str = Field(description="When the run was opened (UTC).")
    finished_at: str | None = Field(description="Null until the run is closed.")
    runbook_version: str = Field(description="Runbook version the run follows.")
    sources: list[str] = Field(description="Source ids the run reads.")
    notes: str | None = Field(description="Free-text notes, or null.")
    new: int = Field(description="Claims this run posted that were new.")
    changed: int = Field(description="Claims this run posted that superseded an earlier one.")
    unchanged: int = Field(description="Claims this run posted that matched the current one.")


class EventIn(BaseModel):
    name: str = Field(
        description="Event name, without year. The event id is its slug: 'FynArts' -> 'fynarts'. "
        "Search `GET /events?q=` first; create only if nothing matches."
    )
    description: str | None = Field(default=None, description="One or two sentences.")
    tags: list[Tag] = Field(default=[], description="Tags from the fixed set.")


class EventOut(BaseModel):
    id: str = Field(description="Event id. Create its editions under it.")
    name: str = Field(description="Event name, without year.")
    description: str | None = Field(description="One or two sentences, or null.")
    tags: list[str] = Field(description="The event's tags.")
    created_at: str = Field(description="When the event was created (UTC).")


class EditionIn(BaseModel):
    label: str = Field(
        description="Which occurrence, usually the year: '2027'. The edition id is "
        "`{event_id}-{slug of label}`: 'fynarts-2027'. An open-ended event (a weekly "
        "market) has one edition, e.g. label 'ongoing'."
    )


class EditionOut(BaseModel):
    id: str = Field(description="Edition id. Send it as `edition_id` with claims.")
    event_id: str = Field(description="The event this is an edition of.")
    label: str = Field(description="Which occurrence, usually the year.")
    created_at: str = Field(description="When the edition was created (UTC).")


class ClaimIn(BaseModel):
    edition_id: str = Field(description="The edition this claim is about.")
    run_id: int = Field(description="The open run posting this claim.")
    source: Source = Field(description="Where the claim was read.")
    source_key: str = Field(
        description="Identifies the listing within its source: the event page URL, or for "
        "list pages (Overstrand diary/PDF, seed) the page URL plus the normalised title. "
        "Once linked to an edition, a listing stays linked to it."
    )
    source_url: str | None = Field(default=None, description="Page the claim was read from.")
    ticket_url: str | None = Field(default=None, description="Where to buy tickets.")
    title: str = Field(description="The listing's title, as the source gives it.")
    venue: str | None = Field(default=None, description="Venue name.")
    town: str | None = Field(default=None, description="Overstrand town, e.g. 'Hermanus'.")
    start: date | None = Field(
        default=None,
        description="First day. For month precision, the 1st of the first month. "
        "Null only when precision is 'none'.",
    )
    end: date | None = Field(
        default=None,
        description="Last day. For month precision, the last day of the last month. "
        "Null means start day only, or open-ended for a repeat.",
    )
    precision: Literal["day", "month", "none"] = Field(
        description="'day', 'month' (e.g. whale season Jun-Nov), or 'none' if no dates are known."
    )
    repeat: Annotated[str, Field(pattern=REPEAT_PATTERN)] | None = Field(
        default=None,
        description="'weekly:SAT' or 'monthly:1st-FRI' (1st-4th, MON-SUN), bounded by "
        "start and end. Needs a start.",
    )
    when_text: str | None = Field(default=None, description="The source's own date wording.")
    estimated: bool = Field(
        default=False,
        description="True if based only on earlier years: nothing announced for this edition.",
    )
    cancelled: bool = Field(default=False, description="True if the source says it is off.")

    @model_validator(mode="after")
    def check_when(self) -> Self:
        if self.precision == "none":
            if self.start or self.end or self.repeat:
                raise ValueError("precision 'none' takes no start, end or repeat")
        elif self.start is None:
            raise ValueError(f"precision '{self.precision}' needs a start")
        if self.start and self.end and self.end < self.start:
            raise ValueError("end is before start")
        return self


class ClaimOut(BaseModel):
    result: Literal["new", "changed", "unchanged"] = Field(
        description="'new': first claim from this listing for the edition. 'changed': it "
        "differs from the listing's last claim, which is now superseded. 'unchanged': "
        "identical, only last-seen time and run updated."
    )
    claim_id: int = Field(description="The current claim's id.")
    edition_id: str = Field(description="The edition the claim is about.")


class CurrentClaim(BaseModel):
    edition_id: str = Field(description="Edition the listing is linked to. Post to it again.")
    source_key: str = Field(description="Identifies the listing. Reuse it exactly when posting.")
    source_url: str | None = Field(description="Page the claim was read from.")
    ticket_url: str | None = Field(description="Where to buy tickets.")
    title: str = Field(description="The listing's title, as posted.")
    venue: str | None = Field(description="Venue name.")
    town: str | None = Field(description="Overstrand town.")
    start: str | None = Field(description="First day. Null when precision is 'none'.")
    end: str | None = Field(
        description="Last day. Null means start day only, or open-ended for a repeat."
    )
    precision: str = Field(description="'day', 'month' or 'none'.")
    repeat: str | None = Field(description="'weekly:SAT' or 'monthly:1st-FRI', or null.")
    when_text: str | None = Field(description="The source's own date wording.")
    estimated: bool = Field(description="True if based only on earlier years.")
    cancelled: bool = Field(description="True if the source says it is off.")
    last_seen_at: str = Field(description="When this claim was last seen (UTC).")


class When(BaseModel):
    start: str | None = Field(
        description="First day (YYYY-MM-DD). For month precision, the 1st of the first month. "
        "Null when precision is 'none'."
    )
    end: str | None = Field(
        description="Last day. Null means start day only, or open-ended for a repeat."
    )
    precision: str = Field(description="'day', 'month', or 'none' (no dates known yet).")
    repeat: str | None = Field(description="'weekly:SAT' or 'monthly:1st-FRI', or null.")
    when_text: str | None = Field(description="The source's own date wording.")
    occurrences: list[str] | None = Field(
        description="For a repeat: its dates inside the window, or only the next one when the "
        "window has no end. Null when there is no repeat."
    )


class OtherClaim(BaseModel):
    source: str = Field(description="Source of this losing current claim.")
    source_url: str | None = Field(description="Page the claim was read from.")
    ticket_url: str | None = Field(description="Where this source sells tickets.")
    title: str = Field(description="The listing's title, as this source gives it.")
    start: str | None = Field(description="First day this source gives.")
    end: str | None = Field(description="Last day this source gives.")
    precision: str = Field(description="'day', 'month' or 'none'.")
    repeat: str | None = Field(description="This source's repeat rule, or null.")
    when_text: str | None = Field(description="This source's own date wording.")
    estimated: bool = Field(description="True if based only on earlier years.")
    cancelled: bool = Field(description="True if this source says it is off.")
    last_checked: str = Field(description="When this claim was last seen (UTC).")


class FeedItem(BaseModel):
    edition_id: str = Field(description="Edition id, e.g. 'fynarts-2027'.")
    edition_label: str = Field(description="Which occurrence, usually the year.")
    event_id: str = Field(description="Event id, e.g. 'fynarts'.")
    event_name: str = Field(description="Event name, without year.")
    event_tags: list[str] = Field(description="The event's tags.")
    status: Literal["estimated", "announced", "confirmed", "cancelled"] = Field(
        description="'estimated': happened last year, nothing announced. 'announced': "
        "happening, no dates yet. 'confirmed': happening, with dates. 'cancelled': called off."
    )
    when: When = Field(description="The dates shown, from the winning claim.")
    source: str = Field(description="Source of the winning claim.")
    source_url: str | None = Field(description="Page the winning claim was read from.")
    ticket_url: str | None = Field(
        description="Where to buy tickets: the winning claim's, else the best-ranked other one."
    )
    last_checked: str = Field(description="When the winning claim was last seen (UTC).")
    other_claims: list[OtherClaim] = Field(
        description="The edition's other current claims, which lost to the winner."
    )


class EditionRef(BaseModel):
    id: str = Field(description="Edition id. Post claims about this occurrence to it.")
    label: str = Field(description="Which occurrence, usually the year, or 'ongoing'.")


class EventMatch(BaseModel):
    id: str = Field(description="Event id. Create a new edition under it if none fits.")
    name: str = Field(description="Event name, without year.")
    description: str | None = Field(description="One or two sentences, or null.")
    tags: list[str] = Field(description="The event's tags.")
    editions: list[EditionRef] = Field(description="The event's editions, by label.")


# Routes


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _run_out(run: dict) -> RunOut:
    return RunOut(**run | {"sources": json.loads(run["sources"])})


@writes.post("/runs", status_code=201)
def open_run(body: RunIn) -> RunOut:
    """Open a run before posting its claims."""
    with closing(db.connect()) as conn:
        with conn:
            run_id = db.insert_run(
                conn, body.runbook_version, now=now(), sources=body.sources, notes=body.notes
            )
        return _run_out(db.get_run(conn, run_id))


@writes.patch("/runs/{run_id}")
def close_run(run_id: int, body: RunClose) -> RunOut:
    """Close a run when its claims are posted. Returns its final counts."""
    with closing(db.connect()) as conn:
        if db.get_run(conn, run_id) is None:
            raise HTTPException(404, f"no run {run_id}; open one with POST /runs")
        with conn:
            db.close_run(conn, run_id, now=now(), notes=body.notes)
        return _run_out(db.get_run(conn, run_id))


@writes.post("/events", status_code=201)
def create_event(body: EventIn) -> EventOut:
    """Create an event. 409 if its id exists: use that event instead."""
    event_id = slugify(body.name)
    with closing(db.connect()) as conn:
        if db.get_event(conn, event_id):
            raise HTTPException(409, f"event `{event_id}` already exists; use it")
        try:
            with conn:
                db.insert_event(
                    conn,
                    event_id,
                    body.name,
                    now=now(),
                    description=body.description,
                    tags=body.tags,
                )
        except sqlite3.IntegrityError:  # created by a concurrent request
            raise HTTPException(409, f"event `{event_id}` already exists; use it") from None
        event = db.get_event(conn, event_id)
        return EventOut(**event | {"tags": json.loads(event["tags"])})


@writes.post("/events/{event_id}/editions", status_code=201)
def create_edition(event_id: str, body: EditionIn) -> EditionOut:
    """Create an edition of an event. 409 if its id exists: use that edition instead."""
    edition_id = f"{event_id}-{slugify(body.label)}"
    with closing(db.connect()) as conn:
        if db.get_event(conn, event_id) is None:
            raise HTTPException(404, f"no event `{event_id}`; create it with POST /events")
        existing = db.get_edition(conn, edition_id)
        if existing and existing["event_id"] != event_id:
            raise HTTPException(
                409,
                f"edition id `{edition_id}` is taken by an edition of event "
                f"`{existing['event_id']}`; choose a different label",
            )
        if existing:
            raise HTTPException(409, f"edition `{edition_id}` already exists; use it")
        try:
            with conn:
                db.insert_edition(conn, edition_id, event_id, body.label, now=now())
        except sqlite3.IntegrityError:  # created by a concurrent request
            raise HTTPException(409, f"edition `{edition_id}` already exists; use it") from None
        return EditionOut(**db.get_edition(conn, edition_id))


@writes.post(
    "/claims",
    status_code=201,
    responses={200: {"description": "Unchanged: identical to the current claim."}},
)
def post_claim(body: ClaimIn, response: Response) -> ClaimOut:
    """Post what one source says about one edition. Safe to repeat: an identical claim
    is a no-op apart from its last-seen time. 409 if the listing is already linked to
    another edition: post to that edition instead."""
    claim = body.model_dump(mode="json")
    claim |= {"estimated": int(body.estimated), "cancelled": int(body.cancelled)}
    with closing(db.connect()) as conn:
        if db.get_edition(conn, body.edition_id) is None:
            raise HTTPException(404, f"no edition `{body.edition_id}`; create it first")
        if db.get_run(conn, body.run_id) is None:
            raise HTTPException(404, f"no run {body.run_id}; open one with POST /runs")
        try:
            result, claim_id = db.write_claim(conn, claim, run_id=body.run_id, now=now())
        except db.ListingLinked as e:
            raise HTTPException(
                409,
                f"this {body.source} listing is already linked to `{e.edition_id}`; "
                "post the claim to that edition",
            ) from None
    if result == "unchanged":
        response.status_code = 200
    return ClaimOut(result=result, claim_id=claim_id, edition_id=body.edition_id)


@app.get("/claims")
def get_claims(
    source: Annotated[Source, Query(description="Source id.")],
) -> list[CurrentClaim]:
    """One source's current claims, by source_key. Compare a new extraction with these
    before posting."""
    with closing(db.connect()) as conn:
        return [CurrentClaim(**claim) for claim in db.source_claims(conn, source)]


def feed(
    from_: date | None = None,
    to: date | None = None,
    tags: Sequence[str] = (),
    changed_since: datetime | None = None,
) -> list[dict]:
    """The feed: every edition that overlaps the window, as derived, in feed order.

    `tags` matches any. Today comes from `now()`. `GET /editions` and `GET /` both call this.
    """
    # South Africa has been UTC+2 with no DST since 1944, so no tzdata is needed.
    sast = timezone(timedelta(hours=2), "SAST")
    today = datetime.fromisoformat(now()).astimezone(sast).date()
    since = None
    if changed_since:
        if changed_since.tzinfo is None:
            changed_since = changed_since.replace(tzinfo=UTC)
        since = changed_since.astimezone(UTC).strftime(TIMESTAMP)
    with closing(db.connect()) as conn:
        editions = db.list_editions(conn, tags=tags, changed_since=since)
        claims = defaultdict(list)
        for claim in db.current_claims(conn):
            claims[claim["edition_id"]].append(claim)
    items = []
    for edition in editions:
        shown = derive_edition(claims[edition["id"]], from_, to, today)
        if shown:
            items.append(
                shown
                | {
                    "edition_id": edition["id"],
                    "edition_label": edition["label"],
                    "event_id": edition["event_id"],
                    "event_name": edition["event_name"],
                    "event_tags": json.loads(edition["event_tags"]),
                }
            )
    return sorted(items, key=lambda item: (sort_key(item), item["event_name"]))


@app.get("/editions")
def get_editions(
    from_: Annotated[
        date | None,
        Query(alias="from", description="First day of the trip. Default: today."),
    ] = None,
    to: Annotated[date | None, Query(description="Last day of the trip. Default: no end.")] = None,
    tags: Annotated[
        list[Tag] | None,
        Query(description="Repeat to filter by tags: editions whose event has any of them."),
    ] = None,
    changed_since: Annotated[
        datetime | None,
        Query(
            description="Only editions with a claim first seen after this time, e.g. your "
            "last look or the start of the last run. ISO 8601; UTC if no offset."
        ),
    ] = None,
) -> list[FeedItem]:
    """The feed: what is on in the window, one list, dated editions by first date, then
    editions without dates last."""
    return feed(from_, to, tags or (), changed_since)


@app.get("/events")
def search_events(
    q: Annotated[
        str, Query(description="Part of the event name, any case. Empty lists every event.")
    ] = "",
) -> list[EventMatch]:
    """Find events by name before creating one. Similar names can be different events
    (Wild Whale Festival is not the Hermanus Whale Festival): check the editions."""
    with closing(db.connect()) as conn:
        events = db.search_events(conn, q)
    return [EventMatch(**e | {"tags": json.loads(e["tags"])}) for e in events]


def _form_date(value: str) -> date | None:
    """A date from a plain GET form, where an empty field arrives as ''."""
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        raise HTTPException(422, f"{value!r} is not a date (YYYY-MM-DD)") from None


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def planner(
    from_: Annotated[str, Query(alias="from")] = "",
    to: str = "",
    tags: Annotated[list[Tag] | None, Query()] = None,
    changed_since: str = "",
    view: str = "list",
) -> str:
    """The planner page: the feed as HTML, with the same filters as `GET /editions`."""
    trip_from, trip_to, since = _form_date(from_), _form_date(to), _form_date(changed_since)
    since_time = datetime.combine(since, time(), UTC) if since else None
    items = feed(trip_from, trip_to, tags or (), since_time)
    return page.render(items, trip_from, trip_to, tags or [], since, view, all_tags=get_args(Tag))


app.include_router(writes)
