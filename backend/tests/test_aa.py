import json
from datetime import datetime, timezone

from app.adapters import bench_openrouter, openrouter
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)


def raw():
    return json.loads((FIXTURES / "openrouter_bench.json").read_text())


def test_aa_and_design_arena_rows(con):
    openrouter.ingest(con, raw(), NOW)                    # tickers first
    r = bench_openrouter.ingest(con, raw(), NOW)
    assert r["items"] > 0
    again = bench_openrouter.ingest(con, raw(), NOW)
    n = con.execute("SELECT count(*) AS n FROM benchmarks").fetchone()["n"]
    assert again["items"] == r["items"] == n             # idempotent: upsert, not duplicate
    rows = con.execute("SELECT * FROM benchmarks WHERE ticker_id='or:openai/gpt-6.3-astra'").fetchall()
    by = {x["benchmark"]: x for x in rows}
    assert by["AA Intelligence Index"]["score"] == 64 and by["AA Intelligence Index"]["source"] == "aa"
    assert by["AA Intelligence Index"]["independent"] and by["AA Intelligence Index"]["category"] == "reasoning"
    assert by["AA Finance & Accounting Index"]["score"] == 61
    assert "AA Coding Index" not in by                    # null in the source -> no row, never a guess
    gd = by["Design Arena · models/gamedev"]
    assert gd["score"] == 1621 and gd["unit"] == "Elo" and gd["category"] == "preference"


def test_unknown_tickers_skipped(con):
    assert bench_openrouter.ingest(con, raw(), NOW)["items"] == 0
