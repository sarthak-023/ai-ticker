"""Charts fill from our own runs: two runs a day apart give real deltas and two score points."""
import json
from datetime import timedelta

from app import score
from app.adapters import github
from conftest import FIXTURES
from test_github import NOW


def raw(bump=0):
    s = json.loads((FIXTURES / "gh_search.json").read_text())
    for r in s["items"]:
        r["stargazers_count"] += bump
    return {"searches": [s], "releases": {}}


def test_two_runs_give_history_and_real_delta(con):
    t1, t2 = NOW - timedelta(days=1), NOW
    github.ingest(con, raw(), t1); score.run(con, t1)
    github.ingest(con, raw(bump=100), t2); score.run(con, t2)
    pts = {r["ticker_id"]: r["n"] for r in con.execute(
        "SELECT ticker_id, count(*) AS n FROM signals WHERE metric='score' GROUP BY 1")}
    assert len(pts) == 30 and min(pts.values()) >= 2
    latest, past = score._latest_and_past(con, t2)
    v = score.velocities(latest["gh:HKUDS/Game-Anything"], past["gh:HKUDS/Game-Anything"], age_days=10)
    assert v["stars"] == 100                     # the real 24 h delta, not stars / age
    assert con.execute("SELECT count(*) AS n FROM tickers WHERE ch24 IS NOT NULL").fetchone()["n"] == 30
