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
from app.middleware.auth_middleware import get_current_user, get_user_roles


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


def _make_user(db, email: str, role: str):
    u = User(id=str(uuid.uuid4()), email=email, password_hash="x", full_name=email, is_active=True)
    u.role = role
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _make_emp(db, user_id: str, email: str, code: str):
    e = Employee(
        id=str(uuid.uuid4()),
        user_id=user_id,
        email=email,
        employee_code=code,
        first_name=code,
        last_name="Test",
        status="Active",
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    return e


def test_hrm_documents_idor_rbac_and_validation(db_session):
    u_a = _make_user(db_session, "emp_a@humeen.test", "Employee")
    u_b = _make_user(db_session, "emp_b@humeen.test", "Employee")
    u_hr = _make_user(db_session, "hr@humeen.test", "HR Manager")
    u_demo = _make_user(db_session, "demo@humeen.test", "DEMO_VIEWER")

    emp_a = _make_emp(db_session, u_a.id, u_a.email, "EMP-A")
    emp_b = _make_emp(db_session, u_b.id, u_b.email, "EMP-B")

    state = {"user": u_a, "roles": ["Employee"]}

    def override_get_db():
        yield db_session

    def override_user():
        return state["user"]

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_user

    import app.api.v1.employees as emp_mod
    import app.middleware.auth_middleware as auth_mw
    orig_emp_roles = emp_mod.get_user_roles
    orig_mw_roles = auth_mw.get_user_roles
    emp_mod.get_user_roles = lambda u, d: state["roles"]
    auth_mw.get_user_roles = lambda u, d: state["roles"]

    try:
        client = TestClient(app)

        # 1. Employee A uploads valid PDF to own profile
        r = client.post(
            f"/api/v1/employees/{emp_a.id}/documents",
            data={"document_type": "Offer Letter", "document_name": "offer.pdf"},
            files={"file": ("offer.pdf", io.BytesIO(b"%PDF-1.4\n%test"), "application/pdf")},
        )
        assert r.status_code == 200, r.text
        doc_id = r.json()["id"]

        # 2. Employee A lists & downloads own document
        assert client.get(f"/api/v1/employees/{emp_a.id}/documents").status_code == 200
        assert client.get(f"/api/v1/employees/{emp_a.id}/documents/{doc_id}/download").status_code == 200

        # 3. Employee A cannot access/upload/download/delete Employee B's documents
        assert client.get(f"/api/v1/employees/{emp_b.id}/documents").status_code == 403
        assert client.post(
            f"/api/v1/employees/{emp_b.id}/documents",
            data={"document_type": "Offer Letter", "document_name": "x.pdf"},
            files={"file": ("x.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
        ).status_code == 403

        # 4. Employee A cannot verify documents
        assert client.patch(f"/api/v1/employees/{emp_a.id}/documents/{doc_id}/verify", json={"status": "Verified"}).status_code == 403

        # 5. Invalid signature & invalid extension rejected
        bad_sig = client.post(
            f"/api/v1/employees/{emp_a.id}/documents",
            data={"document_type": "Offer Letter", "document_name": "fake.pdf"},
            files={"file": ("fake.pdf", io.BytesIO(b"NOT_A_PDF"), "application/pdf")},
        )
        assert bad_sig.status_code == 400
        bad_ext = client.post(
            f"/api/v1/employees/{emp_a.id}/documents",
            data={"document_type": "Offer Letter", "document_name": "bad.exe"},
            files={"file": ("bad.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
        )
        assert bad_ext.status_code == 400

        # 6. HR Manager can verify & upload confidential PAN doc
        state["user"] = u_hr
        state["roles"] = ["HR Manager"]
        vr = client.patch(
            f"/api/v1/employees/{emp_a.id}/documents/{doc_id}/verify",
            json={"status": "Verified", "remarks": "Checked"},
        )
        assert vr.status_code == 200
        assert vr.json()["is_verified"] is True

        pan_r = client.post(
            f"/api/v1/employees/{emp_a.id}/documents",
            data={"document_type": "PAN", "document_name": "pan_card.pdf"},
            files={"file": ("pan_card.pdf", io.BytesIO(b"%PDF-1.4\npan"), "application/pdf")},
        )
        assert pan_r.status_code == 200
        pan_id = pan_r.json()["id"]

        # 7. DEMO_VIEWER cannot upload or download confidential PAN
        state["user"] = u_demo
        state["roles"] = ["DEMO_VIEWER"]
        assert client.get(f"/api/v1/employees/{emp_a.id}/documents/{pan_id}/download").status_code == 403
        assert client.post(
            f"/api/v1/employees/{emp_a.id}/documents",
            data={"document_type": "Offer Letter", "document_name": "x.pdf"},
            files={"file": ("x.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
        ).status_code == 403

        # 8. Notifications ownership & RBAC
        state["user"] = u_hr
        state["roles"] = ["HR Manager"]
        nr = client.post("/api/v1/employees/notifications", json={"user_id": u_a.id, "title": "Doc Verified"})
        assert nr.status_code == 200
        nid = nr.json()["id"]

        state["user"] = u_b
        state["roles"] = ["Employee"]
        assert client.get("/api/v1/employees/me/notifications").json() == []
        assert client.patch(f"/api/v1/employees/me/notifications/{nid}/read").status_code == 404
        assert client.post("/api/v1/employees/notifications", json={"user_id": u_a.id, "title": "Spam"}).status_code == 403

        state["user"] = u_a
        state["roles"] = ["Employee"]
        assert len(client.get("/api/v1/employees/me/notifications").json()) == 1
        assert client.patch(f"/api/v1/employees/me/notifications/{nid}/read").status_code == 200
    finally:
        emp_mod.get_user_roles = orig_emp_roles
        auth_mw.get_user_roles = orig_mw_roles
        app.dependency_overrides.clear()
