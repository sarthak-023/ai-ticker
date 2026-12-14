"""OpenRouter (public models API): new hosted models and their prices.

A model with a Hugging Face id shares that ticker (hf:<id>); closed models get or:<id>.
Signals: price per million input/output tokens and context length. Event: 'release' for a model
added in the last 14 days ("New on OpenRouter").
"""
from datetime import datetime, timedelta, timezone

from app import sectors, store

API = "https://openrouter.ai/api/v1/models"
MAX_AGE = timedelta(days=14)


def fetch(client):
    return client.get(API, timeout=30).raise_for_status().json()


def sector_of(m):
    out = set((m.get("architecture") or {}).get("output_modalities") or ["text"])
    if "video" in out:
        return "video"
    if "image" in out:
        return "image"
    if "audio" in out and "text" not in out:
        return "audio"
    return sectors.classify("model", m["id"], m.get("description") or "")


def per_million(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return round(x * 1e6, 4) if x >= 0 else None


def ingest(con, raw, now):
    new = 0
    # ':batch'/':free' variants and '~…-latest' aliases are the same models again; skip them.
    models = [m for m in raw.get("data", []) if not m["id"].startswith("~") and ":" not in m["id"]]
    for m in models:
        tid = f"hf:{m['hugging_face_id']}" if m.get("hugging_face_id") else f"or:{m['id']}"
        name = m.get("name") or m["id"]
        created = datetime.fromtimestamp(m["created"], timezone.utc) if m.get("created") else None
        urls = {"openrouter": f"https://openrouter.ai/{m['id']}"}
        if m.get("hugging_face_id"):
            urls["hf"] = f"https://huggingface.co/{m['hugging_face_id']}"
        store.upsert_ticker(con, tid, kind="model", name=m.get("hugging_face_id") or name, sector=sector_of(m),
                            urls=urls, source_ids={"openrouter": m["id"]},
                            description=(m.get("description") or "")[:600],
                            is_open=bool(m.get("is_open_weight") or m.get("hugging_face_id")), first_seen=created)
        pr = m.get("pricing") or {}
        store.add_signal(con, tid, "openrouter", "price_in", per_million(pr.get("prompt")), now)
        store.add_signal(con, tid, "openrouter", "price_out", per_million(pr.get("completion")), now)
        store.add_signal(con, tid, "openrouter", "context", m.get("context_length"), now)
        if created and now - created <= MAX_AGE:
            new += store.add_event(con, f"or:new:{m['id']}", ticker_id=tid, type="release",
                                   title=f"New on OpenRouter: {name}", url=urls["openrouter"],
                                   source="openrouter", ts=created)
    con.commit()
    return {"items": len(models), "new_events": new}
