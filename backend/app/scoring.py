"""Deterministic scoring. The LLM only judges each factor (0..1 + reason); Python does the maths."""
WEIGHTS = {"business_fit": 30, "buying_signals": 20, "growth": 15, "technology_fit": 15, "hiring": 10, "recency": 10}
LABELS = {"business_fit": "Business fit", "buying_signals": "Buying signals", "growth": "Growth",
          "technology_fit": "Technology fit", "hiring": "Hiring", "recency": "Recency"}
LEVELS = [0, 0.25, 0.5, 0.75, 1.0]

def snap(x: float) -> float:
    return min(LEVELS, key=lambda l: abs(l - x))

def compute(scores: dict, confidence: str = "unknown") -> dict:
    comps, total = {}, 0.0
    for k, w in WEIGHTS.items():
        s = scores.get(k)
        level = snap(s["level"] if isinstance(s, dict) else getattr(s, "level", 0)) if s else 0
        reason = (s["reason"] if isinstance(s, dict) else getattr(s, "reason", "")) if s else ""
        if not s or level == 0 and not reason:
            reason = "Unknown: no evidence found, scored 0 (missing data is never given a neutral score)"
        pts = round(level * w, 1); total += pts
        comps[k] = {"label": LABELS[k], "points": pts, "max": w, "level": level, "reason": reason}
    return {"total": round(total, 1), "components": comps, "confidence": confidence}
