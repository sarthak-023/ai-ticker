"""Alias rules against a hand review of the top-100 Arena text names (fixtures/alias_review.json)."""
import json

from app import aliases
from conftest import FIXTURES


def review():
    d = json.loads((FIXTURES / "alias_review.json").read_text())
    return aliases.build_index([tuple(p) for p in d["tickers"]]), d["expected"]


def test_agreement_and_no_false_matches():
    idx, expected = review()
    pred = {n: aliases.match(idx, n) for n in expected}
    agree = sum(pred[n] == expected[n] for n in expected)
    false = [n for n in expected if pred[n] is not None and pred[n] != expected[n]]
    assert agree >= 90 and false == [], (agree, false)
    has = [n for n in expected if expected[n]]
    assert sum(pred[n] == expected[n] for n in has) / len(has) >= 0.90   # recall on names that have a ticker


def test_snapshots_never_cross():
    idx = aliases.build_index([("hf:x/M-1-0731", "x/M-1-0731"), ("hf:x/M-1", "x/M-1")])
    assert aliases.match(idx, "M-1 (20260731)") == "hf:x/M-1-0731"
    assert aliases.match(idx, "M-1-20260910") == "hf:x/M-1"          # undated base, not the 0731 build
    assert aliases.match(idx, "M-1") == "hf:x/M-1"
    idx2 = aliases.build_index([("hf:x/M-1-0731", "x/M-1-0731")])
    assert aliases.match(idx2, "M-1-20260910") is None


def test_unmatched_listed(con):
    from app import store
    store.upsert_ticker(con, "or:a/known-1", kind="model", name="A: Known 1")
    idx = aliases.index(con)
    assert aliases.resolve(con, "Known 1 (High)", "arena", idx) == "or:a/known-1"
    assert aliases.resolve(con, "Mystery 9", "arena", idx) is None
    assert aliases.unmatched(con) == [{"alias": "Mystery 9", "source": "arena"}]
    con.execute("UPDATE model_aliases SET ticker_id='or:a/known-1', confirmed=true WHERE alias='Mystery 9'")
    assert aliases.resolve(con, "Mystery 9", "arena", idx) == "or:a/known-1"   # a confirmed review wins
