import copy
import json
from datetime import datetime, timedelta, timezone

from api_util import client_for
from app.adapters import openrouter
from conftest import FIXTURES

T0 = datetime(2026, 12, 13, tzinfo=timezone.utc)


def test_price_change_event_and_endpoint(con):
    raw = json.loads((FIXTURES / "openrouter.json").read_text())
    openrouter.ingest(con, raw, T0)
    assert con.execute("SELECT count(*) AS n FROM events WHERE type='price'").fetchone()["n"] == 0     # first sight: no change
    cheaper = copy.deepcopy(raw)
    m = next(x for x in cheaper["data"] if x["id"] == "openai/gpt-6.3-astra")
    m["pricing"]["prompt"] = "0.000006"                                                                # $8 -> $6 per M
    openrouter.ingest(con, cheaper, T0 + timedelta(hours=1))
    openrouter.ingest(con, cheaper, T0 + timedelta(hours=2))                                           # unchanged again: no event
    ev = con.execute("SELECT * FROM events WHERE type='price'").fetchall()
    assert len(ev) == 1 and "input $8 → $6 (-25%)" in ev[0]["title"]
    con.commit()
    d = client_for(con).get("/prices").json()
    assert d["changes"][0]["title"] == ev[0]["title"]
    assert any(r["id"] == "or:openai/gpt-6.3-astra" and r["price_in"] == 6 for r in d["current"])
