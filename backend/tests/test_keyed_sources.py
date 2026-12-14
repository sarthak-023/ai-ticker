import json
from datetime import datetime, timezone

import httpx

from app.adapters import keyed
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)
FX = json.loads((FIXTURES / "keyed.json").read_text())


def test_producthunt(con):
    r = keyed.ingest_producthunt(con, FX["producthunt"], NOW)
    assert r == {"items": 2, "new_events": 2}
    t = {x["id"]: x for x in con.execute("SELECT * FROM tickers")}
    assert t["ph:901"]["sector"] == "audio" and t["ph:902"]["sector"] == "agents" and t["ph:901"]["urls"]["home"]


def test_replicate(con):
    assert keyed.ingest_replicate(con, FX["replicate"], NOW)["items"] == 2
    s = con.execute("SELECT value FROM signals WHERE ticker_id='rep:black-forest-labs/flux-3-schnell'").fetchone()
    assert s["value"] == 98000000


def test_youtube_links_to_ticker(con):
    from app import store
    store.upsert_ticker(con, "hf:Qwen/Qwen4-35B-A3B", kind="model", name="Qwen/Qwen4-35B-A3B")
    assert keyed.ingest_youtube(con, FX["youtube"], NOW)["new_events"] == 1
    assert con.execute("SELECT ticker_id FROM events WHERE id='yt:abc123'").fetchone()["ticker_id"] == "hf:Qwen/Qwen4-35B-A3B"


def test_all_skip_without_keys(monkeypatch, con):
    for v in ("PRODUCTHUNT_TOKEN", "REPLICATE_API_TOKEN", "YOUTUBE_API_KEY"):
        monkeypatch.delenv(v, raising=False)
    boom = httpx.Client(transport=httpx.MockTransport(lambda r: (_ for _ in ()).throw(AssertionError("no network"))))
    for raw in (keyed.fetch_producthunt(boom), keyed.fetch_replicate(boom), keyed.fetch_youtube(boom, NOW)):
        assert "skipped" in raw
    assert keyed.ingest_youtube(con, keyed.fetch_youtube(boom, NOW), NOW)["items"] == 0
