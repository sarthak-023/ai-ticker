"""Turn a plain request ("free model to clone my voice on my laptop") into a field, a collection and
keywords, then a ranked shortlist with reasons. Rules only, so it is fast, free and predictable."""
import re

from app import collections_

SECTOR_WORDS = [
    ("audio", r"voice|speech|speak|tts|text to speech|podcast|music|song|transcri|subtitle|audio|sing|narrat|dub"),
    ("video", r"video|animation|animate|clip|film|movie|reel|short"),
    ("image", r"image|photo|picture|logo|art|drawing|illustrat|design|avatar|thumbnail|edit pictures|upscale|background"),
    ("code", r"\bcode\b|coder|coding|codestral|program|developer|debug|software|website|web app|\bapp\b|script"),
    ("robotics", r"robot|drone|humanoid"),
    ("agents", r"agent|automate|automation|browser|workflow|book flights|assistant that does"),
    ("datasets", r"dataset|training data|data to train"),
    ("research", r"paper|research|study"),
    ("llm", r"chat|write|writing|summar|translat|email|essay|question|reason|math|assistant|llm|language model|gpt"),
]
COLLECTION_WORDS = [
    ("runs-on-a-laptop", r"laptop|local|offline|my (own )?(pc|computer|machine)|on device|without internet|privately"),
    ("free-for-commercial-use", r"commercial|business|company|client|sell|startup"),
    ("cheapest-per-token", r"cheap|cheapest|budget|low cost|affordable|inexpensive"),
    ("best-open-model", r"best open|open.?source|open weight"),
    ("new-this-week", r"\bnew\b|latest|this week|just released"),
    ("best-for-coding", r"best .*cod|cod.* best|smartest .*cod"),
]
# Words that really mark an item as belonging to a field (stricter than the request words above).
STRICT = {"code": r"coder|coding|codestral|\bcode\b|swe-", "audio": r"\btts\b|speech|voice|whisper|audio|music",
          "video": r"video|i2v|t2v", "image": r"image|diffusion|flux|sdxl", "agents": r"\bagent", "robotics": r"robot|vla"}
STOP = set("i want to a an the for my on of with and that can me find need some best good free model models tool tools ai using use".split())


def parse(q):
    low = q.lower()
    sector = next((s for s, rx in SECTOR_WORDS if re.search(rx, low)), None)
    collection = next((c for c, rx in COLLECTION_WORDS if re.search(rx, low)), None)
    if collection is None and sector == "code" and re.search(r"\bmodel\b|\bllm\b", low):
        collection = "best-for-coding"
    words = [w for w in re.findall(r"[a-z0-9.+-]+", low) if w not in STOP and len(w) > 2]
    return {"sector": sector, "collection": collection, "keywords": words}


def find(con, q, limit=12):
    p = parse(q)
    pool, reasons = [], {}
    if p["collection"]:
        for it in collections_.collection(con, p["collection"], limit=200)["items"]:
            pool.append(it["ticker"]); reasons[it["ticker"]["id"]] = it["reason"]
    else:
        pool = [dict(r) for r in con.execute(f"SELECT {collections_.COLS} FROM tickers t ORDER BY t.score DESC NULLS LAST LIMIT 400")]
    note = None
    if p["sector"]:
        in_sector = [t for t in pool if t["sector"] == p["sector"]]
        if not in_sector:      # e.g. code models are often labelled as language models: match by words instead
            rx = STRICT.get(p["sector"], dict(SECTOR_WORDS)[p["sector"]])
            in_sector = [t for t in pool if re.search(rx, f"{t['name']} {t.get('oneliner') or ''}".lower())]
            if in_sector:
                note = f"Matched by name and description (few items are labelled {p['sector']} in this list)."
        if not in_sector:
            note = f"Nothing in this list is specific to {p['sector']} yet, so these are the best general options."
        pool = in_sector or pool
    pool.sort(key=lambda t: -(t["score"] or -9))
    out = []
    label = dict(collections_.META).get(p["collection"], ("",))[0]
    for t in pool[:limit]:
        why = [reasons.get(t["id"]) or (f"Momentum {t['score']:.2f}" if t["score"] is not None else "")]
        if p["sector"] and t["sector"] == p["sector"]:
            why.insert(0, f"In {p['sector']}")
        out.append({"ticker": t, "reason": " · ".join(w for w in why if w)})
    return {"query": q, "understood": {**p, "collection_title": label or None}, "note": note, "items": out}
