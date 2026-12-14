from api_util import client_for
from app import store, tryit


def T(**kw):
    base = {"id": "x", "kind": "model", "name": "x", "urls": {}, "licence": "", "is_open": True}
    return {**base, **kw}


def test_licence_words():
    v = lambda lic, open_=True, kind="model": tryit.licence_verdict(lic, open_, kind)["verdict"]
    assert v("apache-2.0") == "yes" and v("MIT") == "yes" and v("gpl-3.0") == "yes"
    assert v("cc-by-nc-4.0") == "no" and v("llama3.3") == "conditions" and v("openrail++") == "conditions"
    assert v("") == "check" and v("other") == "check" and v("", False) == "api"


def test_commands_and_cost():
    g = tryit.facts(T(id="hf:unsloth/Qwen4-GGUF", urls={"hf": "https://huggingface.co/unsloth/Qwen4-GGUF"}), {})
    assert g["commands"][0]["code"] == "ollama run hf.co/unsloth/Qwen4-GGUF" and g["cost"].startswith("Free to download")
    o = tryit.facts(T(id="or:openai/gpt-x", is_open=False, urls={"openrouter": "https://openrouter.ai/openai/gpt-x"}),
                    {"price_in": 2.0, "price_out": 8.0})
    assert "openrouter.ai/chat?models=openai/gpt-x" in o["links"][0]["url"] and '"model": "openai/gpt-x"' in o["commands"][0]["code"]
    assert o["cost"].startswith("About $2 per million tokens in and $8") and o["licence"]["verdict"] == "api"
    r = tryit.facts(T(id="gh:a/b", kind="repo", urls={"github": "https://github.com/a/b"}, licence="MIT"), {})
    assert r["commands"][0]["code"] == "git clone https://github.com/a/b.git" and r["licence"]["verdict"] == "yes"
    s = tryit.facts(T(id="hf:spaces/a/b", kind="space", urls={"hf": "https://huggingface.co/spaces/a/b"}), {})
    assert s["links"][0]["label"] == "Open the live demo" and s["commands"] == []
    d = tryit.facts(T(id="hf:datasets/a/b", kind="dataset", urls={"hf": "u"}), {})
    assert 'load_dataset("a/b")' in d["commands"][0]["code"]


def test_endpoint(con):
    store.upsert_ticker(con, "gh:a/b", kind="repo", name="a/b", urls={"github": "https://github.com/a/b"}, licence="MIT")
    con.commit()
    r = client_for(con).get("/tickers/gh:a/b/tryit").json()
    assert r["licence"]["verdict"] == "yes" and r["links"][0]["url"] == "https://github.com/a/b"
    assert client_for(con).get("/tickers/nope/tryit").status_code == 404
