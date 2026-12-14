import json
from datetime import datetime, timezone

from app.adapters import modelscope
from conftest import FIXTURES

NOW = datetime(2026, 12, 14, tzinfo=timezone.utc)


def test_models_with_downloads(con):
    raw = json.loads((FIXTURES / "modelscope.json").read_text())
    assert modelscope.ingest(con, raw, NOW)["items"] == 20
    t = con.execute("SELECT * FROM tickers WHERE id='ms:iic/speech_fsmn_vad_zh-cn-16k-common-pytorch'").fetchone()
    assert t["sector"] == "audio" and t["licence"] == "apache-2.0" and t["urls"]["modelscope"].startswith("https://modelscope.cn/models/")
    d = con.execute("SELECT value FROM signals WHERE ticker_id=%s AND metric='downloads'", (t["id"],)).fetchone()
    assert d["value"] == 303599425
