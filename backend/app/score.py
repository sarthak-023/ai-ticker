"""Momentum: how fast each ticker is gaining traction today, relative to its own sector.

For each metric we take a per-day velocity:
  - cumulative counts (stars, downloads, likes): value now minus value ~24 h ago; with no history
    yet, value / age in days (an honest proxy, replaced by the real delta once history exists);
  - attention metrics (HN points, Reddit score, paper upvotes, HF trending score): the latest value.
Each velocity is log-compressed and z-scored within the sector; the score is the weighted mean of
the z-scores present. ch24/ch7 are score-point changes against the stored score history.
"""
import math
from collections import defaultdict
from datetime import timedelta

from app import store

CUMULATIVE = {"stars": 0.35, "downloads": 0.30, "likes": 0.15, "runs": 0.30, "votes": 0.20}
ATTENTION = {"hn_points": 0.20, "reddit_score": 0.20, "upvotes": 0.20, "trending_score": 0.20}
WEIGHTS = {**CUMULATIVE, **ATTENTION}
LISTING_TOP_N = 10
MIN_SECTOR = 3          # z-scores need a few peers; smaller sectors score 0


def velocities(latest, past, age_days):
    """latest/past: {metric: value}; past may be empty. Returns {metric: per-day velocity >= 0}."""
    v = {}
    for m, x in latest.items():
        if m in CUMULATIVE:
            if m in past:
                v[m] = max(x - past[m], 0.0)
            elif age_days:
                v[m] = x / max(age_days, 1.0)
        elif m in ATTENTION:
            v[m] = max(x, 0.0)
    return v


def zscores(vals):
    xs = [math.log1p(x) for x in vals.values()]
    if len(xs) < MIN_SECTOR:
        return {k: 0.0 for k in vals}
    mu = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / len(xs))
    if sd == 0:
        return {k: 0.0 for k in vals}
    return {k: (math.log1p(x) - mu) / sd for k, x in vals.items()}


def compute(tickers):
    """tickers: {id: {"sector": s, "vel": {metric: v}}} -> {id: score}"""
    z = defaultdict(dict)                      # z[id][metric]
    by = defaultdict(lambda: defaultdict(dict))  # by[sector][metric][id] = v
    for tid, t in tickers.items():
        for m, v in t["vel"].items():
            by[t["sector"]][m][tid] = v
    for sector, metrics in by.items():
        for m, vals in metrics.items():
            for tid, s in zscores(vals).items():
                z[tid][m] = s
    out = {}
    for tid in tickers:
        w = {m: WEIGHTS[m] for m in z[tid]}
        out[tid] = round(sum(z[tid][m] * w[m] for m in w) / sum(w.values()), 4) if w else 0.0
    return out


def _latest_and_past(con, now):
    latest, past = defaultdict(dict), defaultdict(dict)
    for r in con.execute(
            """SELECT DISTINCT ON (ticker_id, metric) ticker_id, metric, value FROM signals
               WHERE ts <= %s AND metric = ANY(%s) ORDER BY ticker_id, metric, ts DESC""", (now, list(WEIGHTS))):
        latest[r["ticker_id"]][r["metric"]] = r["value"]
    for r in con.execute(
            """SELECT DISTINCT ON (ticker_id, metric) ticker_id, metric, value FROM signals
               WHERE ts <= %s AND metric = ANY(%s) ORDER BY ticker_id, metric, ts DESC""",
            (now - timedelta(hours=20), list(CUMULATIVE))):
        past[r["ticker_id"]][r["metric"]] = r["value"]
    return latest, past


def _score_at(con, hours, now):
    return {r["ticker_id"]: r["value"] for r in con.execute(
        """SELECT DISTINCT ON (ticker_id) ticker_id, value FROM signals
           WHERE metric='score' AND ts <= %s ORDER BY ticker_id, ts DESC""", (now - timedelta(hours=hours),))}


def run(con, now):
    """Score every ticker, store score history, update ch24/ch7, emit listing events."""
    latest, past = _latest_and_past(con, now)
    meta = {r["id"]: r for r in con.execute("SELECT id, name, sector, first_seen FROM tickers")}
    tickers = {}
    for tid, lv in latest.items():
        age = (now - meta[tid]["first_seen"]).total_seconds() / 86400
        tickers[tid] = {"sector": meta[tid]["sector"], "vel": velocities(lv, past.get(tid, {}), age)}
    scores = compute(tickers)
    s24, s7 = _score_at(con, 20, now), _score_at(con, 24 * 6.5, now)
    for tid, s in scores.items():
        con.execute("UPDATE tickers SET score=%s, ch24=%s, ch7=%s WHERE id=%s",
                    (s, round(s - s24[tid], 4) if tid in s24 else None,
                     round(s - s7[tid], 4) if tid in s7 else None, tid))
        store.add_signal(con, tid, "ai-ticker", "score", s, now)
    listed = listings(con, scores, meta, now)
    con.commit()
    return {"scored": len(scores), "listings": listed}


def listings(con, scores, meta, now):
    """A ticker 'lists' the first time it enters its sector's top N. One listing event per ticker, ever.
    The very first scoring run only sets the baseline: with no earlier scores, everything would be 'new'."""
    if not con.execute("SELECT 1 FROM signals WHERE metric='score' AND ts < %s LIMIT 1", (now,)).fetchone():
        return 0
    already = {r["ticker_id"] for r in con.execute("SELECT ticker_id FROM events WHERE type='listing'")}
    by = defaultdict(list)
    for tid, s in scores.items():
        by[meta[tid]["sector"]].append((s, tid))
    n = 0
    for sector, rows in by.items():
        if len(rows) < MIN_SECTOR:
            continue
        for rank, (s, tid) in enumerate(sorted(rows, reverse=True)[:LISTING_TOP_N], 1):
            if tid not in already:
                n += store.add_event(con, f"listing:{tid}", ticker_id=tid, type="listing",
                                     title=f"New listing: {meta[tid]['name']} enters the {sector} top {LISTING_TOP_N} at #{rank}",
                                     source="ai-ticker", ts=now)
    return n
