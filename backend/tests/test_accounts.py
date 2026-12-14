from api_util import client_for, seed
from app import alerts


def test_sync_code_moves_watchlist_and_alerts(con):
    seed(con)
    tok = alerts.new_device(con)
    alerts.add_rule(con, tok, "listing_in_sector", sector="video")
    con.commit()
    c = client_for(con)
    assert c.put(f"/devices/{tok}/watch", json={"watch": ["t0", "t2", "t0"]}).json() == {"watch": ["t0", "t2"]}
    s = c.get(f"/devices/{tok}/sync").json()                     # "another device" restores with the same code
    assert s == {"watch": ["t0", "t2"], "alerts": 1}
    assert c.get("/devices/not-a-code/sync").status_code == 404
    assert c.put(f"/devices/{tok}/watch", json={"watch": ["x"] * 600}).status_code == 400


def test_one_vote_per_device(con):
    seed(con)
    a, b = alerts.new_device(con), alerts.new_device(con)
    con.commit()
    c = client_for(con)
    c.post("/votes", json={"token": a, "ticker_id": "t0", "value": 1})
    c.post("/votes", json={"token": a, "ticker_id": "t0", "value": 1})            # same device again: still one vote
    c.post("/votes", json={"token": b, "ticker_id": "t0", "value": -1})
    assert c.get(f"/tickers/t0/votes?token={a}").json() == {"up": 1, "down": 1, "mine": 1}
    c.post("/votes", json={"token": a, "ticker_id": "t0", "value": -1})           # changing your mind replaces it
    assert c.get("/tickers/t0/votes").json() == {"up": 0, "down": 2, "mine": 0}
    assert c.post("/votes", json={"token": a, "ticker_id": "t0", "value": 5}).status_code == 422
    assert c.post("/votes", json={"token": "nope", "ticker_id": "t0", "value": 1}).status_code == 404
