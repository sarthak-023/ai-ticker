"""Company (lab) pages: every model from one organisation plus its official posts, on one timeline.
Organisation = the owner part of a ticker id ('or:openai/…', 'hf:Qwen/…'), normalized with ALIASES."""
from collections import defaultdict

ALIASES = {  # owner (lower case) -> (key, display name)
    "openai": ("openai", "OpenAI"), "anthropic": ("anthropic", "Anthropic"), "google": ("google", "Google"),
    "google-deepmind": ("google", "Google"), "meta": ("meta", "Meta"), "meta-llama": ("meta", "Meta"), "facebook": ("meta", "Meta"),
    "meta-models": ("meta", "Meta"), "qwen": ("qwen", "Qwen (Alibaba)"), "deepseek-ai": ("deepseek", "DeepSeek"),
    "deepseek": ("deepseek", "DeepSeek"), "mistralai": ("mistral", "Mistral AI"), "x-ai": ("xai", "xAI"),
    "moonshotai": ("moonshot", "Moonshot AI"), "zai-org": ("zai", "Z.ai (GLM)"), "z-ai": ("zai", "Z.ai (GLM)"),
    "nvidia": ("nvidia", "NVIDIA"), "microsoft": ("microsoft", "Microsoft"), "amazon": ("amazon", "Amazon"),
    "cohere": ("cohere", "Cohere"), "coherelabs": ("cohere", "Cohere"), "baidu": ("baidu", "Baidu"),
    "xiaomi": ("xiaomi", "Xiaomi"), "xiaomimimo": ("xiaomi", "Xiaomi"), "stepfun-ai": ("stepfun", "StepFun"),
    "bytedance-seed": ("bytedance", "ByteDance"), "bytedance": ("bytedance", "ByteDance"), "minimax": ("minimax", "MiniMax"),
    "minimaxai": ("minimax", "MiniMax"), "ibm-granite": ("ibm", "IBM"), "lightricks": ("lightricks", "Lightricks"),
    "black-forest-labs": ("bfl", "Black Forest Labs"), "stabilityai": ("stability", "Stability AI"), "tencent": ("tencent", "Tencent"),
    "perplexity": ("perplexity", "Perplexity"), "upstage": ("upstage", "Upstage"), "ideogram-ai": ("ideogram", "Ideogram"),
    "thinkingmachines": ("thinkingmachines", "Thinking Machines"), "ai21": ("ai21", "AI21 Labs"), "writer": ("writer", "Writer"),
}
RSS_LAB = {"OpenAI": "openai", "Google DeepMind": "google", "Google AI": "google", "Mistral AI": "mistral", "NVIDIA": "nvidia",
           "Qwen": "qwen", "Hugging Face": None}


def org_of(tid):
    if ":" not in tid or "/" not in tid:
        return None
    owner = tid.split(":", 1)[1].removeprefix("datasets/").removeprefix("spaces/").split("/")[0].lower()
    return ALIASES.get(owner, (owner, None))


def labs(con, min_models=3):
    counts, names, latest = defaultdict(int), {}, {}
    for r in con.execute("SELECT id, first_seen FROM tickers WHERE kind='model'"):
        o = org_of(r["id"])
        if not o:
            continue
        key, display = o
        counts[key] += 1
        names[key] = display or names.get(key) or key
        latest[key] = max(latest.get(key, r["first_seen"]), r["first_seen"])
    out = [{"key": k, "name": names[k], "models": n, "latest": latest[k], "known": any(v[0] == k for v in ALIASES.values())}
           for k, n in counts.items() if n >= min_models or any(v[0] == k for v in ALIASES.values())]
    return sorted(out, key=lambda x: (-x["known"], -x["models"], x["name"]))


def lab(con, key):
    owners = [o for o, (k, _) in ALIASES.items() if k == key] or [key]
    name = next((d for o, (k, d) in ALIASES.items() if k == key), key)
    models = [dict(r) for r in con.execute(
        """SELECT id, kind, sector, name, oneliner, is_open, licence, first_seen, score, ch24 FROM tickers
           WHERE kind='model' AND lower(split_part(split_part(id, ':', 2), '/', 1)) = ANY(%s)
           ORDER BY first_seen DESC""", (owners,))]
    posts = []
    labels = [l for l, k in RSS_LAB.items() if k == key]
    for l in labels:
        posts += [dict(r) for r in con.execute(
            "SELECT id, title, url, ts, source FROM events WHERE source='rss' AND title LIKE %s ORDER BY ts DESC LIMIT 30", (l + ": %",))]
    timeline = sorted([{"when": m["first_seen"], "kind": "model", "title": m["name"], "ticker_id": m["id"], "url": ""} for m in models] +
                      [{"when": p["ts"], "kind": "post", "title": p["title"], "ticker_id": None, "url": p["url"]} for p in posts],
                      key=lambda x: x["when"], reverse=True)
    if not models and not posts:
        return None
    return {"key": key, "name": name, "models": models, "timeline": timeline[:60]}
