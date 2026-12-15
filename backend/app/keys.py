"""Public API keys and a per-key, per-minute rate limit, counted in Postgres so every server process shares it
(Vercel runs many; an in-memory count let each one allow the full limit: audit 6).

  python -m app.keys create "<owner>" [per_minute]
"""
import secrets
import sys


def create(con, owner, per_minute=60):
    key = "atk_" + secrets.token_urlsafe(24)
    con.execute("INSERT INTO api_keys (key, owner, per_minute) VALUES (%s,%s,%s)", (key, owner, per_minute))
    con.commit()
    return key


def allow(con, key, per_minute):
    """Fixed one-minute windows: the n-th request of this key in this minute is allowed while n <= per_minute."""
    n = con.execute("""INSERT INTO api_hits (key, minute, n) VALUES (%s, date_trunc('minute', now()), 1)
                       ON CONFLICT (key, minute) DO UPDATE SET n = api_hits.n + 1 RETURNING n""", (key,)).fetchone()["n"]
    if n == 1:                                       # first hit of a new minute: drop old windows
        con.execute("DELETE FROM api_hits WHERE minute < now() - interval '1 hour'")
    con.commit()
    return n <= per_minute


if __name__ == "__main__" and sys.argv[1:2] == ["create"]:
    from app.db import connect
    with connect() as c:
        print(create(c, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 60))
