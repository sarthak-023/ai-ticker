import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from api_util import client_for
from app import store, weekly

NOW = datetime(2026, 12, 14, 18, tzinfo=timezone.utc)


def test_week_idempotent_page_and_rss(con):
    for i in range(12):
        store.upsert_ticker(con, f"t{i}", kind="model", name=f"M{i}", sector="llm")
        con.execute("UPDATE tickers SET score=%s, ch7=%s WHERE id=%s", (5 - i * 0.3, 1 - i * 0.1, f"t{i}"))
    con.commit()
    assert weekly.week_key(NOW) == "2026-W51"
    assert weekly.run(con, NOW) == {"week": "2026-W51", "items": 10}
    weekly.run(con, NOW)
    rows = con.execute("SELECT * FROM weeklies").fetchall()
    assert len(rows) == 1 and rows[0]["items"][0]["title"].startswith("M0 gained") and "this week" in rows[0]["items"][0]["title"]
    con.commit()
    c = client_for(con)
    assert c.get("/weekly/latest").json()["week"] == "2026-W51"
    assert ET.fromstring(c.get("/weekly.rss").text).find("channel/item/title").text.startswith("Weekly")


def test_signup_double_opt_in(con, monkeypatch):
    for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM"):
        monkeypatch.delenv(k, raising=False)
    assert weekly.subscribe(con, "Me@Example.com")["status"] == "saved"
    for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM"):
        monkeypatch.setenv(k, "x")
    sent = []
    assert weekly.subscribe(con, "me@example.com", send=lambda *a: sent.append(a))["status"] == "confirm-sent"
    tok = con.execute("SELECT token FROM subscribers").fetchone()["token"]
    assert tok in sent[0][2] and weekly.confirm(con, tok)
    assert con.execute("SELECT confirmed FROM subscribers").fetchone()["confirmed"] is True
    try:
        weekly.subscribe(con, "not-an-email"); raise AssertionError
    except ValueError:
        pass


def _smtp_on(monkeypatch):
    for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM"):
        monkeypatch.setenv(k, "x")


def test_confirm_resend_limit(con, monkeypatch):
    """T1.5.1: one confirmation email per address per hour, however often the form is sent; the first link stays valid."""
    _smtp_on(monkeypatch)
    sent = []
    statuses = [weekly.subscribe(con, "me@example.com", send=lambda *a: sent.append(a))["status"] for _ in range(5)]
    assert statuses == ["confirm-sent"] + ["confirm-pending"] * 4 and len(sent) == 1
    tok = con.execute("SELECT token FROM subscribers").fetchone()["token"]
    assert tok in sent[0][2]                                                    # the one link sent still works
    assert weekly.subscribe(con, "other@example.com", send=lambda *a: sent.append(a))["status"] == "confirm-sent"
    con.execute("UPDATE mail_sends SET ts = now() - interval '61 minutes'")
    assert weekly.subscribe(con, "me@example.com", send=lambda *a: sent.append(a))["status"] == "confirm-sent"


def test_unsubscribe(con, monkeypatch):
    """T1.5.2: every email carries an unsubscribe link, and the link removes the address."""
    _smtp_on(monkeypatch)
    sent = []
    weekly.subscribe(con, "me@example.com", send=lambda *a: sent.append(a))
    assert "/unsubscribe?token=" in sent[0][2]
    unsub = sent[0][2].split("/unsubscribe?token=")[1].split()[0]
    c = client_for(con)
    assert c.get(f"/unsubscribe?token={unsub}").json() == {"unsubscribed": True}
    assert con.execute("SELECT count(*) AS n FROM subscribers").fetchone()["n"] == 0
    assert c.get(f"/unsubscribe?token={unsub}").status_code == 404
