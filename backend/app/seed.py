"""Fictional DEMO companies (clearly flagged is_demo). Two snapshots each so trigger detection has history."""
from datetime import datetime, timedelta
from . import models as m, pipeline, reliability
from .schemas import Analysis, Score, Event, Persona

# name, domain, industry, location, description, (emp0,emp1), (jobs0,jobs1), products, newest_product_is_new,
# event(text,type)|None, days_ago(of the change), levels[fit,buy,growth,tech,hire,recency], confidence, personas, noise
ROWS = [
 ("Acme AI","acmeai.example","AI SaaS","Bengaluru","B2B AI agent platform for enterprise support teams.",(80,170),(3,15),["Acme Insights","Acme Studio","Acme Agent"],True,("Announced partnership with a major cloud provider","partnership"),1,[1,.75,1,1,1,1],"high",["Head of Product","VP Engineering"],[]),
 ("Beta Labs","betalabs.example","Developer tools","Bengaluru","API-first developer tooling for data teams.",(200,290),(8,22),["Beta CLI","Beta Cloud","Beta Docs"],False,("Opened a new enterprise sales office","expansion"),2,[.75,.75,.75,.75,1,.75],"medium",["VP Engineering","CTO"],[]),
 ("Gamma Technologies","gammatech.example","Fintech infrastructure","Mumbai","Payments infrastructure for mid-size lenders.",(60,64),(4,5),["Gamma Core","Gamma Ledger"],False,None,40,[1,.5,.5,.75,.25,.25],"high",["Head of Operations","CTO"],[]),
 ("Delta Systems","deltasystems.example","Logistics software","Pune","Fleet and warehouse management software.",(150,152),(10,11),["Delta Fleet","Delta Warehouse"],False,("Series B funding announced","funding"),3,[.75,.75,.75,.5,.5,.75],"medium",["COO","Head of Product"],[]),
 ("Epsilon Cloud","epsiloncloud.example","Cloud infrastructure","Hyderabad","Managed cloud and AI infrastructure.",(300,310),(12,12),["Epsilon Compute","Epsilon Storage","Epsilon Edge","Epsilon AI Gateway"],True,("Launched a managed AI gateway product","product_launch"),5,[.75,.75,.5,1,.5,.75],"high",["Head of Product","VP Engineering"],[]),
 ("Zeta Payments","zetapay.example","Fintech","Bengaluru","Merchant payments and reconciliation.",(90,92),(2,3),["Zeta Pay","Zeta Recon"],False,None,25,[.5,.25,.25,.5,.25,.25],"medium",["CTO"],[]),
 ("Eta Logistics","etalogistics.example","Supply chain","Chennai","Freight visibility platform.",(500,505),(30,31),["Eta Track","Eta Route","Eta Portal"],False,None,30,[.5,.5,.25,.25,.5,.25],"medium",["Head of Operations"],["Website footer text changed"]),
 ("Theta Health","thetahealth.example","Healthtech","Bengaluru","Clinic management and patient engagement SaaS.",(120,175),(6,18),["Theta Clinic","Theta Care"],False,("Hired a new Chief Technology Officer","leadership"),4,[.75,.5,.75,.5,1,.75],"medium",["CTO","Head of Product"],[]),
 ("Iota Retail","iotaretail.example","Retail SaaS","Delhi","Point-of-sale software for small retailers.",(70,71),(2,2),["Iota POS"],False,None,60,[.25,.25,.25,.25,.25,0],"low",["Head of Operations"],[]),
 ("Kappa Robotics","kapparobotics.example","Robotics","Bengaluru","Warehouse automation robots.",(40,60),(2,9),["Kappa Pick","Kappa Move"],True,("Launched warehouse robot v2","product_launch"),6,[.5,.5,.75,.5,.75,.75],"medium",["Head of Product"],[]),
 ("Lambda Security","lambdasec.example","Cybersecurity","Bengaluru","Cloud security posture management.",(110,118),(5,6),["Lambda Scan","Lambda Guard","Lambda Audit"],False,("Announced an integration partnership","partnership"),9,[.75,.5,.5,.75,.5,.5],"medium",["Head of Product","CTO"],[]),
 ("Mu Analytics","muanalytics.example","Data analytics","Bengaluru","Self-serve analytics for product teams.",(85,150),(4,16),["Mu Dash","Mu Query","Mu Alerts"],True,("Raised Series A funding","funding"),2,[1,.75,1,.75,1,1],"high",["Founder / CEO","VP Engineering"],[]),
 ("Nu Commerce","nucommerce.example","E-commerce enablement","Gurugram","Storefront and order-management platform.",(200,201),(9,9),["Nu Store","Nu Orders"],False,None,50,[.5,.25,.25,.5,.5,.25],"medium",["Head of Product"],[]),
 ("Xi Learning","xilearning.example","Edtech","Bengaluru","Online learning platform for professionals.",(55,58),(3,4),["Xi Courses","Xi Live"],False,None,35,[.25,.25,.25,.25,.25,.25],"low",["Head of Product"],["Website copyright year updated"]),
 ("Omicron Data","omicrondata.example","Data infrastructure","Bengaluru","Streaming data pipelines for enterprises.",(140,200),(7,19),["Omicron Stream","Omicron Sync","Omicron Vault"],True,("Expanded into an enterprise tier","expansion"),7,[.75,.75,.75,1,1,.75],"medium",["VP Engineering","Head of Product"],[]),
]

def _analysis(r, emp, jobs, prods, event):
    name, dom, ind, loc, desc, _, _, _, _, _, _, lv, conf, personas, _ = r
    reasons = [f"{ind}, B2B; matches our target profile (demo rating).", event[0] if event else "No recent buying event in the data.",
               f"Headcount {r[5][0]} to {r[5][1]}.", "Modern API/cloud stack (demo assumption).",
               f"Open roles {r[6][0]} to {r[6][1]}.", event[0] if event else "Nothing recent."]
    keys = ["business_fit", "buying_signals", "growth", "technology_fit", "hiring", "recency"]
    return Analysis(company_name=name, industry=ind, description=desc, business_model="B2B SaaS", location=loc, employee_count=emp,
        open_jobs=jobs, products=prods, growth_signals=[f"Headcount {r[5][0]} to {r[5][1]}"] if r[5][1] > r[5][0] * 1.05 else [],
        hiring_signals=[f"{jobs} open roles"], technology_signals=["APIs / cloud (demo)"],
        recent_events=[Event(text=event[0], type=event[1])] if event else [],
        potential_opportunities=["Workflow automation and integration around recent product/organisation changes (potential, based on these signals)"],
        recommended_personas=[Persona(persona=p, why=f"Likely owns decisions on workflows and integrations related to: {event[0] if event else 'current roadmap'}.", relevance=1 - i * .25) for i, p in enumerate(personas)],
        confidence=conf, scores={k: Score(level=l, reason=reasons[i]) for i, (k, l) in enumerate(zip(keys, lv))})

def seed(db):
    for c in db.query(m.Company).filter_by(is_demo=True).all(): db.delete(c)
    db.commit()
    now = datetime.utcnow()
    for r in ROWS:
        dom, (e0, e1), (j0, j1), prods, newp, event, days, noise = r[1], r[5], r[6], r[7], r[8], r[9], r[10], r[14]
        url = f"https://{dom}"
        src = [{"source_name": "DEMO DATA (fictional)", "source_url": url, "source_type": "demo", "reliability": "unknown", "retrieved_at": now}]
        old_prods = prods[:-1] if newp else prods
        pipeline.persist(db, url, _analysis(r, e0, j0, old_prods, None), src, is_demo=True, taken_at=now - timedelta(days=days + 30))
        emp_res = conflicts = None
        if r[0] == "Acme AI":   # showcase Task 7: conflicting sources
            emp_res = reliability.resolve("employee_count", [
                {"value": 170, "source": "Company website", "tier": 1}, {"value": 150, "source": "LinkedIn (manual entry)", "tier": 2},
                {"value": 200, "source": "Third-party database", "tier": 3}])
            src += [{"source_name": "LinkedIn (manual entry)", "source_url": "https://linkedin.example/acme", "source_type": "secondary", "reliability": "medium", "retrieved_at": now},
                    {"source_name": "Third-party database", "source_url": "https://db.example/acme", "source_type": "aggregator", "reliability": "low", "retrieved_at": now}]
        pipeline.persist(db, url, _analysis(r, e1, j1, prods, event), src, is_demo=True, taken_at=now - timedelta(days=days),
                         noise=noise, emp_resolved=emp_res)
    return len(ROWS)
