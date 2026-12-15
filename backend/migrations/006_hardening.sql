-- Security hardening (audit 2026-12-15, co-development track T1).
-- Random tokens from two UUIDv4s (about 244 random bits), hex, URL-safe.
-- T1.4.2: the personal RSS feed gets its own code, so the device token never has to sit in a URL.
ALTER TABLE devices ADD COLUMN feed_token text UNIQUE
  DEFAULT replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
UPDATE devices SET feed_token = replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '') WHERE feed_token IS NULL;
ALTER TABLE devices ALTER COLUMN feed_token SET NOT NULL;
-- T1.4.1: an alert email is stored as pending until its owner clicks the confirm link; `email` holds confirmed ones only.
ALTER TABLE devices ADD COLUMN email_pending text, ADD COLUMN email_token text UNIQUE;
-- T1.5.2: every newsletter email carries an unsubscribe link.
ALTER TABLE subscribers ADD COLUMN unsub_token text NOT NULL UNIQUE
  DEFAULT replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
-- T1.4.1 + T1.5.1: every confirmation email sent, to limit them per address (one per hour, newsletter and alerts together).
CREATE TABLE mail_sends (email text NOT NULL, kind text NOT NULL, ts timestamptz NOT NULL DEFAULT now());
CREATE INDEX mail_sends_email_ts ON mail_sends (email, ts);
-- T1.2.1: device creations per client address (stored as a hash, kept one day).
CREATE TABLE device_creations (ip_hash text NOT NULL, ts timestamptz NOT NULL DEFAULT now());
CREATE INDEX device_creations_ip_ts ON device_creations (ip_hash, ts);
-- T1.6.1: public API requests per key per minute, shared by every server process.
CREATE TABLE api_hits (key text NOT NULL REFERENCES api_keys(key) ON DELETE CASCADE, minute timestamptz NOT NULL,
  n integer NOT NULL DEFAULT 0, PRIMARY KEY (key, minute));
