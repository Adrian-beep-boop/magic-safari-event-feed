-- Hermanus Event Feed schema. See docs/design.md, "Data model".
--
-- Claims are append-only: a changed claim inserts a new row and stamps
-- superseded_at on the old one. Status, shown dates and "changed since" are
-- derived at read time and never stored.
--
-- Dates are ISO 8601 TEXT: 'YYYY-MM-DD' for start/end, UTC
-- 'YYYY-MM-DDTHH:MM:SS.ffffffZ' for timestamps. Booleans are INTEGER 0/1.
-- Foreign keys need PRAGMA foreign_keys = ON on every connection.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS event (
    id          TEXT PRIMARY KEY,               -- slug, e.g. 'fynarts'
    name        TEXT NOT NULL,
    description TEXT,
    tags        TEXT NOT NULL DEFAULT '[]'      -- JSON list from the fixed tag set
                CHECK (json_valid(tags) AND json_type(tags) = 'array'),
    created_at  TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS edition (
    id         TEXT PRIMARY KEY,                -- slug, e.g. 'fynarts-2027'
    event_id   TEXT NOT NULL REFERENCES event (id),
    label      TEXT NOT NULL,                   -- e.g. '2027'
    created_at TEXT NOT NULL,
    UNIQUE (event_id, label)
) STRICT;

CREATE TABLE IF NOT EXISTS run (
    id              INTEGER PRIMARY KEY,
    started_at      TEXT NOT NULL,
    finished_at     TEXT,
    runbook_version TEXT NOT NULL,
    sources         TEXT NOT NULL DEFAULT '[]'
                    CHECK (json_valid(sources) AND json_type(sources) = 'array'),
    notes           TEXT,
    new             INTEGER NOT NULL DEFAULT 0 CHECK (new >= 0),
    changed         INTEGER NOT NULL DEFAULT 0 CHECK (changed >= 0),
    unchanged       INTEGER NOT NULL DEFAULT 0 CHECK (unchanged >= 0)
) STRICT;

CREATE TABLE IF NOT EXISTS claim (
    id            INTEGER PRIMARY KEY,
    edition_id    TEXT NOT NULL REFERENCES edition (id),
    -- Source ids and ranks live in code; this list must match it.
    source        TEXT NOT NULL
                  CHECK (source IN ('seed', 'quicket', 'ticketbee', 'overstrand', 'allevents')),
    source_key    TEXT NOT NULL,                -- URL, or URL + normalised title for list pages
    source_url    TEXT,
    ticket_url    TEXT,
    title         TEXT NOT NULL,
    venue         TEXT,
    town          TEXT,
    start         TEXT,                         -- 'YYYY-MM-DD'; null when precision = 'none'
    "end"         TEXT,                         -- 'YYYY-MM-DD'; null = start day only, or open-ended on a repeat
    precision     TEXT NOT NULL CHECK (precision IN ('day', 'month', 'none')),
    repeat        TEXT CHECK (repeat GLOB 'weekly:*' OR repeat GLOB 'monthly:*'),
    when_text     TEXT,                         -- the source's own wording
    estimated     INTEGER NOT NULL DEFAULT 0 CHECK (estimated IN (0, 1)),
    cancelled     INTEGER NOT NULL DEFAULT 0 CHECK (cancelled IN (0, 1)),
    content_hash  TEXT NOT NULL,                -- covers every field the source states
    first_seen_at TEXT NOT NULL,
    last_seen_at  TEXT NOT NULL,
    superseded_at TEXT,                         -- NULL = current claim
    first_run_id  INTEGER NOT NULL REFERENCES run (id),
    last_run_id   INTEGER NOT NULL REFERENCES run (id),
    CHECK (precision != 'none' OR (start IS NULL AND "end" IS NULL)),
    CHECK (precision = 'none' OR start IS NOT NULL),
    CHECK ("end" IS NULL OR start IS NULL OR "end" >= start),
    CHECK (last_seen_at >= first_seen_at)
) STRICT;

-- One current claim per listing per edition. Also serves the current-claim
-- lookup in POST /claims.
CREATE UNIQUE INDEX IF NOT EXISTS ux_claim_current
    ON claim (edition_id, source, source_key)
    WHERE superseded_at IS NULL;

-- Sticky-link lookup: which edition is this listing already linked to?
CREATE INDEX IF NOT EXISTS ix_claim_listing ON claim (source, source_key);

-- Feed window queries over current claims.
CREATE INDEX IF NOT EXISTS ix_claim_current_dates
    ON claim (start, "end")
    WHERE superseded_at IS NULL;

-- "Changed since T".
CREATE INDEX IF NOT EXISTS ix_claim_first_seen ON claim (first_seen_at);

-- Sticky link backstop: once (source, source_key) is linked to an edition it
-- stays linked. The API checks first and returns 409; this guards the data.
CREATE TRIGGER IF NOT EXISTS claim_sticky_link
BEFORE INSERT ON claim
WHEN EXISTS (
    SELECT 1 FROM claim
    WHERE source = NEW.source
      AND source_key = NEW.source_key
      AND edition_id != NEW.edition_id
)
BEGIN
    SELECT RAISE(ABORT, 'listing already linked to a different edition');
END;

-- Append-only: only last_seen_at, last_run_id and superseded_at may change,
-- and superseded_at only from NULL.
CREATE TRIGGER IF NOT EXISTS claim_append_only
BEFORE UPDATE ON claim
WHEN NEW.id IS NOT OLD.id
  OR NEW.edition_id IS NOT OLD.edition_id
  OR NEW.source IS NOT OLD.source
  OR NEW.source_key IS NOT OLD.source_key
  OR NEW.source_url IS NOT OLD.source_url
  OR NEW.ticket_url IS NOT OLD.ticket_url
  OR NEW.title IS NOT OLD.title
  OR NEW.venue IS NOT OLD.venue
  OR NEW.town IS NOT OLD.town
  OR NEW.start IS NOT OLD.start
  OR NEW."end" IS NOT OLD."end"
  OR NEW.precision IS NOT OLD.precision
  OR NEW.repeat IS NOT OLD.repeat
  OR NEW.when_text IS NOT OLD.when_text
  OR NEW.estimated IS NOT OLD.estimated
  OR NEW.cancelled IS NOT OLD.cancelled
  OR NEW.content_hash IS NOT OLD.content_hash
  OR NEW.first_seen_at IS NOT OLD.first_seen_at
  OR NEW.first_run_id IS NOT OLD.first_run_id
  OR (OLD.superseded_at IS NOT NULL AND NEW.superseded_at IS NOT OLD.superseded_at)
BEGIN
    SELECT RAISE(ABORT, 'claims are append-only');
END;

CREATE TRIGGER IF NOT EXISTS claim_no_delete
BEFORE DELETE ON claim
BEGIN
    SELECT RAISE(ABORT, 'claims are append-only');
END;
