"""Arena (formerly LMArena) human-preference leaderboards, from the official Hugging Face dataset
lmarena-ai/leaderboard-dataset (split 'latest'), read as JSON through the dataset viewer API.
Arena has no public API; this dataset is its published source. Overall category, top 100 per arena.
"""
from app import aliases, store

API = "https://datasets-server.huggingface.co/filter"
ARENAS = {"text": "Arena Text", "vision": "Arena Vision", "webdev": "Arena WebDev", "search": "Arena Search",
          "document": "Arena Document", "text_to_image": "Arena Text-to-Image", "image_edit": "Arena Image Edit",
          "text_to_video": "Arena Text-to-Video", "image_to_video": "Arena Image-to-Video"}


def fetch(client):
    out = {}
    for cfg in ARENAS:
        try:
            out[cfg] = client.get(API, params={"dataset": "lmarena-ai/leaderboard-dataset", "config": cfg,
                                               "split": "latest", "where": "\"category\"='overall'",
                                               "orderby": "\"rank\"", "length": 100}, timeout=30).raise_for_status().json()
        except Exception as e:  # noqa: BLE001
            print(f"arena {cfg}:", e)
    return out


def ingest(con, raw, now):
    idx = aliases.index(con)
    rows = matched = 0
    for cfg, page in raw.items():
        for r in page.get("rows", []):
            x = r["row"]
            rows += 1
            base, variant = aliases.split_variant(x["model_name"])
            tid = aliases.resolve(con, x["model_name"], "arena", idx)
            if not tid:
                continue
            matched += 1
            ci = (x["rating_upper"] - x["rating_lower"]) / 2 if x.get("rating_upper") else None
            store.upsert_benchmark(
                con, tid, ARENAS[cfg], round(x["rating"], 1), source="arena", independent=True,
                category="preference",
                unit=f"Elo (±{ci:.0f}, {int(x['vote_count']):,} votes, rank {int(x['rank'])})" if ci else "Elo",
                setting=variant or "default", measured_at=x.get("leaderboard_publish_date"))
    con.commit()
    return {"items": rows, "matched": matched, "new_events": 0}
