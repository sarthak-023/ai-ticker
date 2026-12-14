"""One plain-English line per ticker, written once and cached in tickers.oneliner.

With ANTHROPIC_API_KEY set, Claude Haiku 4.5 writes it from the name, sector and source description;
without a key (or if the call fails or is declined), the first sentence of the source description is
used. A ticker that already has a one-liner is never sent again.
"""
import os
import re

MODEL = "claude-haiku-4-5"
MAX = 140
PROMPT = ("Write one plain-English sentence (max 20 words) saying what this AI item is and who it is for. "
          "No hype, no marketing words, no emoji, no quotes. If the description is empty or unclear, "
          "describe only what the name and sector show.\n\nName: {name}\nKind: {kind}\nSector: {sector}\n"
          "Source description: {description}")


def from_description(description, name):
    text = re.sub(r"\s+", " ", re.sub(r"[\[\]()#*_`>]|https?://\S+", " ", description or "")).strip()
    if not text:
        return ""
    first = re.split(r"(?<=[.!?。])\s", text, maxsplit=1)[0]
    return first if len(first) <= MAX else first[:MAX - 1].rsplit(" ", 1)[0] + "…"


def from_claude(client, t):
    msg = client.messages.create(
        model=MODEL, max_tokens=120,
        messages=[{"role": "user", "content": PROMPT.format(**{k: t[k] or "" for k in ("name", "kind", "sector", "description")})}])
    if msg.stop_reason != "end_turn":
        return ""
    text = " ".join(b.text for b in msg.content if b.type == "text").strip().strip('"')
    return text if 0 < len(text) <= MAX else ""


def default_client():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    import anthropic
    return anthropic.Anthropic()


def run(con, client=None, limit=200):
    """Fill missing one-liners: Claude for up to `limit` tickers (best-scored first), the source
    description for all the rest (cheap, so no limit)."""
    client = default_client() if client is None else (client or None)   # False = force no Claude
    rows = con.execute("""SELECT id, name, kind, sector, description FROM tickers WHERE oneliner = ''
                          ORDER BY score DESC NULLS LAST""").fetchall()
    by = {"claude": 0, "description": 0, "none": 0}
    for i, t in enumerate(rows):
        line, how = "", "none"
        if client and i < limit:
            try:
                line, how = from_claude(client, t), "claude"
            except Exception as e:  # noqa: BLE001 - fall back to the description
                print("oneliner:", type(e).__name__, e)
        if not line:
            line = from_description(t["description"], t["name"])
            how = "description" if line else "none"
        if line:
            con.execute("UPDATE tickers SET oneliner=%s WHERE id=%s", (line, t["id"]))
        by[how] += 1
    con.commit()
    return by
