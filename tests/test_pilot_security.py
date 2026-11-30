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
