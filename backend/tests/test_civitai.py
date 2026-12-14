import json
from datetime import datetime, timezone

from app.adapters import civitai
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, tzinfo=timezone.utc)


def test_only_safe_items(con):
    raw = json.loads((FIXTURES / "civitai.json").read_text())
    r = civitai.ingest(con, raw, NOW)
    expected = sum(1 for x in raw["items"] if civitai.safe(x))
    assert r["items"] == expected and expected < len(raw["items"])          # the fixture has unsafe items: skipped
    rows = con.execute("SELECT * FROM tickers").fetchall()
    assert len(rows) == expected and all(t["sector"] == "image" and t["urls"]["civitai"] for t in rows)
    assert civitai.ingest(con, raw, NOW)["new_events"] == 0
    assert not civitai.safe({"nsfw": False, "nsfwLevel": 31}) and civitai.safe({"nsfw": False, "nsfwLevel": 1})
