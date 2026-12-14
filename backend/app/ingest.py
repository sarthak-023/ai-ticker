"""Run every source adapter once. One source failing never stops the others.

  python -m app.ingest [--only hf,github,...]     # uses DATABASE_URL
"""
import argparse
import time
from datetime import datetime, timezone

import httpx

from app import alerts, delivery, enrich, hype, quality, score, translate
from app.adapters import arena, bench_openrouter, civitai, epoch, feeds, github, hf, hfevals, hn, keyed, modelscope, openrouter, reddit
from app.db import connect

SOURCES = {
    "hf": lambda c, now: hf.fetch(c),
    "github": lambda c, now: github.fetch(c, now),
    "hn": lambda c, now: hn.fetch(c, now),
    "feeds": lambda c, now: feeds.fetch(c),
    "openrouter": lambda c, now: openrouter.fetch(c),
    "reddit": lambda c, now: reddit.fetch(c),
    "civitai": lambda c, now: civitai.fetch(c),
    "modelscope": lambda c, now: modelscope.fetch(c),
    "producthunt": lambda c, now: keyed.fetch_producthunt(c),
    "replicate": lambda c, now: keyed.fetch_replicate(c),
    "youtube": lambda c, now: keyed.fetch_youtube(c, now),
}
INGEST = {"hf": hf.ingest, "github": github.ingest, "hn": hn.ingest, "feeds": feeds.ingest,
          "openrouter": openrouter.ingest, "reddit": reddit.ingest, "civitai": civitai.ingest, "modelscope": modelscope.ingest,
          "producthunt": keyed.ingest_producthunt, "replicate": keyed.ingest_replicate, "youtube": keyed.ingest_youtube}
# Benchmarks change slowly: run them a few times a day (--bench), not every 10 minutes.
BENCH = {
    "bench_openrouter": (lambda c, con: bench_openrouter.fetch(c), bench_openrouter.ingest),
    "arena": (lambda c, con: arena.fetch(c), arena.ingest),
    "epoch": (lambda c, con: epoch.fetch(c), epoch.ingest),
    "hfevals": (hfevals.fetch, hfevals.ingest),
}


def run_bench(con, client=None, now=None):
    now = now or datetime.now(timezone.utc).replace(microsecond=0)
    client = client or httpx.Client(headers={"User-Agent": "ai-ticker/0.1"}, follow_redirects=True)
    report = {}
    for name, (fetch, ingest) in BENCH.items():
        t0 = time.monotonic()
        try:
            out = ingest(con, fetch(client, con), now)
            out["ok"] = True
        except Exception as e:  # noqa: BLE001
            con.rollback()
            out = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
        out["secs"] = round(time.monotonic() - t0, 1)
        report[name] = out
        print(f"{name:16s} {out}")
    record(con, report, now)
    return report


def record(con, report, now):
    """Source health: one row per source per run (P8.5.2)."""
    for name, r in report.items():
        if name in INGEST or name in BENCH:
            con.execute("""INSERT INTO source_runs (source, ts, ok, items, new_events, error, secs) VALUES (%s,%s,%s,%s,%s,%s,%s)
                           ON CONFLICT DO NOTHING""",
                        (name, now, bool(r.get("ok")), int(r.get("items", 0) or 0), int(r.get("new_events", 0) or 0),
                         r.get("error", "") or r.get("skipped", ""), float(r.get("secs", 0))))
    con.commit()


def run(con, only=None, client=None, now=None):
    now = now or datetime.now(timezone.utc).replace(microsecond=0)
    client = client or httpx.Client(headers={"User-Agent": "ai-ticker/0.1"}, follow_redirects=True)
    report = {}
    for name in only or SOURCES:
        t0 = time.monotonic()
        try:
            out = INGEST[name](con, SOURCES[name](client, now), now)
            out["ok"] = True
        except Exception as e:  # noqa: BLE001 - isolate each source
            con.rollback()
            out = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
        out["secs"] = round(time.monotonic() - t0, 1)
        report[name] = out
        print(f"{name:11s} {out}")
    record(con, report, now)
    report["score"] = score.run(con, now)
    print(f"{'score':11s} {report['score']}")
    report["quality"] = quality.run(con)
    report["hype"] = hype.run(con, now)
    report["enrich"] = enrich.run(con)
    print(f"{'enrich':11s} {report['enrich']}")
    report["translate"] = translate.run(con)
    report["alerts"] = alerts.evaluate(con)
    report["delivered"] = delivery.deliver(con, client)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated sources")
    ap.add_argument("--bench", action="store_true", help="refresh benchmark sources instead")
    ap.add_argument("--digest", action="store_true", help="write today's closing bell and this week's newsletter")
    a = ap.parse_args()
    with connect() as con:
        if a.digest:
            from app import digest, weekly
            now = datetime.now(timezone.utc)
            print(digest.run(con, now), weekly.run(con, now))
        elif a.bench:
            run_bench(con)
        else:
            run(con, a.only.split(",") if a.only else None)
