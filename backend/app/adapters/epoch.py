"""Epoch AI Benchmarking Hub (CC-BY 4.0; credit "Epoch AI, 'Capabilities & benchmarking', epoch.ai/benchmarks").

One ZIP of per-benchmark CSVs. Epoch-run evals carry 'mean_score'; '*_external' files are leaderboards
Epoch collects from other publishers (their 'Source' is kept in the setting; their own licences apply).
'Model version' is '<model>_<effort>', so the suffix becomes the setting. Scores stored in percent.
"""
import csv
import io
import zipfile

from app import aliases, store

URL = "https://epoch.ai/data/benchmark_data.zip"
BENCHES = {  # file: (display name, category, score column)
    "gpqa_diamond.csv": ("GPQA Diamond", "reasoning", "mean_score"),
    "math_level_5.csv": ("MATH Level 5", "math", "mean_score"),
    "otis_mock_aime_2024_2025.csv": ("OTIS Mock AIME 2024-25", "math", "mean_score"),
    "frontiermath.csv": ("FrontierMath", "math", "mean_score"),
    "simpleqa_verified.csv": ("SimpleQA Verified", "knowledge", "mean_score"),
    "swe_bench_verified.csv": ("SWE-bench Verified", "coding", "mean_score"),
    "terminalbench_external.csv": ("Terminal-Bench 2.0", "agents", "Accuracy mean"),
    "scicode_external.csv": ("SciCode", "coding", "Score"),
    "simplebench_external.csv": ("SimpleBench", "reasoning", "Score (AVG@5)"),
    "osworld_2_external.csv": ("OSWorld 2", "agents", "Binary accuracy"),
}


def fetch(client):
    return client.get(URL, timeout=60, follow_redirects=True).raise_for_status().content


def split_effort(version):
    model, _, effort = version.rpartition("_")
    return (model, effort) if model and effort and len(effort) <= 12 and " " not in effort else (version, "")


def ingest(con, raw_zip, now):
    z = zipfile.ZipFile(io.BytesIO(raw_zip))
    idx = aliases.index(con)
    rows = matched = 0
    for fname, (bench, category, col) in BENCHES.items():
        if fname not in z.namelist():
            continue
        data = list(csv.DictReader(io.TextIOWrapper(z.open(fname), encoding="utf-8")))
        vals = [float(r[col]) for r in data if r.get(col) not in (None, "")]
        scale = 100 if vals and max(vals) <= 1.0 else 1
        for r in data:
            if r.get(col) in (None, ""):
                continue
            rows += 1
            model, effort = split_effort(r["Model version"])
            tid = aliases.resolve(con, model, "epoch", idx)
            if not tid:
                continue
            matched += 1
            setting = ", ".join(filter(None, [effort and f"effort {effort}", r.get("Agent") and f"agent {r['Agent']}",
                                              r.get("Source") and f"source {r['Source']}"])) or "default"
            when = (r.get("Started at") or r.get("Run date") or r.get("Created") or "")[:10] or None
            store.upsert_benchmark(con, tid, bench, round(float(r[col]) * scale, 2), source="epoch",
                                   independent=True, category=category, unit="%", setting=setting, measured_at=when)
    con.commit()
    return {"items": rows, "matched": matched, "new_events": 0}
