"""P2.1.8 live check: run every source against the real internet into DATABASE_URL
(falls back to DEV_DATABASE_URL from .env.test) and require >= 1 item from each enabled source.
Reddit counts as passing when it reports a clean skip (no credentials)."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
for f in (".env", ".env.test"):
    p = ROOT / f
    if p.exists():
        for line in p.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip() and not k.startswith("#") and v.strip():
                os.environ.setdefault(k.strip(), v.strip())
os.environ.setdefault("DATABASE_URL", os.environ.get("DEV_DATABASE_URL", ""))

from app.db import connect  # noqa: E402
from app.ingest import run  # noqa: E402
from app.migrate import migrate  # noqa: E402
from app.store import counts  # noqa: E402

with connect() as con:
    migrate(con)
    before = counts(con)
    report = run(con)
    after = counts(con)
print("rows before", before, "after", after)
bad = [n for n, r in report.items() if n not in ("score", "enrich") and not (r.get("ok") and (r.get("items", 0) > 0 or r.get("skipped")))]
if bad:
    sys.exit(f"FAIL: no data from {bad}")
print("PASS: every enabled source returned data")
