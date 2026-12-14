import xml.etree.ElementTree as ET

from psycopg.types.json import Jsonb

from api_util import client_for, seed
from app import store


def test_peers_and_compare(con):
    seed(con)
    store.upsert_benchmark(con, "t0", "GPQA Diamond", 80, source="epoch", independent=True, category="reasoning", unit="%")
    store.upsert_ticker(con, "t9", kind="model", name="Model 9", sector="llm")
    con.commit()
    c = client_for(con)
    p = c.get("/tickers/t0/peers").json()["peers"]
    assert p and all(x["id"] != "t0" for x in p)
    m = c.get("/compare?ids=t0,t1").json()
    assert [x["id"] for x in m["models"]] == ["t0", "t1"]
    row = m["groups"][0]["rows"][0]
    assert row["cells"]["t0"]["source"] == "epoch" and row["cells"]["t1"] is None
    assert c.get("/compare?ids=").status_code in (400, 422)


def test_digest_and_rss(con):
    seed(con)
    con.execute("INSERT INTO digests (date, items, text) VALUES ('2026-12-13', %s, 'Quiet day & co.')",
                (Jsonb([{"title": "Model 2 jumps <big>", "ticker_id": "t2"}]),))
    con.commit()
    c = client_for(con)
    assert c.get("/digest/2026-12-13").json()["text"] == "Quiet day & co."
    assert c.get("/digest/today").json()["date"] == "2026-12-13"
    assert c.get("/digest/2020-01-01").status_code == 404
    r = c.get("/digest.rss")
    assert r.headers["content-type"].startswith("application/rss+xml")
    root = ET.fromstring(r.text)                                    # parses as XML
    assert root.find("channel/item/title").text == "Closing bell — 2026-12-13"
