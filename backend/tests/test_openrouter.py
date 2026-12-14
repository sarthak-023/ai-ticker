import json
from datetime import datetime, timezone

from app import store
from app.adapters import openrouter
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)


def raw():
    return json.loads((FIXTURES / "openrouter.json").read_text())


def test_models_prices_and_new(con):
    r = openrouter.ingest(con, raw(), NOW)
    assert r["items"] == 23 and r["new_events"] > 0          # 40 in the fixture, 17 are :batch/~latest aliases
    assert openrouter.ingest(con, raw(), NOW)["new_events"] == 0
    assert con.execute("SELECT count(*) AS n FROM tickers WHERE id LIKE '%:batch' OR id LIKE 'or:~%'").fetchone()["n"] == 0
    t = con.execute("SELECT * FROM tickers WHERE id='or:openai/gpt-6.3-astra'").fetchone()
    assert t["sector"] == "llm" and t["is_open"] is False
    p = {s["metric"]: s["value"] for s in con.execute(
        "SELECT metric, value FROM signals WHERE ticker_id='or:openai/gpt-6.3-astra'")}
    assert p["price_in"] == 8.0 and p["price_out"] == 40.0 and p["context"] == 1050000
    ev = con.execute("SELECT title FROM events WHERE id='or:new:openai/gpt-6.3-astra'").fetchone()
    assert ev["title"] == "New on OpenRouter: OpenAI: GPT-6.3 Astra"


def test_open_weights_share_hf_ticker(con):
    openrouter.ingest(con, raw(), NOW)
    ids = [m["hugging_face_id"] for m in raw()["data"] if m.get("hugging_face_id")]
    if ids:
        assert con.execute("SELECT is_open FROM tickers WHERE id=%s", (f"hf:{ids[0]}",)).fetchone()["is_open"]


def test_sector_and_price_parsing():
    assert openrouter.sector_of({"id": "x/y", "architecture": {"output_modalities": ["image"]}}) == "image"
    assert openrouter.sector_of({"id": "x/qwen-coder", "architecture": {"output_modalities": ["text"]}}) == "code"
    assert openrouter.per_million("-1") is None and openrouter.per_million(None) is None
