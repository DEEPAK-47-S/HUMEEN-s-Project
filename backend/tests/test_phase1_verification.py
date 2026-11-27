import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import app
from app.core.security import get_password_hash, verify_password

client = TestClient(app)

def test_password_hashing():
    pw = "SecurePass!2026"
    hashed = get_password_hash(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("wrong", hashed) is False

def test_jwt_access_and_refresh_rotation():
    res = client.post("/api/v1/auth/login", json={
        "email": "founder@humeen.com",
        "password": "founder12345"
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert "refresh_token" in data

    # Refresh token rotation
    refresh_res = client.post("/api/v1/auth/refresh", json={
        "refresh_token": data["refresh_token"]
    })
    assert refresh_res.status_code == 200
    assert "access_token" in refresh_res.json()

    # Invalid refresh token rejected
    bad_refresh = client.post("/api/v1/auth/refresh", json={
        "refresh_token": data["access_token"]  # access token must not work as refresh
    })
    assert bad_refresh.status_code == 401

def test_branch_isolation_and_founder_switching():
    # 1. Login as Founder
    founder_res = client.post("/api/v1/auth/login", json={
        "email": "founder@humeen.com",
        "password": "founder12345"
    })
    founder_token = founder_res.json()["access_token"]
    founder_headers = {"Authorization": f"Bearer {founder_token}"}

    # Get all branches
    branches = client.get("/api/v1/branches", headers=founder_headers).json()
    chn = next(b for b in branches if b["code"] == "CHN")
    cbe = next(b for b in branches if b["code"] == "CBE")

    # Founder sees all employees when X-Branch-ID is ALL
    all_emps = client.get("/api/v1/employees", headers={**founder_headers, "X-Branch-ID": "ALL"}).json()
    chn_emps = client.get("/api/v1/employees", headers={**founder_headers, "X-Branch-ID": chn["id"]}).json()
    cbe_emps = client.get("/api/v1/employees", headers={**founder_headers, "X-Branch-ID": cbe["id"]}).json()
    assert len(all_emps) >= len(chn_emps) + len(cbe_emps)
    assert all(e["branch_id"] == chn["id"] for e in chn_emps)
    assert all(e["branch_id"] == cbe["id"] for e in cbe_emps)

    # 2. Login as Chennai Employee
    chn_staff_res = client.post("/api/v1/auth/login", json={
        "email": "kavitha.r@humeen.com",
        "password": "humeen12345"
    })
    assert chn_staff_res.status_code == 200
    chn_token = chn_staff_res.json()["access_token"]

    # Chennai staff tries to spoof X-Branch-ID to Coimbatore
    spoof_emps = client.get(
        "/api/v1/employees",
        headers={"Authorization": f"Bearer {chn_token}", "X-Branch-ID": cbe["id"]}
    ).json()
    # Must still be strictly scoped to Chennai!
    assert len(spoof_emps) > 0
    assert all(e["branch_id"] == chn["id"] for e in spoof_emps)

    # 3. Chennai Employee cannot create company or branch (RBAC 403)
    rbac_res = client.post(
        "/api/v1/companies",
        json={"name": "Rogue Corp", "code": "ROGUE"},
        headers={"Authorization": f"Bearer {chn_token}"}
    )
    assert rbac_res.status_code == 403

if __name__ == "__main__":
    test_password_hashing()
    test_jwt_access_and_refresh_rotation()
    test_branch_isolation_and_founder_switching()
    print("✅ Phase 1 Verification Suite: All security, JWT, RBAC & branch isolation checks passed!")
