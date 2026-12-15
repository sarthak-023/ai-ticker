"""The live tape: a real server, a real SSE client, and an event inserted mid-stream."""
import json
import socket
import threading
import time
from contextlib import contextmanager

import httpx
import uvicorn

from app import main, store
from app.db import connect, url


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def test_new_event_reaches_client_within_15s(con, monkeypatch):
    store.upsert_ticker(con, "t0", kind="model", name="Model 0", sector="llm")
    con.commit()
    dsn = url(test=True)

    @contextmanager
    def factory():
        c = connect(dsn); c.autocommit = True
        try:
            yield c
        finally:
            c.close()
    main.app.dependency_overrides[main.stream_db] = lambda: factory
    monkeypatch.setattr(main, "HEARTBEAT", 1.0)
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=port, log_level="warning", lifespan="off"))
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    while not server.started:
        time.sleep(0.05)

    def insert_later():
        time.sleep(3)                                     # after the first heartbeat (polls are 2 s apart)
        with factory() as c:
            # an OLD source timestamp: the stream must still deliver it, because it was just stored
            store.add_event(c, "late-paper", ticker_id="t0", type="paper", title="Paper: old but new to us",
                            source="hf_papers", ts="2026-01-01T00:00:00Z")
    threading.Thread(target=insert_later, daemon=True).start()

    got, beats, t0 = None, 0, time.monotonic()
    with httpx.stream("GET", f"http://127.0.0.1:{port}/stream?timeout=15&poll=2", timeout=20) as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        for line in r.iter_lines():
            if line.startswith(": heartbeat"):
                beats += 1
            if line.startswith("data: "):
                got = json.loads(line[6:]); break
    elapsed = time.monotonic() - t0
    server.should_exit = True
    th.join(timeout=15)                             # let in-flight stream reads finish before the next test drops the schema
    assert got and got["id"] == "late-paper" and got["ticker_name"] == "Model 0"
    assert elapsed < 15 and beats >= 1


def test_idle_streams_do_not_starve_other_requests(con, monkeypatch):
    """60 open streams (more than the 40-thread pool) must not block a normal request."""
    from contextlib import contextmanager
    dsn = url(test=True)

    @contextmanager
    def factory():
        c = connect(dsn); c.autocommit = True
        try:
            yield c
        finally:
            c.close()
    main.app.dependency_overrides[main.stream_db] = lambda: factory
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=port, log_level="warning", lifespan="off"))
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    while not server.started:
        time.sleep(0.05)
    clients = [httpx.Client(timeout=30) for _ in range(60)]
    streams = [c.stream("GET", f"http://127.0.0.1:{port}/stream?timeout=20&poll=5") for c in clients]
    for s in streams:
        s.__enter__()
    t0 = time.monotonic()
    r = httpx.get(f"http://127.0.0.1:{port}/health", timeout=10)
    took = time.monotonic() - t0
    for s in streams:
        s.__exit__(None, None, None)
    server.should_exit = True
    th.join(timeout=15)                             # let in-flight stream reads finish before the next test drops the schema
    assert r.status_code == 200 and took < 2, took


def test_stream_bounds(con, monkeypatch):
    """T1.1.1: polling faster than every 2 s is refused, and every stream ends by STREAM_MAX, even with timeout=0."""
    from fastapi.testclient import TestClient
    dsn = url(test=True)

    @contextmanager
    def factory():
        c = connect(dsn); c.autocommit = True
        try:
            yield c
        finally:
            c.close()
    main.app.dependency_overrides[main.stream_db] = lambda: factory
    assert TestClient(main.app).get("/stream?poll=0.5").status_code == 422
    monkeypatch.setattr(main, "STREAM_MAX", 2.0)
    port = free_port()
    server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=port, log_level="warning", lifespan="off"))
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    while not server.started:
        time.sleep(0.05)
    took = {}
    for q in ("timeout=0&poll=2", "timeout=600&poll=2"):
        t0 = time.monotonic()
        with httpx.stream("GET", f"http://127.0.0.1:{port}/stream?{q}", timeout=20) as r:
            for _ in r.iter_lines():
                pass
        took[q] = time.monotonic() - t0
    server.should_exit = True
    th.join(timeout=15)                             # let in-flight stream reads finish before the next test drops the schema
    assert all(t < 6 for t in took.values()), took        # ended by the cap (2 s + one poll), not after 600 s
