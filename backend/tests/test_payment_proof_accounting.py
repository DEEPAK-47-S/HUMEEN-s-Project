"""Automated tests for Client Payment Proof upload, Finance approval, and Trial Balance."""
import io
import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.session import SessionLocal
from app.models.core import Company, Branch
from app.models.identity import User, Role, UserRole
from app.models.finance import Invoice
from app.core.security import get_password_hash, create_access_token


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def payment_proof_env():
    db_session = SessionLocal()
    try:
        comp = db_session.query(Company).first()
    if not comp:
        comp = Company(id=str(uuid.uuid4()), name="Humeen Test Co")
        db_session.add(comp)
        db_session.flush()
    branch = db_session.query(Branch).first()
    if not branch:
        branch = Branch(id=str(uuid.uuid4()), company_id=comp.id, name="Chennai HQ", code="CHN")
        db_session.add(branch)
        db_session.flush()

    def _mk_user(email: str, role_name: str):
        u = db_session.query(User).filter(User.email == email).first()
        if not u:
            u = User(
                id=str(uuid.uuid4()),
                email=email,
                password_hash=get_password_hash("TestPass123!"),
                is_active=True,
                default_branch_id=branch.id,
            )
            db_session.add(u)
            db_session.flush()
            r = db_session.query(Role).filter(Role.name == role_name).first()
            if not r:
                r = Role(id=str(uuid.uuid4()), name=role_name)
                db_session.add(r)
                db_session.flush()
            db_session.add(UserRole(user_id=u.id, role_id=r.id))
            db_session.flush()
        tok = create_access_token(data={"sub": u.email, "user_id": u.id})
        return u, {"Authorization": f"Bearer {tok}"}

    _, h_a = _mk_user("qa.pay.client.a@example.com", "Client")
    _, h_b = _mk_user("qa.pay.client.b@example.com", "Client")
    _, h_fin = _mk_user("qa.pay.finance@example.com", "Finance Manager")

    inv = Invoice(
        id=str(uuid.uuid4()),
        company_id=comp.id,
        branch_id=branch.id,
        invoice_number=f"INV-QA-{uuid.uuid4().hex[:6]}",
        client_name="QA Client A",
        client_email="qa.pay.client.a@example.com",
        subtotal=1000.0,
        tax_amount=180.0,
        total_amount=1180.0,
        paid_amount=0.0,
        balance_due=1180.0,
        status="SENT",
    )
    db_session.add(inv)
    db_session.commit()
    return {"h_a": h_a, "h_b": h_b, "h_fin": h_fin, "inv": inv}
    finally:
        db_session.close()


def test_payment_proof_rejects_invalid_signature(client, payment_proof_env):
    fake_png = io.BytesIO(b"not-a-real-png-binary")
    res = client.post(
        f"/api/v1/finance/portal/my-invoices/{payment_proof_env['inv'].id}/payment-proof",
        data={"amount": "1000", "utr": "UTR-FAKE-001", "method": "UPI", "payment_date": "2026-12-04"},
        files={"file": ("fake.png", fake_png, "image/png")},
        headers=payment_proof_env["h_a"],
    )
    assert res.status_code == 422


def test_payment_proof_client_b_isolation(client, payment_proof_env):
    valid_pdf = io.BytesIO(b"%PDF-1.4\n%test\n")
    res = client.post(
        f"/api/v1/finance/portal/my-invoices/{payment_proof_env['inv'].id}/payment-proof",
        data={"amount": "1000", "utr": "UTR-ISO-001", "method": "UPI", "payment_date": "2026-12-04"},
        files={"file": ("proof.pdf", valid_pdf, "application/pdf")},
        headers=payment_proof_env["h_b"],
    )
    assert res.status_code == 403


def test_payment_proof_full_journey_and_trial_balance(client, payment_proof_env):
    inv = payment_proof_env["inv"]
    h_a = payment_proof_env["h_a"]
    h_fin = payment_proof_env["h_fin"]
    utr = f"UTR-E2E-{uuid.uuid4().hex[:6]}"
    valid_pdf = io.BytesIO(b"%PDF-1.4\n%valid-proof\n")
    up = client.post(
        f"/api/v1/finance/portal/my-invoices/{inv.id}/payment-proof",
        data={"amount": "500", "utr": utr, "method": "UPI", "payment_date": "2026-12-04"},
        files={"file": ("proof.pdf", valid_pdf, "application/pdf")},
        headers=h_a,
    )
    assert up.status_code == 200
    proof_id = up.json()["proof_id"]

    # Duplicate UTR must be rejected with 409
    dup = client.post(
        f"/api/v1/finance/portal/my-invoices/{inv.id}/payment-proof",
        data={"amount": "500", "utr": utr, "method": "UPI", "payment_date": "2026-12-04"},
        files={"file": ("proof.pdf", io.BytesIO(b"%PDF-1.4\n%dup\n"), "application/pdf")},
        headers=h_a,
    )
    assert dup.status_code == 409

    # Finance approves proof
    app = client.post(
        f"/api/v1/finance/payment-proofs/{proof_id}/verify",
        json={"action": "approve"},
        headers=h_fin,
    )
    assert app.status_code == 200
    assert app.json()["journal_balanced"] is True

    # Re-approving same proof must fail
    re_app = client.post(
        f"/api/v1/finance/payment-proofs/{proof_id}/verify",
        json={"action": "approve"},
        headers=h_fin,
    )
    assert re_app.status_code == 404

    # Trial balance must remain balanced
    tb = client.get("/api/v1/finance/trial-balance", headers=h_fin)
    assert tb.status_code == 200
    assert tb.json()["balanced"] is True
    assert tb.json()["difference"] == 0
