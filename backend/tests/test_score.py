from app import score


def test_velocities():
    v = score.velocities({"stars": 150, "hn_points": 40}, {"stars": 100}, age_days=10)
    assert v == {"stars": 50, "hn_points": 40}
    assert score.velocities({"stars": 100}, {}, age_days=4) == {"stars": 25}
    assert score.velocities({"stars": 90}, {"stars": 100}, age_days=4) == {"stars": 0}   # never negative


def test_ranking_within_sector():
    t = {
        "fast": {"sector": "code", "vel": {"stars": 5000, "hn_points": 300}},
        "mid":  {"sector": "code", "vel": {"stars": 300}},
        "slow": {"sector": "code", "vel": {"stars": 5}},
        "big-but-other-sector": {"sector": "video", "vel": {"stars": 99999}},
    }
    s = score.compute(t)
    assert s["fast"] > s["mid"] > s["slow"]
    assert s["big-but-other-sector"] == 0.0          # a lone ticker in its sector is not compared with others


def test_single_and_flat_sectors_do_not_divide_by_zero():
    assert score.compute({"a": {"sector": "x", "vel": {"stars": 1}}}) == {"a": 0.0}
    flat = {k: {"sector": "y", "vel": {"stars": 7}} for k in "abc"}
    assert set(score.compute(flat).values()) == {0.0}
