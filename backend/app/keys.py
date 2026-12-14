"""Public API keys and a per-key, per-minute rate limit (in memory: fine for one process; use Redis when scaled out).

  python -m app.keys create "<owner>" [per_minute]
"""
import secrets
import sys
import time
from collections import defaultdict, deque

_hits = defaultdict(deque)


def create(con, owner, per_minute=60):
    key = "atk_" + secrets.token_urlsafe(24)
    con.execute("INSERT INTO api_keys (key, owner, per_minute) VALUES (%s,%s,%s)", (key, owner, per_minute))
    con.commit()
    return key


def allow(key, per_minute, now=None):
    now = now or time.monotonic()
    q = _hits[key]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= per_minute:
        return False
    q.append(now)
    return True


if __name__ == "__main__" and sys.argv[1:2] == ["create"]:
    from app.db import connect
    with connect() as c:
        print(create(c, sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 60))
