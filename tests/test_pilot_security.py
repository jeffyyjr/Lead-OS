from fastapi.testclient import TestClient

from app.main import app
from app.models import Lead
from app.tools import send_customer_message

ADMIN = {"X-Admin-Key": "test-admin-key"}

def test_customer_data_requires_operator_key():
    with TestClient(app) as client:
        assert client.post("/api/demo/hvac").status_code == 401
        lead = client.post("/api/demo/hvac", headers=ADMIN).json()
        base = f"/api/leads/{lead['id']}"
        for path in ("", "/events", "/questions"):
            assert client.get(base + path).status_code == 401
        for path, body in (("/reply", {"message": "hello"}), ("/agent/run", {}),
                           ("/agent/loop", {}), ("/book", {"appointment_time": "tomorrow"}),
                           ("/followups", {}), ("/opt-out", {})):
            assert client.post(base + path, json=body).status_code == 401
        assert client.get(base, headers={"X-Admin-Key": "wrong"}).status_code == 401
        assert client.get(base, headers=ADMIN).status_code == 200
        assert client.post("/api/leads", json={"name": "Test", "email": "test@example.com"}).status_code == 401

def test_initial_inquiry_dispatches_agent_and_opt_out_stays_closed():
    with TestClient(app, headers=ADMIN) as client:
        response = client.post("/api/leads", json={"name": "Test", "email": "test@example.com", "consent_to_contact": True})
        assert response.status_code == 200
        base = f"/api/leads/{response.json()['id']}"
        events = client.get(base + "/events").json()
        assert any(e["event_type"] == "agent_action_executed" for e in events)
        assert client.post(base + "/opt-out").json()["status"] == "opted_out"
        assert client.post(base + "/reply", json={"message": "today"}).json()["status"] == "opted_out"
        assert client.post(base + "/followups").json()["jobs"] == []

def test_simulated_message_is_not_reported_as_delivered():
    lead = Lead(tenant_id="demo-hvac", source="test", name="Test", email="test@example.com", consent_to_contact=True)
    result = send_customer_message(lead, "Hello")
    assert result["mode"] == "simulation"
    assert result["sent"] is False
    assert result["ok"] is False


def test_readiness_is_protected_and_reports_no_credentials():
    with TestClient(app) as client:
        assert client.get("/api/admin/readiness").status_code == 401
        response = client.get("/api/admin/readiness", headers=ADMIN)
        assert response.status_code == 200
        data = response.json()
        assert data["database"] == {"backend": "sqlite", "reachable": True}
        assert data["messaging"] == {"email_configured": False, "webhook_configured": False, "delivery_verified": False}
        assert data["ai_configured"] is False
        assert data["scheduled_followup_worker_implemented"] is False


def test_readiness_does_not_echo_secrets(monkeypatch):
    monkeypatch.setenv("GMAIL_ADDRESS", "private@example.com")
    monkeypatch.setenv("GMAIL_APP_PASSWORD", "private-password")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "private-ai-key")
    with TestClient(app, headers=ADMIN) as client:
        response = client.get("/api/admin/readiness")
        assert response.status_code == 200
        assert response.json()["messaging"]["email_configured"] is True
        assert response.json()["ai_configured"] is True
        assert "private" not in response.text


def test_public_demo_is_fictional_and_does_not_create_records():
    from app import store
    with TestClient(app) as client:
        response = client.get("/demo")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "No real emails, texts, bookings or customer records" in response.text
        assert "test-admin-key" not in response.text
        assert client.get("/api/admin/readiness").status_code == 401
        with store._connect() as conn:
            assert conn.execute("SELECT count(*) AS n FROM leads").fetchone()["n"] == 0
