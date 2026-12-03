import os
import uuid
from datetime import date
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database.session import Base, get_db
from app.models.identity import User
from app.models.core import Company
from app.models.crm import Client
from app.models.finance import Invoice
from app.middleware.auth_middleware import get_current_user
from app.core.security import verify_password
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


def test_create_client_with_portal_login_and_duplicate_409(db_session, auth_client):
    client, state = auth_client
    u_admin = User(id=str(uuid.uuid4()), email=f"admin_{uuid.uuid4().hex[:6]}@humeen.test", password_hash="x", is_active=True)
    db_session.add(u_admin)
    db_session.commit()
    state["user"], state["roles"] = u_admin, ["Founder"]

    tag = uuid.uuid4().hex[:8]
    c_email = f"client_{tag}@acme.test"
    pw = "ClientPass!123"

    r = client.post("/api/v1/crm/clients", json={
        "company_name": f"Acme {tag}",
        "contact_person": "Jane",
        "email": c_email,
        "phone": "9999999999",
        "portal_password": pw,
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["portal_login_created"] is True
    assert "password" not in body and "portal_password" not in body

    u_created = db_session.query(User).filter(User.email == c_email).first()
    assert u_created is not None
    assert verify_password(pw, u_created.password_hash)

    # Exact duplicate, uppercase, and whitespace variations -> 409
    for variant in [c_email, c_email.upper(), f"  {c_email}  "]:
        dup = client.post("/api/v1/crm/clients", json={"company_name": "Dup", "email": variant, "portal_password": pw})
        assert dup.status_code == 409

    # Existing User email -> 409 and no orphaned Client
    u_emp = User(id=str(uuid.uuid4()), email=f"emp_{tag}@humeen.test", password_hash="x", is_active=True)
    db_session.add(u_emp)
    db_session.commit()
    r_emp = client.post("/api/v1/crm/clients", json={"company_name": "OrphanCheck", "email": u_emp.email, "portal_password": pw})
    assert r_emp.status_code == 409
    assert db_session.query(Client).filter(Client.email == u_emp.email).first() is None


def test_client_a_b_invoice_isolation(db_session, auth_client):
    client, state = auth_client
    tag = uuid.uuid4().hex[:8]
    u_a = User(id=str(uuid.uuid4()), email=f"ca_{tag}@humeen.test", password_hash="x", is_active=True)
    u_b = User(id=str(uuid.uuid4()), email=f"cb_{tag}@humeen.test", password_hash="x", is_active=True)
    comp = db_session.query(Company).first()
    c_a = Client(id=str(uuid.uuid4()), company_id=comp.id, name="Client A", email=u_a.email, status="Active")
    c_b = Client(id=str(uuid.uuid4()), company_id=comp.id, name="Client B", email=u_b.email, status="Active")
    db_session.add_all([u_a, u_b, c_a, c_b])
    db_session.flush()

    inv_a = Invoice(id=str(uuid.uuid4()), company_id=comp.id, invoice_number=f"INV-A-{tag}", client_id=c_a.id, client_name="Client A", due_date=date.today(), total_amount=Decimal("1000.00"), status="Sent")
    inv_b = Invoice(id=str(uuid.uuid4()), company_id=comp.id, invoice_number=f"INV-B-{tag}", client_id=c_b.id, client_name="Client B", due_date=date.today(), total_amount=Decimal("2000.00"), status="Sent")
    db_session.add_all([inv_a, inv_b])
    db_session.commit()

    state["user"], state["roles"] = u_a, ["Client"]
    my_invs = client.get("/api/v1/finance/portal/my-invoices")
    assert my_invs.status_code == 200
    ids = [x["id"] for x in my_invs.json()]
    assert inv_a.id in ids and inv_b.id not in ids
    assert client.get(f"/api/v1/finance/portal/my-invoices/{inv_b.id}/pdf").status_code == 403
