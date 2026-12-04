# Company Action Intelligence

A daily action queue for a business-development person: **which companies should I act on today, why now, who do I contact, what do I say?**

> Demo companies are **fictional** and flagged `demo` in the UI. Use "Analyze company" for real websites.

## Features
- Company intelligence from a URL (fetch public pages, LLM extraction into validated JSON, sources kept)
- Explainable Opportunity Score (6 weighted factors, reason for each)
- Personas to approach with reasoning (never invents names)
- Contextual outreach that uses only verified facts
- Snapshots + trigger detection (meaningful vs noise, ACT / WATCH / IGNORE verdict)
- Conflicting-source handling with confidence
- **Today** page: Action Priority gates + ranking, top 5 (or fewer)
- n8n webhook workflow (input to research to AI to DB)
- **Ask AI** assistant per company: answers only from saved research, says "not found" otherwise
- **Grounding check**: AI facts not found in the fetched pages are removed and listed (employee count, contact names, source links)
- **Missing info list** and a clear **Real AI / MOCK / Demo** badge on every company
- Safer fetching (every redirect re-checked for internal addresses) and simple rate limiting
- **AI evaluation tests** (`backend/tests/test_ai_eval.py`, 40 tests total, no API key needed)

## Architecture
```
React (Vite) -> FastAPI -> research.py (fetch) -> llm.py (validated JSON) -> scoring.py / triggers.py / priority.py (pure Python) -> DB (SQLite or PostgreSQL)
n8n webhook -> POST /api/webhook/analyze (X-API-Key)
```
Rule: **Python does arithmetic, validation, diffing, sorting. The LLM does extraction, interpretation, writing.** Prompts live in `backend/prompts/`.

## Setup

**Install once:** Python 3.11+ (3.14 works), Node.js LTS.

### Windows (easiest)
From the project folder, in two terminals:
```powershell
.\run_backend.bat        # creates .venv, installs, copies .env, starts API on :8000
.\run_frontend.bat       # installs and starts the UI on :5173
```
If PowerShell blocks scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
If a `.venv` folder is broken (e.g. "Unable to copy venvlauncher.exe"): stop the server with Ctrl+C, delete `backend\.venv`, run again.

### Mac / Linux
```bash
cd backend && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && cp .env.example .env
uvicorn app.main:app --reload --port 8000
# new terminal
cd frontend && npm install && npm run dev
```
Open http://localhost:5173 and click **Load demo data**. API docs: http://localhost:8000/docs. Tests: `cd backend && python -m pytest`.

### Turn on real AI
Get a free key at aistudio.google.com. In `backend/.env`: `LLM_PROVIDER=gemini`, `LLM_API_KEY=...`, restart the backend. Default model `gemini-3.1-flash-lite`; change `LLM_MODEL` if Google renames models. Without a key the app uses a clearly-labelled keyword fallback.

### Optional: PostgreSQL (Neon)
`pip install -r requirements-postgres.txt`, then set `DATABASE_URL` to your Neon connection string.

## Environment variables
`DATABASE_URL` (SQLite default, or Neon URL), `LLM_PROVIDER` (`gemini|openai|mock`), `LLM_API_KEY`, `LLM_MODEL` (optional), `API_KEY` (n8n secret).

## n8n
`npx n8n` then open http://localhost:5678. Import `n8n/analyze_company_workflow.json` (on-demand) and `n8n/daily_refresh_workflow.json` (weekday 08:00 re-research, then fetch today's actions; add a Slack/email node at the end). Create two *Header Auth* credentials: **Webhook Key** (any header, e.g. `X-Webhook-Key`) and **CAI Backend Key** (header `X-API-Key`, value = `API_KEY` from `.env`). Activate, then:
```bash
curl -X POST http://localhost:5678/webhook/analyze-company -H "X-Webhook-Key: <your value>" -H "Content-Type: application/json" -d '{"website":"https://example.com"}'
```
Response: `{status, company_id, name, opportunity_score, confidence}`. Failures return HTTP 422 with a friendly message.

## API
`POST /api/companies/analyze` · `GET /api/companies` · `GET /api/companies/{id}` · `POST /api/companies/{id}/research` · `POST /api/companies/{id}/compare` · `POST /api/companies/{id}/outreach` · `POST /api/companies/{id}/ask` · `GET /api/opportunities` · `GET /api/actions/today?mode=today|all&limit=5` · `PATCH /api/actions/{id}` · `GET /api/triggers` · `POST /api/demo/seed` · `POST /api/webhook/analyze`

## Scoring
Opportunity = Fit 30 + Buying 20 + Growth 15 + Technology 15 + Hiring 10 + Recency 10. The LLM picks a level (0, .25, .5, .75, 1) with a reason; Python multiplies. Missing data = 0 ("Unknown").
Action Priority = 0.40 Opportunity + 0.30 Trigger + 0.15 Urgency + 0.15 Confidence; trigger value halves every 7 days. Gates: opportunity >= 50 and a non-noise trigger in the last 14 days. These are heuristics, not truth.

## Reliability
Sources are tiered (company site > reputable secondary > aggregator). If numeric values differ by > 15% the field is flagged as conflicting, confidence is downgraded, and every candidate is shown.

## Trigger detection
Snapshots are append-only. Diff rules: headcount >= 15% and >= 10 people = high; jobs +50% and >= 5 = high; new product/funding/partnership/leadership = high; tiny changes and cosmetic edits = noise.

## Requirement change (Task 9)
`GET /api/actions/today?mode=all` is the original long list ranked by fit. `mode=today` is the new product: gate (opportunity >= 50 and a real trigger in 14 days, not done/snoozed/dismissed), rank by Action Priority, cap at 5. The UI checkbox toggles between them. Done / Snooze / Not relevant make tomorrow's queue differ.

## Demo and interview
See `DEMO_SCRIPT.md` and `INTERVIEW_PREP.md`. Rewrite `DECISIONS.md` in your own words.

## Tests
`cd backend && python -m pytest` (40 tests: scoring, triggers, API, AI evaluation). See `GUIDE.md` for what each group proves.

## Limitations
Single user, no auth on the UI (rate limiting is in-memory and per-IP). Grounding check is conservative: a real number written differently (e.g. "1.2k") may be removed and flagged. DNS-rebinding is not fully handled. Sites that block bots or render with JavaScript return little text. A first analysis has no history, so triggers come only from events the site itself dates or states (marked low confidence if undated). Live re-runs detect changes in extracted facts only (no cosmetic-noise detection). Named people appear only when on the company's own pages. Tailwind via CDN. No migrations.

## Future improvements
Alembic, background jobs, scheduled n8n refresh + Slack alert, LinkedIn/API enrichment, user feedback loop on actions, auth.
