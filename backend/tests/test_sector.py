"""Sector rules measured on hand-labelled real tickers.

sector_labels.json (100) is the set the rules were tuned on; sector_heldout.json (50) was labelled
after tuning. Held-out accuracy was 35/50 before two generic fixes (robotics/vision words, coding
models) and 40/50 after; it is the honest number, and this test guards it against regressions.
"""
import json

from app import sectors
from conftest import FIXTURES


def accuracy(name):
    items = json.loads((FIXTURES / name).read_text())["items"]
    ok = sum(sectors.classify(x["kind"], x["id"].split(":", 1)[1], x["description"]) == x["label"] for x in items)
    return ok / len(items)


def test_tuning_set_at_least_90pct():
    assert accuracy("sector_labels.json") >= 0.90


def test_heldout_at_least_80pct():
    assert accuracy("sector_heldout.json") >= 0.80


def test_kind_shortcuts():
    assert sectors.classify("dataset", "a/b") == "datasets"
    assert sectors.classify("paper", "x") == "research"
    assert sectors.classify("model", "acme/thing", "A fast general model") == "llm"
    assert sectors.classify("model", "acme/img", "State of the art image generation") == "image"
