import json
from datetime import datetime, timezone

from app import store
from app.adapters import hf
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)


def raw():
    return json.loads((FIXTURES / "hf_trending.json").read_text())


def test_ingest_shapes_and_idempotent(con):
    r = hf.ingest(con, raw(), NOW)
    assert r["items"] == 60 and r["new_events"] == 60
    first = store.counts(con)
    assert hf.ingest(con, raw(), NOW)["new_events"] == 0
    assert store.counts(con) == first
    sectors = {row["sector"] for row in con.execute("SELECT DISTINCT sector FROM tickers")}
    assert {"llm", "datasets", "video", "audio"} <= sectors
    q = con.execute("SELECT * FROM tickers WHERE id='hf:Qwen/Qwen4-35B-A3B'").fetchone()
    assert q["kind"] == "model" and q["urls"]["hf"].endswith("Qwen/Qwen4-35B-A3B")
    m = {r["metric"] for r in con.execute("SELECT metric FROM signals WHERE ticker_id='hf:Qwen/Qwen4-35B-A3B'")}
    assert m == {"likes", "downloads", "trend_rank"}


def test_sector_examples(con):
    hf.ingest(con, raw(), NOW)
    s = {r["id"]: r["sector"] for r in con.execute("SELECT id, sector FROM tickers")}
    assert s["hf:Lightricks/LTX-2.5"] == "video"
    assert s["hf:CohereLabs/cohere-transcribe-2.0"] == "audio"
    assert s["hf:ACE-Music/ACE-Music-V1-Flash"] == "audio"
    assert s["hf:datasets/Vyber07/cyber-security"] == "datasets"
