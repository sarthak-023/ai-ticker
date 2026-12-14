import json
from datetime import datetime, timezone

from app import store
from app.adapters import feeds
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)


def raw():
    return {"papers": json.loads((FIXTURES / "hf_papers.json").read_text()),
            "labs": {"OpenAI": (FIXTURES / "feed_openai.xml").read_text(),
                     "Mistral AI": (FIXTURES / "feed_mistral.xml").read_text(),
                     "Broken": "<<<not xml"}}


def test_papers_and_posts(con):
    r = feeds.ingest(con, raw(), NOW)
    assert r["papers"] == 25 and r["posts"] > 0
    assert feeds.ingest(con, raw(), NOW)["new_events"] == 0
    p = con.execute("SELECT * FROM tickers WHERE kind='paper' LIMIT 1").fetchone()
    assert p["sector"] == "research" and p["urls"]["arxiv"].startswith("https://arxiv.org/abs/")
    titles = [e["title"] for e in con.execute("SELECT title FROM events WHERE source='rss'")]
    assert any(t.startswith("OpenAI: ") for t in titles)


def test_old_posts_skipped(con):
    feeds.ingest(con, raw(), NOW)
    oldest = con.execute("SELECT min(ts) AS t FROM events WHERE source='rss'").fetchone()["t"]
    assert (NOW - oldest).days <= 14


def test_fetch_fails_soft():
    import httpx
    def handler(req):
        return httpx.Response(500)
    out = feeds.fetch(httpx.Client(transport=httpx.MockTransport(handler)))
    assert out == {"papers": [], "labs": {}}
