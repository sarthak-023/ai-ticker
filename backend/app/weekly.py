"""The weekly newsletter: the week's top moves (same mix as the daily digest over 7 days), one row per ISO week.
Sign-up stores the email with a token; when SMTP is configured a confirmation link is sent (double opt-in),
otherwise the address waits unconfirmed and nothing is sent."""
import os
import re
import secrets

from psycopg.types.json import Jsonb

from app import digest

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def week_key(now):
    y, w, _ = now.isocalendar()
    return f"{y}-W{w:02d}"


def run(con, now):
    items, text = digest.build(con, now, hours=24 * 7)
    key = week_key(now)
    con.execute("""INSERT INTO weeklies (week, items, text) VALUES (%s,%s,%s)
                   ON CONFLICT (week) DO UPDATE SET items=excluded.items, text=excluded.text""", (key, Jsonb(items), text))
    con.commit()
    return {"week": key, "items": len(items)}


def subscribe(con, email, send=None):
    email = email.strip().lower()
    if not EMAIL.match(email):
        raise ValueError("That does not look like an email address.")
    token = secrets.token_urlsafe(16)
    con.execute("INSERT INTO subscribers (email, token) VALUES (%s,%s) ON CONFLICT (email) DO UPDATE SET token=excluded.token WHERE NOT subscribers.confirmed",
                (email, token))
    con.commit()
    mail_on = all(os.environ.get(k) for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM"))
    if mail_on:
        from app.delivery import email_send
        site = os.environ.get("SITE_URL", "http://127.0.0.1:7111")
        (send or email_send)(email, "Confirm your ai-ticker weekly", f"Confirm your subscription: {site}/api/subscribe/confirm?token={token}")
        return {"status": "confirm-sent"}
    return {"status": "saved", "note": "Email sending is not switched on yet; we will ask you to confirm when it is."}


def confirm(con, token):
    cur = con.execute("UPDATE subscribers SET confirmed=true WHERE token=%s", (token,))
    con.commit()
    return cur.rowcount == 1
