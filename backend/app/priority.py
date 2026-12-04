"""Action Priority = heuristic for 'should I act TODAY?'. Not objective truth; every term is shown in the UI."""
from datetime import datetime
IMP = {"high": 100, "medium": 60, "low": 0}
URGENCY = {"product_launch": 1.0, "funding": 1.0, "new_product": .9, "partnership": .8, "leadership": .8,
           "expansion": .6, "hiring": .5, "headcount": .5, "contraction": .3}
CONF = {"high": 100, "medium": 65, "low": 35, "unknown": 0}
W = {"opportunity": .40, "trigger": .30, "urgency": .15, "confidence": .15}
OPP_FLOOR, WINDOW_DAYS, HALF_LIFE = 50, 14, 7

def decay(age_days: float) -> float: return 0.5 ** (max(age_days, 0) / HALF_LIFE)

def score(opp_total, confidence, triggers, now=None) -> dict | None:
    """triggers: [{type, importance, is_noise, detected_at}]. Returns None if it fails the gates."""
    now = now or datetime.utcnow()
    live = [t for t in triggers if not t["is_noise"] and t["importance"] != "low"
            and (now - t["detected_at"]).days <= WINDOW_DAYS]
    if opp_total < OPP_FLOOR or not live: return None
    def age(t): return (now - t["detected_at"]).total_seconds() / 86400
    best = max(live, key=lambda t: IMP[t["importance"]] * decay(age(t)))
    trig = IMP[best["importance"]] * decay(age(best))
    urg = 100 * URGENCY.get(best["type"], .5) * decay(age(best))
    conf = CONF.get(confidence, 0)
    parts = {"opportunity": opp_total * W["opportunity"], "trigger": trig * W["trigger"],
             "urgency": urg * W["urgency"], "confidence": conf * W["confidence"]}
    return {"priority": round(sum(parts.values()), 1), "parts": {k: round(v, 1) for k, v in parts.items()},
            "top_trigger": best, "age_days": round(age(best), 1)}
