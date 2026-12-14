from datetime import datetime, timedelta, timezone

from app import score, store

NOW = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)


def seed(con):
    for i in range(12):
        store.upsert_ticker(con, f"t{i}", kind="repo", name=f"t{i}", sector="code", first_seen=NOW - timedelta(days=30))
    # 8 days of daily star counts; t0 accelerates, the rest grow by i stars/day
    for d in range(8, -1, -1):
        ts = NOW - timedelta(days=d)
        for i in range(12):
            stars = 1000 + i * (8 - d) + (0 if i else (8 - d) ** 3 * 10)
            store.add_signal(con, f"t{i}", "github", "stars", stars, ts)
    con.commit()


def test_history_changes_and_listing(con):
    seed(con)
    for d in (7, 1, 0):                                     # score as the hourly job would, at 3 moments
        r = score.run(con, NOW - timedelta(days=d))
    t0 = con.execute("SELECT score, ch24, ch7 FROM tickers WHERE id='t0'").fetchone()
    hist = {r["ts"]: r["value"] for r in con.execute(
        "SELECT ts, value FROM signals WHERE ticker_id='t0' AND metric='score'")}
    assert t0["ch24"] == round(hist[NOW] - hist[NOW - timedelta(days=1)], 4)
    assert t0["ch7"] == round(hist[NOW] - hist[NOW - timedelta(days=7)], 4)
    top = con.execute("SELECT id FROM tickers ORDER BY score DESC LIMIT 1").fetchone()["id"]
    assert top == "t0"
    # listings: exactly one per ticker ever, and only for tickers that reached the top 10
    rows = con.execute("SELECT ticker_id, count(*) AS n FROM events WHERE type='listing' GROUP BY 1").fetchall()
    assert rows and all(r["n"] == 1 for r in rows) and len(rows) <= 12
    assert "t0" in {x["ticker_id"] for x in rows}


def test_first_run_is_baseline_then_listing_once(con):
    seed(con)
    assert score.run(con, NOW - timedelta(hours=1))["listings"] == 0          # baseline: nothing is "new" yet
    score.run(con, NOW)
    first = con.execute("SELECT count(*) AS n FROM events WHERE type='listing'").fetchone()["n"]
    score.run(con, NOW)
    assert con.execute("SELECT count(*) AS n FROM events WHERE type='listing'").fetchone()["n"] == first == 10
