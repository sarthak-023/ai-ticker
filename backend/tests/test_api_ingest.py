from api_util import client_for, seed
from app import main


def test_ingest_requires_secret(con, monkeypatch):
    c = client_for(con)
    ran = []
    monkeypatch.setattr(main, "_run_ingest", lambda: ran.append(1))
    monkeypatch.setenv("INGEST_SECRET", "s3cret")
    assert c.post("/ingest/run").status_code == 401
    assert c.post("/ingest/run", headers={"Authorization": "Bearer wrong"}).status_code == 401
    r = c.post("/ingest/run", headers={"Authorization": "Bearer s3cret"})
    assert r.status_code == 202 and ran == [1]
    monkeypatch.delenv("INGEST_SECRET")
    assert c.post("/ingest/run", headers={"Authorization": "Bearer "}).status_code == 401   # unset secret never opens


def test_board_cache_ttl(con, monkeypatch):
    seed(con)
    c = client_for(con)
    main._cache.clear()
    calls = []
    real = main._board
    monkeypatch.setattr(main, "_board", lambda *a: calls.append(1) or real(*a))
    clock = [1000.0]
    monkeypatch.setattr(main.time, "monotonic", lambda: clock[0])
    c.get("/boards/top"); c.get("/boards/top")
    assert len(calls) == 1                       # served from cache within 60 s
    clock[0] += 61
    c.get("/boards/top")
    assert len(calls) == 2                       # recomputed after the TTL
    c.get("/boards/top?sector=llm")
    assert len(calls) == 3                       # different key


def test_cron_requires_secret(con, monkeypatch):
    c = client_for(con)
    monkeypatch.setattr(main, "_run_mode", lambda m: {"ran": m})
    monkeypatch.setenv("CRON_SECRET", "cs")
    assert c.get("/cron/data").status_code == 401
    assert c.get("/cron/data", headers={"Authorization": "Bearer cs"}).json()["report"] == {"ran": "data"}
    assert c.get("/cron/nope", headers={"Authorization": "Bearer cs"}).status_code == 404
