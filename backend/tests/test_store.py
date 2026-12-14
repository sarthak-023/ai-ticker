from datetime import datetime, timezone

from app import store

TS = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)


def batch(con):
    store.upsert_ticker(con, "gh:a/b", kind="repo", name="a/b", sector="code", urls={"github": "https://github.com/a/b"})
    store.add_signal(con, "gh:a/b", "github", "stars", 10, TS)
    store.add_event(con, "gh:release:a/b:v1", ticker_id="gh:a/b", type="release", title="a/b v1", source="github", ts=TS)


def test_idempotent(con):
    batch(con); con.commit()
    first = store.counts(con)
    batch(con); con.commit()
    assert store.counts(con) == first == {"tickers": 1, "signals": 1, "events": 1}


def test_merge_keeps_first_seen_and_sector(con):
    batch(con)
    seen = con.execute("SELECT first_seen FROM tickers").fetchone()["first_seen"]
    store.upsert_ticker(con, "gh:a/b", kind="repo", name="a/b", sector="other", urls={"hf": "x"})
    row = con.execute("SELECT * FROM tickers").fetchone()
    assert row["first_seen"] == seen and row["sector"] == "code"
    assert row["urls"] == {"github": "https://github.com/a/b", "hf": "x"}


def test_event_is_new_once(con):
    args = dict(ticker_id=None, type="paper", title="p", source="arxiv", ts=TS)
    assert store.add_event(con, "arxiv:1", **args) is True
    assert store.add_event(con, "arxiv:1", **args) is False
