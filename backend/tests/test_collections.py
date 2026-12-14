from datetime import datetime, timedelta, timezone

from app import collections_ as C
from app import store


def model(con, tid, name=None, is_open=True, licence="", score=1.0, price=None, aa=None, first_seen=None, kind="model"):
    store.upsert_ticker(con, tid, kind=kind, name=name or tid, is_open=is_open, licence=licence, first_seen=first_seen)
    con.execute("UPDATE tickers SET score=%s WHERE id=%s", (score, tid))
    if price is not None:
        store.add_signal(con, tid, "openrouter", "price_in", price, datetime.now(timezone.utc))
    if aa is not None:
        store.upsert_benchmark(con, tid, "AA Intelligence Index", aa, source="aa", independent=True)


def test_size_parse():
    assert C.size_b("Qwen/Qwen3.8-27B") == 27 and C.size_b("x/X-35B-A3B") == 35 and C.size_b("gemma-4-2b-it") == 2
    assert C.size_b("claude-opus") is None
    assert C.size_b("mistralai/Mistral-Large-4-1T-A52B") == 1000 and C.size_b("x/Y-26B-A4B") == 26


def test_rules(con):
    model(con, "hf:a/Small-8B", licence="apache-2.0", score=3)
    model(con, "hf:a/Big-400B", licence="apache-2.0", score=5, aa=60)
    model(con, "hf:a/Thing-GGUF", score=2)
    model(con, "hf:a/NC-7B", licence="cc-by-nc-4.0", score=4)
    model(con, "or:x/closed", is_open=False, price=10, aa=70)
    model(con, "or:x/cheap", is_open=False, price=0.2, aa=65)
    model(con, "or:x/cheap-bad", is_open=False, price=0.05, aa=20)
    model(con, "gh:a/old", kind="repo", first_seen=datetime.now(timezone.utc) - timedelta(days=30))
    store.upsert_benchmark(con, "or:x/closed", "SWE-bench Verified", 70, source="epoch", independent=True, category="coding")
    store.upsert_benchmark(con, "or:x/cheap", "SWE-bench Verified", 60, source="epoch", independent=True, category="coding")
    store.upsert_benchmark(con, "hf:a/Small-8B", "SWE-bench Verified", 99, source="hf", independent=False, category="coding")
    con.commit()
    ids = lambda k: [i["ticker"]["id"] for i in C.collection(con, k)["items"]]
    assert ids("best-for-coding") == ["or:x/closed", "or:x/cheap"]               # self-reported 99 not counted
    assert set(ids("runs-on-a-laptop")) == {"hf:a/Small-8B", "hf:a/Thing-GGUF", "hf:a/NC-7B"} and "hf:a/Big-400B" not in ids("runs-on-a-laptop")
    assert ids("free-for-commercial-use") == ["hf:a/Big-400B", "hf:a/Small-8B"]
    assert ids("cheapest-per-token")[0] == "or:x/cheap"                          # cheap-bad is below the median quality
    assert ids("best-open-model") == ["hf:a/Big-400B"]
    assert "gh:a/old" not in ids("new-this-week") and "hf:a/Small-8B" in ids("new-this-week")
    assert all(i["reason"] for k in C.META for i in C.collection(con, k)["items"])
