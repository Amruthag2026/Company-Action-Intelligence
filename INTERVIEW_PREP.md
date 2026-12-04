# Interview prep (answer in your own words; these are the ideas)

**Why this design?** The user doesn't need 100 scored companies; they need to know what to do today. So fit (Opportunity) and timing (Action Priority) are separate.
**Why should anyone trust the score?** Every factor has a fixed scale and a written reason, Python does the maths, missing data scores 0 and is labelled Unknown, and the UI calls it a heuristic.
**Why these weights?** Fit is a precondition (30). Buying signals beat growth (20 vs 15) because they're closer to intent. Hiring is a noisy proxy (10). Recency is small because Action Priority already handles time (avoid double counting).
**Why FastAPI / Postgres / React / n8n?** FastAPI: typed, fast to build, auto docs. Postgres: relational data with history (snapshots). React: matches the JD. n8n: scheduling and integrations without code; logic stays in the API so it's testable.
**Why not all in Python?** n8n gives non-engineers a visible, editable automation layer and ready connectors (Slack, email).
**Why an LLM here?** Messy web text into structured fields, qualitative judgement, and writing outreach. Not for arithmetic, sorting or diffing.
**Hallucinations?** Prompt forbids guessing, claims need a source, Pydantic validates, one retry with the error, then a friendly failure; outreach may only use listed facts; names only if on the company's own site.
**Sources disagree?** Tier by source, flag if values differ >15%, downgrade confidence, keep all candidates visible.
**Measure confidence?** Rule-based: source tier, number of agreeing sources, conflict flag; company confidence reflects the weakest key input.
**What changed for Top 5? Why not LIMIT 5?** The requirement is a quality bar. We gate (fit floor and a real trigger in 14 days), rank by Action Priority, then cap. It can show fewer. LIMIT 5 just truncates a list that was ranked for the wrong question.
**10,000 companies?** Background jobs and queue, scheduled refresh per company, indexes, cache fetches, store derived scores, paginate, rate-limit LLM calls.
**One day left, what would you remove?** n8n workflow B and batch UI; never scoring explainability, triggers, or the Top-5 logic.
**Another week?** Alembic, auth, feedback loop (done/dismissed trains weights), real enrichment APIs, Slack alerts, per-company seller profile, e2e tests.
**Known limitations (say them first):** JS-heavy sites give thin text; first analysis has no history so triggers come from dated events only; demo companies are fictional; single user; Tailwind via CDN.
