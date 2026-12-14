import json
from datetime import datetime, timezone

import httpx

from app.adapters import reddit
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)


def raw():
    return {"listings": [json.loads((FIXTURES / "reddit_top.json").read_text())]}


def test_mentions_links_and_filters(con):
    r = reddit.ingest(con, raw(), NOW)
    assert r == {"items": 2, "new_events": 2}            # stickied + low-score skipped
    assert reddit.ingest(con, raw(), NOW)["new_events"] == 0
    s = con.execute("SELECT value FROM signals WHERE ticker_id='hf:unsloth/Qwen4-35B-A3B-GGUF'").fetchone()
    assert s["value"] == 1450
    assert con.execute("SELECT sector FROM tickers WHERE id='gh:someone/open-tts'").fetchone()["sector"] == "audio"


def test_skips_without_credentials(monkeypatch):
    monkeypatch.delenv("REDDIT_CLIENT_ID", raising=False)
    monkeypatch.delenv("REDDIT_CLIENT_SECRET", raising=False)
    client = httpx.Client(transport=httpx.MockTransport(lambda req: (_ for _ in ()).throw(AssertionError("no calls"))))
    out = reddit.fetch(client)
    assert out["listings"] == [] and "skipped" in out
