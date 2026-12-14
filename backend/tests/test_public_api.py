from api_util import client_for, seed
from app import keys, main


def test_keys_and_rate_limit(con, monkeypatch):
    seed(con)
    k = keys.create(con, "test", per_minute=3)
    con.commit()
    c = client_for(con)
    keys._hits.clear()
    assert c.get("/v1/tape").status_code == 401
    assert c.get("/v1/tape", headers={"X-API-Key": "nope"}).status_code == 401
    codes = [c.get("/v1/boards/top", headers={"X-API-Key": k}).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]
    r = c.get("/v1/boards/top", headers={"X-API-Key": k})
    assert r.status_code == 429 and "retry" in r.json()["detail"].lower()


def test_v1_routes_shapes(con):
    seed(con)
    k = keys.create(con, "shape", per_minute=100)
    con.commit()
    c = client_for(con)
    h = {"X-API-Key": k}
    assert len(c.get("/v1/tape?limit=2", headers=h).json()["events"]) == 2
    assert c.get("/v1/tickers/t0", headers=h).json()["ticker"]["id"] == "t0"
    assert "groups" in c.get("/v1/compare?ids=t0,t1", headers=h).json()


def test_digest_script_endpoint(con):
    from psycopg.types.json import Jsonb
    seed(con)
    con.execute("INSERT INTO digests (date, items, text) VALUES ('2026-12-14', %s, 'x')",
                (Jsonb([{"title": "A", "ticker_id": "t0", "detail": "top", "url": ""}]),))
    con.commit()
    r = client_for(con).get("/digest/2026-12-14/script").json()
    assert r["writer"] in ("template", "claude") and "STORY 1" in r["script"]
