"""Deterministic snapshot diff. Separates meaningful signals from noise and gives a verdict."""
PERSONA = {"product_launch": "Head of Product", "funding": "COO / Head of Operations", "partnership": "Head of Product / Partnerships",
           "leadership": "The new leader (CTO/VP)", "expansion": "VP Engineering", "headcount": "VP Engineering",
           "hiring": "VP Engineering", "new_product": "Head of Product", "contraction": "Head of Operations"}
ACTION = {"product_launch": "Reference the launch and offer help with the workflows/integrations around it.",
          "new_product": "Reference the new product and offer help with the workflows/integrations around it.",
          "funding": "Congratulate briefly, then ask whether scaling internal workflows is a priority.",
          "partnership": "Reference the partnership and offer integration/automation support.",
          "leadership": "New leaders review tooling early. Introduce yourself with one relevant example.",
          "expansion": "Ask how the expansion is affecting operations; offer a short example.",
          "headcount": "Rapid growth creates process gaps. Open with an observation about scaling workflows.",
          "hiring": "Hiring spike suggests capacity pressure. Offer automation as a complement to hiring.",
          "contraction": "Contraction: approach carefully, or wait."}
EVENT_IMPORTANCE = {"product_launch": "high", "funding": "high", "partnership": "high", "leadership": "high", "expansion": "medium"}

def _pct(o, n): return (n - o) / o if o else 0

def diff(old: dict, new: dict) -> list[dict]:
    """old/new: {employee_count, open_jobs, product_count, data:{products,events,noise}}"""
    out = []
    def add(t, imp, desc, o, n, noise=False, conf="medium"):
        out.append({"type": t, "importance": imp, "is_noise": noise, "description": desc, "old_value": str(o), "new_value": str(n),
                    "recommended_action": "None. Ignore." if noise else ACTION.get(t, ""), "persona": None if noise else PERSONA.get(t), "confidence": conf})
    o, n = old.get("employee_count"), new.get("employee_count")
    if o and n:
        ch, ab = _pct(o, n), n - o
        if ch >= .15 and ab >= 10: add("headcount", "high", f"Employee count grew {ch:.0%}: significant expansion.", o, n)
        elif ch >= .05 and ab >= 5: add("headcount", "medium", f"Employee count grew {ch:.0%}: steady growth.", o, n)
        elif ch <= -.15 and ab <= -10: add("contraction", "medium", f"Employee count fell {abs(ch):.0%}: possible contraction.", o, n)
        else: add("headcount", "low", "Headcount change is within normal fluctuation.", o, n, noise=True)
    o, n = old.get("open_jobs"), new.get("open_jobs")
    if o is not None and n is not None:
        ab = n - o
        if ab >= 5 and _pct(max(o, 1), n) >= .5: add("hiring", "high", f"Open roles rose from {o} to {n}: strong hiring activity.", o, n)
        elif ab >= 3: add("hiring", "medium", f"Open roles rose from {o} to {n}.", o, n)
        elif ab != 0: add("hiring", "low", f"Open roles changed by {ab:+d}: too small to matter.", o, n, noise=True)
    od, nd = old.get("data") or {}, new.get("data") or {}
    for p in sorted(set(nd.get("products", [])) - set(od.get("products", []))):
        add("new_product", "high", f"New product appeared: {p}.", "-", p)
    seen = {e["text"] for e in od.get("events", [])}
    for e in nd.get("events", []):
        if e["text"] not in seen:
            imp = EVENT_IMPORTANCE.get(e.get("type"), "low")
            add(e.get("type", "other"), imp, e["text"], "-", "new", noise=(imp == "low"))
    for nz in nd.get("noise", []):
        add("cosmetic", "low", f"{nz}: cosmetic change.", "-", "changed", noise=True, conf="high")
    return out

def from_event(e: dict, now) -> dict | None:
    """First-ever analysis has no previous snapshot, so a dated, high-importance event found on the site becomes a trigger.
    Undated events are kept but marked low-confidence, because we can't prove they are recent."""
    from datetime import datetime
    imp = EVENT_IMPORTANCE.get(e.get("type"), "low")
    if imp == "low": return None
    when, dated = now, False
    try: when, dated = datetime.fromisoformat(str(e.get("date"))[:10]), True
    except Exception: pass
    return {"type": e["type"], "importance": imp, "is_noise": False, "detected_at": when,
            "description": e["text"] + ("" if dated else " (date not stated on the site)"), "old_value": "-", "new_value": "new",
            "recommended_action": ACTION.get(e["type"], ""), "persona": PERSONA.get(e["type"]), "confidence": "medium" if dated else "low"}

def verdict(triggers: list[dict]) -> dict:
    real = [t for t in triggers if not t["is_noise"]]
    if any(t["importance"] == "high" for t in real):
        top = [t for t in real if t["importance"] == "high"]
        return {"verdict": "ACT", "reason": "; ".join(t["description"] for t in top[:2]),
                "recommended_action": f"Contact {top[0]['persona']}. {top[0]['recommended_action']}"}
    if real: return {"verdict": "WATCH", "reason": real[0]["description"], "recommended_action": "Monitor; no immediate outreach."}
    return {"verdict": "IGNORE", "reason": "Only cosmetic or negligible changes.", "recommended_action": "None."}
