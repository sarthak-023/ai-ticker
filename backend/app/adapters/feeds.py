"""Papers (Hugging Face daily papers: arXiv papers picked by the community, with upvotes) and
official lab blogs (RSS). Lab posts become 'release' events; a feed that fails is skipped."""
import calendar
from datetime import datetime, timedelta, timezone

import feedparser

from app import store

PAPERS = "https://huggingface.co/api/daily_papers?limit=100"
LABS = {  # checked 2026-12-14: each returned a parseable feed
    "OpenAI": "https://openai.com/news/rss.xml",
    "Google DeepMind": "https://deepmind.google/blog/rss.xml",
    "Google AI": "https://blog.google/technology/ai/rss/",
    "Hugging Face": "https://huggingface.co/blog/feed.xml",
    "Mistral AI": "https://mistral.ai/rss.xml",
    "NVIDIA": "https://blogs.nvidia.com/feed/",
    "Qwen": "https://qwenlm.github.io/blog/index.xml",
}
MAX_AGE = timedelta(days=14)


def fetch(client):
    raw = {"papers": [], "labs": {}}
    try:
        raw["papers"] = client.get(PAPERS, timeout=30).raise_for_status().json()
    except Exception as e:  # noqa: BLE001 - one source failing must not stop the others
        print("papers:", e)
    for lab, url in LABS.items():
        try:
            raw["labs"][lab] = client.get(url, timeout=20, follow_redirects=True,
                                          headers={"User-Agent": "ai-ticker/0.1"}).raise_for_status().text
        except Exception as e:  # noqa: BLE001
            print(f"feed {lab}:", e)
    return raw


def ingest(con, raw, now):
    new = papers = posts = 0
    for item in raw.get("papers", []):
        p = item["paper"]
        tid = f"arxiv:{p['id']}"
        urls = {"arxiv": f"https://arxiv.org/abs/{p['id']}", "hf": f"https://huggingface.co/papers/{p['id']}"}
        if p.get("githubRepo"):
            urls["github"] = p["githubRepo"]
        store.upsert_ticker(con, tid, kind="paper", name=p["title"], sector="research", urls=urls,
                            source_ids={"arxiv": p["id"]}, description=(p.get("summary") or "")[:600],
                            first_seen=p.get("publishedAt"))
        store.add_signal(con, tid, "hf", "upvotes", p.get("upvotes"), now)
        store.add_signal(con, tid, "github", "stars", p.get("githubStars"), now)
        new += store.add_event(con, f"paper:{p['id']}", ticker_id=tid, type="paper",
                               title=f"Paper: {p['title']}", url=urls["hf"], source="hf_papers",
                               ts=item.get("publishedAt") or p.get("publishedAt"))
        papers += 1
    for lab, xml in raw.get("labs", {}).items():
        feed = feedparser.parse(xml)
        for e in feed.entries:
            when = e.get("published_parsed") or e.get("updated_parsed")
            if not when or not e.get("link"):
                continue
            ts = datetime.fromtimestamp(calendar.timegm(when), timezone.utc)
            if now - ts > MAX_AGE:
                continue
            new += store.add_event(con, f"rss:{e.get('id') or e['link']}", ticker_id=None, type="release",
                                   title=f"{lab}: {e.get('title', '').strip()}", url=e["link"], source="rss", ts=ts)
            posts += 1
    con.commit()
    return {"items": papers + posts, "papers": papers, "posts": posts, "new_events": new}
