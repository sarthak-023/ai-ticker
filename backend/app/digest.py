"""The closing bell: the day's 10 biggest moves, built only from rows already in the database.

Mix (each slot falls through to the next when empty): 3 biggest 24 h gainers, 3 new listings,
2 official lab posts, 1 most-upvoted paper, 1 most-discussed item, then top momentum to fill 10.
One row per UTC date; re-running the same day replaces it, never duplicates.
"""
from datetime import timedelta

from psycopg.types.json import Jsonb

N = 10


def build(con, now, hours=24):
    since = now - timedelta(hours=hours)
    picks, seen = [], set()

    def add(rows, limit, make):
        n = 0
        for r in rows:
            key = r.get("ticker_id") or r.get("id")
            if n >= limit or len(picks) >= N or key in seen:
                continue
            seen.add(key)
            picks.append(make(r))
            n += 1

    ch = "ch7" if hours > 24 else "ch24"
    span = "this week" if hours > 24 else "in 24 h"
    gainers = con.execute(f"""SELECT id AS ticker_id, name, sector, {ch} AS ch, score FROM tickers
                             WHERE {ch} > 0 AND NOT hidden ORDER BY {ch} DESC LIMIT 10""").fetchall()
    add(gainers, 3, lambda r: {"title": f"{r['name']} gained {r['ch']:+.2f} momentum {span}", "ticker_id": r["ticker_id"],
                               "sector": r["sector"], "detail": "gainer", "url": ""})
    listings = con.execute("""SELECT e.ticker_id, e.title, e.url, t.sector FROM events e JOIN tickers t ON t.id=e.ticker_id
                              WHERE e.type='listing' AND e.ts > %s ORDER BY t.score DESC NULLS LAST LIMIT 10""", (since,)).fetchall()
    add(listings, 3, lambda r: {"title": r["title"], "ticker_id": r["ticker_id"], "sector": r["sector"], "detail": "listing", "url": r["url"]})
    labs = con.execute("""SELECT id, title, url FROM events WHERE source='rss' AND ts > %s ORDER BY ts DESC LIMIT 10""", (since,)).fetchall()
    add(labs, 2, lambda r: {"title": r["title"], "ticker_id": None, "sector": None, "detail": "lab post", "url": r["url"]})
    papers = con.execute("""SELECT t.id AS ticker_id, t.name, s.value FROM tickers t
                            JOIN LATERAL (SELECT value FROM signals WHERE ticker_id=t.id AND metric='upvotes' ORDER BY ts DESC LIMIT 1) s ON true
                            WHERE t.kind='paper' AND t.first_seen > %s ORDER BY s.value DESC LIMIT 5""", (now - timedelta(hours=max(hours, 72)),)).fetchall()
    add(papers, 1, lambda r: {"title": f"Paper of the day: {r['name']} ({int(r['value'])} upvotes)", "ticker_id": r["ticker_id"],
                              "sector": "research", "detail": "paper", "url": ""})
    talked = con.execute("""SELECT e.ticker_id, count(*) AS n, max(t.name) AS name, max(t.sector) AS sector FROM events e
                            JOIN tickers t ON t.id=e.ticker_id WHERE e.type='mention' AND e.ts > %s
                            GROUP BY e.ticker_id ORDER BY n DESC LIMIT 5""", (since,)).fetchall()
    add(talked, 1, lambda r: {"title": f"Most discussed: {r['name']} ({r['n']} threads)", "ticker_id": r["ticker_id"],
                              "sector": r["sector"], "detail": "buzz", "url": ""})
    top = con.execute("SELECT id AS ticker_id, name, sector, score FROM tickers WHERE score IS NOT NULL AND NOT hidden ORDER BY score DESC LIMIT 30").fetchall()
    add(top, N, lambda r: {"title": f"{r['name']} leads {r['sector']} momentum ({r['score']:.2f})", "ticker_id": r["ticker_id"],
                           "sector": r["sector"], "detail": "top", "url": ""})
    kinds = [p["detail"] for p in picks]
    labels = [("gainer", "big gainer"), ("listing", "new listing"), ("lab post", "lab post"), ("paper", "paper"), ("buzz", "talking point")]
    text = ", ".join(f"{kinds.count(k)} {label}{'s' if kinds.count(k) > 1 else ''}" for k, label in labels
                     if kinds.count(k)) or "A quiet day"
    return picks, text + "."


def run(con, now):
    items, text = build(con, now)
    con.execute("""INSERT INTO digests (date, items, text) VALUES (%s, %s, %s)
                   ON CONFLICT (date) DO UPDATE SET items = excluded.items, text = excluded.text""",
                (now.date(), Jsonb(items), text))
    con.commit()
    return {"date": now.date().isoformat(), "items": len(items)}


if __name__ == "__main__":
    from datetime import datetime, timezone
    from app.db import connect
    with connect() as c:
        print(run(c, datetime.now(timezone.utc)))
