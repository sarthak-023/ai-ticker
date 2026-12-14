from datetime import datetime, timezone

from app import aliases, store
from app.adapters import epoch
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)


def test_split_effort():
    assert epoch.split_effort("gpt-5-mini-2025-08-07_medium") == ("gpt-5-mini-2025-08-07", "medium")
    assert epoch.split_effort("claude-opus-4-6") == ("claude-opus-4-6", "")


def test_rows_percent_setting_and_unmatched(con):
    store.upsert_ticker(con, "or:openai/gpt-5-mini", kind="model", name="OpenAI: GPT-5 Mini")
    con.commit()
    raw = (FIXTURES / "epoch_sample.zip").read_bytes()
    r = epoch.ingest(con, raw, NOW)
    assert r["items"] == 75 and r["matched"] >= 1
    rows = con.execute("SELECT * FROM benchmarks WHERE ticker_id='or:openai/gpt-5-mini'").fetchall()
    swe = [x for x in rows if x["benchmark"] == "SWE-bench Verified" and x["setting"] == "effort medium"]
    assert swe and round(swe[0]["score"], 2) == 64.67 and swe[0]["unit"] == "%" and swe[0]["source"] == "epoch"
    assert all(0 <= x["score"] <= 100 for x in con.execute("SELECT score FROM benchmarks"))
    assert len(aliases.unmatched(con, "epoch")) > 0          # the rest wait for review, nothing is guessed
