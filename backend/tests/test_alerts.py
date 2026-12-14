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
