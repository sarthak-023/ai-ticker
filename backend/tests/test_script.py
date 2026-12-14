from types import SimpleNamespace

from app import script

D = {"date": "2026-12-14", "items": [
    {"title": "M0 gained +0.50 momentum in 24 h", "ticker_id": "t0", "detail": "gainer", "url": ""},
    {"title": "OpenAI: Something new", "ticker_id": None, "detail": "lab post", "url": "https://openai.com/x"},
    {"title": "New listing: V", "ticker_id": "v", "detail": "listing", "url": ""}]}


def test_template_structure_and_sources():
    s = script.make(D, client=False)
    assert s["writer"] == "template" and script.valid(s["script"], D)
    assert "SOURCE: https://openai.com/x" in s["script"] and "SOURCE: ai-ticker data (t0)" in s["script"]
    assert "Why it matters: it broke into the top 10" in s["script"]


class Fake:
    def __init__(self, text):
        self.text, self.messages = text, self

    def create(self, **kw):
        assert kw["model"] == "claude-opus-5-5"
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=self.text)])


def test_claude_rewrite_kept_only_if_structure_survives():
    good = script.template(D).replace("Here is what moved", "Hey everyone, here's what moved")
    assert script.make(D, client=Fake(good)) == {"script": good, "writer": "claude"}
    assert script.make(D, client=Fake("A nice script with no sources"))["writer"] == "template"
