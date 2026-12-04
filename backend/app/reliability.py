"""Resolve conflicting values from different sources. Never silent: alternatives + reason are kept."""
TIER = {1: "Primary (company's own)", 2: "Secondary (reputable)", 3: "Third-party aggregator"}
TOLERANCE = 0.15
DOWN = {"high": "medium", "medium": "low", "low": "low", "unknown": "unknown"}

def resolve(field: str, candidates: list[dict]) -> dict:
    """candidates: [{value, source, tier(1-3), retrieved_at?}] -> selected value + conflict info."""
    if not candidates: return {"field": field, "selected": None, "confidence": "unknown", "conflict": False, "note": "Not found"}
    best = sorted(candidates, key=lambda c: (c.get("tier", 3), -(c.get("value") or 0)))[0]
    vals = [c["value"] for c in candidates if isinstance(c.get("value"), (int, float))]
    spread = (max(vals) - min(vals)) / max(vals) if vals and max(vals) else 0
    conflict = len(vals) > 1 and spread > TOLERANCE
    conf = {1: "high", 2: "medium", 3: "low"}[best.get("tier", 3)]
    if len(candidates) == 1 and best.get("tier") == 1: conf = "medium"   # self-reported, unverified
    if conflict: conf = DOWN[conf]
    return {"field": field, "selected": best["value"], "selected_source": best["source"], "confidence": conf,
            "conflict": conflict, "candidates": candidates,
            "reason": f"Chose {TIER.get(best.get('tier', 3))} source '{best['source']}'.",
            "note": ("Other sources disagree (spread {:.0%}). The value may have changed since they were updated.".format(spread) if conflict
                     else "Sources agree." if len(candidates) > 1 else "Single source, self-reported, not independently verified.")}
