"""How a newcomer can try a ticker: links, a command to run, what it costs and whether it can be used
commercially, in plain words. Only facts we hold (urls, licence, prices, kind) are used; when we don't
know, we say "check" instead of guessing."""
import re

COMMERCIAL_YES = {"apache-2.0", "mit", "bsd-2-clause", "bsd-3-clause", "isc", "mpl-2.0", "cc-by-4.0", "cc-by-sa-4.0",
                  "unlicense", "cc0-1.0", "zlib", "bsl-1.0", "0bsd", "postgresql"}
COPYLEFT = {"gpl-2.0", "gpl-3.0", "lgpl-2.1", "lgpl-3.0", "agpl-3.0"}
CONDITIONS = ("llama", "gemma", "openrail", "qwen", "deepseek", "falcon", "mistral-research", "nvidia-open-model")


def licence_verdict(licence, is_open, kind):
    lic = (licence or "").lower()
    if kind == "model" and is_open is False:
        return {"verdict": "api", "text": "Closed model: use it through the provider's API, under the provider's terms."}
    if not lic or lic in ("other", "unknown", "noassertion"):
        return {"verdict": "check", "text": "Licence not stated by the source. Check the project page before using it commercially."}
    if lic in COMMERCIAL_YES:
        return {"verdict": "yes", "text": f"Commercial use allowed ({licence})."}
    if lic in COPYLEFT:
        return {"verdict": "yes", "text": f"Commercial use allowed, but changes you distribute must stay open ({licence})."}
    if "nc" in lic.split("-") or "non-commercial" in lic or "noncommercial" in lic:
        return {"verdict": "no", "text": f"Non-commercial only ({licence})."}
    if any(c in lic for c in CONDITIONS):
        return {"verdict": "conditions", "text": f"Commercial use allowed with conditions ({licence}). Read the licence terms."}
    return {"verdict": "check", "text": f"Licence: {licence}. Check its terms before commercial use."}


def facts(t, prices):
    """t: ticker row (id, kind, name, urls, licence, is_open); prices: {"price_in": x, "price_out": y}."""
    tid, urls, name = t["id"], t["urls"] or {}, t["name"]
    links, commands = [], []
    if tid.startswith("hf:spaces/"):
        links.append({"label": "Open the live demo", "url": urls.get("hf")})
    elif tid.startswith("hf:datasets/"):
        repo = tid.removeprefix("hf:datasets/")
        links.append({"label": "Browse the dataset", "url": urls.get("hf")})
        commands.append({"label": "Load it in Python", "code": f'from datasets import load_dataset\nds = load_dataset("{repo}")'})
    elif tid.startswith("hf:"):
        repo = tid.removeprefix("hf:")
        links.append({"label": "Model page on Hugging Face", "url": urls.get("hf")})
        if re.search(r"gguf", repo, re.I):
            commands.append({"label": "Run it on your computer (Ollama)", "code": f"ollama run hf.co/{repo}"})
        else:
            commands.append({"label": "Download it (Hugging Face CLI)", "code": f"hf download {repo}"})
    if urls.get("openrouter"):
        or_id = urls["openrouter"].rstrip("/").split("openrouter.ai/", 1)[-1]
        links.append({"label": "Try it in the OpenRouter chat", "url": f"https://openrouter.ai/chat?models={or_id}"})
        commands.append({"label": "Call it from code (OpenRouter API)", "code":
                         f'curl https://openrouter.ai/api/v1/chat/completions \\\n  -H "Authorization: Bearer $OPENROUTER_API_KEY" \\\n'
                         f'  -d \'{{"model": "{or_id}", "messages": [{{"role": "user", "content": "Hello"}}]}}\''})
    if tid.startswith("gh:"):
        repo = tid.removeprefix("gh:")
        links.append({"label": "Source code on GitHub", "url": urls.get("github")})
        commands.append({"label": "Get the code", "code": f"git clone https://github.com/{repo}.git"})
    if urls.get("home"):
        links.append({"label": "Project website", "url": urls["home"]})
    if tid.startswith("arxiv:"):
        links.append({"label": "Read the paper", "url": urls.get("arxiv")})
        if urls.get("github"):
            links.append({"label": "Code for the paper", "url": urls["github"]})
    pin, pout = prices.get("price_in"), prices.get("price_out")
    if pin is not None and pout is not None:
        cost = (f"About ${pin:g} per million tokens in and ${pout:g} per million tokens out "
                f"(roughly ${(pin * 0.75 + pout * 0.25) * 0.001:.4f} for a typical 1,000-token chat), via OpenRouter.")
    elif t["kind"] in ("model", "dataset") and t.get("is_open") is not False:
        cost = "Free to download. Running it costs only your own computer or cloud time."
    elif t["kind"] in ("repo", "space"):
        cost = "Free to use the open-source code. Hosted versions may charge."
    elif t["kind"] == "paper":
        cost = "Free to read."
    else:
        cost = "Price not published by our sources."
    return {"links": [l for l in links if l.get("url")], "commands": commands, "cost": cost,
            "licence": licence_verdict(t.get("licence"), t.get("is_open"), t["kind"])}
