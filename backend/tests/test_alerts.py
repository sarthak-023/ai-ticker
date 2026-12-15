from datetime import datetime, timedelta, timezone

from app import alerts, store


def seed(con):
    store.upsert_ticker(con, "m", kind="model", name="M", sector="llm")
    store.upsert_ticker(con, "v", kind="model", name="V", sector="video")
    con.commit()


def test_each_rule_fires_once(con):
    seed(con)
    tok = alerts.new_device(con)
    r_list = alerts.add_rule(con, tok, "listing_in_sector", sector="video")
    r_trend = alerts.add_rule(con, tok, "watched_trending", ticker_id="m")
    r_bench = alerts.add_rule(con, tok, "new_benchmark", ticker_id="m")
    r_price = alerts.add_rule(con, tok, "price_drop", ticker_id="m", threshold=20)
    now = datetime.now(timezone.utc)
    store.add_event(con, "listing:v", ticker_id="v", type="listing", title="New listing: V", source="ai-ticker", ts=now)
    store.add_event(con, "listing:m", ticker_id="m", type="listing", title="New listing: M", source="ai-ticker", ts=now)
    store.upsert_benchmark(con, "m", "GPQA Diamond", 70, source="epoch", independent=True)
    store.add_signal(con, "m", "openrouter", "price_in", 10, now + timedelta(seconds=1))
    store.add_signal(con, "m", "openrouter", "price_in", 9, now + timedelta(seconds=2))     # -10%: below threshold
    store.add_signal(con, "m", "openrouter", "price_in", 6, now + timedelta(seconds=3))     # -33%: fires
    con.commit()
    assert alerts.evaluate(con)["fired"] == 4
    assert alerts.evaluate(con)["fired"] == 0                                             # never twice
    hits = {r["rule_id"]: r["title"] for r in con.execute("SELECT * FROM alert_hits")}
    assert hits[r_list] == "New listing: V" and hits[r_trend] == "New listing: M"
    assert "GPQA Diamond 70" in hits[r_bench] and "$9 → $6" in hits[r_price] and "−33%" in hits[r_price]


def test_validation(con):
    tok = alerts.new_device(con)
    for bad in [dict(kind="nope"), dict(kind="listing_in_sector"), dict(kind="price_drop")]:
        try:
            alerts.add_rule(con, tok, **bad)
            raise AssertionError("should fail")
        except ValueError:
            con.rollback()


def test_rule_cap(con):
    """T1.2.2: at most 50 alert rules per device."""
    from api_util import client_for
    seed(con)
    tok = alerts.new_device(con)
    for _ in range(alerts.MAX_RULES):
        alerts.add_rule(con, tok, "listing_in_sector", sector="video")
    con.commit()
    r = client_for(con).post("/alerts", json={"token": tok, "kind": "listing_in_sector", "sector": "llm"})
    assert r.status_code == 400 and "at most 50" in r.json()["detail"]


def test_contact_email_needs_confirm(con, monkeypatch):
    """T1.4.1: an alert email is used only after its owner clicks the link; the link goes to that address only."""
    from api_util import client_for
    from app import delivery
    for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM"):
        monkeypatch.setenv(k, "x")
    outbox = []
    monkeypatch.setattr(delivery, "email_send", lambda to, subject, body: outbox.append((to, subject, body)))
    seed(con)
    tok = alerts.new_device(con)
    rid = alerts.add_rule(con, tok, "listing_in_sector", sector="video")
    con.execute("INSERT INTO alert_hits (rule_id, key, title, url) VALUES (%s, 'k1', 'New listing: V', '')", (rid,))
    con.commit()
    c = client_for(con)
    assert c.post("/devices/contact", json={"token": tok, "email": "Victim@Example.com"}).json()["email"] == "confirm-sent"
    assert [o[0] for o in outbox] == ["victim@example.com"] and "Confirm" in outbox[0][1]
    mails = []
    delivery.deliver(con, mail=lambda *a: mails.append(a))
    assert mails == []                                                          # not confirmed: nothing sent
    link_token = outbox[0][2].split("token=")[1].split()[0]
    assert c.get(f"/devices/contact/confirm?token={link_token}").json() == {"confirmed": True}
    assert c.get(f"/devices/contact/confirm?token={link_token}").status_code == 404          # one use
    delivery.deliver(con, mail=lambda *a: mails.append(a))
    assert len(mails) == 1 and mails[0][0] == "victim@example.com" and "/alerts/email/stop?token=" in mails[0][2]
    stop = mails[0][2].split("/alerts/email/stop?token=")[1].split()[0]
    assert c.get(f"/alerts/email/stop?token={stop}").json() == {"stopped": True}
    assert con.execute("SELECT email FROM devices WHERE token=%s", (tok,)).fetchone()["email"] is None
