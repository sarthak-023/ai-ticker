"""Normalized writes. Every write is idempotent on its natural key, so re-running an
adapter on the same input never duplicates rows."""
import json

from psycopg.types.json import Jsonb


def upsert_ticker(con, id, *, kind, name, sector="other", urls=None, source_ids=None,
                  description="", licence="", is_open=None, first_seen=None):
    """Insert a ticker, or refresh its descriptive fields. first_seen, score and oneliner are kept;
    urls and source_ids are merged, and an existing non-default sector is never downgraded."""
    con.execute(
        """INSERT INTO tickers (id, kind, sector, name, urls, source_ids, description, licence, is_open, first_seen)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s, coalesce(%s, now()))
           ON CONFLICT (id) DO UPDATE SET
             name = excluded.name,
             sector = CASE WHEN tickers.sector = 'other' THEN excluded.sector ELSE tickers.sector END,
             urls = tickers.urls || excluded.urls,
             source_ids = tickers.source_ids || excluded.source_ids,
             description = CASE WHEN excluded.description <> '' THEN excluded.description ELSE tickers.description END,
             licence = CASE WHEN excluded.licence <> '' THEN excluded.licence ELSE tickers.licence END,
             is_open = coalesce(excluded.is_open, tickers.is_open),
             updated_at = now()""",
        (id, kind, sector, name, Jsonb(urls or {}), Jsonb(source_ids or {}), description, licence, is_open, first_seen))


def add_signal(con, ticker_id, source, metric, value, ts):
    if value is None:
        return
    con.execute(
        """INSERT INTO signals (ticker_id, source, metric, value, ts) VALUES (%s,%s,%s,%s,%s)
           ON CONFLICT DO NOTHING""", (ticker_id, source, metric, float(value), ts))


def add_event(con, id, *, ticker_id, type, title, source, ts, url=""):
    """Returns True when the event is new (used to count and to push to the live tape)."""
    cur = con.execute(
        """INSERT INTO events (id, ticker_id, type, title, url, source, ts) VALUES (%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT (id) DO NOTHING""", (id, ticker_id, type, title, url, source, ts))
    return cur.rowcount == 1


def counts(con):
    return {t: con.execute(f"SELECT count(*) AS n FROM {t}").fetchone()["n"] for t in ("tickers", "signals", "events")}


def upsert_benchmark(con, ticker_id, benchmark, score, *, source, independent, category="other", unit="",
                     setting="", measured_at=None):
    """One score per (ticker, benchmark, source, setting); a newer fetch replaces the value."""
    if score is None:
        return
    con.execute(
        """INSERT INTO benchmarks (ticker_id, benchmark, category, score, unit, source, setting, independent, measured_at)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT (ticker_id, benchmark, source, setting) DO UPDATE SET
             score = excluded.score, category = excluded.category, unit = excluded.unit,
             measured_at = excluded.measured_at, fetched_at = now()""",
        (ticker_id, benchmark, category, float(score), unit, source, setting, independent, measured_at))
