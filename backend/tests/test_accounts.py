from api_util import client_for, seed
from app import alerts


def test_sync_code_moves_watchlist_and_alerts(con):
    seed(con)
    tok = alerts.new_device(con)
    alerts.add_rule(con, tok, "listing_in_sector", sector="video")
    con.commit()
    c = client_for(con)
    h = {"X-Device-Token": tok}
    assert c.put("/devices/watch", headers=h, json={"watch": ["t0", "t2", "t0"]}).json() == {"watch": ["t0", "t2"]}
    s = c.get("/devices/sync", headers=h).json()                 # "another device" restores with the same code
    assert s == {"watch": ["t0", "t2"], "alerts": 1}
    assert c.get("/devices/sync", headers={"X-Device-Token": "not-a-code"}).status_code == 404
    assert c.put("/devices/watch", headers=h, json={"watch": ["x"] * 600}).status_code == 400


def test_one_vote_per_device(con):
    seed(con)
    a, b = alerts.new_device(con), alerts.new_device(con)
    con.execute("UPDATE devices SET created_at = now() - interval '2 days'")      # old enough for their votes to count
    con.commit()
    c = client_for(con)
    c.post("/votes", json={"token": a, "ticker_id": "t0", "value": 1})
    c.post("/votes", json={"token": a, "ticker_id": "t0", "value": 1})            # same device again: still one vote
    c.post("/votes", json={"token": b, "ticker_id": "t0", "value": -1})
    assert c.get("/tickers/t0/votes", headers={"X-Device-Token": a}).json() == {"up": 1, "down": 1, "mine": 1}
    c.post("/votes", json={"token": a, "ticker_id": "t0", "value": -1})           # changing your mind replaces it
    assert c.get("/tickers/t0/votes").json() == {"up": 0, "down": 2, "mine": 0}
    assert c.post("/votes", json={"token": a, "ticker_id": "t0", "value": 5}).status_code == 422
    assert c.post("/votes", json={"token": "nope", "ticker_id": "t0", "value": 1}).status_code == 404


def test_new_devices_votes_do_not_count_yet(con):
    """Audit 4: a script making fresh devices cannot stuff the count; the voter still sees their own vote."""
    seed(con)
    fresh = alerts.new_device(con)
    con.commit()
    c = client_for(con)
    c.post("/votes", json={"token": fresh, "ticker_id": "t0", "value": 1})
    assert c.get("/tickers/t0/votes", headers={"X-Device-Token": fresh}).json() == {"up": 0, "down": 0, "mine": 1, "mine_pending": True}
    con.execute("UPDATE devices SET created_at = now() - interval '25 hours'")
    assert c.get("/tickers/t0/votes").json()["up"] == 1


def test_device_rate_limit(con):
    """T1.2.1: the 21st new device from one address within an hour is refused; another address still works."""
    c = client_for(con)
    codes = [c.post("/devices", headers={"x-real-ip": "203.0.113.7"}).status_code for _ in range(21)]
    assert codes == [200] * 20 + [429]
    assert c.post("/devices", headers={"x-real-ip": "198.51.100.1"}).status_code == 200
    assert "203.0.113.7" not in str(con.execute("SELECT * FROM device_creations").fetchall())     # stored hashed


def test_device_token_header(con):
    """T1.4.2: private routes read the token from X-Device-Token, never from the URL; the feed has its own code."""
    seed(con)
    tok = alerts.new_device(con)
    alerts.add_rule(con, tok, "listing_in_sector", sector="video")
    con.commit()
    c = client_for(con)
    assert c.get(f"/alerts?token={tok}").status_code == 401
    d = c.get("/alerts", headers={"X-Device-Token": tok}).json()
    assert len(d["rules"]) == 1 and d["feed_token"] and d["feed_token"] != tok
    assert c.get(f"/alerts/feed/{d['feed_token']}.xml").status_code == 200
    assert c.get(f"/alerts/feed/{tok}.xml").status_code == 404                 # the device token opens nothing here
    rid = d["rules"][0]["id"]
    assert c.delete(f"/alerts/{rid}?token={tok}").status_code == 401
    assert c.delete(f"/alerts/{rid}", headers={"X-Device-Token": tok}).status_code == 200
    assert c.get(f"/devices/{tok}/sync").status_code == 404                    # the old URL form is gone
