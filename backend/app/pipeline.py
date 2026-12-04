"""Orchestrates: persist analysis -> snapshot -> triggers -> score. Shared by live analyze, seed and n8n."""
import logging, re
from datetime import datetime
from sqlalchemy.orm import Session
from . import models as m, scoring, triggers as trg, config, llm, research, grounding
from .schemas import Analysis

log = logging.getLogger("cai.pipeline")

def snapshot_dict(s: m.Snapshot) -> dict:
    return {"employee_count": s.employee_count, "open_jobs": s.open_jobs, "product_count": s.product_count, "data": s.data or {}}

def persist(db: Session, website: str, a: Analysis, sources: list[dict], is_demo=False, taken_at=None,
            noise=None, conflicts=None, emp_resolved=None) -> m.Company:
    """Upsert company, add snapshot, detect triggers vs previous snapshot, re-score."""
    c = db.query(m.Company).filter_by(website=website).first() or m.Company(website=website)
    emp = emp_resolved["selected"] if emp_resolved and emp_resolved.get("selected") else a.employee_count
    conf = a.confidence
    if emp_resolved and emp_resolved.get("conflict"): conf = {"high": "medium"}.get(conf, conf)
    c.name, c.industry, c.description, c.location = a.company_name, a.industry, a.description, a.location
    c.business_model, c.employee_count, c.confidence, c.is_demo = a.business_model, emp, conf, is_demo
    c.analysis = a.model_dump(); c.conflicts = conflicts or ([emp_resolved] if emp_resolved and emp_resolved.get("conflict") else [])
    db.add(c); db.flush()

    prev = c.snapshots[-1] if c.snapshots else None
    snap = m.Snapshot(company_id=c.id, taken_at=taken_at or datetime.utcnow(), employee_count=emp, open_jobs=a.open_jobs,
                      product_count=len(a.products),
                      data={"products": a.products, "events": [{"text": e.text, "type": e.type} for e in a.recent_events], "noise": noise or []})
    db.add(snap); db.flush()
    if prev:
        for t in trg.diff(snapshot_dict(prev), snapshot_dict(snap)):
            db.add(m.Trigger(company_id=c.id, detected_at=snap.taken_at, **t))

    else:   # first snapshot: use dated events extracted from the site as triggers
        for e in a.recent_events:
            t = trg.from_event(e.model_dump(), snap.taken_at)
            if t: db.add(m.Trigger(company_id=c.id, **t))

    result = scoring.compute({k: v.model_dump() for k, v in a.scores.items()}, conf)
    db.add(m.Opportunity(company_id=c.id, total=result["total"], components=result["components"], confidence=conf))

    db.query(m.Contact).filter_by(company_id=c.id).delete()
    for p in sorted(a.recommended_personas, key=lambda p: -p.relevance):
        db.add(m.Contact(company_id=c.id, name=p.name, persona=p.persona, relevance=p.relevance, reasoning=p.why,
                         source="Company site" if p.name else "Role-level recommendation (no person guessed)"))
    db.query(m.Source).filter_by(company_id=c.id).delete()
    for s in sources:
        db.add(m.Source(company_id=c.id, **s))
    db.commit(); db.refresh(c)
    return c

def mock_analysis(text: str, base: str) -> Analysis:
    """Deterministic fallback when no LLM key is set. Keyword heuristics, clearly lower confidence."""
    low = text.lower(); hit = lambda *ws: sum(low.count(w) for w in ws)
    lvl = lambda n: 1.0 if n >= 8 else .75 if n >= 4 else .5 if n >= 2 else .25 if n >= 1 else 0
    name = re.sub(r"^https?://(www\.)?", "", base).split(".")[0].title()
    ai, saas, hire, launch, grow = hit("ai ", "llm", "machine learning", "agent"), hit("saas", "platform", "b2b", "enterprise"), hit("hiring", "careers", "open roles", "join us"), hit("launch", "introducing", "announce"), hit("partner", "funding", "raised", "expan")
    S = lambda n, r: {"level": lvl(n), "reason": f"Keyword heuristic (no LLM configured): {n} matching mentions." if n else "Unknown: nothing found."}
    return Analysis(company_name=name, description=text[:300], confidence="low", analysis_mode="mock",
                    growth_signals=["Growth-related wording found"] if grow else [], hiring_signals=["Careers/hiring content found"] if hire else [],
                    technology_signals=["AI/LLM wording found"] if ai else [],
                    recommended_personas=[{"persona": "Head of Product", "why": "Role-level default; configure an LLM for evidence-based reasoning.", "relevance": .6}],
                    scores={"business_fit": S(saas, ""), "buying_signals": S(launch, ""), "growth": S(grow, ""),
                            "technology_fit": S(ai, ""), "hiring": S(hire, ""), "recency": S(launch, "")})

def analyze_url(db: Session, raw_url: str) -> m.Company:
    base = research.normalize_url(raw_url)
    pages = research.fetch_pages(base)
    text = research.to_source_text(pages)
    prompt = llm.load_prompt("company_analysis").format(seller="\n".join(f"- {k}: {v}" for k, v in config.SELLER.items()), text=text)
    try:
        a = llm.generate_structured(prompt, Analysis)
    except llm.LLMUnavailable:
        a = mock_analysis(text, base)
        log.warning("No LLM configured: used the keyword fallback for %s (analysis_mode=mock)", base)
    except llm.LLMError as e:
        raise research.UserError(f"{e}. Please try again in a minute.")
    a = grounding.check(a, text, [p["url"] for p in pages])   # drop facts not found in the pages; list what is missing
    now = datetime.utcnow()
    sources = [{"source_name": "Company website", "source_url": p["url"], "source_type": "primary", "reliability": "high", "retrieved_at": now} for p in pages]
    return persist(db, base, a, sources)
