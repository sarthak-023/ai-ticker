"""Translate one-liners into the UI languages with Claude Haiku 4.5, once per ticker and language (cached).
Without ANTHROPIC_API_KEY nothing is translated and the UI shows the English line."""
from app.enrich import MODEL, default_client

LANGS = {"hi": "Hindi", "es": "Spanish", "zh": "Simplified Chinese", "pt": "Portuguese (Brazil)", "ar": "Arabic"}
PROMPT = ("Translate this one-sentence description of an AI product into {language}. Keep product and company names, "
          "numbers and units unchanged. Reply with the translation only.\n\n{text}")


def translate(client, text, lang):
    msg = client.messages.create(model=MODEL, max_tokens=200,
                                 messages=[{"role": "user", "content": PROMPT.format(language=LANGS[lang], text=text)}])
    if msg.stop_reason != "end_turn":
        return ""
    return " ".join(b.text for b in msg.content if b.type == "text").strip().strip('"')


def run(con, client=None, limit=50, langs=tuple(LANGS)):
    client = default_client() if client is None else (client or None)
    if not client:
        return {"translated": 0, "skipped": "no ANTHROPIC_API_KEY"}
    rows = con.execute("""SELECT t.id, t.oneliner, l.lang FROM tickers t CROSS JOIN unnest(%s::text[]) AS l(lang)
                          WHERE t.oneliner <> '' AND NOT t.hidden
                            AND NOT EXISTS (SELECT 1 FROM oneliner_i18n o WHERE o.ticker_id=t.id AND o.lang=l.lang)
                          ORDER BY t.score DESC NULLS LAST LIMIT %s""", (list(langs), limit)).fetchall()
    n = 0
    for r in rows:
        try:
            text = translate(client, r["oneliner"], r["lang"])
        except Exception as e:  # noqa: BLE001
            print("translate:", type(e).__name__, e)
            continue
        if text:
            con.execute("INSERT INTO oneliner_i18n VALUES (%s,%s,%s) ON CONFLICT DO NOTHING", (r["id"], r["lang"], text))
            n += 1
    con.commit()
    return {"translated": n}


def get(con, ticker_id, lang):
    if lang == "en":
        return None
    r = con.execute("SELECT text FROM oneliner_i18n WHERE ticker_id=%s AND lang=%s", (ticker_id, lang)).fetchone()
    return r["text"] if r else None
