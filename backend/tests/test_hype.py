from datetime import datetime, timedelta, timezone

from app import hype, store

E = dict(age_days=30, score=2.0, bench_ind=0, bench_self=0, downloads=0, stars=0, releases=0, attention=True)


def test_rules():
    assert hype.judge({**E, "bench_ind": 3})[0] == "proven"
    assert hype.judge({**E, "downloads": 250_000})[0] == "proven"
    assert hype.judge({**E, "stars": 6_000})[0] == "proven"
    assert hype.judge({**E, "stars": 300})[0] == "promising"
    assert hype.judge({**E, "bench_self": 2})[0] == "promising"
    assert hype.judge(E) == ("talk", "lots of attention, but no downloads, stars, releases or benchmark results yet")
    assert hype.judge({**E, "age_days": 1})[0] == "new"
    assert hype.judge({**E, "score": 0.1, "attention": False})[0] == "new"


def test_run_writes_labels(con):
    now = datetime(2026, 12, 14, tzinfo=timezone.utc)
    store.upsert_ticker(con, "a", kind="repo", name="a", first_seen=now - timedelta(days=20))
    store.add_signal(con, "a", "github", "stars", 9000, now)
    store.upsert_ticker(con, "b", kind="repo", name="b", first_seen=now - timedelta(days=20))
    store.add_signal(con, "b", "hn", "hn_points", 400, now)
    con.execute("UPDATE tickers SET score=2")
    con.commit()
    hype.run(con, now)
    got = {r["id"]: (r["hype"], r["hype_why"]) for r in con.execute("SELECT id, hype, hype_why FROM tickers")}
    assert got["a"] == ("proven", "9,000 GitHub stars") and got["b"][0] == "talk"
