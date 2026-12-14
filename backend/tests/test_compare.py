from app import compare, store


def seed(con):
    for t in ("a", "b", "c"):
        store.upsert_ticker(con, t, kind="model", name=t.upper(), sector="llm")
    B = store.upsert_benchmark
    B(con, "a", "GPQA Diamond", 80, source="epoch", independent=True, category="reasoning", unit="%", setting="effort high", measured_at="2026-11-01")
    B(con, "a", "GPQA Diamond", 75, source="epoch", independent=True, category="reasoning", unit="%", setting="effort low", measured_at="2026-11-01")
    B(con, "b", "GPQA Diamond", 70, source="epoch", independent=True, category="reasoning", unit="%", measured_at="2026-11-02")
    B(con, "b", "GPQA Diamond", 90, source="hf", independent=False, category="reasoning", setting="self-reported")
    B(con, "c", "Arena Text", 1500, source="arena", independent=True, category="preference", unit="Elo (±5, 1,000 votes, rank 1)")
    con.execute("INSERT INTO signals VALUES ('a','openrouter','price_in',5, now()), ('b','openrouter','price_in',1, now())")
    con.commit()


def test_matrix_rules(con):
    seed(con)
    m = compare.matrix(con, ["a", "b", "c", "missing"])
    assert [x["id"] for x in m["models"]] == ["a", "b", "c"]
    rows = {r["benchmark"]: r for g in m["groups"] for r in g["rows"]}
    gpqa = rows["GPQA Diamond"]
    assert gpqa["cells"]["a"]["score"] == 80 and gpqa["cells"]["a"]["others"] == 1     # best setting shown, rest counted
    assert gpqa["cells"]["c"] is None                                                  # not reported, never guessed
    assert gpqa["best"] == ["a"]
    self_rep = rows["GPQA Diamond (self-reported)"]
    assert self_rep["cells"]["b"]["score"] == 90 and not self_rep["independent"]       # kept apart from independent
    assert self_rep["best"] == []                                                      # nothing to compare against
    price = rows["Price · input ($ per M tokens)"]
    assert price["lower_is_better"] and price["best"] == ["b"]
    for g in m["groups"]:
        for r in g["rows"]:
            for c in r["cells"].values():
                assert c is None or (c["source"] and "date" in c)
    cats = [g["category"] for g in m["groups"]]
    assert cats == ["reasoning", "preference", "price"]
    assert any("Epoch AI" in c for c in m["credits"]) and any("Arena" in c for c in m["credits"])
