"""Tests for Employer-Controlled Payroll Lifecycle & Payslip Publication Gate."""
import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.session import SessionLocal
from app.models.core import Branch
from app.models.identity import User, Role, UserRole
from app.core.security import get_password_hash, create_access_token


@pytest.fixture
def payroll_env():
    db = SessionLocal()
    branch = db.query(Branch).first()

    def _mk(email: str, role_name: str):
        u = db.query(User).filter(User.email == email).first()
        if not u:
            u = User(id=str(uuid.uuid4()), email=email, password_hash=get_password_hash("TestPass123!"), is_active=True, default_branch_id=branch.id if branch else None)
            db.add(u)
            db.flush()
        r = db.query(Role).filter(Role.name == role_name).first()
        if not r:
            r = Role(id=str(uuid.uuid4()), name=role_name)
            db.add(r)
            db.flush()
        if not db.query(UserRole).filter(UserRole.user_id == u.id, UserRole.role_id == r.id).first():
            db.add(UserRole(user_id=u.id, role_id=r.id))
            db.flush()
        tok = create_access_token(data={"sub": u.email, "user_id": u.id})
        return {"Authorization": f"Bearer {tok}"}

    h_hr = _mk("qa.paycycle.hr@example.com", "HR Manager")
    h_emp = _mk("qa.paycycle.emp@example.com", "Employee")
    db.commit()
    yield {"hr": h_hr, "emp": h_emp}
    db.close()


def test_employer_payroll_lifecycle_and_unpublished_block(payroll_env):
    c = TestClient(app)
    h_hr = payroll_env["hr"]
    h_emp = payroll_env["emp"]
    month = f"TestMonth-{uuid.uuid4().hex[:4]}"

    # Employee cannot download unpublished payslip
    assert c.get(f"/api/v1/hr/payroll/payslip/self/pdf?month={month}", headers=h_emp).status_code == 403

    # Employee cannot create payroll cycle
    assert c.post("/api/v1/hr/payroll/cycles", json={"month": month}, headers=h_emp).status_code == 403

    # HR creates cycle -> HR Review -> Finance Review -> Approved -> Paid (requires UTR) -> Published
    cy = c.post("/api/v1/hr/payroll/cycles", json={"month": month}, headers=h_hr)
    assert cy.status_code == 201
    cid = cy.json()["id"]

    assert c.post(f"/api/v1/hr/payroll/cycles/{cid}/transition", json={"target_status": "UNDER_HR_REVIEW"}, headers=h_hr).status_code == 200
    assert c.post(f"/api/v1/hr/payroll/cycles/{cid}/transition", json={"target_status": "UNDER_FINANCE_REVIEW"}, headers=h_hr).status_code == 200
    assert c.post(f"/api/v1/hr/payroll/cycles/{cid}/transition", json={"target_status": "APPROVED"}, headers=h_hr).status_code == 200
    # Marking PAID without UTR must fail
    assert c.post(f"/api/v1/hr/payroll/cycles/{cid}/transition", json={"target_status": "PAID"}, headers=h_hr).status_code == 422
    assert c.post(f"/api/v1/hr/payroll/cycles/{cid}/transition", json={"target_status": "PAID", "utr": "UTR-PAY-001"}, headers=h_hr).status_code == 200
    assert c.post(f"/api/v1/hr/payroll/cycles/{cid}/transition", json={"target_status": "PAYSLIPS_PUBLISHED"}, headers=h_hr).status_code == 200

    # Now Employee can download published payslip PDF
    pdf = c.get(f"/api/v1/hr/payroll/payslip/self/pdf?month={month}", headers=h_emp)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF-")


def test_branch_isolation_and_maker_checker_payment(payroll_env):
    c = TestClient(app)
    h_hr = payroll_env["hr"]
    month = f"BranchTest-{uuid.uuid4().hex[:4]}"

    # Branch-scoped user cannot create payroll for another branch
    resp_other = c.post("/api/v1/hr/payroll/cycles", json={"month": month, "branch_id": "non-existent-other-branch"}, headers=h_hr)
    assert resp_other.status_code == 403

    # Create cycle in own branch & approve
    cy = c.post("/api/v1/hr/payroll/cycles", json={"month": month}, headers=h_hr)
    assert cy.status_code == 201
    cid = cy.json()["id"]
    c.post(f"/api/v1/hr/payroll/cycles/{cid}/transition", json={"target_status": "UNDER_HR_REVIEW"}, headers=h_hr)
    c.post(f"/api/v1/hr/payroll/cycles/{cid}/transition", json={"target_status": "UNDER_FINANCE_REVIEW"}, headers=h_hr)
    c.post(f"/api/v1/hr/payroll/cycles/{cid}/transition", json={"target_status": "APPROVED"}, headers=h_hr)

    # Recording PAID directly via /payments must be rejected (422)
    r_direct = c.post(f"/api/v1/hr/payroll/cycles/{cid}/payments", json={"employee_code": "ANY", "payment_status": "PAID", "utr": "UTR-1"}, headers=h_hr)
    assert r_direct.status_code == 422
