"""Trends over time from our own score history: per-field momentum by day, and the top-10 ranking at
each scoring run (frames for the ranking-race chart). History starts when ingest started; the page says so."""


def trends(con, days=30, frames=24):
    fields = con.execute(
        """SELECT date_trunc('day', s.ts) AS day, t.sector, round(avg(s.value)::numeric, 3) AS avg_score,
                  count(DISTINCT s.ticker_id) AS items
           FROM signals s JOIN tickers t ON t.id = s.ticker_id
           WHERE s.metric='score' AND NOT t.hidden AND s.ts > now() - %s * interval '1 day'
           GROUP BY 1, 2 ORDER BY 1, 2""", (days,)).fetchall()
    stamps = [r["ts"] for r in con.execute(
        """SELECT DISTINCT ts FROM signals WHERE metric='score' ORDER BY ts DESC LIMIT %s""", (frames,))][::-1]
    race = []
    for ts in stamps:
        rows = con.execute(
            """SELECT s.ticker_id AS id, t.name, t.sector, s.value FROM signals s JOIN tickers t ON t.id=s.ticker_id
               WHERE s.metric='score' AND s.ts=%s AND NOT t.hidden ORDER BY s.value DESC LIMIT 10""", (ts,)).fetchall()
        race.append({"ts": ts, "top": rows})
    since = con.execute("SELECT min(ts) AS t FROM signals WHERE metric='score'").fetchone()["t"]
    return {"fields": fields, "race": race, "history_since": since}
