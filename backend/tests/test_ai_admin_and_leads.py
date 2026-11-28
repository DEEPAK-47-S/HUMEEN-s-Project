import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.ai.config import ai_config

client = TestClient(app)


def _get_founder_token():
    res = client.post("/api/v1/auth/login", json={"email": "founder@humeen.com", "password": "founder12345"})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_ai_admin_config_get():
    token = _get_founder_token()
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/ai/admin/config", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "is_enabled" in data
    assert "is_configured" in data
    assert "available_models" in data
    assert "daily_budget_usd" in data


def test_ai_admin_config_update():
    token = _get_founder_token()
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "is_enabled": True,
        "default_model": "gpt-4o",
        "daily_budget": 25.0,
        "monthly_budget": 250.0,
    }
    response = client.post("/api/v1/ai/admin/config", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["config"]["daily_budget_usd"] == 25.0


def test_ai_admin_test_connection_unconfigured():
    token = _get_founder_token()
    headers = {"Authorization": f"Bearer {token}"}
    response = client.post("/api/v1/ai/admin/test-connection", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "success" in data
    assert "status" in data


def test_ai_lead_automation_discovery():
    token = _get_founder_token()
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/ai/lead-automation/leads", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "leads" in data
    assert len(data["leads"]) >= 3
    first_lead = data["leads"][0]
    assert "business_name" in first_lead
    assert "audit_score" in first_lead


def test_ai_lead_automation_generate_script():
    token = _get_founder_token()
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "lead_name": "Murugan",
        "company_name": "Kovai Precision Tex",
        "industry": "Textile",
        "website_status": "No mobile responsive website",
        "language": "Tamil",
    }
    response = client.post("/api/v1/ai/lead-automation/generate-script", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "வணக்கம்" in data["script"]


def test_ai_lead_automation_call_preview():
    token = _get_founder_token()
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "lead_id": "lead-chn-01",
        "phone_number": "+91 98421 88721",
        "lead_name": "Murugan",
        "company_name": "Kovai Precision Tex",
        "call_hour_ist": 14,
    }
    response = client.post("/api/v1/ai/lead-automation/call-preview", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["compliance"]["within_trai_calling_hours"] is True
    assert data["compliance"]["compliance_approved"] is True
