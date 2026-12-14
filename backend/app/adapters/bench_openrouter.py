"""Independent benchmark scores that OpenRouter's public models API republishes per model:

  - Artificial Analysis indices (0-100): intelligence, domain indices, openness... (source 'aa').
    Attribution to https://artificialanalysis.ai/ is required and shown in the UI.
  - Design Arena human-preference Elo per arena/category (source 'design_arena').

No key needed. The direct Artificial Analysis API (AA_API_KEY) can replace the first part later.
"""
from app import store
from app.adapters import openrouter

SETTING = "via OpenRouter models API"
AA_CATEGORY = {
    "intelligence_index": "reasoning", "coding_index": "coding", "agentic_index": "agents",
    "multilingual_index": "knowledge", "cyber_index": "knowledge", "decision_index": "reasoning",
    "openness_index": "openness",
}
AA_NAMES = {"intelligence_index": "AA Intelligence Index", "coding_index": "AA Coding Index",
            "agentic_index": "AA Agentic Index", "openness_index": "AA Openness Index"}


def fetch(client):
    return openrouter.fetch(client)


def aa_name(key):
    return AA_NAMES.get(key) or "AA " + key.removesuffix("_index").replace("_and_", " & ").replace("_", " ").title() + " Index"


def ingest(con, raw, now):
    rows = 0
    models = [m for m in raw.get("data", []) if not m["id"].startswith("~") and ":" not in m["id"]]
    known = {r["id"] for r in con.execute("SELECT id FROM tickers")}
    for m in models:
        b = m.get("benchmarks") or {}
        tid = f"hf:{m['hugging_face_id']}" if m.get("hugging_face_id") else f"or:{m['id']}"
        if tid not in known or not b:
            continue
        for key, score in (b.get("artificial_analysis") or {}).items():
            if score is None:
                continue
            store.upsert_benchmark(con, tid, aa_name(key), score, source="aa", independent=True,
                                   category=AA_CATEGORY.get(key, "knowledge"), unit="index /100", setting=SETTING,
                                   measured_at=now.date())
            rows += 1
        for e in b.get("design_arena") or []:
            store.upsert_benchmark(con, tid, f"Design Arena · {e['arena']}/{e['category']}", e["elo"],
                                   source="design_arena", independent=True, category="preference", unit="Elo",
                                   setting=f"{SETTING}; rank {e.get('rank')}, win rate {e.get('win_rate')}%",
                                   measured_at=now.date())
            rows += 1
    con.commit()
    return {"items": rows, "new_events": 0}
