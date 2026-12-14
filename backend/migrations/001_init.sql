-- ai-ticker core schema (Brain.md "Data model sketch")
CREATE TABLE tickers (
  id          text PRIMARY KEY,               -- e.g. 'hf:Qwen/Qwen3-8B', 'gh:owner/repo'
  kind        text NOT NULL,                  -- model | dataset | space | repo | tool | paper
  sector      text NOT NULL DEFAULT 'other',
  name        text NOT NULL,
  symbol      text NOT NULL DEFAULT '',
  urls        jsonb NOT NULL DEFAULT '{}',
  source_ids  jsonb NOT NULL DEFAULT '{}',
  description text NOT NULL DEFAULT '',
  oneliner    text NOT NULL DEFAULT '',
  licence     text NOT NULL DEFAULT '',
  is_open     boolean,
  first_seen  timestamptz NOT NULL DEFAULT now(),
  score       double precision,
  ch24        double precision,
  ch7         double precision,
  updated_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX tickers_sector_score ON tickers (sector, score DESC NULLS LAST);

CREATE TABLE signals (
  ticker_id text NOT NULL REFERENCES tickers(id) ON DELETE CASCADE,
  source    text NOT NULL,
  metric    text NOT NULL,                    -- stars | downloads | likes | points | mentions | price_in ...
  value     double precision NOT NULL,
  ts        timestamptz NOT NULL,
  PRIMARY KEY (ticker_id, source, metric, ts)
);
CREATE INDEX signals_series ON signals (ticker_id, metric, ts);

CREATE TABLE events (
  id        text PRIMARY KEY,                 -- natural key from the source, so re-ingest is idempotent
  ticker_id text REFERENCES tickers(id) ON DELETE CASCADE,
  type      text NOT NULL CHECK (type IN ('release','trend','listing','mention','paper')),
  title     text NOT NULL,
  url       text NOT NULL DEFAULT '',
  source    text NOT NULL,
  ts        timestamptz NOT NULL
);
CREATE INDEX events_ts ON events (ts DESC);

CREATE TABLE benchmarks (
  ticker_id   text NOT NULL REFERENCES tickers(id) ON DELETE CASCADE,
  benchmark   text NOT NULL,
  category    text NOT NULL DEFAULT 'other',  -- reasoning | coding | math | knowledge | multimodal | speed | price | preference
  score       double precision NOT NULL,
  unit        text NOT NULL DEFAULT '',
  source      text NOT NULL,                  -- aa | arena | epoch | hf
  setting     text NOT NULL DEFAULT '',
  independent boolean NOT NULL,
  measured_at date,
  fetched_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (ticker_id, benchmark, source, setting)
);

CREATE TABLE model_aliases (
  alias     text NOT NULL,
  source    text NOT NULL,
  ticker_id text REFERENCES tickers(id) ON DELETE CASCADE,  -- null = unmatched, waiting for review
  confirmed boolean NOT NULL DEFAULT false,
  PRIMARY KEY (alias, source)
);

CREATE TABLE digests (
  date  date PRIMARY KEY,
  items jsonb NOT NULL,
  text  text NOT NULL DEFAULT ''
);

CREATE TABLE tasks (
  id         text PRIMARY KEY,
  parent     text NOT NULL DEFAULT '',
  title      text NOT NULL,
  acceptance text NOT NULL DEFAULT '',
  component  text NOT NULL DEFAULT '',
  status     text NOT NULL DEFAULT 'open',
  updated_at timestamptz NOT NULL
);
