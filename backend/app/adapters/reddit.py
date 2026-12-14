"""Reddit (official OAuth API, app-only): top posts of the day in AI subreddits.

Anonymous JSON is blocked (403), so this needs REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET; without
them the adapter skips. Posts with score >= MIN_SCORE become 'mention' events; posts linking a
GitHub/Hugging Face repo attach to that ticker and add a reddit_score signal.
"""
import os
from collections import defaultdict
from datetime import datetime, timezone

from app import links, sectors, store

SUBS = ("LocalLLaMA", "MachineLearning", "StableDiffusion", "singularity", "OpenAI", "ClaudeAI", "comfyui")
MIN_SCORE = 100
UA = "ai-ticker/0.1 (github.com/sarthak-023/ai-ticker)"


def enabled():
    return bool(os.environ.get("REDDIT_CLIENT_ID") and os.environ.get("REDDIT_CLIENT_SECRET"))


def fetch(client):
    if not enabled():
        return {"skipped": "no REDDIT_CLIENT_ID/REDDIT_CLIENT_SECRET", "listings": []}
    tok = client.post("https://www.reddit.com/api/v1/access_token", data={"grant_type": "client_credentials"},
                      auth=(os.environ["REDDIT_CLIENT_ID"], os.environ["REDDIT_CLIENT_SECRET"]),
                      headers={"User-Agent": UA}, timeout=20).raise_for_status().json()["access_token"]
    h = {"Authorization": f"bearer {tok}", "User-Agent": UA}
    return {"listings": [client.get(f"https://oauth.reddit.com/r/{s}/top", params={"t": "day", "limit": 50},
                                    headers=h, timeout=20).raise_for_status().json() for s in SUBS]}


def ingest(con, raw, now):
    new, n, score = 0, 0, defaultdict(float)
    for listing in raw.get("listings", []):
        for child in listing["data"]["children"]:
            p = child["data"]
            if p.get("stickied") or p.get("score", 0) < MIN_SCORE:
                continue
            n += 1
            tid = links.ticker_for(p.get("url"))
            if tid:
                name = tid.split(":", 1)[1].removeprefix("datasets/").removeprefix("spaces/")
                store.upsert_ticker(con, tid, kind="repo" if tid.startswith("gh:") else "model", name=name,
                                    sector=sectors.classify("repo" if tid.startswith("gh:") else "model", name, p["title"]),
                                    urls={"github" if tid.startswith("gh:") else "hf": p["url"]})
                score[tid] += p["score"]
            new += store.add_event(con, f"reddit:{p['id']}", ticker_id=tid, type="mention",
                                   title=f"r/{p['subreddit']}: {p['title']} ({p['score']} upvotes)",
                                   url=f"https://www.reddit.com{p['permalink']}", source="reddit",
                                   ts=datetime.fromtimestamp(p["created_utc"], timezone.utc))
    for tid, s in score.items():
        store.add_signal(con, tid, "reddit", "reddit_score", s, now)
    con.commit()
    return {"items": n, "new_events": new, **({"skipped": raw["skipped"]} if raw.get("skipped") else {})}
