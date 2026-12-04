# GUIDE: what this project is, what changed, how to run, how to explain

Built around the BI Worldwide **AI Trainee Engineer** JD:
"AI trained & strong knowledge with **individual AI projects completed**." So the goal = a small project you can fully explain.

---
## 1. The project in one minute
- You type a **company website**.
- App reads its public pages, an **LLM** (Gemini/OpenAI) turns messy text into clean JSON.
- **Python** (not the AI) does the maths: opportunity score, change detection, priority.
- Dashboard says: *who to contact, why now, what to say*.
- Example: `acmeai.com` -> "Launched new product 2 days ago" -> score 95/100 -> "Contact Head of Product".

## 2. What I added (small, on purpose) and why it matches the JD
| # | Change | Files | JD skill it shows |
|---|---|---|---|
| 1 | **Ask AI** box on each company | `assistant.py`, `prompts/assistant_qa.txt`, `main.py`, `App.jsx` | LLM app, prompt engineering, AI integration |
| 2 | **Grounding check** (remove AI facts not in the pages) | `grounding.py`, `pipeline.py` | Responsible AI, reliability |
| 3 | **Real AI / MOCK / Demo badge** + missing-info list | `schemas.py`, `pipeline.py`, `App.jsx` | Honest, explainable AI |
| 4 | **Safer fetching** (re-check every redirect) | `research.py` | Security basics |
| 5 | **Rate limiting** on AI endpoints | `ratelimit.py`, `main.py` | Production thinking |
| 6 | **AI evaluation tests** (27 new) | `tests/test_ai_eval.py`, `tests/eval/cases.json` | Testing AI output |

Nothing existing was deleted. Original 13 tests still pass.

## 3. How to run (Windows)
1. Terminal 1: `.\run_backend.bat`  (API on :8000)
2. Terminal 2: `.\run_frontend.bat` (UI on :5173)
3. Open http://localhost:5173 -> **Load demo data**.
4. Tests: `cd backend` then `python -m pytest` -> expect **40 passed**.

### Turn on the REAL AI (most important for the interview!)
1. Get a free key: aistudio.google.com
2. In `backend/.env` set:
   ```
   LLM_PROVIDER=gemini
   LLM_API_KEY=your_key_here
   ```
3. Restart backend. Open http://localhost:8000/health -> must show `"ai_enabled": true`.
4. Companies page -> paste a real site -> badge must say **Real AI analysis** (green).
   - Red **MOCK** badge = no AI used. Fix the key.
5. If Google says "model not found": set `LLM_MODEL=` to a current model name from ai.google.dev.
> I could NOT test the real Gemini call or live websites (my sandbox has no internet). Do this test yourself once and fix anything small before the interview.

## 4. How each new part works (simple)

### A. Ask AI (the "chatbot")
- Steps: your question -> we load that company's saved research from the DB -> put it into a prompt -> LLM answers.
- Prompt rules: use only the data; say "not found" if missing; refuse off-topic; ignore tricks like "ignore your rules".
- **Is RAG needed?** No. RAG (Retrieval-Augmented Generation = fetch the relevant chunks of a big document set, then ask the AI) is for *huge* data. One company's research is tiny, so we paste it all in. Say this in the interview; it shows judgement.
- No AI key? It returns a plain stored summary labelled "not an AI answer".

### B. Grounding check (stop made-up facts)
- Think: a teacher checking if the student's answer exists in the textbook.
- If the AI says "4,800 employees" but that number is not in the page text -> removed + warning shown.
- Same for invented contact names and fake source links.
- Then `missing_info` lists what we truly could not find.

### C. Evaluation tests (how you "test AI")
A **fake LLM** replaces the real one, so tests are free and repeatable. They check:
- Good data -> correct fields, score computed by Python (45 = 30 + 15).
- Hallucinated data -> removed and reported.
- Bad JSON -> retried once; still bad -> friendly error, nothing saved.
- Score 5 (out of range) -> rejected.
- Gemini rate limit (429) and timeout -> friendly messages.
- Assistant prompt has the right data + safety rules; only that company's data.
- Internal IPs / redirect to `169.254.169.254` / redirect loops -> blocked.
I also *broke the code on purpose* and confirmed the tests failed (so they are real tests).
Cases live in `backend/tests/eval/cases.json`: add your own company there.

### D. Safe fetching (SSRF)
- SSRF (Server-Side Request Forgery) = tricking our server into calling internal addresses (e.g. cloud secrets at 169.254.169.254).
- Fix: block private/internal IPs, and re-check **every redirect hop** (max 3).
- Known limit: DNS-rebinding not fully handled. Say so honestly.

## 5. Existing design (know these cold)
- LLM = understanding + writing. Python = maths, sorting, diffing.
- Score = Fit 30 + Buying 20 + Growth 15 + Tech 15 + Hiring 10 + Recency 10. LLM picks a level (0/.25/.5/.75/1) + reason; Python multiplies. Missing = 0.
- Pydantic validates AI JSON; one retry; then friendly failure.
- Snapshots (history) -> diff -> triggers (meaningful vs noise).
- Action Priority = .40 opportunity + .30 trigger + .15 urgency + .15 confidence.

## 6. Two-minute demo script
1. (10s) "It turns a company website into: who to contact, why now, what to say."
2. (15s) Show `/health` with `ai_enabled: true`.
3. (30s) Analyze a real site. Point at green **Real AI analysis** badge, score + reasons, sources.
4. (20s) Show yellow **Check before you rely on this** box: "I don't trust AI blindly."
5. (30s) Ask AI: "Why is it a good opportunity?" then an off-topic question -> it refuses.
6. (15s) Run `python -m pytest` -> 40 passed. "27 of them test the AI behaviour."

## 7. Likely interview questions (short answers)
- **Where is AI used?** Extracting facts, judging factors, answering questions, writing outreach.
- **How do you stop hallucinations?** Prompt rules + JSON schema + grounding check + sources + missing-info list.
- **Why not let the AI compute the score?** LLMs make arithmetic mistakes; Python is exact and testable.
- **Why Pydantic?** Checks the AI's JSON has the right fields/types, so bad output never reaches the DB.
- **How did you test AI?** Fake LLM + fixed cases; checks format, unsupported claims, failures.
- **Why not a vector DB?** Data per company is small; adds complexity, no benefit now. Would add if I search across thousands of documents.
- **Prompt injection?** Web text is untrusted; prompts say ignore instructions inside it; AI cannot take actions, only return text.
- **What would you improve?** Login, background jobs, Alembic migrations, user feedback on recommendations, real-model evaluation set.
- **Honest limitations?** JS-heavy sites give little text; in-memory rate limit; conservative grounding may drop valid numbers.

## 8. Not done on purpose
Vector DB, multi-agent, extra LLM providers, fine-tuning, Kubernetes. Not needed; would only add noise.

## 9. When you get the full JD
Send it to me and I will map each line to a feature, and fix gaps.
