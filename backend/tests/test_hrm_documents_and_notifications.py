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
from app.models.employee import Employee
from app.middleware.auth_middleware import get_current_user
import app.api.v1.employees as emp_mod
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


def _make_user(db, prefix: str, role: str):
    tag = uuid.uuid4().hex[:8]
    u = User(id=str(uuid.uuid4()), email=f"{prefix}_{tag}@humeen.test", password_hash="x", is_active=True)
    u.role = role
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _make_emp(db, user_id: str, email: str, prefix: str):
    tag = uuid.uuid4().hex[:6]
    e = Employee(
        id=str(uuid.uuid4()),
        user_id=user_id,
        email=email,
        employee_code=f"{prefix}-{tag}",
        first_name=prefix,
        last_name="Test",
        status="Active",
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    return e


@pytest.fixture()
def auth_client(db_session):
    state = {"user": None, "roles": ["Employee"]}
    orig_emp_roles = emp_mod.get_user_roles
    orig_mw_roles = auth_mw.get_user_roles

    app.dependency_overrides[get_db] = lambda: (yield db_session)
    app.dependency_overrides[get_current_user] = lambda: state["user"]
    emp_mod.get_user_roles = lambda u, d: state["roles"]
    auth_mw.get_user_roles = lambda u, d: state["roles"]

    yield TestClient(app), state

    emp_mod.get_user_roles = orig_emp_roles
    auth_mw.get_user_roles = orig_mw_roles
    app.dependency_overrides.clear()


def test_employee_a_own_document_lifecycle(db_session, auth_client):
    client, state = auth_client
    u_a = _make_user(db_session, "emp_a", "Employee")
    emp_a = _make_emp(db_session, u_a.id, u_a.email, "EMPA")
    state["user"], state["roles"] = u_a, ["Employee"]

    up = client.post(
        f"/api/v1/employees/{emp_a.id}/documents",
        data={"document_type": "Offer Letter", "document_name": "offer.pdf"},
        files={"file": ("offer.pdf", io.BytesIO(b"%PDF-1.4\n%ok"), "application/pdf")},
    )
    assert up.status_code == 200, up.text
    doc_id = up.json()["id"]
    assert len(client.get(f"/api/v1/employees/{emp_a.id}/documents").json()) == 1
    assert client.get(f"/api/v1/employees/{emp_a.id}/documents/{doc_id}/download").status_code == 200
    assert client.delete(f"/api/v1/employees/{emp_a.id}/documents/{doc_id}").status_code == 200


def test_employee_a_cannot_access_employee_b_documents(db_session, auth_client):
    client, state = auth_client
    u_a = _make_user(db_session, "emp_a", "Employee")
    u_b = _make_user(db_session, "emp_b", "Employee")
    _make_emp(db_session, u_a.id, u_a.email, "EMPA")
    emp_b = _make_emp(db_session, u_b.id, u_b.email, "EMPB")

    state["user"], state["roles"] = u_b, ["Employee"]
    up = client.post(
        f"/api/v1/employees/{emp_b.id}/documents",
        data={"document_type": "Offer Letter", "document_name": "b.pdf"},
        files={"file": ("b.pdf", io.BytesIO(b"%PDF-1.4\n%b"), "application/pdf")},
    )
    doc_b = up.json()["id"]

    state["user"], state["roles"] = u_a, ["Employee"]
    assert client.get(f"/api/v1/employees/{emp_b.id}/documents").status_code == 403
    assert client.post(
        f"/api/v1/employees/{emp_b.id}/documents",
        data={"document_type": "Offer Letter", "document_name": "x.pdf"},
        files={"file": ("x.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    ).status_code == 403
    assert client.get(f"/api/v1/employees/{emp_b.id}/documents/{doc_b}/download").status_code == 403
    assert client.delete(f"/api/v1/employees/{emp_b.id}/documents/{doc_b}").status_code == 403


def test_employee_cannot_verify_documents(db_session, auth_client):
    client, state = auth_client
    u_a = _make_user(db_session, "emp_a", "Employee")
    emp_a = _make_emp(db_session, u_a.id, u_a.email, "EMPA")
    state["user"], state["roles"] = u_a, ["Employee"]

    doc_id = client.post(
        f"/api/v1/employees/{emp_a.id}/documents",
        data={"document_type": "Offer Letter", "document_name": "offer.pdf"},
        files={"file": ("offer.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    ).json()["id"]
    assert client.patch(f"/api/v1/employees/{emp_a.id}/documents/{doc_id}/verify", json={"status": "Verified"}).status_code == 403


def test_hr_manager_can_verify_and_reject_with_remarks(db_session, auth_client):
    client, state = auth_client
    u_a = _make_user(db_session, "emp_a", "Employee")
    u_hr = _make_user(db_session, "hr", "HR Manager")
    emp_a = _make_emp(db_session, u_a.id, u_a.email, "EMPA")

    state["user"], state["roles"] = u_a, ["Employee"]
    doc_id = client.post(
        f"/api/v1/employees/{emp_a.id}/documents",
        data={"document_type": "Offer Letter", "document_name": "offer.pdf"},
        files={"file": ("offer.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    ).json()["id"]

    state["user"], state["roles"] = u_hr, ["HR Manager"]
    v = client.patch(f"/api/v1/employees/{emp_a.id}/documents/{doc_id}/verify", json={"status": "Verified", "remarks": "OK"})
    assert v.status_code == 200 and v.json()["is_verified"] is True
    r = client.patch(f"/api/v1/employees/{emp_a.id}/documents/{doc_id}/verify", json={"status": "Rejected", "remarks": "Blurry"})
    assert r.status_code == 200 and r.json()["is_verified"] is False


def test_demo_viewer_confidential_document_restrictions(db_session, auth_client):
    client, state = auth_client
    u_hr = _make_user(db_session, "hr", "HR Manager")
    u_demo = _make_user(db_session, "demo", "DEMO_VIEWER")
    emp_a = _make_emp(db_session, u_hr.id, u_hr.email, "EMPA")

    state["user"], state["roles"] = u_hr, ["HR Manager"]
    pan_id = client.post(
        f"/api/v1/employees/{emp_a.id}/documents",
        data={"document_type": "PAN", "document_name": "pan.pdf"},
        files={"file": ("pan.pdf", io.BytesIO(b"%PDF-1.4\npan"), "application/pdf")},
    ).json()["id"]

    state["user"], state["roles"] = u_demo, ["DEMO_VIEWER"]
    assert client.get(f"/api/v1/employees/{emp_a.id}/documents/{pan_id}/download").status_code == 403
    assert client.post(
        f"/api/v1/employees/{emp_a.id}/documents",
        data={"document_type": "Offer Letter", "document_name": "x.pdf"},
        files={"file": ("x.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    ).status_code == 403
    assert all(d["id"] != pan_id for d in client.get(f"/api/v1/employees/{emp_a.id}/documents").json())


def test_invalid_magic_bytes_and_extension_rejected(db_session, auth_client):
    client, state = auth_client
    u_a = _make_user(db_session, "emp_a", "Employee")
    emp_a = _make_emp(db_session, u_a.id, u_a.email, "EMPA")
    state["user"], state["roles"] = u_a, ["Employee"]

    assert client.post(
        f"/api/v1/employees/{emp_a.id}/documents",
        data={"document_type": "Offer Letter", "document_name": "fake.pdf"},
        files={"file": ("fake.pdf", io.BytesIO(b"NOT_A_PDF"), "application/pdf")},
    ).status_code == 400
    assert client.post(
        f"/api/v1/employees/{emp_a.id}/documents",
        data={"document_type": "Offer Letter", "document_name": "bad.exe"},
        files={"file": ("bad.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    ).status_code == 400


def test_oversized_file_rejected(db_session, auth_client):
    client, state = auth_client
    u_a = _make_user(db_session, "emp_a", "Employee")
    emp_a = _make_emp(db_session, u_a.id, u_a.email, "EMPA")
    state["user"], state["roles"] = u_a, ["Employee"]

    big = b"%PDF-1.4" + (b"0" * (5 * 1024 * 1024 + 10))
    assert client.post(
        f"/api/v1/employees/{emp_a.id}/documents",
        data={"document_type": "Offer Letter", "document_name": "big.pdf"},
        files={"file": ("big.pdf", io.BytesIO(big), "application/pdf")},
    ).status_code == 400


def test_notification_ownership_and_read_all(db_session, auth_client):
    client, state = auth_client
    u_a = _make_user(db_session, "emp_a", "Employee")
    u_b = _make_user(db_session, "emp_b", "Employee")
    u_hr = _make_user(db_session, "hr", "HR Manager")

    state["user"], state["roles"] = u_hr, ["HR Manager"]
    nid = client.post("/api/v1/employees/notifications", json={"user_id": u_a.id, "title": "Notice"}).json()["id"]

    state["user"], state["roles"] = u_b, ["Employee"]
    assert client.get("/api/v1/employees/me/notifications").json() == []
    assert client.patch(f"/api/v1/employees/me/notifications/{nid}/read").status_code == 404
    assert client.post("/api/v1/employees/notifications", json={"user_id": u_a.id, "title": "Spam"}).status_code == 403

    state["user"], state["roles"] = u_a, ["Employee"]
    assert len(client.get("/api/v1/employees/me/notifications").json()) == 1
    assert client.patch("/api/v1/employees/me/notifications/read-all").status_code == 200
    assert client.get("/api/v1/employees/me/notifications?unread_only=true").json() == []
