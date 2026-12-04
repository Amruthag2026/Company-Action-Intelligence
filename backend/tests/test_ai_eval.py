"""AI evaluation tests. A fake LLM replaces the real one, so these run offline, free and the same every time.
They check the ENGINEERING around the AI: format validation, retries, grounding, failure handling, assistant rules."""
import json, pathlib
import httpx, pytest
from fastapi.testclient import TestClient
from app import llm, research, config, grounding, schemas
from app.main import app

client = TestClient(app, raise_server_exceptions=False)
CASES = json.loads((pathlib.Path(__file__).parent / "eval" / "cases.json").read_text())


def fake_llm(monkeypatch, replies):
    """Make the LLM return the given replies in order (the last one repeats). Returns the list of prompts it received."""
    seen, it = [], iter(replies)
    last = {"v": replies[-1]}
    def _call(prompt, want_json):
        seen.append(prompt)
        try: last["v"] = next(it)
        except StopIteration: pass
        return last["v"] if isinstance(last["v"], str) else json.dumps(last["v"])
    monkeypatch.setattr(llm, "_call", _call)
    return seen


def run_case(monkeypatch, case, replies=None):
    fake_llm(monkeypatch, replies or [case["llm_output"]])
    monkeypatch.setattr(research, "fetch_pages", lambda base: [{"url": case["site"], "text": case["page_text"]}])
    return client.post("/api/companies/analyze", json={"website": case["site"]})


# ---------- 1. Correct extraction + structured output ----------
def test_good_case_is_extracted_and_scored_in_python(monkeypatch):
    case = CASES["sample_companies"][0]; r = run_case(monkeypatch, case)
    d = r.json(); assert r.status_code == 200
    assert d["employee_count"] == case["expect"]["employee_count"]
    assert d["contacts"][0]["name"] == case["expect"]["contact_name"]
    assert d["analysis_mode"] == "ai"
    comp = d["opportunity"]["components"]
    assert comp["business_fit"]["points"] == 30 and comp["buying_signals"]["points"] == 15   # 1.0*30, 0.75*20
    assert comp["growth"]["points"] == 0 and "Unknown" in comp["growth"]["reason"]           # missing data = 0
    assert d["opportunity"]["total"] == 45

# ---------- 2. Unsupported claims are removed ----------
def test_hallucinated_facts_are_removed_and_reported(monkeypatch):
    case = CASES["sample_companies"][1]; d = run_case(monkeypatch, case).json()
    assert d["employee_count"] is None and d["analysis"]["open_jobs"] is None
    assert all(c["name"] is None for c in d["contacts"])
    assert d["analysis"]["recent_events"][0]["source_url"] is None
    assert len(d["warnings"]) >= case["expect"]["min_warnings"]
    assert "Employee count not found" in d["missing_info"]

# ---------- 3. Bad format: retry, then fail safely ----------
def test_invalid_json_is_retried_once(monkeypatch):
    case = CASES["sample_companies"][0]
    seen = fake_llm(monkeypatch, ["Sorry, here is some text, not JSON", case["llm_output"]])
    a = llm.generate_structured("prompt", schemas.Analysis)
    assert a.company_name == "GoodCo" and len(seen) == 2 and "invalid" in seen[1]

def test_score_out_of_range_is_rejected(monkeypatch):
    bad = {"company_name": "X", "scores": {"business_fit": {"level": 5, "reason": "too high"}}}
    fake_llm(monkeypatch, [bad])
    with pytest.raises(llm.LLMError): llm.generate_structured("prompt", schemas.Analysis)

def test_unreadable_ai_answer_gives_friendly_error_and_saves_nothing(monkeypatch):
    case = CASES["sample_companies"][0]
    before = len(client.get("/api/companies").json())
    r = run_case(monkeypatch, case, replies=["garbage", "more garbage"])
    assert r.status_code == 400 and "unreadable" in r.json()["error"]["user_message"]
    assert len(client.get("/api/companies").json()) == before

# ---------- 4. Real provider path (Gemini) with a fake HTTP layer ----------
def _gemini(monkeypatch, handler):
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini"); monkeypatch.setattr(config, "LLM_API_KEY", "fake-key")
    monkeypatch.setattr(httpx, "post", handler)

def test_gemini_response_is_parsed(monkeypatch):
    out = json.dumps(CASES["sample_companies"][0]["llm_output"])
    def post(url, json=None, headers=None, timeout=None):
        assert headers["x-goog-api-key"] == "fake-key" and "key=" not in url      # key goes in a header, not the URL
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": out}]}}]}, request=httpx.Request("POST", url))
    _gemini(monkeypatch, post)
    assert llm.generate_structured("p", schemas.Analysis).company_name == "GoodCo"

def test_rate_limit_from_provider_is_handled(monkeypatch):
    def post(url, **kw): return httpx.Response(429, text="quota", request=httpx.Request("POST", url))
    _gemini(monkeypatch, post)
    with pytest.raises(llm.LLMError, match="Rate limited"): llm.generate_text("p")

def test_provider_timeout_is_handled(monkeypatch):
    def post(url, **kw): raise httpx.ReadTimeout("slow")
    _gemini(monkeypatch, post)
    with pytest.raises(llm.LLMError, match="timed out"): llm.generate_text("p")

# ---------- 5. Mock vs real is always visible ----------
def test_mock_mode_is_labelled(monkeypatch):
    monkeypatch.setattr(research, "fetch_pages", lambda base: [{"url": base, "text": "We are a B2B SaaS platform. " * 20}])
    d = client.post("/api/companies/analyze", json={"website": "https://mockco.example"}).json()
    assert d["analysis_mode"] == "mock" and d["confidence"] == "low"
    assert client.get("/health").json()["ai_enabled"] is False

def test_demo_companies_are_labelled_demo():
    client.post("/api/demo/seed")
    cid = client.get("/api/companies").json()[0]["id"]
    assert client.get(f"/api/companies/{cid}").json()["analysis_mode"] == "demo"

# ---------- 6. The assistant ----------
def _company(monkeypatch):
    case = CASES["sample_companies"][0]; return run_case(monkeypatch, case).json()["id"]

@pytest.mark.parametrize("item", CASES["assistant_questions"])
def test_assistant_prompt_has_context_and_safety_rules(monkeypatch, item):
    cid = _company(monkeypatch)
    seen = fake_llm(monkeypatch, ["ok answer"])
    r = client.post(f"/api/companies/{cid}/ask", json={"question": item["q"]})
    assert r.status_code == 200 and r.json()["mode"] == "ai" and r.json()["answer"] == "ok answer"
    for needle in item["must_be_in_prompt"]: assert needle in seen[0]
    assert item["q"] in seen[0]

def test_assistant_only_gets_this_companys_data(monkeypatch):
    cid = _company(monkeypatch); client.post("/api/demo/seed")
    seen = fake_llm(monkeypatch, ["ok"])
    client.post(f"/api/companies/{cid}/ask", json={"question": "What does it do?"})
    assert "GoodCo" in seen[0] and "Acme AI" not in seen[0]

def test_assistant_fallback_without_ai_is_honest():
    client.post("/api/demo/seed"); cid = client.get("/api/companies").json()[0]["id"]
    r = client.post(f"/api/companies/{cid}/ask", json={"question": "Summarise this company"}).json()
    assert r["mode"] == "fallback" and "not an AI answer" in r["answer"]

def test_assistant_input_validation_and_failures(monkeypatch):
    cid = _company(monkeypatch)
    assert client.post(f"/api/companies/{cid}/ask", json={"question": "hi"}).status_code == 422
    assert client.post(f"/api/companies/{cid}/ask", json={"question": "x" * 501}).status_code == 422
    assert client.post("/api/companies/99999/ask", json={"question": "What is this?"}).status_code == 404
    fake_llm(monkeypatch, ["unused"])
    monkeypatch.setattr(llm, "_call", lambda p, j: (_ for _ in ()).throw(llm.LLMError("The AI service timed out")))
    r = client.post(f"/api/companies/{cid}/ask", json={"question": "What does it do?"})
    assert r.status_code == 400 and "timed out" in r.json()["error"]["user_message"]

def test_ask_is_rate_limited(monkeypatch):
    cid = _company(monkeypatch); fake_llm(monkeypatch, ["ok"])
    codes = [client.post(f"/api/companies/{cid}/ask", json={"question": "What does it do?"}).status_code for _ in range(31)]
    assert codes[:30] == [200] * 30 and codes[30] == 429

# ---------- 7. Safe website fetching (SSRF) ----------
@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "10.0.0.5", "192.168.1.1", "169.254.169.254", "0.0.0.0"])
def test_internal_addresses_are_blocked(host):
    assert research._is_public(host) is False

def test_redirect_to_internal_address_is_blocked(monkeypatch):
    monkeypatch.setattr(research, "_is_public", lambda h: h == "public.example")
    def handler(request):
        return httpx.Response(302, headers={"location": "http://169.254.169.254/latest/meta-data"})
    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as c:
        with pytest.raises(research.ResearchError): research._safe_get(c, "https://public.example/")

def test_redirect_loop_is_stopped(monkeypatch):
    monkeypatch.setattr(research, "_is_public", lambda h: True)
    handler = lambda request: httpx.Response(302, headers={"location": "https://loop.example/"})
    with httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=False) as c:
        with pytest.raises(research.ResearchError, match="too many"): research._safe_get(c, "https://loop.example/")

# ---------- 8. Grounding rules directly ----------
def test_grounding_keeps_numbers_with_commas():
    a = schemas.Analysis(company_name="Big", employee_count=1200)
    assert grounding.check(a, "We employ 1,200 people.", []).employee_count == 1200
