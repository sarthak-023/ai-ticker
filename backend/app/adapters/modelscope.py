"""ModelScope (Alibaba's model hub, many Chinese models): most downloaded models, with download and like signals."""
from app import sectors, store

API = "https://modelscope.cn/openapi/v1/models"
LICENCE = {"apache license 2.0": "apache-2.0", "mit": "mit", "mit license": "mit"}


def fetch(client):
    # page_size 100 returns 400; 50 is accepted
    return client.get(API, params={"page_size": 50, "sort": "downloads"}, timeout=30).raise_for_status().json()


def ingest(con, raw, now):
    models = raw.get("data", {}).get("models", [])
    for m in models:
        tid = f"ms:{m['id']}"
        task = (m.get("tasks") or [""])[0]
        sector = sectors.HF_PIPELINE.get(task) or sectors.classify("model", m["id"], " ".join([m.get("display_name") or "", task]))
        lic = (m.get("license") or "").strip()
        store.upsert_ticker(con, tid, kind="model", name=m["id"], sector=sector,
                            urls={"modelscope": f"https://modelscope.cn/models/{m['id']}"}, source_ids={"modelscope": m["id"]},
                            description=(m.get("description") or m.get("display_name") or "")[:600],
                            licence=LICENCE.get(lic.lower(), lic), is_open=not m.get("gated", False), first_seen=m.get("created_at"))
        store.add_signal(con, tid, "modelscope", "downloads", m.get("downloads"), now)
        store.add_signal(con, tid, "modelscope", "likes", m.get("likes"), now)
    con.commit()
    return {"items": len(models), "new_events": 0}
