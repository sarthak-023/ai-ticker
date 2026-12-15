"""Series for the live chart: the current top-N models by momentum and their score history in a window.
Points are our own score snapshots (one per ingest run), so the chart grows as the schedule runs."""
from datetime import datetime, timedelta, timezone


def top_series(con, n=8, hours=48, sector=None, kind="model"):
    where, args = "NOT hidden AND score IS NOT NULL AND kind = %s", [kind]
    if sector:
        where += " AND sector = %s"; args.append(sector)
    top = con.execute(f"""SELECT id, name, sector, score, ch24, hype FROM tickers WHERE {where}
                          ORDER BY score DESC LIMIT %s""", [*args, n]).fetchall()
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    series = []
    for t in top:
        pts = con.execute("""SELECT ts, value FROM signals WHERE ticker_id=%s AND metric='score' AND ts >= %s
                             ORDER BY ts""", (t["id"], since)).fetchall()
        series.append({**t, "points": [[p["ts"], round(p["value"], 4)] for p in pts]})
    latest = con.execute("SELECT max(ts) AS t FROM signals WHERE metric='score'").fetchone()["t"]
    return {"series": series, "latest": latest, "hours": hours, "source": "ai-ticker momentum (from GitHub, Hugging Face, HN, Reddit, paper signals)"}
