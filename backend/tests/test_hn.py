import json
from datetime import datetime, timezone

from app import links, store
from app.adapters import hn
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)
RAW = {"hits": [
    {"objectID": "1", "title": "Show HN: a tiny LLM inference engine", "url": "https://github.com/a/tiny-llm",
     "points": 120, "created_at": "2026-12-14T08:00:00Z"},
    {"objectID": "2", "title": "Qwen4 weights are out", "url": "https://huggingface.co/Qwen/Qwen4-35B-A3B",
     "points": 300, "created_at": "2026-12-14T07:00:00Z"},
    {"objectID": "3", "title": "My favourite bread recipe", "url": "https://example.com/bread",
     "points": 500, "created_at": "2026-12-14T06:00:00Z"},
    {"objectID": "4", "title": "OpenAI announces a new model", "url": "https://openai.com/x",
     "points": 50, "created_at": "2026-12-14T05:00:00Z"},
]}


def test_links():
    assert links.ticker_for("https://github.com/a/b/blob/main/x.md") == "gh:a/b"
    assert links.ticker_for("https://github.com/orgs/a") is None
    assert links.ticker_for("https://huggingface.co/datasets/x/y") == "hf:datasets/x/y"
    assert links.ticker_for("https://huggingface.co/papers/123") is None


def test_ai_filter_links_and_points(con):
    r = hn.ingest(con, RAW, NOW)
    assert r == {"items": 3, "new_events": 3}               # the bread story is not AI
    assert hn.ingest(con, RAW, NOW)["new_events"] == 0
    ev = {e["id"]: e for e in con.execute("SELECT * FROM events")}
    assert ev["hn:1"]["ticker_id"] == "gh:a/tiny-llm" and ev["hn:4"]["ticker_id"] is None
    p = con.execute("SELECT value FROM signals WHERE ticker_id='hf:Qwen/Qwen4-35B-A3B' AND metric='hn_points'").fetchone()
    assert p["value"] == 300


def test_recorded_fixture_runs(con):
    raw = json.loads((FIXTURES / "hn.json").read_text())
    r = hn.ingest(con, raw, NOW)
    assert 0 < r["items"] <= len(raw["hits"]) and store.counts(con)["events"] == r["items"]
