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


def test_youtube_key_not_in_url_or_errors(con, monkeypatch):
    """T1.3.1: the key travels in a header, and a failing call stores no key or query string in the public error."""
    from app import ingest
    secret = "AIzaSECRET-do-not-show"
    monkeypatch.setenv("YOUTUBE_API_KEY", secret)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    seen = []

    def handler(req):
        seen.append(req)
        return httpx.Response(403, json={"error": "quota"})
    ingest.run(con, only=["youtube"], client=httpx.Client(transport=httpx.MockTransport(handler)))
    yt = [r for r in seen if r.url.host == "www.googleapis.com"]
    assert yt and secret not in str(yt[0].url) and yt[0].headers["X-goog-api-key"] == secret
    err = con.execute("SELECT error FROM source_runs WHERE source='youtube'").fetchone()["error"]
    assert err == "HTTPStatusError 403 from www.googleapis.com", err
    assert secret not in str(con.execute("SELECT * FROM source_runs").fetchall())


def test_safe_error_hides_query_strings_and_secrets():
    from app.errors import safe_error
    e = ValueError("failed https://api.example.com/x?key=abc123&q=1 token=zzz")
    out = safe_error(e)
    assert "abc123" not in out and "zzz" not in out and out.startswith("ValueError:")
