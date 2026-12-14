from types import SimpleNamespace

from app import enrich, store


class FakeClaude:
    def __init__(self, text="A small open model that turns text prompts into short videos for creators.", stop="end_turn"):
        self.calls, self.text, self.stop = 0, text, stop
        self.messages = self

    def create(self, **kw):
        self.calls += 1
        assert kw["model"] == "claude-haiku-4-5"
        return SimpleNamespace(stop_reason=self.stop, content=[SimpleNamespace(type="text", text=self.text)])


def seed(con):
    store.upsert_ticker(con, "gh:a/b", kind="repo", name="a/b", sector="video",
                        description="Turn any prompt into a video. Runs locally on 8 GB. See https://x.y for more.")
    store.upsert_ticker(con, "gh:c/d", kind="repo", name="c/d", sector="tools", description="")
    con.commit()


def test_without_key_uses_description(con):
    seed(con)
    assert enrich.run(con, client=False) == {"claude": 0, "description": 1, "none": 1}
    line = con.execute("SELECT oneliner FROM tickers WHERE id='gh:a/b'").fetchone()["oneliner"]
    assert line == "Turn any prompt into a video." and len(line) <= 140


def test_with_claude_cached(con):
    seed(con)
    fake = FakeClaude()
    enrich.run(con, client=fake)
    assert fake.calls == 2
    enrich.run(con, client=fake)                 # cached: no new request for tickers that have a line
    assert fake.calls == 2 + 0
    assert con.execute("SELECT oneliner FROM tickers WHERE id='gh:a/b'").fetchone()["oneliner"].startswith("A small open")


def test_declined_or_overlong_falls_back(con):
    seed(con)
    enrich.run(con, client=FakeClaude(stop="refusal"))
    assert con.execute("SELECT oneliner FROM tickers WHERE id='gh:a/b'").fetchone()["oneliner"] == "Turn any prompt into a video."


def test_long_description_truncated():
    s = enrich.from_description("word " * 80, "x")
    assert len(s) <= 140 and s.endswith("…")
