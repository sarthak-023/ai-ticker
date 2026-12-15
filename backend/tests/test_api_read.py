from api_util import client_for, seed


def test_tape(con):
    seed(con); c = client_for(con)
    ev = c.get("/tape?limit=3").json()["events"]
    assert len(ev) == 3 and all({"source", "ts", "title"} <= e.keys() for e in ev)
    assert c.get("/tape?type=mention").json()["events"][0]["id"] == "m1"
    assert {e["sector"] for e in c.get("/tape?sector=video").json()["events"]} == {"video"}
    since = ev[0]["ts"]
    assert c.get("/tape", params={"since": since}).json()["events"] == []


def test_boards(con):
    seed(con); c = client_for(con)
    g = c.get("/boards/gainers").json()
    assert [t["id"] for t in g["tickers"]] == ["t2", "t0"] and g["as_of"] and g["source"]
    assert [t["id"] for t in c.get("/boards/losers").json()["tickers"]] == ["t1"]
    assert [t["id"] for t in c.get("/boards/new").json()["tickers"]] == ["t2"]
    assert [t["id"] for t in c.get("/boards/talked").json()["tickers"]] == ["t1"]
    assert [t["id"] for t in c.get("/boards/top?sector=llm").json()["tickers"]] == ["t0", "t1"]
    assert c.get("/boards/nope").status_code == 404


def test_ticker_search_sectors(con):
    seed(con); c = client_for(con)
    t = c.get("/tickers/t0").json()
    assert t["ticker"]["oneliner"] == "line 0" and t["series"]["stars"]["source"] == "github"
    assert len(t["series"]["stars"]["points"]) == 2 and t["events"]
    assert c.get("/tickers/nope").status_code == 404
    assert [x["id"] for x in c.get("/search?q=Model 2").json()["tickers"]] == ["t2"]
    s = {x["sector"]: x for x in c.get("/sectors").json()["sectors"]}
    assert s["llm"]["tickers"] == 2 and s["llm"]["leader"] == "t0"


def test_admin_routes_need_secret(con, monkeypatch):
    """T1.6.2: the review list needs the ingest secret; the API docs are off when VERCEL_ENV is production."""
    import importlib
    import sys
    from fastapi.testclient import TestClient
    monkeypatch.setenv("INGEST_SECRET", "s3cret")
    c = client_for(con)
    assert c.get("/review/aliases").status_code == 401
    assert c.get("/review/aliases", headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert c.get("/review/aliases", headers={"Authorization": "Bearer s3cret"}).status_code == 200
    assert c.get("/docs").status_code == 200                                   # local: docs stay on
    monkeypatch.setenv("VERCEL_ENV", "production")
    prod = importlib.reload(sys.modules["app.main"])
    try:
        pc = TestClient(prod.app)
        assert pc.get("/docs").status_code == 404 and pc.get("/openapi.json").status_code == 404
    finally:
        monkeypatch.delenv("VERCEL_ENV")
        importlib.reload(sys.modules["app.main"])
