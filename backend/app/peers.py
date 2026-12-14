"""Similar models: same sector and kind, then nearest on what we know about each model:
open vs closed, price band (log price per M input tokens), and overall quality (AA Intelligence Index,
or Arena Text Elo). A feature only counts when both models have it; a missing one costs a fixed penalty."""
import math

MISSING = 0.5


def features(con, ids=None):
    q = """SELECT t.id, t.sector, t.kind, t.is_open,
             (SELECT value FROM signals s WHERE s.ticker_id=t.id AND s.metric='price_in' ORDER BY ts DESC LIMIT 1) AS price,
             (SELECT score FROM benchmarks b WHERE b.ticker_id=t.id AND b.benchmark='AA Intelligence Index' LIMIT 1) AS aa,
             (SELECT max(score) FROM benchmarks b WHERE b.ticker_id=t.id AND b.benchmark='Arena Text') AS elo
           FROM tickers t WHERE t.kind='model'"""
    return {r["id"]: r for r in con.execute(q)}


def distance(a, b):
    d = 0.0
    pairs = [
        (a["is_open"], b["is_open"], lambda x, y: 0.0 if x == y else 1.0),
        (a["price"], b["price"], lambda x, y: abs(math.log10(x + 0.01) - math.log10(y + 0.01)) / 2),
        (a["aa"], b["aa"], lambda x, y: abs(x - y) / 20),
        (a["elo"], b["elo"], lambda x, y: abs(x - y) / 100),
    ]
    for x, y, f in pairs:
        d += f(x, y) if x is not None and y is not None else MISSING
    return round(d, 4)


def peers(con, ticker_id, n=5):
    f = features(con)
    me = f.get(ticker_id)
    if not me:
        return []
    cands = [r for tid, r in f.items() if tid != ticker_id and r["sector"] == me["sector"]]
    ranked = sorted(cands, key=lambda r: (distance(me, r), r["id"]))
    return [{"id": r["id"], "distance": distance(me, r)} for r in ranked[:n]]
