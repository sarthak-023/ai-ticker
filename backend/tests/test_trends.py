from datetime import datetime, timedelta, timezone

from api_util import client_for
from app import store


def test_fields_and_race(con):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    for i, sec in enumerate(["llm", "llm", "video"]):
        store.upsert_ticker(con, f"t{i}", kind="model", name=f"M{i}", sector=sec)
    for d in (2, 1, 0):
        ts = now - timedelta(days=d)
        store.add_signal(con, "t0", "ai-ticker", "score", 1.0 + d, ts)        # falling
        store.add_signal(con, "t1", "ai-ticker", "score", 3.2 - d, ts)        # rising, overtakes t0 on day 1
        store.add_signal(con, "t2", "ai-ticker", "score", 0.5, ts)
    store.upsert_ticker(con, "spam", kind="repo", name="spam", sector="llm")
    con.execute("UPDATE tickers SET hidden=true WHERE id='spam'")
    store.add_signal(con, "spam", "ai-ticker", "score", 99, now)
    con.commit()
    d = client_for(con).get("/trends").json()
    llm = [f for f in d["fields"] if f["sector"] == "llm"]
    assert len(llm) == 3 and all(f["items"] == 2 for f in llm)
    assert [fr["top"][0]["id"] for fr in d["race"]] == ["t0", "t1", "t1"]          # the race shows the overtake
    assert all(r["id"] != "spam" for fr in d["race"] for r in fr["top"])           # hidden items never race
    assert d["history_since"]
