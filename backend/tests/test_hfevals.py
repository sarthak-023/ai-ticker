import json
from datetime import datetime, timezone

from app import store
from app.adapters import hfevals
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, 10, tzinfo=timezone.utc)


def test_self_reported_rows(con):
    store.upsert_ticker(con, "hf:Qwen/Qwen4-35B-A3B", kind="model", name="Qwen/Qwen4-35B-A3B", sector="llm")
    con.commit()
    raw = json.loads((FIXTURES / "hf_evals.json").read_text())
    assert hfevals.ingest(con, raw, NOW)["items"] == 6
    hfevals.ingest(con, raw, NOW)
    rows = con.execute("SELECT * FROM benchmarks").fetchall()
    assert len(rows) == 6 and not any(r["independent"] for r in rows) and {r["source"] for r in rows} == {"hf"}
    g = [r for r in rows if r["benchmark"] == "GPQA Diamond"][0]
    assert g["score"] == 86.9 and g["category"] == "reasoning" and g["setting"].startswith("self-reported")
    assert str(g["measured_at"]) == "2026-12-04"
