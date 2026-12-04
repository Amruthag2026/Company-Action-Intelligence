# Decisions (edit these into your own words before the interview)

| Decision | Chosen | Why | Alternative / trade-off |
|---|---|---|---|
| Product framing | Two scores: Opportunity (fit) and Action Priority (act today) | A great-fit company with no news can wait; a decent one with a launch yesterday can't | One score is simpler but hides "why now" |
| Who does maths | Python computes every score; the LLM only rates factors 0-1 with a reason | Reproducible, auditable, no arithmetic errors | Letting the LLM output a total is faster but untrustworthy |
| Missing data | Scores 0 and says "Unknown" | A thin-data company must not rank high by accident | Neutral 50% would flatter unknowns |
| Weights | Fit 30, Buying 20, Growth 15, Tech 15, Hiring 10, Recency 10 | Fit is a precondition; intent > growth > proxies. Recency is small here because Action Priority already handles time | Equal weights are simpler but less meaningful |
| Seller profile | `config.py` SELLER (AI workflow automation/integration) | "Fit" is meaningless without knowing what we sell | Hard-coding fit ignores the user's business |
| Action Priority | 0.40 opportunity + 0.30 trigger + 0.15 urgency + 0.15 confidence, 7-day half-life, gates (opportunity >= 50, real trigger in 14 days) | Explainable heuristic; every term shown on the card | ML ranking needs data we don't have |
| Top 5 (Task 9) | Gate -> rank -> take up to 5. Can show fewer | "5 things worth acting on" is a quality bar; padding with weak items defeats it | `LIMIT 5` just truncates a list nobody trusted |
| Triggers | Deterministic diff with thresholds + noise list | Small counts (1 to 2 jobs = +100%) are not signals | LLM-only diffing is inconsistent |
| Conflicts | Pick by source tier, flag spread > 15%, downgrade confidence, keep all candidates | Never silently choose a number | Averaging hides the truth |
| Contacts | Role-level personas; names only if on the company's own site | Guessing people = inventing facts | Scraping LinkedIn is fragile and restricted |
| LLM output | JSON validated by Pydantic, one retry with the error, then a graceful message | Frontend never depends on free text | Free text is brittle |
| No LLM key | Falls back to a keyword heuristic, labelled low confidence | Demo can't be blocked by API problems | Hard failure |
| DB | PostgreSQL (Neon) supported; SQLite default for zero setup; `create_all` instead of Alembic | 24h deadline | Alembic is the production choice |
| Demo data | 15 fictional companies, flagged `demo` everywhere | Safe, repeatable demo; never presented as real | Real companies need live research |
| n8n | One webhook workflow calling the API with a header key | Shows integration without duplicating logic in n8n | Doing it all in n8n hides logic from tests |
| Tailwind via CDN | No build config | Speed | Use the build plugin for production |
| First-ever analysis | Dated, high-importance events found on the site become triggers (undated = low confidence) | Otherwise real companies could never reach Today until a second snapshot exists | Waiting for a second snapshot is cleaner but slow to demo |
| Gemini default model | `gemini-3.1-flash-lite`, configurable | Older `gemini-2.0-flash` was shut down in June 2026; models change often | Hard-coding a name breaks silently |
