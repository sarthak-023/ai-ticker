"""Benchmark matrix for a set of models.

Rows are (benchmark, independent): an independent score and a self-reported score for the same
benchmark are two separate rows, never merged. A cell is the best value a model has for that row
(with its source, setting and date); a model with no value gets null ("not reported"), never a guess.
Prices come from OpenRouter signals and are the only rows where lower is better.
"""
from collections import defaultdict

ORDER = ["reasoning", "coding", "math", "knowledge", "agents", "multimodal", "preference", "openness", "other", "price"]
CREDITS = {
    "aa": "Artificial Analysis (artificialanalysis.ai), via OpenRouter",
    "design_arena": "Design Arena, via OpenRouter",
    "arena": "Arena (lmarena-ai/leaderboard-dataset)",
    "epoch": "Epoch AI, 'Capabilities & benchmarking', epoch.ai/benchmarks (CC-BY 4.0)",
    "hf": "Model authors' own reports on Hugging Face (self-reported)",
    "openrouter": "OpenRouter models API (prices)",
}
PRICES = {"price_in": "Price · input ($ per M tokens)", "price_out": "Price · output ($ per M tokens)"}


def matrix(con, ids):
    ids = list(dict.fromkeys(ids))
    models = {r["id"]: dict(r) for r in con.execute(
        "SELECT id, name, sector, kind, is_open, oneliner FROM tickers WHERE id = ANY(%s)", (ids,))}
    ids = [i for i in ids if i in models]
    rows = defaultdict(lambda: {"cells": {}, "unit": "", "category": "other", "lower_is_better": False})
    for b in con.execute("SELECT * FROM benchmarks WHERE ticker_id = ANY(%s)", (ids,)):
        name = b["benchmark"] + ("" if b["independent"] else " (self-reported)")
        row = rows[(name, b["independent"])]
        row["category"], row["unit"] = b["category"], row["unit"] or b["unit"].split(" (")[0]
        cur = row["cells"].get(b["ticker_id"])
        if cur is None or b["score"] > cur["score"]:
            row["cells"][b["ticker_id"]] = {
                "score": b["score"], "source": b["source"], "setting": b["setting"], "detail": b["unit"],
                "date": b["measured_at"].isoformat() if b["measured_at"] else None,
                "independent": b["independent"],
                "others": (cur["others"] + 1) if cur else 0}
        else:
            cur["others"] += 1
    for p in con.execute(
            """SELECT DISTINCT ON (ticker_id, metric) ticker_id, metric, value, ts FROM signals
               WHERE ticker_id = ANY(%s) AND metric = ANY(%s) ORDER BY ticker_id, metric, ts DESC""",
            (ids, list(PRICES))):
        row = rows[(PRICES[p["metric"]], True)]
        row.update(category="price", unit="$", lower_is_better=True)
        row["cells"][p["ticker_id"]] = {"score": p["value"], "source": "openrouter", "setting": "list price",
                                        "detail": "", "date": p["ts"].date().isoformat(), "independent": True,
                                        "others": 0}
    groups = defaultdict(list)
    used = set()
    for (name, independent), row in rows.items():
        cells = {i: row["cells"].get(i) for i in ids}
        vals = [c["score"] for c in cells.values() if c]
        best_val = (min(vals) if row["lower_is_better"] else max(vals)) if len(vals) > 1 else None
        used |= {c["source"] for c in cells.values() if c}
        groups[row["category"]].append({
            "benchmark": name, "unit": row["unit"], "independent": independent,
            "lower_is_better": row["lower_is_better"], "cells": cells,
            "best": [i for i, c in cells.items() if c and c["score"] == best_val],
            "coverage": len(vals)})
    out = []
    for cat in sorted(groups, key=lambda c: ORDER.index(c) if c in ORDER else len(ORDER)):
        out.append({"category": cat, "rows": sorted(groups[cat], key=lambda r: (not r["independent"], -r["coverage"], r["benchmark"]))})
    return {"models": [models[i] for i in ids], "groups": out,
            "credits": [CREDITS[s] for s in sorted(used) if s in CREDITS]}
