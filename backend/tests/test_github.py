import json
from datetime import datetime, timezone

import httpx

from app import store
from app.adapters import github
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)


def raw():
    return {"searches": [json.loads((FIXTURES / "gh_search.json").read_text())],
            "releases": {"HKUDS/Game-Anything": json.loads((FIXTURES / "gh_releases.json").read_text())}}


def test_ingest_repos_and_releases(con):
    r = github.ingest(con, raw(), NOW)
    assert r["items"] == 30 and r["new_events"] == 2
    first = store.counts(con)
    assert github.ingest(con, raw(), NOW)["new_events"] == 0 and store.counts(con) == first
    t = con.execute("SELECT * FROM tickers WHERE id='gh:HKUDS/Game-Anything'").fetchone()
    assert t["sector"] == "agents" and t["urls"]["github"].startswith("https://github.com/")
    stars = con.execute("SELECT value FROM signals WHERE ticker_id='gh:HKUDS/Game-Anything' AND metric='stars'").fetchone()
    assert stars["value"] == 7211
    titles = [e["title"] for e in con.execute("SELECT title FROM events ORDER BY ts")]
    assert titles[-1].startswith("HKUDS/Game-Anything released v0.1.3")


def test_stops_on_low_rate_limit():
    calls = []

    def handler(req):
        calls.append(req.url.path)
        return httpx.Response(200, json={"items": []}, headers={"x-ratelimit-limit": "5000", "x-ratelimit-remaining": "10"})

    out = github.fetch(httpx.Client(transport=httpx.MockTransport(handler)), NOW)
    assert len(calls) == 1 and out == {"searches": [], "releases": {}}


def test_waits_for_search_reset_then_continues():
    import time
    seq = iter([429, 200])
    slept = []

    def handler(req):
        code = next(seq)
        return httpx.Response(code, json={"items": []}, headers={
            "x-ratelimit-limit": "10", "x-ratelimit-remaining": "0" if code == 429 else "9",
            "x-ratelimit-reset": str(int(time.time()) + 5)})

    out = github.get(httpx.Client(transport=httpx.MockTransport(handler)), "/search/repositories", sleep=slept.append)
    assert out == {"items": []} and len(slept) == 1 and 0 < slept[0] <= 7
