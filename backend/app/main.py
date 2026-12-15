"""ai-ticker API: a live market terminal for AI models, tools and repos.

Every number the API returns carries where it came from and when (source + ts/as_of)."""
import asyncio
import hmac
import json
import os
import time
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app import compare as compare_mod
from app import peers as peers_mod

pool = None


@asynccontextmanager
async def lifespan(app):
    global pool
    if os.environ.get("DATABASE_URL"):
        pool = ConnectionPool(os.environ["DATABASE_URL"], min_size=1, max_size=8,
                              kwargs={"row_factory": dict_row, "autocommit": True}, open=True)
    yield
    if pool:
        pool.close()


# The interactive API docs are off in production (audit 10); Vercel sets VERCEL_ENV.
_docs = os.environ.get("VERCEL_ENV") != "production"
app = FastAPI(title="ai-ticker", version="0.1.0", lifespan=lifespan, docs_url="/docs" if _docs else None,
              redoc_url="/redoc" if _docs else None, openapi_url="/openapi.json" if _docs else None)
app.add_middleware(CORSMiddleware, allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","), allow_methods=["GET", "POST", "PUT", "DELETE"],
                   allow_headers=["Content-Type", "X-Device-Token", "X-API-Key"])


def require_secret(authorization: str = Header(default="")):
    """Maintainer-only routes: `Authorization: Bearer $INGEST_SECRET`."""
    secret = os.environ.get("INGEST_SECRET", "")
    if not secret or not hmac.compare_digest(authorization.removeprefix("Bearer ").strip().encode(), secret.encode()):
        raise HTTPException(401, "bad or missing secret")


def db():
    if pool is None:
        raise HTTPException(503, "database not configured")
    with pool.connection() as con:
        yield con


def stream_db():
    """A factory of short-lived connections for long-running streams (one per poll, not one per stream)."""
    if pool is None:
        raise HTTPException(503, "database not configured")
    return pool.connection


BOARD_SQL = {
    "top": "NOT hidden AND score IS NOT NULL ORDER BY score DESC",
    "gainers": "NOT hidden AND ch24 IS NOT NULL AND ch24 > 0 ORDER BY ch24 DESC",
    "losers": "NOT hidden AND ch24 IS NOT NULL AND ch24 < 0 ORDER BY ch24 ASC",
    "new": "NOT hidden AND id IN (SELECT ticker_id FROM events WHERE type='listing' AND ts > now() - interval '7 days') ORDER BY score DESC NULLS LAST",
    "talked": """NOT hidden AND id IN (SELECT ticker_id FROM events WHERE type='mention' AND ts > now() - interval '2 days')
                 ORDER BY (SELECT count(*) FROM events e WHERE e.ticker_id=tickers.id AND e.type='mention'
                           AND e.ts > now() - interval '2 days') DESC, score DESC NULLS LAST""",
}
TICKER_COLS = "id, kind, sector, name, urls, oneliner, licence, is_open, first_seen, score, ch24, ch7, updated_at, hype, hype_why, hidden, hidden_why"


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/tape")
def tape(since: str | None = None, limit: int = Query(50, le=200), type: str | None = None, sector: str | None = None,
         con=Depends(db)):
    q = """SELECT e.id, e.type, e.title, e.url, e.source, e.ts, e.ticker_id, t.name AS ticker_name, t.sector
           FROM events e LEFT JOIN tickers t ON t.id = e.ticker_id WHERE t.hidden IS NOT TRUE"""
    args = []
    if since:
        q += " AND e.ts > %s"; args.append(since)
    if type:
        q += " AND e.type = %s"; args.append(type)
    if sector:
        q += " AND t.sector = %s"; args.append(sector)
    q += " ORDER BY e.ts DESC, e.id LIMIT %s"; args.append(limit)
    return {"events": con.execute(q, args).fetchall()}


CACHE_TTL = 60.0
_cache = {}


def cached(key, compute):
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_TTL:
        return hit[1]
    value = compute()
    _cache[key] = (time.monotonic(), value)
    return value


@app.get("/boards/{kind}")
def board(kind: str, sector: str | None = None, limit: int = Query(20, le=100), con=Depends(db)):
    if kind not in BOARD_SQL:
        raise HTTPException(404, f"board must be one of {sorted(BOARD_SQL)}")
    return cached(("board", kind, sector, limit), lambda: _board(con, kind, sector, limit))


def _board(con, kind, sector, limit):
    where, order = BOARD_SQL[kind].split(" ORDER BY ", 1)
    args = []
    if sector:
        where += " AND sector = %s"; args.append(sector)
    rows = con.execute(f"SELECT {TICKER_COLS} FROM tickers WHERE {where} ORDER BY {order} LIMIT %s", [*args, limit]).fetchall()
    as_of = con.execute("SELECT max(ts) AS t FROM signals WHERE metric='score'").fetchone()["t"]
    return {"board": kind, "sector": sector, "as_of": as_of, "source": "ai-ticker momentum score", "tickers": rows}


@app.get("/sectors")
def sectors(con=Depends(db)):
    return {"sectors": con.execute(
        """SELECT sector, count(*) AS tickers, round(avg(score)::numeric, 3) AS avg_score,
                  round(avg(ch24)::numeric, 3) AS avg_ch24,
                  (array_agg(id ORDER BY score DESC NULLS LAST))[1] AS leader
           FROM tickers WHERE NOT hidden GROUP BY sector ORDER BY count(*) DESC""").fetchall()}


@app.get("/search")
def search(q: str = Query(min_length=2), limit: int = Query(20, le=50), con=Depends(db)):
    like = f"%{q}%"
    return {"tickers": con.execute(
        f"""SELECT {TICKER_COLS} FROM tickers WHERE NOT hidden AND (name ILIKE %s OR id ILIKE %s OR oneliner ILIKE %s)
            ORDER BY (name ILIKE %s) DESC, score DESC NULLS LAST LIMIT %s""", (like, like, like, q + "%", limit)).fetchall()}


@app.get("/tickers/{tid:path}/tryit")
def ticker_tryit(tid: str, con=Depends(db)):
    from app import tryit
    t = con.execute("SELECT id, kind, name, urls, licence, is_open FROM tickers WHERE id=%s", (tid,)).fetchone()
    if not t:
        raise HTTPException(404, "no such ticker")
    prices = {r["metric"]: r["value"] for r in con.execute(
        """SELECT DISTINCT ON (metric) metric, value FROM signals WHERE ticker_id=%s AND metric IN ('price_in','price_out')
           ORDER BY metric, ts DESC""", (tid,))}
    return tryit.facts(t, prices)


@app.get("/tickers/{tid:path}/votes")
def ticker_votes(tid: str, x_device_token: str = Header(default=""), con=Depends(db)):
    """Counts only votes from devices at least VOTE_MIN_AGE_HOURS old (default 24), so a script that makes fresh
    devices cannot stuff the count (audit 4). Your own vote (`mine`) shows at once."""
    hours = float(os.environ.get("VOTE_MIN_AGE_HOURS", "24"))
    r = con.execute("""SELECT count(*) FILTER (WHERE v.value=1 AND d.created_at <= now() - make_interval(secs => %s)) AS up,
                              count(*) FILTER (WHERE v.value=-1 AND d.created_at <= now() - make_interval(secs => %s)) AS down,
                              coalesce(max(v.value) FILTER (WHERE v.token=%s), 0) AS mine,
                              coalesce(bool_or(v.token=%s AND d.created_at > now() - make_interval(secs => %s)), false) AS pending
                       FROM votes v JOIN devices d ON d.token = v.token WHERE v.ticker_id=%s""",
                    (hours * 3600, hours * 3600, x_device_token, x_device_token, hours * 3600, tid)).fetchone()
    out = {"up": r["up"], "down": r["down"], "mine": r["mine"]}
    if r["pending"]:
        out["mine_pending"] = True          # your vote is saved but not in the public count yet (new device)
    return out


@app.get("/tickers/{tid:path}/oneliner")
def ticker_oneliner(tid: str, lang: str = "en", con=Depends(db)):
    from app import translate
    text = translate.get(con, tid, lang)
    if text:
        return {"lang": lang, "text": text}
    r = con.execute("SELECT oneliner FROM tickers WHERE id=%s", (tid,)).fetchone()
    if not r:
        raise HTTPException(404, "no such ticker")
    return {"lang": "en", "text": r["oneliner"]}


@app.get("/tickers/{tid:path}/peers")
def ticker_peers(tid: str, n: int = Query(5, le=12), con=Depends(db)):
    return {"ticker": tid, "peers": peers_mod.peers(con, tid, n)}


@app.get("/tickers/{tid:path}")
def ticker(tid: str, days: int = Query(7, le=30), con=Depends(db)):
    t = con.execute(f"SELECT {TICKER_COLS} FROM tickers WHERE id=%s", (tid,)).fetchone()
    if not t:
        raise HTTPException(404, "no such ticker")
    series = {}
    for s in con.execute(
            """SELECT metric, source, value, ts FROM signals WHERE ticker_id=%s AND ts > now() - %s * interval '1 day'
               ORDER BY ts""", (tid, days)):
        series.setdefault(s["metric"], {"source": s["source"], "points": []})["points"].append([s["ts"], s["value"]])
    events = con.execute("SELECT id, type, title, url, source, ts FROM events WHERE ticker_id=%s ORDER BY ts DESC LIMIT 30",
                         (tid,)).fetchall()
    nb = con.execute("SELECT count(*) AS n FROM benchmarks WHERE ticker_id=%s", (tid,)).fetchone()["n"]
    return {"ticker": t, "series": series, "events": events, "benchmarks": nb}


@app.get("/compare")
def compare(ids: str = Query(description="comma-separated ticker ids"), con=Depends(db)):
    wanted = [i for i in ids.split(",") if i][:8]
    if not wanted:
        raise HTTPException(400, "ids required")
    return compare_mod.matrix(con, wanted)


@app.get("/digest.rss")
def digest_rss(con=Depends(db)):
    from email.utils import format_datetime
    from datetime import datetime, time, timezone
    from xml.sax.saxutils import escape
    from fastapi.responses import Response
    site = os.environ.get("SITE_URL", "http://127.0.0.1:7111")
    items = []
    for d in con.execute("SELECT date, items, text FROM digests ORDER BY date DESC LIMIT 30"):
        body = "".join(f"<li>{escape(i['title'])}</li>" for i in d["items"])
        when = format_datetime(datetime.combine(d["date"], time(18), timezone.utc))
        items.append(f"<item><title>Closing bell — {d['date']}</title><link>{site}/digest/{d['date']}</link>"
                     f"<guid>{site}/digest/{d['date']}</guid><pubDate>{when}</pubDate>"
                     f"<description>{escape(d['text'] + '<ul>' + body + '</ul>')}</description></item>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>ai-ticker closing bell</title>'
           f"<link>{site}</link><description>The day's biggest moves in AI, with sources.</description>"
           + "".join(items) + "</channel></rss>")
    return Response(xml, media_type="application/rss+xml")


@app.get("/digest/{day}")
def digest(day: str, con=Depends(db)):
    if day == "today":
        row = con.execute("SELECT * FROM digests ORDER BY date DESC LIMIT 1").fetchone()
    else:
        row = con.execute("SELECT * FROM digests WHERE date = %s", (day,)).fetchone()
    if not row:
        raise HTTPException(404, "no digest for that day")
    return row


def _run_ingest():
    from app.db import connect
    from app.ingest import run
    with connect() as con:
        run(con)
    _cache.clear()


def _run_mode(mode):
    from app.db import connect
    from app import ingest
    with connect() as con:
        if mode == "bench":
            return ingest.run_bench(con)
        if mode == "digest":
            from datetime import datetime, timezone
            from app import digest, weekly
            now = datetime.now(timezone.utc)
            return {"digest": digest.run(con, now), "weekly": weekly.run(con, now)}
        return ingest.run(con)


@app.post("/ingest/run", status_code=202)
def ingest_run(background: BackgroundTasks, authorization: str = Header(default=""), mode: str = "data", wait: bool = False):
    """Start an ingest. `wait=true` runs it inside this request (serverless: work after the response may be frozen),
    so the caller gets the result; `mode` is data | bench | digest."""
    secret = os.environ.get("INGEST_SECRET", "")
    given = authorization.removeprefix("Bearer ").strip()
    if not secret or not hmac.compare_digest(given.encode(), secret.encode()):
        raise HTTPException(401, "bad or missing ingest secret")
    if mode not in ("data", "bench", "digest"):
        raise HTTPException(400, "mode must be data, bench or digest")
    if wait:
        report = _run_mode(mode)
        _cache.clear()
        return {"done": True, "mode": mode, "report": jsonable_encoder(report)}
    background.add_task(_run_ingest)
    return {"started": True}


HEARTBEAT = 20.0
# Every stream ends by this many seconds (the browser's EventSource reconnects by itself, resuming from its last
# event). Keeps one open tab from holding a serverless function and the database busy for minutes (audit 5).
STREAM_MAX = 55.0


@app.get("/stream")
async def stream(timeout: float = Query(0, ge=0, description=f"seconds before the server ends the stream; 0 or more than {STREAM_MAX:.0f} = {STREAM_MAX:.0f}"),
                 poll: float = Query(3.0, ge=2, le=30), conn=Depends(stream_db)):
    """Server-sent events: every newly stored tape event, as it is stored. Heartbeat comment every 20 s.
    Async: an idle stream holds no worker thread; only the short database read runs in the threadpool."""
    timeout = min(timeout or STREAM_MAX, STREAM_MAX)
    def read_cursor():
        with conn() as con:
            return con.execute("SELECT coalesce(max(inserted_at), now()) AS t FROM events").fetchone()["t"]

    def read_new(cursor):
        with conn() as con:
            return con.execute(
                """SELECT e.id, e.type, e.title, e.url, e.source, e.ts, e.ticker_id, e.inserted_at,
                          t.name AS ticker_name, t.sector
                   FROM events e LEFT JOIN tickers t ON t.id = e.ticker_id
                   WHERE e.inserted_at > %s ORDER BY e.inserted_at LIMIT 200""", (cursor,)).fetchall()

    async def gen():
        start = last_beat = time.monotonic()
        cursor = await run_in_threadpool(read_cursor)
        yield "retry: 5000\n\n"
        while time.monotonic() - start < timeout:
            for r in await run_in_threadpool(read_new, cursor):
                cursor = r["inserted_at"]
                yield f"id: {r['id']}\nevent: tape\ndata: {json.dumps(jsonable_encoder(r))}\n\n"
            if time.monotonic() - last_beat >= HEARTBEAT:
                last_beat = time.monotonic()
                yield ": heartbeat\n\n"
            await asyncio.sleep(poll)
    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/collections")
def collections_index():
    from app.collections_ import META
    return {"collections": [{"key": k, "title": t, "description": d} for k, (t, d) in META.items()]}


@app.get("/collections/{key}")
def collection(key: str, limit: int = Query(20, le=50), con=Depends(db)):
    from app.collections_ import collection as get
    try:
        return cached(("col", key, limit), lambda: get(con, key, limit))
    except KeyError:
        raise HTTPException(404, "no such collection")


@app.get("/find")
def find(q: str = Query(min_length=2, max_length=200), con=Depends(db)):
    from app import finder
    return finder.find(con, q)


@app.get("/labs")
def labs_index(con=Depends(db)):
    from app import labs
    return cached(("labs",), lambda: {"labs": labs.labs(con)})


@app.get("/labs/{key}")
def lab_page(key: str, con=Depends(db)):
    from app import labs
    d = labs.lab(con, key.lower())
    if not d:
        raise HTTPException(404, "no such lab")
    return d


@app.get("/sources")
def sources_health(con=Depends(db)):
    """Per source: when it last worked, how much it brought, and the latest error if it is failing."""
    return {"sources": con.execute(
        """SELECT source,
             max(ts) FILTER (WHERE ok) AS last_ok, max(ts) AS last_run,
             (SELECT items FROM source_runs r2 WHERE r2.source=r.source AND r2.ok ORDER BY ts DESC LIMIT 1) AS last_items,
             (SELECT error FROM source_runs r3 WHERE r3.source=r.source ORDER BY ts DESC LIMIT 1) AS last_error,
             count(*) FILTER (WHERE ts > now() - interval '1 day') AS runs_24h,
             count(*) FILTER (WHERE ts > now() - interval '1 day' AND NOT ok) AS failures_24h
           FROM source_runs r GROUP BY source ORDER BY source""").fetchall()}


@app.get("/review/aliases", dependencies=[Depends(require_secret)])
def review_aliases(con=Depends(db)):
    from app import aliases
    return {"unmatched": aliases.unmatched(con)}


# ---------- devices, alerts (P9.4) ----------
from pydantic import BaseModel  # noqa: E402


class RuleIn(BaseModel):
    token: str
    kind: str
    sector: str | None = None
    ticker_id: str | None = None
    threshold: float | None = None


class ContactIn(BaseModel):
    token: str
    email: str | None = None
    telegram_chat: str | None = None


def _device(con, token):
    if not token or not con.execute("SELECT 1 FROM devices WHERE token=%s", (token,)).fetchone():
        raise HTTPException(404, "unknown device token")


def device_header(x_device_token: str = Header(default="")):
    """The device token travels in the X-Device-Token header, never in a URL (URLs land in logs and history; audit 7)."""
    if not x_device_token:
        raise HTTPException(401, "send the device token in the X-Device-Token header")
    return x_device_token


def client_ip(request: Request):
    """Vercel puts the caller's address in x-real-ip; locally the socket address is used."""
    return (request.headers.get("x-real-ip") or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
            or (request.client.host if request.client else "unknown"))


@app.post("/devices")
def create_device(request: Request, con=Depends(db)):
    from app import alerts
    if not alerts.allow_new_device(con, client_ip(request)):
        con.commit()
        raise HTTPException(429, "too many new devices from this address; try again in an hour")
    return {"token": alerts.new_device(con)}


@app.post("/alerts")
def create_alert(rule: RuleIn, con=Depends(db)):
    from app import alerts
    _device(con, rule.token)
    try:
        return {"id": alerts.add_rule(con, rule.token, rule.kind, rule.sector, rule.ticker_id, rule.threshold)}
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/alerts")
def list_alerts(token: str = Depends(device_header), con=Depends(db)):
    _device(con, token)
    rules = con.execute("""SELECT r.*, t.name AS ticker_name FROM alert_rules r LEFT JOIN tickers t ON t.id=r.ticker_id
                           WHERE r.token=%s ORDER BY r.id""", (token,)).fetchall()
    hits = con.execute("""SELECT h.* FROM alert_hits h JOIN alert_rules r ON r.id=h.rule_id WHERE r.token=%s
                          ORDER BY h.ts DESC LIMIT 50""", (token,)).fetchall()
    dev = con.execute("SELECT email, email_pending, telegram_chat, feed_token FROM devices WHERE token=%s", (token,)).fetchone()
    return {"rules": rules, "hits": hits, "feed_token": dev.pop("feed_token"), "contact": dev}


@app.delete("/alerts/{rule_id}")
def delete_alert(rule_id: int, token: str = Depends(device_header), con=Depends(db)):
    con.execute("DELETE FROM alert_rules WHERE id=%s AND token=%s", (rule_id, token))
    con.commit()
    return {"deleted": rule_id}


@app.post("/devices/contact")
def set_contact(c: ContactIn, con=Depends(db)):
    """A new alert email waits as pending until its owner clicks the link we send (audit 2): nobody can point alerts
    at a stranger's inbox. Removing the email (empty) takes effect at once."""
    import secrets as _secrets
    from app import delivery, weekly
    _device(con, c.token)
    con.execute("UPDATE devices SET telegram_chat=%s WHERE token=%s", (c.telegram_chat or None, c.token))
    email = (c.email or "").strip().lower()
    if not email:
        con.execute("UPDATE devices SET email=NULL, email_pending=NULL, email_token=NULL WHERE token=%s", (c.token,))
        con.commit()
        return {"ok": True, "email": "removed"}
    if not weekly.EMAIL.match(email):
        raise HTTPException(400, "That does not look like an email address.")
    cur = con.execute("SELECT email, email_token FROM devices WHERE token=%s", (c.token,)).fetchone()
    if cur["email"] == email:
        con.commit()
        return {"ok": True, "email": "confirmed"}
    etok = _secrets.token_urlsafe(24)
    con.execute("UPDATE devices SET email_pending=%s, email_token=%s WHERE token=%s", (email, etok, c.token))
    status = "pending"
    if delivery.mail_on() and delivery.may_send_confirm(con, email, "alerts"):
        con.commit()
        api = delivery.api_base()
        delivery.email_send(email, "Confirm alert emails from ai-ticker",
                            f"Confirm that alerts may be emailed to this address: {api}/devices/contact/confirm?token={etok}\n\n"
                            "If you did not ask for this, ignore this email: nothing will be sent.")
        status = "confirm-sent"
    con.commit()
    return {"ok": True, "email": status}


@app.get("/devices/contact/confirm")
def confirm_contact(token: str, con=Depends(db)):
    cur = con.execute("""UPDATE devices SET email=email_pending, email_pending=NULL
                         WHERE email_token=%s AND email_pending IS NOT NULL""", (token,))
    con.commit()
    if cur.rowcount != 1:
        raise HTTPException(404, "unknown or used link")
    return {"confirmed": True}


@app.get("/alerts/email/stop")
def stop_alert_email(token: str, con=Depends(db)):
    """The link at the bottom of every alert email."""
    cur = con.execute("UPDATE devices SET email=NULL, email_pending=NULL, email_token=NULL WHERE email_token=%s", (token,))
    con.commit()
    if cur.rowcount != 1:
        raise HTTPException(404, "unknown or used link")
    return {"stopped": True}


@app.get("/alerts/feed/{feed_token}.xml")
def alerts_feed(feed_token: str, con=Depends(db)):
    """The personal RSS feed has its own code (feed_token), so the device token never sits in a URL (audit 7)."""
    from fastapi.responses import Response
    from app import delivery
    row = con.execute("SELECT token FROM devices WHERE feed_token=%s", (feed_token,)).fetchone()
    if not row:
        raise HTTPException(404, "unknown feed")
    return Response(delivery.rss(con, row["token"], os.environ.get("SITE_URL", "http://127.0.0.1:7111")), media_type="application/rss+xml")


# ---------- weekly newsletter (P9.5) ----------
class SubIn(BaseModel):
    email: str


@app.get("/weekly/{week}")
def weekly_page(week: str, con=Depends(db)):
    row = (con.execute("SELECT * FROM weeklies ORDER BY week DESC LIMIT 1").fetchone() if week == "latest"
           else con.execute("SELECT * FROM weeklies WHERE week=%s", (week,)).fetchone())
    if not row:
        raise HTTPException(404, "no weekly digest yet")
    return row


@app.get("/weekly.rss")
def weekly_rss(con=Depends(db)):
    from xml.sax.saxutils import escape
    from fastapi.responses import Response
    site = os.environ.get("SITE_URL", "http://127.0.0.1:7111")
    items = "".join(
        f"<item><title>Weekly — {w['week']}</title><link>{site}/weekly/{w['week']}</link><guid>{site}/weekly/{w['week']}</guid>"
        f"<description>{escape(w['text'] + '<ul>' + ''.join(f'<li>{escape(i['title'])}</li>' for i in w['items']) + '</ul>')}</description></item>"
        for w in con.execute("SELECT * FROM weeklies ORDER BY week DESC LIMIT 20"))
    return Response('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>ai-ticker weekly</title>'
                    f"<link>{site}/weekly/latest</link><description>The week in AI.</description>{items}</channel></rss>",
                    media_type="application/rss+xml")


@app.post("/subscribe")
def subscribe(s: SubIn, con=Depends(db)):
    from app import weekly
    try:
        return weekly.subscribe(con, s.email)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/unsubscribe")
def unsubscribe(token: str, con=Depends(db)):
    from app import weekly
    if not weekly.unsubscribe(con, token):
        raise HTTPException(404, "unknown link, or already unsubscribed")
    return {"unsubscribed": True}


@app.get("/subscribe/confirm")
def subscribe_confirm(token: str, con=Depends(db)):
    from app import weekly
    if not weekly.confirm(con, token):
        raise HTTPException(404, "unknown or used link")
    return {"confirmed": True}


@app.get("/trends")
def trends(days: int = Query(30, le=180), con=Depends(db)):
    from app import trends as t
    return cached(("trends", days), lambda: t.trends(con, days))


@app.get("/prices")
def prices(limit: int = Query(30, le=100), con=Depends(db)):
    changes = con.execute("""SELECT e.id, e.title, e.url, e.ts, e.ticker_id, t.name FROM events e JOIN tickers t ON t.id=e.ticker_id
                             WHERE e.type='price' ORDER BY e.ts DESC LIMIT %s""", (limit,)).fetchall()
    current = con.execute("""SELECT t.id, t.name, pi.value AS price_in, po.value AS price_out, pi.ts FROM tickers t
             JOIN LATERAL (SELECT value, ts FROM signals WHERE ticker_id=t.id AND metric='price_in' ORDER BY ts DESC LIMIT 1) pi ON true
             JOIN LATERAL (SELECT value FROM signals WHERE ticker_id=t.id AND metric='price_out' ORDER BY ts DESC LIMIT 1) po ON true
             WHERE pi.value > 0 ORDER BY pi.value LIMIT 200""").fetchall()
    return {"changes": changes, "current": current}


# ---------- creators: script export, public API (P9.8) ----------
@app.get("/digest/{day}/script")
def digest_script(day: str, con=Depends(db)):
    from app import script
    d = digest(day, con)
    return script.make({"date": str(d["date"]), "items": d["items"]})


def api_key(x_api_key: str = Header(default=""), con=Depends(db)):
    from app import keys
    row = con.execute("SELECT per_minute FROM api_keys WHERE key=%s", (x_api_key,)).fetchone() if x_api_key else None
    if not row:
        raise HTTPException(401, "missing or unknown X-API-Key")
    if not keys.allow(con, x_api_key, row["per_minute"]):
        raise HTTPException(429, f"rate limit of {row['per_minute']} requests per minute reached; retry in a minute")
    return con


@app.get("/v1/tape")
def v1_tape(limit: int = Query(50, le=200), since: str | None = None, con=Depends(api_key)):
    return tape(since=since, limit=limit, type=None, sector=None, con=con)


@app.get("/v1/boards/{kind}")
def v1_board(kind: str, sector: str | None = None, limit: int = Query(20, le=100), con=Depends(api_key)):
    return board(kind, sector, limit, con)


@app.get("/v1/tickers/{tid:path}")
def v1_ticker(tid: str, con=Depends(api_key)):
    return ticker(tid, 7, con)


@app.get("/v1/compare")
def v1_compare(ids: str, con=Depends(api_key)):
    return compare(ids, con)


# ---------- sync code + votes (P9.9) ----------
from typing import Literal  # noqa: E402

from psycopg.types.json import Jsonb  # noqa: E402


class WatchIn(BaseModel):
    watch: list[str]


class VoteIn(BaseModel):
    token: str
    ticker_id: str
    value: Literal[-1, 1]


@app.get("/devices/sync")
def device_sync(token: str = Depends(device_header), con=Depends(db)):
    """The sync code is the device token: entering it in another browser restores the watchlist and alerts."""
    _device(con, token)
    d = con.execute("SELECT watch FROM devices WHERE token=%s", (token,)).fetchone()
    n = con.execute("SELECT count(*) AS n FROM alert_rules WHERE token=%s", (token,)).fetchone()["n"]
    return {"watch": d["watch"], "alerts": n}


@app.put("/devices/watch")
def device_watch(w: WatchIn, token: str = Depends(device_header), con=Depends(db)):
    _device(con, token)
    if len(w.watch) > 500:
        raise HTTPException(400, "watchlist is limited to 500 items")
    watch = list(dict.fromkeys(w.watch))
    con.execute("UPDATE devices SET watch=%s WHERE token=%s", (Jsonb(watch), token))
    con.commit()
    return {"watch": watch}


@app.post("/votes")
def vote(v: VoteIn, con=Depends(db)):
    _device(con, v.token)
    con.execute("""INSERT INTO votes (token, ticker_id, value) VALUES (%s,%s,%s)
                   ON CONFLICT (token, ticker_id) DO UPDATE SET value=excluded.value, ts=now()""", (v.token, v.ticker_id, v.value))
    con.commit()
    return {"ok": True}





@app.get("/chart/top")
def chart_top(n: int = Query(8, ge=1, le=15), hours: int = Query(48, ge=1, le=720), sector: str | None = None, con=Depends(db)):
    from app import chart
    return chart.top_series(con, n, hours, sector)       # not cached: the chart is the live view



@app.get("/cron/{mode}")
def cron(mode: str, authorization: str = Header(default="")):
    """Vercel Cron (GET, `Authorization: Bearer $CRON_SECRET`). Hobby plans allow one run per job per day."""
    secret = os.environ.get("CRON_SECRET", "")
    if not secret or not hmac.compare_digest(authorization.removeprefix("Bearer ").strip().encode(), secret.encode()):
        raise HTTPException(401, "bad or missing cron secret")
    if mode not in ("data", "bench", "digest"):
        raise HTTPException(404, "unknown cron job")
    report = _run_mode(mode)
    _cache.clear()
    return {"done": True, "mode": mode, "report": jsonable_encoder(report)}
