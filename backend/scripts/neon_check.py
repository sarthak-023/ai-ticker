"""P1.2.2: migrations are applied on Neon (DATABASE_URL from .env) and recorded."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import envfile  # noqa: E402

envfile.load()
import os  # noqa: E402

from app.db import connect  # noqa: E402
from app.migrate import migrate  # noqa: E402

url = os.environ.get("DATABASE_URL", "")
if "neon.tech" not in url:
    sys.exit("FAIL: DATABASE_URL is not a Neon URL")
with connect() as con:
    applied = migrate(con)
    n = con.execute("SELECT count(*) AS n FROM schema_migrations").fetchone()["n"]
    host = con.execute("SELECT current_setting('server_version') AS v").fetchone()["v"]
print(f"Neon Postgres {host}: {n} migrations recorded (applied now: {applied or 'none'})")
sys.exit(0 if n > 0 else 1)
