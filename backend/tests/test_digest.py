from datetime import datetime, timedelta, timezone

from app import digest, store

NOW = datetime(2026, 12, 14, 18, tzinfo=timezone.utc)


def seed(con):
    for i in range(14):
        store.upsert_ticker(con, f"t{i}", kind="model", name=f"M{i}", sector="llm")
        con.execute("UPDATE tickers SET score=%s, ch24=%s WHERE id=%s", (10 - i * 0.5, (5 - i) * 0.1, f"t{i}"))
    store.add_event(con, "listing:t9", ticker_id="t9", type="listing", title="New listing: M9", source="ai-ticker", ts=NOW - timedelta(hours=2))
    store.add_event(con, "rss:x", ticker_id=None, type="release", title="OpenAI: Something", source="rss", ts=NOW - timedelta(hours=3), url="https://x")
    store.add_event(con, "rss:old", ticker_id=None, type="release", title="Old post", source="rss", ts=NOW - timedelta(days=3), url="https://y")
    con.commit()


def test_ten_items_mix_and_idempotent(con):
    seed(con)
    assert digest.run(con, NOW) == {"date": "2026-12-14", "items": 10}
    digest.run(con, NOW + timedelta(hours=1))                         # same UTC day again
    rows = con.execute("SELECT * FROM digests").fetchall()
    assert len(rows) == 1
    items = rows[0]["items"]
    titles = [i["title"] for i in items]
    assert len(items) == 10 and len({i["ticker_id"] for i in items if i["ticker_id"]}) == len([i for i in items if i["ticker_id"]])
    assert titles[0].startswith("M0 gained") and "New listing: M9" in titles and "OpenAI: Something" in titles
    assert "Old post" not in titles
    assert "3 big gainers" in rows[0]["text"] and "1 new listing," in rows[0]["text"]
