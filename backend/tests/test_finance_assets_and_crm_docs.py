import os
import io
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.session import Base, get_db
from app.models.identity import User
from app.models.core import Company, Branch
from app.models.employee import Employee
from app.models.crm import Lead, LeadActivity
from app.middleware.auth_middleware import get_current_user
import app.middleware.auth_middleware as auth_mw


engine = create_engine(os.environ["TEST_MYSQL_URL"])
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def auth_client(db_session):
    state = {"user": None, "roles": ["Founder"]}
    orig_mw_roles = auth_mw.get_user_roles
    app.dependency_overrides[get_db] = lambda: (yield db_session)
    app.dependency_overrides[get_current_user] = lambda: state["user"]
    auth_mw.get_user_roles = lambda u, d: state["roles"]
    yield TestClient(app), state
    auth_mw.get_user_roles = orig_mw_roles
    app.dependency_overrides.clear()


def test_crm_binary_upload_download_and_activity_log(db_session, auth_client):
    client, state = auth_client
    tag = uuid.uuid4().hex[:8]
    u = User(id=str(uuid.uuid4()), email=f"sales_{tag}@humeen.test", password_hash="x", is_active=True)
    lead = db_session.query(Lead).first()
    db_session.add(u)
    db_session.commit()
    state["user"], state["roles"] = u, ["Sales Manager"]

    # Invalid magic bytes -> 400
    bad = client.post(
        f"/api/v1/crm/leads/{lead.id}/documents",
        data={"title": "Bad", "category": "Proposal"},
        files={"file": ("bad.pdf", io.BytesIO(b"NOT_PDF"), "application/pdf")},
    )
    assert bad.status_code == 400

    # Valid PDF upload -> 200 + LeadActivity created + download 200
    ok = client.post(
        f"/api/v1/crm/leads/{lead.id}/documents",
        data={"title": "Brochure", "category": "Proposal"},
        files={"file": ("brochure.pdf", io.BytesIO(b"%PDF-1.4\n%crm"), "application/pdf")},
    )
    assert ok.status_code == 200, ok.text
    doc_id = ok.json()["id"]
    assert client.get(f"/api/v1/crm/leads/{lead.id}/documents/{doc_id}/download").status_code == 200
    acts = db_session.query(LeadActivity).filter(LeadActivity.lead_id == lead.id, LeadActivity.activity_type == "Document").all()
    assert len(acts) >= 1


def test_finance_fixed_assets_lifecycle(db_session, auth_client):
    client, state = auth_client
    tag = uuid.uuid4().hex[:6]
    u = User(id=str(uuid.uuid4()), email=f"fin_{tag}@humeen.test", password_hash="x", is_active=True)
    comp = db_session.query(Company).first()
    branch = db_session.query(Branch).first()
    emp = Employee(id=str(uuid.uuid4()), email=f"emp_{tag}@humeen.test", employee_code=f"FA-{tag}", first_name="Asset", last_name="User", status="Active")
    db_session.add_all([u, emp])
    db_session.commit()
    state["user"], state["roles"] = u, ["Finance Manager"]

    reg = client.post("/api/v1/finance/assets", json={"name": f"MacBook {tag}", "category": "IT Equipment", "purchase_cost": 150000})
    assert reg.status_code == 200, reg.text
    aid = reg.json().get("id") or reg.json().get("asset_id")
    assert aid, reg.json()

    assert client.post(f"/api/v1/finance/assets/{aid}/assign", json={"employee_id": emp.id}).status_code == 200
    assert client.post(f"/api/v1/finance/assets/{aid}/return", json={"condition": "Good", "remarks": "Returned"}).status_code == 200
    if branch:
        assert client.post(f"/api/v1/finance/assets/{aid}/transfer", json={"to_branch_id": branch.id}).status_code == 200
    assert client.post(f"/api/v1/finance/assets/{aid}/maintenance", json={"cost": 2500, "description": "Battery"}).status_code == 200
    assert client.post("/api/v1/finance/assets/depreciation", json={}).status_code == 200
    assert client.post("/api/v1/finance/assets/dispose", json={"asset_id": aid, "disposal_value": 5000, "reason": "End of life"}).status_code == 200

    # Finance statements & GST summary + RBAC check
    assert client.get("/api/v1/finance/profit-loss").status_code == 200
    assert client.get("/api/v1/finance/balance-sheet").status_code == 200
    assert client.get("/api/v1/finance/gst/summary").status_code == 200
    state["roles"] = ["Employee"]
    assert client.get("/api/v1/finance/profit-loss").status_code == 403
