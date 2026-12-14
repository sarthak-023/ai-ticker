from datetime import datetime, timedelta, timezone

from app import quality, store

NOW = datetime.now(timezone.utc)
D = "Chain region scanner: find proxy configs that get you into Google AI Studio"


def repo(con, tid, desc, days, stars=None, forks=None):
    store.upsert_ticker(con, tid, kind="repo", name=tid[3:], description=desc, first_seen=NOW - timedelta(days=days))
    if stars is not None:
        store.add_signal(con, tid, "github", "stars", stars, NOW)
        store.add_signal(con, tid, "github", "forks", forks, NOW)


def test_copy_farm_duplicate_starfarm(con):
    for i, o in enumerate(["WindGatorRise37", "Visionbeyondtrack", "WharfBoulderColander", "TypeTyrantScheme"]):
        repo(con, f"gh:{o}/Gemini-Config-Checker-", D, 5 + i)
    repo(con, "gh:orig/cool-tool", "A genuinely useful tool for agents and more", 30)
    repo(con, "gh:copycat/cool-tool", "A genuinely useful tool for agents and more", 2)
    repo(con, "gh:x/farmed", "Some repo that got a lot of fake stars quickly", 1, stars=9000, forks=3)
    repo(con, "gh:x/real-hit", "A real viral repo with lots of forks and stars", 1, stars=9000, forks=400)
    con.commit()
    r = quality.run(con)
    vis = {x["id"] for x in con.execute("SELECT id FROM tickers WHERE NOT hidden")}
    assert not any("Gemini-Config-Checker" in v for v in vis)                     # collapses to 0 visible
    assert "gh:orig/cool-tool" in vis and "gh:copycat/cool-tool" not in vis
    assert "gh:x/farmed" not in vis and "gh:x/real-hit" in vis
    assert r["hidden"] == 6
    why = con.execute("SELECT hidden_why FROM tickers WHERE id='gh:x/farmed'").fetchone()["hidden_why"]
    assert why.startswith("suspicious star growth")
    assert quality.run(con)["hidden"] == 6                                          # re-running is stable
