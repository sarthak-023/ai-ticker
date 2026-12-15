"""The weekly newsletter: the week's top moves (same mix as the daily digest over 7 days), one row per ISO week.
Sign-up stores the email with a token; when SMTP is configured a confirmation link is sent (double opt-in),
otherwise the address waits unconfirmed and nothing is sent."""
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
    """Double opt-in. Signing up again keeps the first link valid, and at most one confirmation email goes to an
    address per hour (audit 3); every email carries an unsubscribe link."""
    from app import delivery
    email = email.strip().lower()
    if not EMAIL.match(email):
        raise ValueError("That does not look like an email address.")
    con.execute("INSERT INTO subscribers (email, token) VALUES (%s,%s) ON CONFLICT (email) DO NOTHING",
                (email, secrets.token_urlsafe(16)))
    row = con.execute("SELECT token, unsub_token, confirmed FROM subscribers WHERE email=%s", (email,)).fetchone()
    con.commit()
    if row["confirmed"]:
        return {"status": "already-confirmed"}
    if not delivery.mail_on():
        return {"status": "saved", "note": "Email sending is not switched on yet; we will ask you to confirm when it is."}
    if not delivery.may_send_confirm(con, email, "weekly"):
        con.commit()
        return {"status": "confirm-pending", "note": "We sent a confirmation email in the last hour; please check your inbox."}
    con.commit()
    api = delivery.api_base()
    (send or delivery.email_send)(email, "Confirm your ai-ticker weekly",
                                  f"Confirm your subscription: {api}/subscribe/confirm?token={row['token']}\n\n"
                                  f"Did not sign up, or changed your mind? Unsubscribe: {api}/unsubscribe?token={row['unsub_token']}")
    return {"status": "confirm-sent"}


def unsubscribe(con, unsub_token):
    cur = con.execute("DELETE FROM subscribers WHERE unsub_token=%s", (unsub_token,))
    con.commit()
    return cur.rowcount == 1


def confirm(con, token):
    cur = con.execute("UPDATE subscribers SET confirmed=true WHERE token=%s", (token,))
    con.commit()
    return cur.rowcount == 1
