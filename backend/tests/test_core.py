from datetime import datetime, timedelta
from app import scoring, triggers, priority, reliability

def test_scoring_is_deterministic_and_unknown_is_zero():
    r = scoring.compute({"business_fit": {"level": 1, "reason": "x"}})
    assert r["total"] == 30 and r["components"]["growth"]["points"] == 0
    assert "Unknown" in r["components"]["growth"]["reason"]

def test_trigger_diff_meaningful_vs_noise():
    old = {"employee_count": 80, "open_jobs": 3, "product_count": 2, "data": {"products": ["A"], "events": [], "noise": []}}
    new = {"employee_count": 130, "open_jobs": 15, "product_count": 3, "data": {"products": ["A", "B"], "events": [], "noise": ["Footer"]}}
    t = triggers.diff(old, new)
    assert any(x["type"] == "headcount" and x["importance"] == "high" for x in t)
    assert any(x["type"] == "new_product" for x in t)
    assert any(x["is_noise"] for x in t) and triggers.verdict(t)["verdict"] == "ACT"

def test_small_job_change_is_noise():
    t = triggers.diff({"open_jobs": 1, "data": {}}, {"open_jobs": 2, "data": {}})
    assert t[0]["is_noise"]

def test_priority_gates():
    now = datetime.utcnow(); tr = [{"type": "funding", "importance": "high", "is_noise": False, "detected_at": now - timedelta(days=1)}]
    assert priority.score(90, "high", tr, now)["priority"] > 60
    assert priority.score(40, "high", tr, now) is None            # below opportunity floor
    assert priority.score(90, "high", [], now) is None            # no trigger -> not actionable today
    old = [{**tr[0], "detected_at": now - timedelta(days=30)}]
    assert priority.score(90, "high", old, now) is None           # stale trigger

def test_conflict_is_flagged_not_silent():
    r = reliability.resolve("employees", [{"value": 170, "source": "site", "tier": 1}, {"value": 150, "source": "li", "tier": 2}, {"value": 200, "source": "db", "tier": 3}])
    assert r["selected"] == 170 and r["conflict"] and r["confidence"] == "medium"
