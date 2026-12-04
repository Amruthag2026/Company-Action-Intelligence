"""Q&A assistant. Simple approach: put the company's stored research into the prompt (no vector database needed
because one company's research is small enough to fit in a single prompt)."""
import json, logging
from . import llm, models as m, research

log = logging.getLogger("cai.assistant")


def build_context(c: m.Company) -> dict:
    """Everything the assistant is allowed to know about this company, taken from our database."""
    a = c.analysis or {}
    opp = c.opportunities[-1] if c.opportunities else None
    return {
        "company": {"name": c.name, "website": c.website, "industry": c.industry, "location": c.location,
                    "employees": c.employee_count, "description": c.description, "confidence": c.confidence},
        "products": a.get("products", []), "growth_signals": a.get("growth_signals", []),
        "hiring_signals": a.get("hiring_signals", []), "technology_signals": a.get("technology_signals", []),
        "recent_events": a.get("recent_events", []), "potential_opportunities": a.get("potential_opportunities", []),
        "opportunity_score": ({"total_out_of_100": opp.total,
                               "factors": [{"factor": v["label"], "points": v["points"], "max": v["max"], "reason": v["reason"]}
                                           for v in (opp.components or {}).values()]} if opp else None),
        "detected_changes": [{"importance": t.importance, "what": t.description} for t in c.triggers if not t.is_noise][:8],
        "recommended_contacts": [{"role": x.persona, "why": x.reasoning} for x in c.contacts][:3],
        "missing_information": a.get("missing_info", []), "unverified_removed": a.get("warnings", []),
        "source_pages": [s.source_url for s in c.sources],
    }


def fallback_answer(ctx: dict) -> str:
    """Used when no AI key is set. No AI involved, so we only repeat stored facts and say so."""
    co = ctx["company"]; sc = ctx["opportunity_score"]
    lines = [f"(AI assistant is not configured, so this is a plain summary of stored research, not an AI answer.)",
             f"{co['name']}: {co['description'] or 'description not found'}"]
    if sc: lines.append(f"Opportunity score: {sc['total_out_of_100']}/100. " + " ".join(f"{f['factor']}: {f['points']}/{f['max']}." for f in sc["factors"]))
    if ctx["missing_information"]: lines.append("Missing: " + "; ".join(ctx["missing_information"]) + ".")
    return "\n".join(lines)


def ask(c: m.Company, question: str) -> dict:
    ctx = build_context(c)
    prompt = llm.load_prompt("assistant_qa").format(context=json.dumps(ctx, indent=1, default=str), question=question.strip())
    try:
        return {"answer": llm.generate_text(prompt), "mode": "ai", "sources": ctx["source_pages"]}
    except llm.LLMUnavailable:
        return {"answer": fallback_answer(ctx), "mode": "fallback", "sources": ctx["source_pages"]}
    except llm.LLMError as e:
        raise research.UserError(f"{e}. Please try again in a minute.")
