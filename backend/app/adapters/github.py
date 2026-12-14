"""GitHub: new and fast-rising AI repositories, their stars, and their releases.

Search finds AI repos created in the last 30 days (by topic, sorted by stars); each gets star,
fork and issue signals. Releases are fetched for the top repos only. A run stops calling the API
when the rate-limit budget falls below RESERVE. Token: GITHUB_TOKEN (5,000 requests/hour).
"""
import os
import time
from datetime import timedelta

from app import sectors, store

API = "https://api.github.com"
TOPICS = ("llm", "ai-agents", "generative-ai", "diffusion-models", "text-to-speech", "computer-vision",
          "mcp", "rag", "robotics", "machine-learning")
RESERVE = 50
RELEASES_FOR_TOP = 30
MAX_WAIT = 65


class Budget(Exception):
    pass


def headers():
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if os.environ.get("GITHUB_TOKEN"):
        h["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    return h


def get(client, path, params=None, sleep=time.sleep):
    r = client.get(API + path, params=params, headers=headers(), timeout=30)
    limit = int(r.headers.get("x-ratelimit-limit", 5000))
    left = int(r.headers.get("x-ratelimit-remaining", limit))
    if limit < 1000:
        # Per-minute budget (search: 10/min anonymous, 30/min with a token): wait for the reset, at most a minute.
        if r.status_code in (403, 429) or left == 0:
            wait = int(r.headers.get("x-ratelimit-reset", 0)) - time.time()
            if wait > MAX_WAIT:
                raise Budget(f"search budget empty for {wait:.0f}s")
            sleep(max(wait, 0) + 1)
            if r.status_code in (403, 429):
                return get(client, path, params, sleep)
    elif left < RESERVE:  # hourly budget: keep RESERVE calls spare
        raise Budget(f"rate limit low ({left} left)")
    return r.raise_for_status().json()


def fetch(client, now):
    since = (now - timedelta(days=30)).strftime("%Y-%m-%d")
    searches, releases = [], {}
    try:
        for t in TOPICS:
            searches.append(get(client, "/search/repositories",
                                {"q": f"topic:{t} created:>{since}", "sort": "stars", "order": "desc", "per_page": 50}))
        top = sorted({r["full_name"]: r for s in searches for r in s["items"]}.values(),
                     key=lambda r: -r["stargazers_count"])[:RELEASES_FOR_TOP]
        for r in top:
            releases[r["full_name"]] = get(client, f"/repos/{r['full_name']}/releases", {"per_page": 3})
    except Budget as e:
        print("github:", e)
    return {"searches": searches, "releases": releases}


def ingest(con, raw, now):
    repos = {r["full_name"]: r for s in raw["searches"] for r in s.get("items", [])}
    new = 0
    for name, r in repos.items():
        tid = f"gh:{name}"
        sector = sectors.from_text(" ".join(r.get("topics") or []), r.get("description"), name)
        store.upsert_ticker(
            con, tid, kind="repo", name=name, sector="tools" if sector == "other" else sector,
            urls={"github": r["html_url"], **({"home": r["homepage"]} if r.get("homepage") else {})},
            source_ids={"github": name}, description=r.get("description") or "",
            licence=(r.get("license") or {}).get("spdx_id") or "", is_open=True, first_seen=r.get("created_at"))
        store.add_signal(con, tid, "github", "stars", r["stargazers_count"], now)
        store.add_signal(con, tid, "github", "forks", r["forks_count"], now)
        store.add_signal(con, tid, "github", "open_issues", r["open_issues_count"], now)
    for name, rels in raw["releases"].items():
        if name not in repos:
            continue
        for rel in rels:
            if rel.get("draft") or not rel.get("published_at"):
                continue
            title = f"{name} released {rel['tag_name']}"
            if rel.get("name") and rel["name"] != rel["tag_name"]:
                title += f": {rel['name'].split(' — ', 1)[-1]}"
            new += store.add_event(con, f"gh:release:{name}:{rel['tag_name']}", ticker_id=f"gh:{name}",
                                   type="release", title=title[:200], url=rel["html_url"], source="github",
                                   ts=rel["published_at"])
    con.commit()
    return {"items": len(repos), "new_events": new}
