"""Hugging Face Hub: trending models, datasets and spaces (public API, no key).

Signals: likes, downloads (models/datasets), trending rank. Event: 'trend' the first day an item
is on the trending list (id hf:trend:<repo>:<date>, so one per item per day at most).
"""
from app import sectors, store

TRENDING = "https://huggingface.co/api/trending?limit=20"   # 20 per type is the maximum (30 returns 400)
MODELS = "https://huggingface.co/api/models?sort=trendingScore&direction=-1&limit=100"
KIND = {"model": "model", "dataset": "dataset", "space": "space"}
PREFIX = {"model": "", "dataset": "datasets/", "space": "spaces/"}


def fetch(client):
    raw = client.get(TRENDING, timeout=30).raise_for_status().json()
    raw["models"] = client.get(MODELS, timeout=30).raise_for_status().json()
    return raw


def licence_of(tags):
    for t in tags or []:
        if t.startswith("license:"):
            return t.split(":", 1)[1]
    return ""


def ingest(con, raw, now):
    new = 0
    items = raw.get("recentlyTrending", [])
    for rank, item in enumerate(items, 1):
        rt, d = item["repoType"], item["repoData"]
        repo = d["id"]
        tid = f"hf:{PREFIX[rt]}{repo}"
        if rt == "dataset":
            sector = "datasets"
        elif rt == "space":
            sector = sectors.classify("space", repo, " ".join(filter(None, [d.get("title"), d.get("ai_short_description"),
                                                                          d.get("ai_category")])))
        else:
            sector = sectors.from_hf(d.get("pipeline_tag"), repo)
        url = f"https://huggingface.co/{PREFIX[rt]}{repo}"
        store.upsert_ticker(
            con, tid, kind=KIND[rt], name=repo, sector=sector, urls={"hf": url},
            source_ids={"hf": f"{PREFIX[rt]}{repo}"},
            description=d.get("ai_short_description") or d.get("title") or "",
            licence=licence_of(d.get("tags")), is_open=not d.get("gated", False) if rt == "model" else None)
        store.add_signal(con, tid, "hf", "likes", d.get("likes"), now)
        store.add_signal(con, tid, "hf", "downloads", d.get("downloads"), now)
        store.add_signal(con, tid, "hf", "trend_rank", rank, now)
        what = {"model": "model", "dataset": "dataset", "space": "app"}[rt]
        new += store.add_event(con, f"hf:trend:{PREFIX[rt]}{repo}:{now:%Y-%m-%d}", ticker_id=tid, type="trend",
                               title=f"{repo} is trending on Hugging Face ({what}, #{rank} today)",
                               url=url, source="hf", ts=now)
    # The wider top-100 by trending score: tickers and signals only (the tape gets the top list above).
    for m in raw.get("models", []):
        tid = f"hf:{m['id']}"
        store.upsert_ticker(con, tid, kind="model", name=m["id"], sector=sectors.from_hf(m.get("pipeline_tag"), m["id"]),
                            urls={"hf": f"https://huggingface.co/{m['id']}"}, source_ids={"hf": m["id"]},
                            licence=licence_of(m.get("tags")), is_open=not m.get("gated", False),
                            first_seen=m.get("createdAt"))
        store.add_signal(con, tid, "hf", "likes", m.get("likes"), now)
        store.add_signal(con, tid, "hf", "downloads", m.get("downloads"), now)
        store.add_signal(con, tid, "hf", "trending_score", m.get("trendingScore"), now)
    con.commit()
    return {"items": len(items) + len(raw.get("models", [])), "new_events": new}
