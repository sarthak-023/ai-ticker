"""Hype vs substance: is the attention backed by evidence?

  proven    independent benchmark scores, or real adoption (>= 100k downloads or >= 5k stars)
  promising some evidence (>= 1k downloads, >= 200 stars, a release, or self-reported scores)
  talk      high momentum from mentions/trending alone, with no evidence yet
  new       under 3 days old and no evidence yet: too early to say
"""
from datetime import timedelta

LABEL = {"proven": "Proven", "promising": "Promising", "talk": "All talk (so far)", "new": "Too new to tell"}


def judge(e):
    """e: {age_days, score, bench_ind, bench_self, downloads, stars, releases, attention}"""
    if e["bench_ind"] > 0:
        return "proven", f"{e['bench_ind']} independent benchmark score(s)"
    if e["downloads"] >= 100_000:
        return "proven", f"{e['downloads']:,.0f} downloads"
    if e["stars"] >= 5_000:
        return "proven", f"{e['stars']:,.0f} GitHub stars"
    some = []
    if e["downloads"] >= 1_000: some.append(f"{e['downloads']:,.0f} downloads")
    if e["stars"] >= 200: some.append(f"{e['stars']:,.0f} stars")
    if e["releases"]: some.append(f"{e['releases']} release(s)")
    if e["bench_self"]: some.append(f"{e['bench_self']} self-reported score(s)")
    if some:
        return "promising", ", ".join(some)
    if e["age_days"] < 3:
        return "new", f"first seen {e['age_days']:.0f} day(s) ago, no usage data yet"
    if (e["score"] or 0) > 1 and e["attention"]:
        return "talk", "lots of attention, but no downloads, stars, releases or benchmark results yet"
    return "promising" if (e["downloads"] or e["stars"]) else "new", "little usage data yet"


def run(con, now):
    rows = con.execute(
        """SELECT t.id, t.score, t.first_seen,
             (SELECT count(*) FROM benchmarks b WHERE b.ticker_id=t.id AND b.independent) AS bench_ind,
             (SELECT count(*) FROM benchmarks b WHERE b.ticker_id=t.id AND NOT b.independent) AS bench_self,
             coalesce((SELECT value FROM signals s WHERE s.ticker_id=t.id AND s.metric='downloads' ORDER BY ts DESC LIMIT 1), 0) AS downloads,
             coalesce((SELECT value FROM signals s WHERE s.ticker_id=t.id AND s.metric='stars' ORDER BY ts DESC LIMIT 1), 0) AS stars,
             (SELECT count(*) FROM events e WHERE e.ticker_id=t.id AND e.type='release') AS releases,
             EXISTS (SELECT 1 FROM signals s WHERE s.ticker_id=t.id AND s.metric IN ('hn_points','reddit_score','trending_score','trend_rank','upvotes')) AS attention
           FROM tickers t""").fetchall()
    n = 0
    for r in rows:
        e = dict(r, age_days=(now - r["first_seen"]).total_seconds() / 86400)
        label, why = judge(e)
        con.execute("UPDATE tickers SET hype=%s, hype_why=%s WHERE id=%s", (label, why, r["id"]))
        n += 1
    con.commit()
    return {"judged": n}
