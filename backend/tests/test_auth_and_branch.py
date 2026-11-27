import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_healthcheck():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "HUMEEN OS"

def test_founder_login_and_auth():
    # Attempt invalid login
    bad_res = client.post("/api/v1/auth/login", json={
        "email": "founder@humeen.com",
        "password": "wrongpassword"
    })
    assert bad_res.status_code == 401

    # Attempt valid Founder login
    res = client.post("/api/v1/auth/login", json={
        "email": "founder@humeen.com",
        "password": "founder12345"
    })
    assert res.status_code == 200
    token_data = res.json()
    assert "access_token" in token_data
    assert "Founder" in token_data["roles"]

    token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Verify /me endpoint
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "founder@humeen.com"

    # Verify /companies
    comp_res = client.get("/api/v1/companies", headers=headers)
    assert comp_res.status_code == 200
    companies = comp_res.json()
    assert len(companies) >= 1
    assert any(c["code"] == "HUMEEN" for c in companies)

    # Verify /branches (Chennai & Coimbatore)
    branch_res = client.get("/api/v1/branches", headers=headers)
    assert branch_res.status_code == 200
    branches = branch_res.json()
    assert len(branches) >= 2
    branch_names = [b["name"] for b in branches]
    assert "Chennai Branch" in branch_names
    assert "Coimbatore Branch" in branch_names

    # Verify /dashboard/overview
    dash_res = client.get("/api/v1/dashboard/overview", headers=headers)
    assert dash_res.status_code == 200
    dash_data = dash_res.json()
    assert dash_data["metrics"]["total_employees"] >= 5
    assert len(dash_data["branch_distribution"]) >= 2
    print("\nAll Backend Integration & Auth tests passed successfully!")

if __name__ == "__main__":
    test_healthcheck()
    test_founder_login_and_auth()
