"""Automated MySQL tests for Company Announcements & Private Employee Channels."""
import io
import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.session import SessionLocal
from app.models.core import Branch
from app.models.identity import User, Role, UserRole
from app.core.security import get_password_hash, create_access_token


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def comm_env():
    db_session = SessionLocal()
    branch = db_session.query(Branch).first()

    def _mk(email: str, role_name: str):
        u = db_session.query(User).filter(User.email == email).first()
            if not u:
                u = User(
                    id=str(uuid.uuid4()),
                    email=email,
                    password_hash=get_password_hash("TestPass123!"),
                    is_active=True,
                    default_branch_id=branch.id if branch else None,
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

            u_founder, h_founder = _mk("qa.comm.founder@example.com", "Founder")
            u_hr, h_hr = _mk("qa.comm.hr@example.com", "HR Manager")
            u_emp_a, h_emp_a = _mk("qa.comm.emp.a@example.com", "Employee")
            u_emp_b, h_emp_b = _mk("qa.comm.emp.b@example.com", "Employee")
            u_emp_c, h_emp_c = _mk("qa.comm.emp.c@example.com", "Employee")
            u_client, h_client = _mk("qa.comm.client@example.com", "Client")
            db_session.commit()
            return {
            "founder": (u_founder, h_founder),
            "hr": (u_hr, h_hr),
            "emp_a": (u_emp_a, h_emp_a),
            "emp_b": (u_emp_b, h_emp_b),
            "emp_c": (u_emp_c, h_emp_c),
            "client": (u_client, h_client),
            }
    finally:
        db_session.close()


def test_announcements_rbac_and_all_employee_notifications(client, comm_env):
    _, h_founder = comm_env["founder"]
    _, h_emp_a = comm_env["emp_a"]
    _, h_client = comm_env["client"]

    # Employee cannot publish
    res_emp = client.post(
        "/api/v1/communication/announcements",
        data={"title": "Emp Try", "content": "Nope", "channel_id": "ch-general"},
        headers=h_emp_a,
    )
    assert res_emp.status_code == 403

    # Founder publishes with valid PNG
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    res_pub = client.post(
        "/api/v1/communication/announcements",
        data={"title": "Q4 Townhall", "content": "All hands!", "channel_id": "ch-general"},
        files={"image": ("banner.png", io.BytesIO(png_bytes), "image/png")},
        headers=h_founder,
    )
    assert res_pub.status_code == 201
    ann_id = res_pub.json()["id"]
    assert res_pub.json()["notified_employees"] >= 5

    # Employee A sees announcement and can comment
    feed = client.get("/api/v1/communication/announcements", headers=h_emp_a)
    assert feed.status_code == 200
    assert any(a["id"] == ann_id for a in feed.json()["items"])

    cmt = client.post(
        f"/api/v1/communication/announcements/{ann_id}/comments",
        json={"content": "Excited!"},
        headers=h_emp_a,
    )
    assert cmt.status_code == 201

    # Client cannot access announcements or comments
    assert client.get("/api/v1/communication/announcements", headers=h_client).status_code == 403
    assert client.get(f"/api/v1/communication/announcements/{ann_id}/image", headers=h_client).status_code == 403


def test_private_channel_strict_isolation_no_higher_role_bypass(client, comm_env):
    u_emp_a, h_emp_a = comm_env["emp_a"]
    u_emp_b, h_emp_b = comm_env["emp_b"]
    _, h_emp_c = comm_env["emp_c"]
    _, h_founder = comm_env["founder"]
    _, h_hr = comm_env["hr"]
    u_client, _ = comm_env["client"]

    # Employee A creates private channel
    ch_res = client.post(
        "/api/v1/communication/private-channels",
        json={"name": "Design Team Discussion", "description": "Private UI chat"},
        headers=h_emp_a,
    )
    assert ch_res.status_code == 201
    ch_id = ch_res.json()["id"]

    # Founder, HR Manager, and Employee C CANNOT see it (404)
    assert client.get(f"/api/v1/communication/private-channels/{ch_id}", headers=h_founder).status_code == 404
    assert client.get(f"/api/v1/communication/private-channels/{ch_id}", headers=h_hr).status_code == 404
    assert client.get(f"/api/v1/communication/private-channels/{ch_id}", headers=h_emp_c).status_code == 404

    # Client cannot be added (422)
    assert client.post(
        f"/api/v1/communication/private-channels/{ch_id}/members",
        json={"user_id": u_client.id},
        headers=h_emp_a,
    ).status_code == 422

    # Employee A adds Employee B
    add_res = client.post(
        f"/api/v1/communication/private-channels/{ch_id}/members",
        json={"user_id": u_emp_b.id},
        headers=h_emp_a,
    )
    assert add_res.status_code == 200

    # Employee B sends text message
    msg_res = client.post(
        f"/api/v1/communication/private-channels/{ch_id}/messages",
        data={"content": "Hello Design Team!"},
        headers=h_emp_b,
    )
    assert msg_res.status_code == 201

    # Employee A removes Employee B -> Employee B immediately loses access (404)
    rem_res = client.delete(
        f"/api/v1/communication/private-channels/{ch_id}/members/{u_emp_b.id}",
        headers=h_emp_a,
    )
    assert rem_res.status_code == 200
    assert client.get(f"/api/v1/communication/private-channels/{ch_id}/messages", headers=h_emp_b).status_code == 404

    # Owner deletes channel -> unavailable to all
    del_res = client.delete(f"/api/v1/communication/private-channels/{ch_id}", headers=h_emp_a)
    assert del_res.status_code == 200
    assert client.get(f"/api/v1/communication/private-channels/{ch_id}", headers=h_emp_a).status_code == 404
