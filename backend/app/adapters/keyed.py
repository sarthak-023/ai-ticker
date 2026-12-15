"""Sources that need a key. Each skips cleanly without one.

  Product Hunt  PRODUCTHUNT_TOKEN   AI products launched today (GraphQL, topic 'artificial-intelligence')
  Replicate     REPLICATE_API_TOKEN models in Replicate's 'trending' collection, with run counts
  YouTube       YOUTUBE_API_KEY     most viewed AI videos of the last 2 days (Data API v3 search)
"""
import os
from datetime import timedelta

from app import links, sectors, store

PH_QUERY = """{ posts(first: 30, topic: "artificial-intelligence", order: VOTES) { edges { node {
  id name tagline votesCount createdAt url website } } } }"""


def skip(var):
    return {"skipped": f"no {var}"} if not os.environ.get(var) else None


def fetch_producthunt(client):
    if (s := skip("PRODUCTHUNT_TOKEN")):
        return s
    return client.post("https://api.producthunt.com/v2/api/graphql", json={"query": PH_QUERY}, timeout=30,
                       headers={"Authorization": f"Bearer {os.environ['PRODUCTHUNT_TOKEN']}"}).raise_for_status().json()


def ingest_producthunt(con, raw, now):
    if raw.get("skipped"):
        return {"items": 0, "new_events": 0, **raw}
    edges = (raw.get("data") or {}).get("posts", {}).get("edges", [])
    new = 0
    for e in edges:
        p = e["node"]
        tid = f"ph:{p['id']}"
        store.upsert_ticker(con, tid, kind="tool", name=p["name"], sector=sectors.classify("repo", p["name"], p.get("tagline") or ""),
                            urls={"producthunt": p["url"], **({"home": p["website"]} if p.get("website") else {})},
                            source_ids={"producthunt": p["id"]}, description=p.get("tagline") or "", first_seen=p.get("createdAt"))
        store.add_signal(con, tid, "producthunt", "votes", p.get("votesCount"), now)
        new += store.add_event(con, f"ph:{p['id']}", ticker_id=tid, type="release", title=f"Launched on Product Hunt: {p['name']} — {p.get('tagline', '')}",
                               url=p["url"], source="producthunt", ts=p.get("createdAt") or now)
    con.commit()
    return {"items": len(edges), "new_events": new}


def fetch_replicate(client):
    if (s := skip("REPLICATE_API_TOKEN")):
        return s
    return client.get("https://api.replicate.com/v1/collections/trending", timeout=30,
                      headers={"Authorization": f"Bearer {os.environ['REPLICATE_API_TOKEN']}"}).raise_for_status().json()


def ingest_replicate(con, raw, now):
    if raw.get("skipped"):
        return {"items": 0, "new_events": 0, **raw}
    models = raw.get("models", [])
    for m in models:
        name = f"{m['owner']}/{m['name']}"
        tid = f"rep:{name}"
        store.upsert_ticker(con, tid, kind="model", name=name, sector=sectors.classify("model", name, m.get("description") or ""),
                            urls={"replicate": m.get("url") or f"https://replicate.com/{name}"}, source_ids={"replicate": name},
                            description=m.get("description") or "")
        store.add_signal(con, tid, "replicate", "runs", m.get("run_count"), now)
    con.commit()
    return {"items": len(models), "new_events": 0}


def fetch_youtube(client, now):
    if (s := skip("YOUTUBE_API_KEY")):
        return s
    # The key goes in a header, never in the URL: error messages (and logs) carry the URL.
    return client.get("https://www.googleapis.com/youtube/v3/search", timeout=30,
                      headers={"X-goog-api-key": os.environ["YOUTUBE_API_KEY"]}, params={
        "part": "snippet", "q": "AI model OR AI tool", "type": "video", "order": "viewCount", "maxResults": 25,
        "publishedAfter": (now - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")}).raise_for_status().json()


def ingest_youtube(con, raw, now):
    if raw.get("skipped"):
        return {"items": 0, "new_events": 0, **raw}
    items = raw.get("items", [])
    new = 0
    for it in items:
        vid, sn = it["id"]["videoId"], it["snippet"]
        url = f"https://www.youtube.com/watch?v={vid}"
        tid = None
        for word in (sn.get("description") or "").split():
            tid = tid or links.ticker_for(word)
        new += store.add_event(con, f"yt:{vid}", ticker_id=tid, type="mention", title=f"YouTube: {sn['title']} ({sn.get('channelTitle', '')})",
                               url=url, source="youtube", ts=sn.get("publishedAt") or now)
    con.commit()
    return {"items": len(items), "new_events": new}
