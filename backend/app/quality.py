"""Keep the lists trustworthy: hide spam farms, copies and star-farmed repos (never delete; `hidden_why` says why).

  copy farm   the same repo name + the same description under 3+ different owners: all hidden
  duplicate   the same name + description under 2 owners: the newer copy is hidden
  star farm   under 7 days old, > 2,000 stars/day and almost no forks (forks/stars < 0.002)
"""
from collections import defaultdict


def run(con):
    con.execute("UPDATE tickers SET hidden=false, hidden_why='' WHERE hidden")
    groups = defaultdict(list)
    for r in con.execute("""SELECT id, first_seen, description FROM tickers WHERE kind='repo' AND id LIKE 'gh:%%'
                            AND length(description) > 20"""):
        name = r["id"].split("/", 1)[1].lower()
        groups[(name, r["description"].strip().lower())].append(r)
    hidden = 0
    for (name, _), rows in groups.items():
        if len(rows) >= 3:
            for r in rows:
                con.execute("UPDATE tickers SET hidden=true, hidden_why=%s WHERE id=%s",
                            (f"copy farm: {len(rows)} identical copies of '{name}' under different owners", r["id"]))
                hidden += 1
        elif len(rows) == 2:
            newer = max(rows, key=lambda r: r["first_seen"])
            con.execute("UPDATE tickers SET hidden=true, hidden_why=%s WHERE id=%s", (f"duplicate of an older copy of '{name}'", newer["id"]))
            hidden += 1
    for r in con.execute(
            """SELECT t.id, extract(epoch FROM now() - t.first_seen) / 86400 AS age,
                 (SELECT value FROM signals WHERE ticker_id=t.id AND metric='stars' ORDER BY ts DESC LIMIT 1) AS stars,
                 (SELECT value FROM signals WHERE ticker_id=t.id AND metric='forks' ORDER BY ts DESC LIMIT 1) AS forks
               FROM tickers t WHERE t.kind='repo' AND NOT t.hidden AND t.first_seen > now() - interval '7 days'""").fetchall():
        if r["stars"] and r["forks"] is not None and r["stars"] / max(float(r["age"]), 0.5) > 2000 and r["forks"] / r["stars"] < 0.002:
            con.execute("UPDATE tickers SET hidden=true, hidden_why='suspicious star growth: thousands of stars a day, almost no forks' WHERE id=%s", (r["id"],))
            hidden += 1
    con.commit()
    return {"hidden": hidden}
