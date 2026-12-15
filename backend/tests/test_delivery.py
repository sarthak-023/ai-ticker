import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from api_util import client_for
from app import alerts, delivery, store


def setup(con):
    store.upsert_ticker(con, "v", kind="model", name="V", sector="video")
    con.commit()
    tok = alerts.new_device(con)
    con.execute("UPDATE devices SET email='me@example.com', telegram_chat='42' WHERE token=%s", (tok,))
    alerts.add_rule(con, tok, "listing_in_sector", sector="video")
    store.add_event(con, "listing:v", ticker_id="v", type="listing", title="New listing: V <video>", source="ai-ticker",
                    ts=datetime.now(timezone.utc), url="https://x/v")
    con.commit()
    alerts.evaluate(con)
    return tok


def test_rss_always(con):
    tok = setup(con)
    root = ET.fromstring(delivery.rss(con, tok, "https://site"))
    assert root.find("channel/item/title").text == "New listing: V <video>"
    con.commit()
    feed = con.execute("SELECT feed_token FROM devices WHERE token=%s", (tok,)).fetchone()["feed_token"]
    con.commit()
    r = client_for(con).get(f"/alerts/feed/{feed}.xml")                 # the feed's own code, not the device token
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/rss+xml")


def test_telegram_and_email_once_when_configured(con, monkeypatch):
    setup(con)
    sent = []
    tg = lambda client, chat, text: sent.append(("tg", chat, text))
    mail = lambda to, subj, body: sent.append(("mail", to, subj))
    assert delivery.deliver(con, tg=tg, mail=mail) == {"telegram": 0, "email": 0}       # not configured: nothing sent
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM"):
        monkeypatch.setenv(k, "x")
    assert delivery.deliver(con, tg=tg, mail=mail) == {"telegram": 1, "email": 1}
    assert delivery.deliver(con, tg=tg, mail=mail) == {"telegram": 0, "email": 0}       # never twice
    assert sent[0][:2] == ("tg", "42") and sent[1][:2] == ("mail", "me@example.com")
