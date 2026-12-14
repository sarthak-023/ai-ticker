"""Self-reported evaluation results from Hugging Face model repos (`.eval_results/*.yaml`, exposed as
`evalResults` by the Hub API). Authors publish these themselves, so every row is independent=false and
the UI keeps them apart from independent scores. Fetched for the top-scored HF model tickers only.
"""
import re

from app import store

API = "https://huggingface.co/api/models/{id}"
TOP = 40
KNOWN = {("gpqa", "diamond"): "GPQA Diamond", ("swe-bench_verified", None): "SWE-bench Verified",
         ("aime", None): "AIME", ("mmlu-pro", None): "MMLU-Pro", ("simpleqa", None): "SimpleQA"}
CATEGORY = [("coding", r"swe|code|terminal|aider|livecodebench"), ("math", r"aime|math|frontiermath"),
            ("reasoning", r"gpqa|hle|last-exam|arc"), ("knowledge", r"mmlu|simpleqa|trivia"),
            ("multimodal", r"mmmu|vision|video|image|chart|doc"), ("agents", r"agent|tau|osworld|browse")]


def fetch(client, con):
    ids = [r["id"].removeprefix("hf:") for r in con.execute(
        """SELECT id FROM tickers WHERE id LIKE 'hf:%%' AND kind='model' AND id NOT LIKE 'hf:datasets/%%'
           AND id NOT LIKE 'hf:spaces/%%' ORDER BY score DESC NULLS LAST LIMIT %s""", (TOP,))]
    out = {}
    for mid in ids:
        try:
            out[mid] = client.get(API.format(id=mid), params={"expand[]": "evalResults"}, timeout=20).raise_for_status().json()
        except Exception as e:  # noqa: BLE001
            print("hfevals", mid, getattr(getattr(e, "response", None), "status_code", type(e).__name__))  # 401 = gated repo
    return out


def name_of(ds_id, task):
    last = ds_id.rsplit("/", 1)[-1].lower()
    return KNOWN.get((last, task)) or KNOWN.get((last, None)) or (f"{last} ({task})" if task else last)


def category_of(name):
    for cat, rx in CATEGORY:
        if re.search(rx, name, re.I):
            return cat
    return "other"


def ingest(con, raw, now):
    rows = 0
    for mid, d in raw.items():
        tid = f"hf:{mid}"
        for e in d.get("evalResults") or []:
            x = e.get("data") or {}
            ds = x.get("dataset") or {}
            if x.get("value") is None or not ds.get("id"):
                continue
            name = name_of(ds["id"], ds.get("task_id"))
            note = re.sub(r"\s+", " ", x.get("notes") or "").strip()[:160]
            setting = "; ".join(filter(None, ["self-reported in model repo", "HF-verified" if e.get("verified") else "",
                                              note])) or "self-reported"
            store.upsert_benchmark(con, tid, name, x["value"], source="hf", independent=False,
                                   category=category_of(name), unit="", setting=setting,
                                   measured_at=(x.get("date") or "")[:10] or None)
            rows += 1
    con.commit()
    return {"items": rows, "new_events": 0}
