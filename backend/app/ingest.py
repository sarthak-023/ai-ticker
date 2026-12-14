"""Run every source adapter once. One source failing never stops the others.

  python -m app.ingest [--only hf,github,...]     # uses DATABASE_URL
"""
import argparse
import time
from datetime import datetime, timezone

import httpx

from app import enrich, score
from app.adapters import arena, bench_openrouter, epoch, feeds, github, hf, hfevals, hn, openrouter, reddit
from app.db import connect

SOURCES = {
    "hf": lambda c, now: hf.fetch(c),
    "github": lambda c, now: github.fetch(c, now),
    "hn": lambda c, now: hn.fetch(c, now),
    "feeds": lambda c, now: feeds.fetch(c),
    "openrouter": lambda c, now: openrouter.fetch(c),
    "reddit": lambda c, now: reddit.fetch(c),
}
INGEST = {"hf": hf.ingest, "github": github.ingest, "hn": hn.ingest, "feeds": feeds.ingest,
          "openrouter": openrouter.ingest, "reddit": reddit.ingest}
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
    return report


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
    report["score"] = score.run(con, now)
    print(f"{'score':11s} {report['score']}")
    report["enrich"] = enrich.run(con)
    print(f"{'enrich':11s} {report['enrich']}")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated sources")
    ap.add_argument("--bench", action="store_true", help="refresh benchmark sources instead")
    a = ap.parse_args()
    with connect() as con:
        if a.bench:
            run_bench(con)
        else:
            run(con, a.only.split(",") if a.only else None)
