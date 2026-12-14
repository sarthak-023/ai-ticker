-- P8.4 hype label + P8.5 data-quality flags + source health
ALTER TABLE tickers ADD COLUMN hype text;          -- proven | promising | talk | new
ALTER TABLE tickers ADD COLUMN hype_why text NOT NULL DEFAULT '';
ALTER TABLE tickers ADD COLUMN hidden boolean NOT NULL DEFAULT false;
ALTER TABLE tickers ADD COLUMN hidden_why text NOT NULL DEFAULT '';
CREATE TABLE source_runs (
  source   text NOT NULL,
  ts       timestamptz NOT NULL,
  ok       boolean NOT NULL,
  items    integer NOT NULL DEFAULT 0,
  new_events integer NOT NULL DEFAULT 0,
  error    text NOT NULL DEFAULT '',
  secs     double precision NOT NULL DEFAULT 0,
  PRIMARY KEY (source, ts)
);
