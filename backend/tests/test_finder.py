from app import finder

CASES = [  # real-style requests -> (sector, collection)
    ("clone my voice", ("audio", None)),
    ("free model for coding on my laptop", ("code", "runs-on-a-laptop")),
    ("make a short video from a photo", ("video", None)),
    ("cheapest model to summarize emails", ("llm", "cheapest-per-token")),
    ("generate a logo for my startup", ("image", "free-for-commercial-use")),
    ("an agent that can automate my browser", ("agents", None)),
    ("transcribe podcasts offline", ("audio", "runs-on-a-laptop")),
    ("best open source model for chat", ("llm", "best-open-model")),
    ("latest robot models", ("robotics", "new-this-week")),
    ("dataset to train a translation model", ("datasets", None)),
]


def test_at_least_8_of_10():
    ok = [(q, finder.parse(q)) for q, _ in CASES]
    hits = sum((p["sector"], p["collection"]) == exp for (q, p), (_, exp) in zip(ok, CASES))
    misses = [(q, p["sector"], p["collection"]) for (q, p), (_, exp) in zip(ok, CASES) if (p["sector"], p["collection"]) != exp]
    assert hits >= 8, misses


def test_find_returns_reasons(con):
    from app import store
    store.upsert_ticker(con, "hf:a/voice-tts", kind="model", name="a/voice-tts", sector="audio")
    store.upsert_ticker(con, "hf:a/chat", kind="model", name="a/chat", sector="llm")
    con.execute("UPDATE tickers SET score=1")
    con.commit()
    r = finder.find(con, "clone my voice")
    assert r["understood"]["sector"] == "audio" and [i["ticker"]["id"] for i in r["items"]] == ["hf:a/voice-tts"]
    assert r["items"][0]["reason"].startswith("In audio")
