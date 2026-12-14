"""Postgres connection (Neon in production, any Postgres locally)."""
import os

import psycopg
from psycopg.rows import dict_row


def url(test=False):
    var = "TEST_DATABASE_URL" if test else "DATABASE_URL"
    u = os.environ.get(var)
    if not u:
        raise RuntimeError(f"{var} is not set")
    return u


def connect(dsn=None):
    return psycopg.connect(dsn or url(), row_factory=dict_row, autocommit=False)
