from datetime import datetime, timedelta, timezone

from api_util import client_for
from app import store


def test_top_series(con):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    for i in range(5):
        store.upsert_ticker(con, f"m{i}", kind="model", name=f"M{i}", sector="llm" if i < 4 else "video")
        con.execute("UPDATE tickers SET score=%s WHERE id=%s", (5 - i, f"m{i}"))
        for h in (30, 10, 0):
            store.add_signal(con, f"m{i}", "ai-ticker", "score", 5 - i - h / 100, now - timedelta(hours=h))
        store.add_signal(con, f"m{i}", "ai-ticker", "score", 1, now - timedelta(hours=100))   # outside the window
    store.upsert_ticker(con, "spam", kind="model", name="spam")
    con.execute("UPDATE tickers SET score=99, hidden=true WHERE id='spam'")
    store.upsert_ticker(con, "repo", kind="repo", name="repo")
    con.execute("UPDATE tickers SET score=50 WHERE id='repo'")
    con.commit()
    c = client_for(con)
    d = c.get("/chart/top?n=3&hours=48").json()
    assert [s["id"] for s in d["series"]] == ["m0", "m1", "m2"]              # hidden and non-models excluded
    assert all(len(s["points"]) == 3 for s in d["series"])                    # 100-hour-old point left out
    assert d["series"][0]["points"][-1][1] == 5 and d["latest"] and d["source"]
    v = c.get("/chart/top?n=5&sector=video").json()
    assert [s["id"] for s in v["series"]] == ["m4"]
