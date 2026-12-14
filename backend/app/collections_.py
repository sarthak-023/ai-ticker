"""Curated lists for newcomers. Each item carries a one-line reason built from the data that put it there."""
import re

from app.tryit import licence_verdict

COLS = "t.id, t.kind, t.sector, t.name, t.urls, t.oneliner, t.licence, t.is_open, t.first_seen, t.score, t.ch24, t.ch7, t.updated_at, t.hype, t.hype_why"
CODING = ["SWE-bench Verified", "AA Coding Index", "Terminal-Bench 2.0", "Arena WebDev", "SciCode"]
META = {
    "best-for-coding": ("Best for coding", "Models with the highest independent coding scores."),
    "runs-on-a-laptop": ("Runs on a laptop", "Open models you can run on your own computer: up to 14B parameters, or up to 40B as a 4-bit GGUF build. Memory needs are shown."),
    "free-for-commercial-use": ("Free for commercial use", "Open models and projects whose licence allows business use."),
    "cheapest-per-token": ("Cheapest good models", "The lowest price per token among models with a solid intelligence score."),
    "best-open-model": ("Best open models", "Open-weight models ranked by independent intelligence scores."),
    "new-this-week": ("New this week", "First seen in the last 7 days, hottest first."),
}


def size_b(name):
    """Total parameters in billions from a name like 'Qwen3.8-27B' or 'X-35B-A3B' (active size ignored)."""
    low = name.lower().replace("_", "-")
    m = re.findall(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)([bt])\b", low)
    if not m:
        return None
    n, unit = m[0]
    return float(n) * (1000 if unit == "t" else 1)


def collection(con, key, limit=20):
    if key not in META:
        raise KeyError(key)
    items = []
    if key == "best-for-coding":
        rows = con.execute(f"""SELECT {COLS}, b.benchmark, b.score AS val, b.source FROM tickers t JOIN LATERAL (
                 SELECT benchmark, score, source FROM benchmarks WHERE ticker_id=t.id AND independent AND benchmark = ANY(%s)
                 ORDER BY array_position(%s::text[], benchmark), score DESC LIMIT 1) b ON true WHERE t.kind='model'""", (CODING, CODING)).fetchall()
        rows.sort(key=lambda r: (CODING.index(r["benchmark"]), -r["val"]))
        items = [(r, f"{r['benchmark']}: {r['val']:g} ({r['source']})") for r in rows]
    elif key == "runs-on-a-laptop":
        rows = con.execute(f"SELECT {COLS} FROM tickers t WHERE t.kind='model' AND t.is_open IS NOT FALSE AND t.id LIKE 'hf:%%' ORDER BY t.score DESC NULLS LAST").fetchall()
        for r in rows:
            b = size_b(r["name"])
            gguf = "gguf" in r["name"].lower()
            if b is None and not gguf:
                continue
            if b is not None and b > (40 if gguf else 14):
                continue
            mem = f", needs about {max(2, round(b * 0.6 + 1))} GB of memory at 4-bit" if b else ""
            how = "runs with Ollama or LM Studio" if gguf else "small enough for a laptop GPU or Apple silicon"
            items.append((r, f"{b:g}B parameters, {how}{mem}" if b else f"GGUF build, {how}"))
    elif key == "free-for-commercial-use":
        rows = con.execute(f"SELECT {COLS} FROM tickers t WHERE t.kind IN ('model','repo','dataset') AND t.licence <> '' ORDER BY t.score DESC NULLS LAST").fetchall()
        items = [(r, licence_verdict(r["licence"], r["is_open"], r["kind"])["text"]) for r in rows
                 if licence_verdict(r["licence"], r["is_open"], r["kind"])["verdict"] == "yes"]
    elif key == "cheapest-per-token":
        rows = con.execute(f"""SELECT {COLS}, p.value AS price, b.score AS aa FROM tickers t
                 JOIN LATERAL (SELECT value FROM signals WHERE ticker_id=t.id AND metric='price_in' ORDER BY ts DESC LIMIT 1) p ON true
                 JOIN benchmarks b ON b.ticker_id=t.id AND b.benchmark='AA Intelligence Index'
                 WHERE p.value > 0""").fetchall()
        if rows:
            cut = sorted(r["aa"] for r in rows)[len(rows) // 2]          # at least the median intelligence
            rows = sorted((r for r in rows if r["aa"] >= cut), key=lambda r: r["price"])
        items = [(r, f"${r['price']:g} per million input tokens, AA Intelligence {r['aa']:g}") for r in rows]
    elif key == "best-open-model":
        rows = con.execute(f"""SELECT {COLS}, b.score AS aa FROM tickers t JOIN benchmarks b ON b.ticker_id=t.id
                 AND b.benchmark='AA Intelligence Index' WHERE t.is_open ORDER BY b.score DESC""").fetchall()
        items = [(r, f"AA Intelligence Index {r['aa']:g} (Artificial Analysis)") for r in rows]
    elif key == "new-this-week":
        rows = con.execute(f"""SELECT {COLS} FROM tickers t WHERE t.first_seen > now() - interval '7 days' AND t.kind <> 'paper'
                 ORDER BY t.score DESC NULLS LAST""").fetchall()
        items = [(r, f"First seen {r['first_seen']:%d %b}") for r in rows]
    seen, out = set(), []
    hidden = {r["id"] for r in con.execute("SELECT id FROM tickers WHERE hidden")}
    for r, why in items:
        if r["id"] in seen or r["id"] in hidden:
            continue
        seen.add(r["id"])
        t = {k: r[k] for k in ("id", "kind", "sector", "name", "urls", "oneliner", "licence", "is_open", "first_seen", "score", "ch24", "ch7", "updated_at", "hype", "hype_why")}
        out.append({"ticker": t, "reason": why})
        if len(out) >= limit:
            break
    title, desc = META[key]
    return {"key": key, "title": title, "description": desc, "items": out}
