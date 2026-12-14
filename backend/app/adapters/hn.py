"""Hacker News (Algolia API, no key): AI stories from the last 24 hours with > 15 points.

Every AI story becomes a 'mention' event on the tape. A story that links to a GitHub or Hugging Face
repo is attached to that ticker (created if needed), and the ticker gets an hn_points signal.
"""
import re
from collections import defaultdict
from datetime import timedelta

from app import links, sectors, store

API = "https://hn.algolia.com/api/v1/search_by_date"
AI = re.compile(r"\b(ai|a\.i\.|llms?|gpt[\w.-]*|claude|gemini|llama|qwen|deepseek|mistral|openai|anthropic|"
                r"model weights|open-weight|neural|machine learning|ml|transformer|diffusion|agents?|agentic|mcp|"
                r"inference|fine-?tun\w*|embedding|rag|copilot|chatbot|tts|speech|whisper|robot\w*|gguf|vllm|"
                r"hugging ?face)\b", re.I)


def fetch(client, now):
    since = int((now - timedelta(days=1)).timestamp())
    return client.get(API, params={"tags": "story", "numericFilters": f"created_at_i>{since},points>15",
                                   "hitsPerPage": 500}, timeout=30).raise_for_status().json()


def is_ai(hit):
    return bool(AI.search(hit.get("title") or "")) or "huggingface.co" in (hit.get("url") or "")


def ingest(con, raw, now):
    new, points = 0, defaultdict(float)
    hits = [h for h in raw.get("hits", []) if is_ai(h)]
    for h in hits:
        url = h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}"
        tid = links.ticker_for(h.get("url"))
        if tid:
            name = tid.split(":", 1)[1].removeprefix("datasets/").removeprefix("spaces/")
            store.upsert_ticker(con, tid, kind="repo" if tid.startswith("gh:") else "model", name=name,
                                sector=sectors.classify("repo" if tid.startswith("gh:") else "model", name, h["title"]),
                                urls={"github" if tid.startswith("gh:") else "hf": url})
            points[tid] += h.get("points") or 0
        new += store.add_event(con, f"hn:{h['objectID']}", ticker_id=tid, type="mention",
                               title=f"HN: {h['title']} ({h.get('points', 0)} pts)", url=url, source="hn",
                               ts=h["created_at"])
    for tid, p in points.items():
        store.add_signal(con, tid, "hn", "hn_points", p, now)
    con.commit()
    return {"items": len(hits), "new_events": new}
