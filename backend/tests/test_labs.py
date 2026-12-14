from datetime import datetime, timedelta, timezone

from api_util import client_for
from app import labs, store

NOW = datetime(2026, 12, 14, tzinfo=timezone.utc)


def test_org_normalization():
    assert labs.org_of("or:openai/gpt-6") == ("openai", "OpenAI")
    assert labs.org_of("hf:Qwen/Qwen4-35B") == ("qwen", "Qwen (Alibaba)")
    assert labs.org_of("hf:meta-llama/Llama-5") == labs.org_of("or:meta/muse") == ("meta", "Meta")
    assert labs.org_of("arxiv:2612.1") is None


def test_index_and_page(con):
    store.upsert_ticker(con, "or:openai/gpt-6", kind="model", name="OpenAI: GPT-6", first_seen=NOW - timedelta(days=30))
    store.upsert_ticker(con, "or:openai/gpt-6.3", kind="model", name="OpenAI: GPT-6.3", first_seen=NOW - timedelta(days=2))
    store.upsert_ticker(con, "hf:someone/tiny", kind="model", name="someone/tiny")
    store.add_event(con, "rss:1", ticker_id=None, type="release", title="OpenAI: Introducing GPT-6.3", source="rss", ts=NOW - timedelta(days=1), url="https://openai.com/x")
    con.commit()
    c = client_for(con)
    idx = {l["key"]: l for l in c.get("/labs").json()["labs"]}
    assert idx["openai"]["models"] == 2 and idx["openai"]["name"] == "OpenAI" and "someone" not in idx
    p = c.get("/labs/OpenAI").json()
    assert [m["id"] for m in p["models"]] == ["or:openai/gpt-6.3", "or:openai/gpt-6"]
    assert [t["kind"] for t in p["timeline"]][:2] == ["post", "model"] and p["timeline"][0]["title"].startswith("OpenAI: Introducing")
    assert c.get("/labs/nobody").status_code == 404
