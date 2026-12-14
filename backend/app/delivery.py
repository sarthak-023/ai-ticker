"""Deliver alert hits. RSS (a feed per device token) is always on and needs nothing here. Telegram and email
go out only when configured (TELEGRAM_BOT_TOKEN; SMTP_HOST/SMTP_USER/SMTP_PASS/SMTP_FROM) and the device has a
chat id / email. Each channel is recorded in alert_hits.delivered so nothing is sent twice."""
import json
import os
import smtplib
from email.message import EmailMessage

from psycopg.types.json import Jsonb


def telegram_send(client, chat, text):
    tok = os.environ["TELEGRAM_BOT_TOKEN"]
    client.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id": chat, "text": text}, timeout=15).raise_for_status()


def email_send(to, subject, body):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = os.environ["SMTP_FROM"], to, subject
    msg.set_content(body)
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", 587))) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        s.send_message(msg)


def deliver(con, client=None, tg=telegram_send, mail=email_send):
    tg_on = bool(os.environ.get("TELEGRAM_BOT_TOKEN"))
    mail_on = all(os.environ.get(k) for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM"))
    sent = {"telegram": 0, "email": 0}
    rows = con.execute("""SELECT h.rule_id, h.key, h.title, h.url, h.delivered, d.email, d.telegram_chat FROM alert_hits h
                          JOIN alert_rules r ON r.id=h.rule_id JOIN devices d ON d.token=r.token""").fetchall()
    for h in rows:
        done = dict(h["delivered"])
        text = f"{h['title']}\n{h['url']}".strip()
        if tg_on and h["telegram_chat"] and not done.get("telegram"):
            try:
                tg(client, h["telegram_chat"], f"ai-ticker alert: {text}"); done["telegram"] = True; sent["telegram"] += 1
            except Exception as e:  # noqa: BLE001
                print("telegram:", e)
        if mail_on and h["email"] and not done.get("email"):
            try:
                mail(h["email"], f"ai-ticker alert: {h['title'][:80]}", text); done["email"] = True; sent["email"] += 1
            except Exception as e:  # noqa: BLE001
                print("email:", e)
        if done != dict(h["delivered"]):
            con.execute("UPDATE alert_hits SET delivered=%s WHERE rule_id=%s AND key=%s", (Jsonb(done), h["rule_id"], h["key"]))
    con.commit()
    return sent


def rss(con, token, site):
    from email.utils import format_datetime
    from xml.sax.saxutils import escape
    hits = con.execute("""SELECT h.* FROM alert_hits h JOIN alert_rules r ON r.id=h.rule_id WHERE r.token=%s
                          ORDER BY h.ts DESC LIMIT 50""", (token,)).fetchall()
    items = "".join(
        f"<item><title>{escape(h['title'])}</title><link>{escape(h['url'] or site + '/alerts')}</link>"
        f"<guid isPermaLink=\"false\">{h['rule_id']}:{escape(h['key'])}</guid><pubDate>{format_datetime(h['ts'])}</pubDate></item>"
        for h in hits)
    return ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Your ai-ticker alerts</title>'
            f"<link>{site}/alerts</link><description>Personal alerts from ai-ticker.</description>{items}</channel></rss>")
