from app.migrate import migrate

TABLES = {"tickers", "signals", "events", "benchmarks", "model_aliases", "digests", "tasks", "schema_migrations"}


def test_schema_and_idempotent(con):
    names = {r["table_name"] for r in con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema='public'")}
    assert TABLES <= names
    assert migrate(con) == []            # second run applies nothing
    n = con.execute("SELECT count(*) AS n FROM schema_migrations").fetchone()["n"]
    assert n >= 1
