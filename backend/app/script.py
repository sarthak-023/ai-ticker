"""Turn a closing-bell digest into a WN News-style video script with every story's source on screen.
With ANTHROPIC_API_KEY, Claude Opus 5.5 rewrites the template into natural narration (structure and sources are
checked afterwards and the template is kept if they are lost); without a key the template itself is returned."""
from app.enrich import default_client

MODEL = "claude-opus-5-5"
PROMPT = ("Rewrite this news-video script so it sounds natural when read aloud by a friendly tech presenter. Keep every "
          "section heading exactly (COLD OPEN, STORY n, OUTRO), keep every 'SOURCE:' line unchanged, add no facts, "
          "no hype words. Reply with the script only.\n\n{script}")


def template(d):
    items = d["items"]
    heads = "; ".join(i["title"] for i in items[:3])
    lines = [f"# WN News · Closing bell · {d['date']}", "", "COLD OPEN",
             f"Here is what moved in AI today: {heads}. Let's go through the top {len(items)}.", ""]
    for n, it in enumerate(items, 1):
        lines += [f"STORY {n}", it["title"] + ".",
                  f"Why it matters: {GLOSS.get(it.get('detail'), 'It is one of the biggest moves of the day.')}",
                  f"SOURCE: {it.get('url') or 'ai-ticker data (' + (it.get('ticker_id') or 'tape') + ')'}", ""]
    lines += ["OUTRO", "That's the closing bell. Every number here has a source on screen; links are in the description. See you tomorrow."]
    return "\n".join(lines)


GLOSS = {"gainer": "it gained attention faster than almost anything else in its field today.",
         "listing": "it broke into the top 10 of its field for the first time.",
         "lab post": "it is an official announcement from the lab itself.",
         "paper": "researchers upvoted it more than any other new paper.",
         "buzz": "people discussed it more than anything else on Hacker News and Reddit.",
         "top": "it has the strongest momentum in its field right now."}


def valid(script, d):
    return ("COLD OPEN" in script and "OUTRO" in script and all(f"STORY {n}" in script for n in range(1, len(d["items"]) + 1))
            and script.count("SOURCE:") == len(d["items"]))


def make(d, client=None):
    base = template(d)
    client = default_client() if client is None else (client or None)
    if not client:
        return {"script": base, "writer": "template"}
    try:
        msg = client.messages.create(model=MODEL, max_tokens=6000, messages=[{"role": "user", "content": PROMPT.format(script=base)}])
        text = " ".join(b.text for b in msg.content if b.type == "text").strip() if msg.stop_reason == "end_turn" else ""
        if text and valid(text, d):
            return {"script": text, "writer": "claude"}
    except Exception as e:  # noqa: BLE001
        print("script:", type(e).__name__, e)
    return {"script": base, "writer": "template"}
