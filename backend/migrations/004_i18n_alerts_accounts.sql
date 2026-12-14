-- P9.1 translated one-liners
CREATE TABLE oneliner_i18n (ticker_id text REFERENCES tickers(id) ON DELETE CASCADE, lang text NOT NULL, text text NOT NULL,
  PRIMARY KEY (ticker_id, lang));
-- P9.4 alerts (owned by an anonymous device/sync token, no email needed)
CREATE TABLE devices (token text PRIMARY KEY, created_at timestamptz NOT NULL DEFAULT now(), watch jsonb NOT NULL DEFAULT '[]',
  email text, telegram_chat text);
CREATE TABLE alert_rules (id bigserial PRIMARY KEY, token text NOT NULL REFERENCES devices(token) ON DELETE CASCADE,
  kind text NOT NULL CHECK (kind IN ('listing_in_sector','price_drop','new_benchmark','watched_trending')),
  sector text, ticker_id text, threshold double precision, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE alert_hits (rule_id bigint NOT NULL REFERENCES alert_rules(id) ON DELETE CASCADE, key text NOT NULL,
  title text NOT NULL, url text NOT NULL DEFAULT '', ts timestamptz NOT NULL DEFAULT now(), delivered jsonb NOT NULL DEFAULT '{}',
  PRIMARY KEY (rule_id, key));
-- P9.5 weekly + newsletter
CREATE TABLE weeklies (week text PRIMARY KEY, items jsonb NOT NULL, text text NOT NULL DEFAULT '');
CREATE TABLE subscribers (email text PRIMARY KEY, token text NOT NULL, confirmed boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now());
-- P9.8 public API keys
CREATE TABLE api_keys (key text PRIMARY KEY, owner text NOT NULL, per_minute integer NOT NULL DEFAULT 60,
  created_at timestamptz NOT NULL DEFAULT now());
-- P9.9 votes (one per device per ticker)
CREATE TABLE votes (token text NOT NULL REFERENCES devices(token) ON DELETE CASCADE, ticker_id text NOT NULL REFERENCES tickers(id) ON DELETE CASCADE,
  value smallint NOT NULL CHECK (value IN (-1, 1)), ts timestamptz NOT NULL DEFAULT now(), PRIMARY KEY (token, ticker_id));
