"""Automated MySQL 8.4 API tests for CRM, HRM/ATS, Finance, and Portals 01-03."""
import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.session import SessionLocal
from app.models.core import Branch
from app.models.identity import User, Role, UserRole
from app.core.security import get_password_hash, create_access_token


@pytest.fixture
def founder_headers():
    db = SessionLocal()
    branch = db.query(Branch).first()
    email = "qa.erp114.founder@example.com"
    u = db.query(User).filter(User.email == email).first()
    if not u:
        u = User(id=str(uuid.uuid4()), email=email, password_hash=get_password_hash("TestPass123!"), is_active=True, default_branch_id=branch.id if branch else None)
        db.add(u)
        db.flush()
    r = db.query(Role).filter(Role.name == "Founder").first()
    if not r:
        r = Role(id=str(uuid.uuid4()), name="Founder")
        db.add(r)
        db.flush()
    if not db.query(UserRole).filter(UserRole.user_id == u.id, UserRole.role_id == r.id).first():
        db.add(UserRole(user_id=u.id, role_id=r.id))
    db.commit()
    tok = create_access_token(data={"sub": u.email, "user_id": u.id})
    db.close()
    return {"Authorization": f"Bearer {tok}"}


def test_crm_v2_endpoints(founder_headers):
    c = TestClient(app)
    assert c.get("/api/v1/crm/reports/summary", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/crm/lead-sources/options", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/crm/automation/rules", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/crm/reports/analytics-13", headers=founder_headers).status_code == 200


def test_hrm_and_portal_v2_endpoints(founder_headers):
    c = TestClient(app)
    assert c.get("/api/v1/hr/dashboard/summary", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/hr/ats/pipeline-stages-14", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/hr/ats/email-integration/status", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/hr/notifications/rules", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/hr/reports/analytics-20", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/hr/portal/dashboard-v2", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/hr/portal/calendar-v2", headers=founder_headers).status_code == 200


def test_finance_and_accounting_v2_endpoints(founder_headers):
    c = TestClient(app)
    assert c.get("/api/v1/finance/dashboard/summary-v2", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/finance/reports/analytics-30", headers=founder_headers).status_code == 200
    assert c.get("/api/v1/finance/automation/rules", headers=founder_headers).status_code == 200

    # Unbalanced journal entry must be rejected (422)
    bad_je = c.post("/api/v1/finance/accounting/post-v2", json={"lines": [{"account": "Cash", "debit": "100.00", "credit": "0.00"}, {"account": "Rev", "debit": "0.00", "credit": "50.00"}]}, headers=founder_headers)
    assert bad_je.status_code == 422

    # Balanced journal entry must succeed (201)
    ok_je = c.post("/api/v1/finance/accounting/post-v2", json={"lines": [{"account": "Cash", "debit": "100.00", "credit": "0.00"}, {"account": "Rev", "debit": "0.00", "credit": "100.00"}]}, headers=founder_headers)
    assert ok_je.status_code == 201
