import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import research

client = TestClient(app, raise_server_exceptions=False)

@pytest.fixture(autouse=True)
def seeded():
    client.post("/api/demo/seed")

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_today_is_gated_ranked_and_capped():
    d = client.get("/api/actions/today?limit=5").json()
    assert len(d["items"]) <= 5 and d["qualified"] >= len(d["items"])
    pri = [i["priority"] for i in d["items"]]
    assert pri == sorted(pri, reverse=True)
    names = {i["company"]["name"] for i in d["items"]}
    assert "Gamma Technologies" not in names          # strong fit but no trigger -> not actionable today
    assert all(i["why_now"] and i["person"] and i["recommended_action"] for i in d["items"])

def test_all_mode_is_the_long_list():
    items = client.get("/api/actions/today?mode=all").json()["items"]
    assert len([i for i in items if i["company"]["is_demo"]]) == 15
    opp = [i["opportunity"] for i in items]
    assert opp == sorted(opp, reverse=True)

def test_status_hides_and_restore_returns():
    top = client.get("/api/actions/today").json()["items"][0]["company"]["id"]
    client.patch(f"/api/actions/{top}", json={"status": "done"})
    assert top not in [i["company"]["id"] for i in client.get("/api/actions/today").json()["items"]]
    client.patch(f"/api/actions/{top}", json={"status": "open"})
    assert top in [i["company"]["id"] for i in client.get("/api/actions/today").json()["items"]]

def test_conflict_is_exposed():
    acme = next(c for c in client.get("/api/companies").json() if c["name"] == "Acme AI")
    d = client.get(f"/api/companies/{acme['id']}").json()
    assert d["conflicts"][0]["conflict"] and len(d["conflicts"][0]["candidates"]) == 3

def test_user_friendly_errors():
    r = client.post("/api/companies/analyze", json={"website": "not a url"})
    assert r.status_code == 400 and "user_message" in r.json()["error"]

def test_webhook_requires_key():
    assert client.post("/api/webhook/analyze", json={"website": "x.com"}).status_code == 401

def test_analyze_pipeline_end_to_end(monkeypatch):
    """Input -> research -> AI analysis (mock) -> structured output -> database, with network stubbed."""
    monkeypatch.setattr(research, "_is_public", lambda h: True)
    monkeypatch.setattr(research, "fetch_pages", lambda base: [{"url": base, "text": "We are a B2B SaaS platform using AI agents. We are hiring. We launched a new product and announced a partnership. " * 5}])
    r = client.post("/api/webhook/analyze", json={"website": "https://livetest.example"}, headers={"X-API-Key": "testkey"})
    assert r.status_code == 200 and r.json()["opportunity_score"] > 0
    cid = r.json()["company_id"]
    d = client.get(f"/api/companies/{cid}").json()
    assert d["opportunity"]["components"]["business_fit"]["reason"] and d["sources"] and d["contacts"]
    assert client.post(f"/api/companies/{cid}/outreach", json={}).status_code == 200
