from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app import main, store

NOW = datetime.now(timezone.utc).replace(microsecond=0)


def client_for(con):
    con.autocommit = True

    def override():
        yield con
    main.app.dependency_overrides[main.db] = override
    return TestClient(main.app)


def seed(con):
    for i, (sector, score, ch24) in enumerate([("llm", 2.0, 0.5), ("llm", 1.0, -0.3), ("video", 1.5, 0.9), ("code", 0.2, None)]):
        tid = f"t{i}"
        store.upsert_ticker(con, tid, kind="model", name=f"Model {i}", sector=sector, description=f"desc {i}")
        con.execute("UPDATE tickers SET score=%s, ch24=%s, oneliner=%s WHERE id=%s", (score, ch24, f"line {i}", tid))
        store.add_signal(con, tid, "ai-ticker", "score", score, NOW)
        store.add_signal(con, tid, "github", "stars", 100 + i, NOW - timedelta(days=1))
        store.add_signal(con, tid, "github", "stars", 150 + i, NOW)
        store.add_event(con, f"e{i}", ticker_id=tid, type="trend", title=f"Model {i} trends", source="hf",
                        ts=NOW - timedelta(minutes=i))
    store.add_event(con, "m1", ticker_id="t1", type="mention", title="HN: Model 1", source="hn", ts=NOW)
    store.add_event(con, "l2", ticker_id="t2", type="listing", title="New listing: Model 2", source="ai-ticker", ts=NOW)
    con.commit()
