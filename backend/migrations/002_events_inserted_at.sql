-- The live stream follows insertion order: an event's own ts can be hours old (a paper, a release)
-- when we first see it, so "newer than X" must use when we stored it.
ALTER TABLE events ADD COLUMN inserted_at timestamptz NOT NULL DEFAULT clock_timestamp();
CREATE INDEX events_inserted_at ON events (inserted_at);
