from datetime import datetime, timezone

import httpx

from api_util import client_for
from app import ingest


def test_runner_records_health(con, monkeypatch):
    now = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)
    monkeypatch.setitem(ingest.SOURCES, "hn", lambda c, n: {"hits": []})
    monkeypatch.setitem(ingest.SOURCES, "openrouter", lambda c, n: (_ for _ in ()).throw(RuntimeError("boom")))
    monkeypatch.setattr(ingest.enrich, "run", lambda con: {})
    ingest.run(con, only=["hn", "openrouter"], client=httpx.Client(), now=now)
    rows = {r["source"]: r for r in con.execute("SELECT * FROM source_runs")}
    assert rows["hn"]["ok"] and not rows["openrouter"]["ok"] and "boom" in rows["openrouter"]["error"]
    con.commit()
    s = {x["source"]: x for x in client_for(con).get("/sources").json()["sources"]}
    assert s["hn"]["last_ok"] and s["openrouter"]["last_ok"] is None and s["openrouter"]["last_error"].endswith("boom")
