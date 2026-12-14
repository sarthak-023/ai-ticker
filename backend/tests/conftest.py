import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Local runs read the throwaway test database from .env.test (CI sets the variable itself).
_env = Path(__file__).resolve().parents[2] / ".env.test"
if _env.exists():
    for line in _env.read_text().splitlines():
        k, _, v = line.partition("=")
        if k.strip() and not k.startswith("#"):
            os.environ.setdefault(k.strip(), v.strip())


@pytest.fixture
def con():
    """A fresh, migrated schema per test on TEST_DATABASE_URL (a throwaway Postgres)."""
    from app.db import connect, url
    from app.migrate import migrate
    try:
        dsn = url(test=True)
    except RuntimeError:
        pytest.skip("TEST_DATABASE_URL not set")
    c = connect(dsn)
    c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    c.commit()
    migrate(c)
    yield c
    c.close()


@pytest.fixture(autouse=True)
def _clear_api_cache():
    from app import main
    main._cache.clear()
    main.app.dependency_overrides.clear()
    yield
