from app import peers, store


def model(con, tid, sector="llm", is_open=False, price=None, aa=None):
    store.upsert_ticker(con, tid, kind="model", name=tid, sector=sector, is_open=is_open)
    if price is not None:
        con.execute("INSERT INTO signals VALUES (%s,'openrouter','price_in',%s, now())", (tid, price))
    if aa is not None:
        store.upsert_benchmark(con, tid, "AA Intelligence Index", aa, source="aa", independent=True)


def test_nearest_same_sector_never_self(con):
    model(con, "frontier-a", price=5, aa=70)
    model(con, "frontier-b", price=4, aa=68)
    model(con, "mid", price=0.5, aa=50)
    model(con, "small-open", is_open=True, price=0.05, aa=30)
    model(con, "no-data")
    model(con, "video-1", sector="video", price=5, aa=70)
    con.commit()
    p = peers.peers(con, "frontier-a")
    ids = [x["id"] for x in p]
    assert len(ids) >= 3 and "frontier-a" not in ids and "video-1" not in ids
    assert ids[0] == "frontier-b"
    assert [x["distance"] for x in p] == sorted(x["distance"] for x in p)
    assert ids.index("mid") < ids.index("small-open")


def test_unknown_ticker():
    class C:
        def execute(self, *a):
            return []
    assert peers.peers(C(), "nope") == []
