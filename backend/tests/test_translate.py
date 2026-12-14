from types import SimpleNamespace

from api_util import client_for
from app import store, translate


class Fake:
    def __init__(self):
        self.calls = []
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw["messages"][0]["content"])
        assert kw["model"] == "claude-haiku-4-5"
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text="अनुवाद")])


def test_cached_one_call_per_ticker_and_language(con):
    store.upsert_ticker(con, "a", kind="model", name="a")
    con.execute("UPDATE tickers SET oneliner='A fast model for chat.'")
    con.commit()
    f = Fake()
    assert translate.run(con, client=f, langs=("hi", "es"))["translated"] == 2
    translate.run(con, client=f, langs=("hi", "es"))
    assert len(f.calls) == 2 and "Hindi" in f.calls[0]
    assert translate.get(con, "a", "hi") == "अनुवाद" and translate.get(con, "a", "en") is None
    assert translate.run(con, client=False)["skipped"]
    con.commit()
    c = client_for(con)
    assert c.get("/tickers/a/oneliner?lang=hi").json() == {"lang": "hi", "text": "अनुवाद"}
    assert c.get("/tickers/a/oneliner?lang=zh").json() == {"lang": "en", "text": "A fast model for chat."}
