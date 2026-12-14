"""Alerts: rules owned by an anonymous device token (no email needed). Each match is stored once in
alert_hits (primary key rule+key), so a rule never fires twice for the same thing.

  listing_in_sector  a new listing in a chosen field
  price_drop         a model's input price falls by at least `threshold` percent
  new_benchmark      a watched model gets a new benchmark score
  watched_trending   a watched model trends, lists or is discussed
"""
import secrets

KINDS = ("listing_in_sector", "price_drop", "new_benchmark", "watched_trending")


def new_device(con):
    token = secrets.token_urlsafe(18)
    con.execute("INSERT INTO devices (token) VALUES (%s)", (token,))
    con.commit()
    return token


def add_rule(con, token, kind, sector=None, ticker_id=None, threshold=None):
    if kind not in KINDS:
        raise ValueError("unknown alert kind")
    if kind == "listing_in_sector" and not sector:
        raise ValueError("choose a field")
    if kind != "listing_in_sector" and not ticker_id:
        raise ValueError("choose a model")
    if kind == "price_drop":
        threshold = threshold or 10
    r = con.execute("""INSERT INTO alert_rules (token, kind, sector, ticker_id, threshold) VALUES (%s,%s,%s,%s,%s) RETURNING id""",
                    (token, kind, sector, ticker_id, threshold)).fetchone()
    con.commit()
    return r["id"]


def _hit(con, rule_id, key, title, url=""):
    cur = con.execute("INSERT INTO alert_hits (rule_id, key, title, url) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                      (rule_id, key, title, url))
    return cur.rowcount


def evaluate(con):
    fired = 0
    for r in con.execute("SELECT * FROM alert_rules").fetchall():
        if r["kind"] == "listing_in_sector":
            for e in con.execute("""SELECT e.id, e.title, e.url FROM events e JOIN tickers t ON t.id=e.ticker_id
                                    WHERE e.type='listing' AND t.sector=%s AND e.inserted_at > %s""", (r["sector"], r["created_at"])):
                fired += _hit(con, r["id"], e["id"], e["title"], e["url"])
        elif r["kind"] == "watched_trending":
            for e in con.execute("""SELECT id, title, url FROM events WHERE ticker_id=%s AND type IN ('trend','listing','mention','release')
                                    AND inserted_at > %s""", (r["ticker_id"], r["created_at"])):
                fired += _hit(con, r["id"], e["id"], e["title"], e["url"])
        elif r["kind"] == "new_benchmark":
            for b in con.execute("""SELECT benchmark, source, setting, score, unit FROM benchmarks WHERE ticker_id=%s AND fetched_at > %s""",
                                 (r["ticker_id"], r["created_at"])):
                fired += _hit(con, r["id"], f"bench:{b['benchmark']}:{b['source']}:{b['setting']}",
                              f"New score for {r['ticker_id']}: {b['benchmark']} {b['score']:g} ({b['source']})")
        elif r["kind"] == "price_drop":
            pts = con.execute("""SELECT value, ts FROM signals WHERE ticker_id=%s AND metric='price_in' ORDER BY ts""", (r["ticker_id"],)).fetchall()
            for prev, cur in zip(pts, pts[1:]):
                if cur["ts"] > r["created_at"] and prev["value"] > 0 and (prev["value"] - cur["value"]) / prev["value"] * 100 >= r["threshold"]:
                    pct = (prev["value"] - cur["value"]) / prev["value"] * 100
                    fired += _hit(con, r["id"], f"price:{cur['ts'].isoformat()}",
                                  f"Price drop for {r['ticker_id']}: ${prev['value']:g} → ${cur['value']:g} per M input tokens (−{pct:.0f}%)")
    con.commit()
    return {"fired": fired}
