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
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)

    def insert_later():
        time.sleep(2)
        with factory() as c:
            # an OLD source timestamp: the stream must still deliver it, because it was just stored
            store.add_event(c, "late-paper", ticker_id="t0", type="paper", title="Paper: old but new to us",
                            source="hf_papers", ts="2026-01-01T00:00:00Z")
    threading.Thread(target=insert_later, daemon=True).start()

    got, beats, t0 = None, 0, time.monotonic()
    with httpx.stream("GET", f"http://127.0.0.1:{port}/stream?timeout=15&poll=0.5", timeout=20) as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        for line in r.iter_lines():
            if line.startswith(": heartbeat"):
                beats += 1
            if line.startswith("data: "):
                got = json.loads(line[6:]); break
    elapsed = time.monotonic() - t0
    server.should_exit = True
    assert got and got["id"] == "late-paper" and got["ticker_name"] == "Model 0"
    assert elapsed < 15 and beats >= 1
