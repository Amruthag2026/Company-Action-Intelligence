import logging
from datetime import datetime
from fastapi import FastAPI, Depends, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from . import models as m, schemas, pipeline, priority, config, llm, research, assistant, seed as seed_mod, triggers as trg
from .ratelimit import limiter
from .db import Base, engine, get_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("cai")
Base.metadata.create_all(engine)
app = FastAPI(title="Company Action Intelligence", version="0.1")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])

def err(code, msg, status): return JSONResponse({"error": {"code": code, "user_message": msg}}, status_code=status)

@app.exception_handler(research.UserError)
async def _user(_: Request, e): return err("bad_request", str(e), 400)

@app.exception_handler(Exception)
async def _any(_: Request, e):
    log.exception("Unhandled error")   # technical detail goes to logs only
    return err("server_error", "Something went wrong on our side. Please try again.", 500)

# ---------- serializers ----------
def company_row(c: m.Company):
    o = c.opportunities[-1] if c.opportunities else None
    return {"id": c.id, "name": c.name, "website": c.website, "industry": c.industry, "location": c.location,
            "employee_count": c.employee_count, "confidence": c.confidence, "is_demo": c.is_demo, "status": c.action_status,
            "opportunity_score": o.total if o else None}

def trig_dict(t, c=None):
    return {"id": t.id, "company_id": t.company_id, "company": c.name if c else None, "type": t.type, "importance": t.importance,
            "is_noise": t.is_noise, "description": t.description, "old_value": t.old_value, "new_value": t.new_value,
            "recommended_action": t.recommended_action, "persona": t.persona, "detected_at": t.detected_at.isoformat()}

def get_or_404(db, cid):
    c = db.get(m.Company, cid)
    if not c: raise HTTPException(404, "Company not found")
    return c

def actions(db: Session, mode="today", limit=5):
    """The heart of the product. mode=all -> every company by opportunity (the old '100 list').
    mode=today -> gate by actionability, rank by Action Priority, then take top N (may be fewer than N)."""
    now, rows = datetime.utcnow(), []
    for c in db.query(m.Company).all():
        if not c.opportunities: continue
        o = c.opportunities[-1]
        tl = [{"type": t.type, "importance": t.importance, "is_noise": t.is_noise, "detected_at": t.detected_at} for t in c.triggers]
        p = priority.score(o.total, c.confidence, tl, now)
        top_c = max(c.contacts, key=lambda x: x.relevance or 0, default=None)
        why_not = None
        if p is None: why_not = "Opportunity below floor" if o.total < priority.OPP_FLOOR else "No meaningful trigger in the last 14 days"
        if p and c.action_status != "open": why_not, p = f"Marked {c.action_status}", None if mode == "today" else p
        tt = None
        if p:
            t = next((t for t in c.triggers if t.type == p["top_trigger"]["type"] and not t.is_noise), None)
            tt = t
        rows.append({"company": company_row(c), "opportunity": o.total, "confidence": c.confidence, "priority": p["priority"] if p else None,
                     "priority_parts": p["parts"] if p else None, "why_not": why_not,
                     "why_it_matters": (c.description or "") + (" " + c.analysis.get("potential_opportunities", [""])[0] if c.analysis.get("potential_opportunities") else ""),
                     "why_now": (f"{tt.description} ({p['age_days']:.0f} days ago)" if tt else None),
                     "person": top_c.persona if top_c else None, "person_reason": top_c.reasoning if top_c else None,
                     "recommended_action": tt.recommended_action if tt else None,
                     "trigger": trig_dict(tt, c) if tt else None})
    if mode == "all":
        rows.sort(key=lambda r: -r["opportunity"]); return {"mode": "all", "total": len(rows), "items": rows}
    qualified = sorted([r for r in rows if r["priority"] is not None], key=lambda r: -r["priority"])
    return {"mode": "today", "total": len(rows), "qualified": len(qualified), "items": qualified[:limit],
            "excluded": [{"id": r["company"]["id"], "status": r["company"]["status"], "name": r["company"]["name"], "why_not": r["why_not"]} for r in rows if r["priority"] is None]}

# ---------- routes ----------
@app.get("/health")
def health():
    real = config.LLM_PROVIDER in ("gemini", "openai") and bool(config.LLM_API_KEY)
    return {"status": "ok", "ai_enabled": real, "llm_provider": config.LLM_PROVIDER if real else "mock (no key set)"}

@app.post("/api/demo/seed")
def seed(db: Session = Depends(get_db)): return {"seeded": seed_mod.seed(db), "note": "Demo data is fictional"}

@app.post("/api/companies/analyze", dependencies=[Depends(limiter("analyze", 15))])
def analyze(body: schemas.AnalyzeIn, db: Session = Depends(get_db)):
    c = pipeline.analyze_url(db, body.website); return get_company(c.id, db)

@app.post("/api/webhook/analyze")   # for n8n: protected by X-API-Key
def webhook_analyze(body: schemas.AnalyzeIn, db: Session = Depends(get_db), x_api_key: str = Header(default="")):
    if config.API_KEY and x_api_key != config.API_KEY: raise HTTPException(401, "Invalid API key")
    c = pipeline.analyze_url(db, body.website)
    o = c.opportunities[-1]
    return {"status": "ok", "company_id": c.id, "name": c.name, "opportunity_score": o.total, "confidence": c.confidence}

@app.get("/api/companies")
def list_companies(q: str = "", db: Session = Depends(get_db)):
    qs = db.query(m.Company)
    if q: qs = qs.filter(m.Company.name.ilike(f"%{q}%") | m.Company.industry.ilike(f"%{q}%"))
    return sorted([company_row(c) for c in qs.all()], key=lambda r: -(r["opportunity_score"] or 0))

@app.get("/api/companies/{cid}")
def get_company(cid: int, db: Session = Depends(get_db)):
    c = get_or_404(db, cid); o = c.opportunities[-1] if c.opportunities else None
    return {**company_row(c), "description": c.description, "business_model": c.business_model, "analysis": c.analysis, "conflicts": c.conflicts,
            "analysis_mode": "demo" if c.is_demo else (c.analysis or {}).get("analysis_mode", "ai"),
            "warnings": (c.analysis or {}).get("warnings", []), "missing_info": (c.analysis or {}).get("missing_info", []),
            "opportunity": {"total": o.total, "components": o.components} if o else None,
            "contacts": [{"id": x.id, "name": x.name, "persona": x.persona, "relevance": x.relevance, "reasoning": x.reasoning, "source": x.source}
                         for x in sorted(c.contacts, key=lambda x: -(x.relevance or 0))],
            "triggers": [trig_dict(t) for t in c.triggers],
            "verdict": trg.verdict([trig_dict(t) for t in c.triggers if (datetime.utcnow() - t.detected_at).days <= 14]),
            "snapshots": [{"taken_at": s.taken_at.isoformat(), "employee_count": s.employee_count, "open_jobs": s.open_jobs,
                           "product_count": s.product_count, "products": (s.data or {}).get("products", [])} for s in c.snapshots],
            "sources": [{"name": s.source_name, "url": s.source_url, "type": s.source_type, "reliability": s.reliability,
                         "retrieved_at": s.retrieved_at.isoformat()} for s in c.sources],
            "outreach": [{"id": x.id, "message": x.message, "created_at": x.created_at.isoformat()} for x in c.outreach]}

@app.post("/api/companies/{cid}/research", dependencies=[Depends(limiter("analyze", 15))])
def re_research(cid: int, db: Session = Depends(get_db)):
    c = get_or_404(db, cid)
    if c.is_demo: raise research.UserError("Demo companies are fictional and can't be researched live.")
    pipeline.analyze_url(db, c.website); return get_company(cid, db)

@app.post("/api/companies/{cid}/ask", dependencies=[Depends(limiter("ask", 30))])
def ask(cid: int, body: schemas.AskIn, db: Session = Depends(get_db)):
    """Natural-language Q&A about one researched company (answers come only from stored research)."""
    return assistant.ask(get_or_404(db, cid), body.question)

@app.post("/api/companies/{cid}/compare")
def compare(cid: int, db: Session = Depends(get_db)):
    c = get_or_404(db, cid)
    if len(c.snapshots) < 2: raise research.UserError("Need at least two snapshots to compare. Re-run research later.")
    a, b = c.snapshots[-2], c.snapshots[-1]
    ch = trg.diff(pipeline.snapshot_dict(a), pipeline.snapshot_dict(b))
    return {"from": a.taken_at.isoformat(), "to": b.taken_at.isoformat(), "meaningful": [x for x in ch if not x["is_noise"]],
            "noise": [x for x in ch if x["is_noise"]], **trg.verdict(ch)}

@app.post("/api/companies/{cid}/outreach", dependencies=[Depends(limiter("ask", 30))])
def make_outreach(cid: int, body: schemas.OutreachIn, db: Session = Depends(get_db)):
    c = get_or_404(db, cid)
    contact = db.get(m.Contact, body.contact_id) if body.contact_id else max(c.contacts, key=lambda x: x.relevance or 0, default=None)
    top = next((t for t in c.triggers if not t.is_noise and t.importance != "low"), None)
    facts = [top.description] if top else []
    facts += [f"Products: {', '.join(c.analysis.get('products', [])[:3])}"] if c.analysis.get("products") else []
    facts += c.analysis.get("growth_signals", [])[:2]
    opp = (c.analysis.get("potential_opportunities") or ["workflow automation"])[0]
    persona = contact.persona if contact else "the relevant leader"
    name = contact.name if contact and contact.name else None
    ctx = {"facts": facts, "opportunity": opp, "contact": name or persona}
    prompt = llm.load_prompt("outreach_generation").format(seller=config.SELLER["offer"], company=c.name, contact=name or "(no name known)",
                                                           persona=persona, facts="; ".join(facts) or "none", opportunity=opp)
    try: msg = llm.generate_text(prompt)
    except llm.LLMError:   # deterministic fallback, still uses only verified facts
        msg = (f"Hi{' ' + name if name else ''},\n\nI noticed a recent change at {c.name}: {facts[0].rstrip('.') if facts else 'the company appears to be growing'}. "
               f"Given that, {config.SELLER['offer']} might be relevant to the work around it.\n\nWould it be useful if I sent over a short example?")
    o = m.Outreach(company_id=c.id, contact_id=contact.id if contact else None, message=msg, context_used=ctx)
    db.add(o); db.commit()
    return {"message": msg, "context_used": ctx, "to": persona}

@app.get("/api/opportunities")
def opportunities(db: Session = Depends(get_db)): return actions(db, "all")["items"]

@app.get("/api/actions/today")
def today(mode: str = "today", limit: int = 5, db: Session = Depends(get_db)): return actions(db, mode, limit)

@app.patch("/api/actions/{cid}")
def set_status(cid: int, body: schemas.StatusIn, db: Session = Depends(get_db)):
    c = get_or_404(db, cid); c.action_status = body.status; db.commit(); return {"id": cid, "status": body.status}

@app.get("/api/triggers")
def all_triggers(db: Session = Depends(get_db)):
    rows = db.query(m.Trigger, m.Company).join(m.Company, m.Company.id == m.Trigger.company_id).order_by(m.Trigger.detected_at.desc()).limit(200).all()
    return [trig_dict(t, c) for t, c in rows]
