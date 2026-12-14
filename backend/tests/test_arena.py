import json
from datetime import datetime, timezone

from app import aliases, store
from app.adapters import arena
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)


def raw():
    return {"text": json.loads((FIXTURES / "arena_text.json").read_text()),
            "text_to_video": json.loads((FIXTURES / "arena_t2v.json").read_text())}


def test_norm_and_variant():
    assert aliases.split_variant("Claude Opus 5.5 (High)") == ("Claude Opus 5.5", "High")
    assert aliases.norm("Claude Opus 5.5 (High)") == aliases.norm("Anthropic: Claude Opus 5.5") == "claudeopus5.5"
    assert aliases.norm("kling-4.0-20261103") == "kling4.0"
    assert aliases.norm("google/gemini-3.8-flash-preview") == "gemini3.8flashpreview"   # a preview is not the GA model


def test_elo_rows_dated_per_arena(con):
    store.upsert_ticker(con, "or:anthropic/claude-opus-5.5", kind="model", name="Anthropic: Claude Opus 5.5")
    store.upsert_ticker(con, "or:kling/kling-4.0", kind="model", name="Kling: Kling 4.0", sector="video")
    con.commit()
    r = arena.ingest(con, raw(), NOW)
    assert r["items"] == 120 and r["matched"] >= 2
    b = {(x["benchmark"], x["setting"]): x for x in con.execute("SELECT * FROM benchmarks")}
    opus = b[("Arena Text", "High")]
    assert opus["ticker_id"] == "or:anthropic/claude-opus-5.5" and round(opus["score"]) == 1514
    assert str(opus["measured_at"]) == "2026-11-22" and opus["unit"].startswith("Elo (±")
    assert ("Arena Text-to-Video", "default") in b
    assert len(aliases.unmatched(con, "arena")) == 120 - r["matched"]
