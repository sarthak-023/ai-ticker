"""P1.2.3: copy the phasedoc task tree (plan/tasks.db) into the Neon `tasks` table so the app and agents can read it.
  python plan/mirror_neon.py           # mirror
  python plan/mirror_neon.py --verify  # mirror, then check the row counts match"""
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app import envfile  # noqa: E402

envfile.load()
from app.db import connect  # noqa: E402

rows = sqlite3.connect(ROOT / "plan" / "tasks.db").execute(
    'SELECT id, parent, title, acceptance, component, status, updated_at FROM tasks').fetchall()
with connect() as con:
    con.execute("DELETE FROM tasks")
    con.cursor().executemany("INSERT INTO tasks (id, parent, title, acceptance, component, status, updated_at) VALUES (%s,%s,%s,%s,%s,%s,%s)", rows)
    con.commit()
    n = con.execute("SELECT count(*) AS n FROM tasks").fetchone()["n"]
print(f"mirrored {len(rows)} tasks; Neon has {n}")
if "--verify" in sys.argv and n != len(rows):
    sys.exit("FAIL: counts differ")
