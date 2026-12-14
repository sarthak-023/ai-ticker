"""Civitai (public API): the week's most downloaded image models (checkpoints, LoRAs).
Safety first for a general audience: only items Civitai marks as not NSFW *and* rated PG / PG-13
(nsfwLevel <= 3) are kept; most popular Civitai items fail this and are skipped."""
from app import store

API = "https://civitai.com/api/v1/models"
SAFE_LEVEL = 3


def fetch(client):
    return client.get(API, params={"sort": "Most Downloaded", "period": "Week", "limit": 100, "nsfw": "false"},
                      timeout=30).raise_for_status().json()


def safe(x):
    return x.get("nsfw") is False and (x.get("nsfwLevel") or 99) <= SAFE_LEVEL and not x.get("poi") and not x.get("minor")


def ingest(con, raw, now):
    n = new = 0
    for x in raw.get("items", []):
        if not safe(x):
            continue
        n += 1
        tid = f"civitai:{x['id']}"
        v = (x.get("modelVersions") or [{}])[0]
        url = f"https://civitai.com/models/{x['id']}"
        commercial = x.get("allowCommercialUse")
        lic = "civitai-commercial-ok" if commercial and (commercial == "Sell" or "Sell" in commercial) else ""
        store.upsert_ticker(con, tid, kind="model", name=x["name"], sector="image", urls={"civitai": url},
                            source_ids={"civitai": x["id"]},
                            description=f"{x.get('type', 'Model')} for {v.get('baseModel') or 'image generation'} on Civitai",
                            licence=lic, is_open=True, first_seen=v.get("publishedAt"))
        st = x.get("stats") or {}
        store.add_signal(con, tid, "civitai", "downloads", st.get("downloadCount"), now)
        store.add_signal(con, tid, "civitai", "likes", st.get("thumbsUpCount"), now)
        new += store.add_event(con, f"civitai:trend:{x['id']}:{now:%Y-%m-%d}", ticker_id=tid, type="trend",
                               title=f"{x['name']} is among the week's most downloaded image models on Civitai", url=url,
                               source="civitai", ts=now)
    con.commit()
    return {"items": n, "new_events": new}
