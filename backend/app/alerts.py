"""Alerts: rules owned by an anonymous device token (no email needed). Each match is stored once in
alert_hits (primary key rule+key), so a rule never fires twice for the same thing.

  listing_in_sector  a new listing in a chosen field
  price_drop         a model's input price falls by at least `threshold` percent
  new_benchmark      a watched model gets a new benchmark score
  watched_trending   a watched model trends, lists or is discussed
"""
import hashlib
import hmac
import os
import secrets

KINDS = ("listing_in_sector", "price_drop", "new_benchmark", "watched_trending")
MAX_RULES = 50                      # per device (audit 4): enough for a person, not for filling the database


def ip_hash(ip):
    """Client addresses are kept only as a keyed hash, and only for a day."""
    return hmac.new(os.environ.get("INGEST_SECRET", "ai-ticker").encode(), ip.encode(), hashlib.sha256).hexdigest()


def allow_new_device(con, ip, per_hour=None):
    """At most DEVICES_PER_HOUR (default 20) new devices per client address per hour (audit 4).
    shortcut: count-then-insert can let a burst of parallel requests past the limit by a few; use a lock if abused."""
    per_hour = per_hour or int(os.environ.get("DEVICES_PER_HOUR", "20"))
    h = ip_hash(ip)
    con.execute("DELETE FROM device_creations WHERE ts < now() - interval '1 day'")
    n = con.execute("SELECT count(*) AS n FROM device_creations WHERE ip_hash=%s AND ts > now() - interval '1 hour'",
                    (h,)).fetchone()["n"]
    if n >= per_hour:
        return False
    con.execute("INSERT INTO device_creations (ip_hash) VALUES (%s)", (h,))
    return True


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
    if con.execute("SELECT count(*) AS n FROM alert_rules WHERE token=%s", (token,)).fetchone()["n"] >= MAX_RULES:
        raise ValueError(f"a device can have at most {MAX_RULES} alerts; delete one first")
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
