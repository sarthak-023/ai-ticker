"""Apply migrations/*.sql in name order, once each, recording them in schema_migrations.

  python -m app.migrate            # uses DATABASE_URL
"""
from pathlib import Path

from app.db import connect

MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"


def migrate(con):
    con.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())")
    done = {r["name"] for r in con.execute("SELECT name FROM schema_migrations")}
    applied = []
    for f in sorted(MIGRATIONS.glob("*.sql")):
        if f.name in done:
            continue
        con.execute(f.read_text())
        con.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (f.name,))
        applied.append(f.name)
    con.commit()
    return applied


if __name__ == "__main__":
    with connect() as con:
        print("applied:", migrate(con) or "nothing new")
