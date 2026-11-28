import uuid
import json
from decimal import Decimal
from datetime import datetime, timezone, timedelta
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database.session import SessionLocal
from app.models.core import Company, Branch
from app.models.identity import User, Role, UserRole, AuditLog
from app.models.crm import Deal
from app.models.ai import AIApproval, AIAgentExecution
from app.ai.services.approval_service import ApprovalService

client = TestClient(app)


def _login(email: str, password: str = "founder12345") -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def auth_tokens():
    """Fixture providing tokens for Founder, HR Manager, and Employee."""
    founder_tok = _login("founder@humeen.com", "founder12345")
    hr_tok = _login("priya.d@humeen.com", "humeen12345")
    emp_tok = _login("kavitha.r@humeen.com", "humeen12345")
    return {
        "founder": founder_tok,
        "hr": hr_tok,
        "employee": emp_tok,
    }


def test_approval_security_self_approval_rejection_and_403(auth_tokens):
    """
    SECURITY REQUIREMENT 1: Self-Approval Prevention
    When a Founder requests an AI action in their own session, they CANNOT approve it.
    System must strictly return HTTP 403 Forbidden with 'Self-approval violation'.
    """
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        tag = uuid.uuid4().hex[:6]
        deal_title = f"Self-Deal {tag}"

        parent_exec = AIAgentExecution(
            id=str(uuid.uuid4()),
            user_id=founder.id,
            agent_id="crm_specialist",
            status="WAITING_APPROVAL",
            instruction=f"Founder requests deal '{deal_title}'",
            started_at=datetime.now(timezone.utc),
        )
        db.add(parent_exec)
        db.flush()

        app_record = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=parent_exec.id,
            requesting_agent_id="crm_specialist",
            requesting_user_id=founder.id,
            action_type="create_deal",
            action_description=f"Founder requests deal '{deal_title}'",
            payload={
                "tool_name": "create_deal",
                "args": {"title": deal_title, "value": 50000.0, "branch_id": chn.id},
            },
            risk_level="HIGH",
        )
        approval_id = app_record.id
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {auth_tokens['founder']}"}
    res = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=headers,
        json={"status": "APPROVED", "review_comments": "Founder approving self"},
    )
    assert res.status_code == 403
    err_body = res.json()
    assert "Self-approval violation" in err_body["detail"]
    assert "Requester cannot approve their own AI action request" in err_body["detail"]

    # Verify status in DB remains PENDING
    db = SessionLocal()
    try:
        check_app = db.query(AIApproval).filter(AIApproval.id == approval_id).first()
        assert check_app.status == "PENDING"
        assert check_app.reviewed_by is None
    finally:
        db.close()


def test_approval_security_cross_user_valid_approval_and_execution(auth_tokens):
    """
    SECURITY REQUIREMENT 2: Valid Cross-User Approval & Execution
    When an action is initiated by HR Manager (priya.d@humeen.com),
    an authorized Founder can approve it.
    System must transition PENDING -> APPROVED -> EXECUTING -> EXECUTED,
    execute the allowlisted tool payload, and write proper audit logs.
    """
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()

        tag = uuid.uuid4().hex[:6]
        deal_title = f"Cross-Approval Deal {tag}"

        parent_exec = AIAgentExecution(
            id=str(uuid.uuid4()),
            user_id=hr_user.id,
            agent_id="crm_specialist",
            status="WAITING_APPROVAL",
            instruction=f"HR creates deal '{deal_title}'",
            started_at=datetime.now(timezone.utc),
        )
        db.add(parent_exec)
        db.flush()

        app_record = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=parent_exec.id,
            requesting_agent_id="crm_specialist",
            requesting_user_id=hr_user.id,
            action_type="create_deal",
            action_description=f"HR creates deal '{deal_title}'",
            payload={
                "tool_name": "create_deal",
                "args": {"title": deal_title, "value": 75000.0, "branch_id": chn.id},
            },
            risk_level="HIGH",
        )
        approval_id = app_record.id
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {auth_tokens['founder']}"}
    res = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=headers,
        json={"status": "APPROVED", "review_comments": "Verified and approved by Founder"},
    )
    assert res.status_code == 200, res.text
    resp_data = res.json()
    assert resp_data["status"] == "EXECUTED"
    assert resp_data["reviewed_by"] is not None

    # Verify Deal was created in DB
    db = SessionLocal()
    try:
        deal = db.query(Deal).filter(Deal.title == deal_title).first()
        assert deal is not None
        assert deal.value == Decimal("75000.0")

        # Verify Audit Logs were created
        audits = db.query(AuditLog).filter(AuditLog.entity_id == approval_id).all()
        actions = [a.action for a in audits]
        assert "AI_APPROVAL_APPROVED" in actions
        assert "AI_APPROVAL_EXECUTING" in actions
    finally:
        db.close()


def test_approval_security_unauthorized_roles_blocked_with_403(auth_tokens):
    """
    SECURITY REQUIREMENT 3: RBAC Enforcement
    Only Founders / Super Admins can list or approve AI actions.
    Employees and Department Managers must be blocked with HTTP 403.
    """
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        tag = uuid.uuid4().hex[:6]
        parent_exec = AIAgentExecution(
            id=str(uuid.uuid4()),
            user_id=founder.id,
            agent_id="crm_specialist",
            status="WAITING_APPROVAL",
            instruction=f"Check RBAC {tag}",
            started_at=datetime.now(timezone.utc),
        )
        db.add(parent_exec)
        db.flush()

        app_record = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=parent_exec.id,
            requesting_agent_id="crm_specialist",
            requesting_user_id=founder.id,
            action_type="create_deal",
            action_description=f"Check RBAC {tag}",
            payload={"tool_name": "create_deal", "args": {"title": f"RBAC Deal {tag}", "branch_id": chn.id}},
            risk_level="HIGH",
        )
        approval_id = app_record.id
    finally:
        db.close()

    # 1. Employee tries to list approvals -> 403
    emp_headers = {"Authorization": f"Bearer {auth_tokens['employee']}"}
    res_list = client.get("/api/v1/ai/approvals", headers=emp_headers)
    assert res_list.status_code == 403

    # 2. Employee tries to approve -> 403
    res_emp = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=emp_headers,
        json={"status": "APPROVED", "review_comments": "Hacked approval"},
    )
    assert res_emp.status_code == 403

    # 3. HR Manager tries to approve -> 403 (Not in FOUNDER_ROLES)
    hr_headers = {"Authorization": f"Bearer {auth_tokens['hr']}"}
    res_hr = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=hr_headers,
        json={"status": "APPROVED", "review_comments": "HR approving"},
    )
    assert res_hr.status_code == 403
    detail_msg = res_hr.json()["detail"]
    assert "Requires one of roles" in detail_msg or "Only authorized Founders or Super Admins" in detail_msg


def test_approval_security_replay_and_duplicate_execution_prevention(auth_tokens):
    """
    SECURITY REQUIREMENT 4: Replay & Duplicate Prevention
    Once an approval is processed (APPROVED/EXECUTED or REJECTED),
    subsequent action attempts must strictly fail with HTTP 400.
    """
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()

        tag = uuid.uuid4().hex[:6]
        parent_exec = AIAgentExecution(
            id=str(uuid.uuid4()),
            user_id=hr_user.id,
            agent_id="crm_specialist",
            status="WAITING_APPROVAL",
            instruction=f"Reject test {tag}",
            started_at=datetime.now(timezone.utc),
        )
        db.add(parent_exec)
        db.flush()

        app_record = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=parent_exec.id,
            requesting_agent_id="crm_specialist",
            requesting_user_id=hr_user.id,
            action_type="create_deal",
            action_description=f"Reject test {tag}",
            payload={"tool_name": "create_deal", "args": {"title": f"Reject Deal {tag}"}},
            risk_level="HIGH",
        )
        approval_id = app_record.id
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {auth_tokens['founder']}"}

    # 1. First review: REJECTED -> Succeeds (HTTP 200)
    res_rej = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=headers,
        json={"status": "REJECTED", "review_comments": "Scope not justified"},
    )
    assert res_rej.status_code == 200
    assert res_rej.json()["status"] == "REJECTED"

    # 2. Second review on REJECTED -> 400 Bad Request
    res_replay = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=headers,
        json={"status": "APPROVED", "review_comments": "Attempting replay"},
    )
    assert res_replay.status_code == 400
    assert "already REJECTED and cannot be re-processed" in res_replay.json()["detail"]


def test_approval_security_requester_identity_immutability(auth_tokens):
    """
    SECURITY REQUIREMENT 5: Immutability of Requester Identity and Payload
    - Requester identity and payload cannot be altered via any API call.
    - Sending malicious parameters in payload does NOT mutate the DB record.
    - No PUT or PATCH endpoint exists on /api/v1/ai/approvals.
    """
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()
        founder_id = founder.id
        hr_user_id = hr_user.id

        tag = uuid.uuid4().hex[:6]
        parent_exec = AIAgentExecution(
            id=str(uuid.uuid4()),
            user_id=founder_id,
            agent_id="crm_specialist",
            status="WAITING_APPROVAL",
            instruction=f"Immutability check {tag}",
            started_at=datetime.now(timezone.utc),
        )
        db.add(parent_exec)
        db.flush()

        app_record = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=parent_exec.id,
            requesting_agent_id="crm_specialist",
            requesting_user_id=founder_id,
            action_type="create_deal",
            action_description=f"Immutability check {tag}",
            payload={"tool_name": "create_deal", "args": {"title": f"Immutable Deal {tag}"}},
            risk_level="HIGH",
        )
        approval_id = app_record.id
    finally:
        db.close()

    headers = {"Authorization": f"Bearer {auth_tokens['founder']}"}

    # 1. Verify PUT /api/v1/ai/approvals/{approval_id} does not exist (405 Method Not Allowed)
    res_put = client.put(
        f"/api/v1/ai/approvals/{approval_id}",
        headers=headers,
        json={"requesting_user_id": hr_user_id},
    )
    assert res_put.status_code in (404, 405)

    # 2. Verify PATCH /api/v1/ai/approvals/{approval_id} does not exist (404 or 405)
    res_patch = client.patch(
        f"/api/v1/ai/approvals/{approval_id}",
        headers=headers,
        json={"requesting_user_id": hr_user_id},
    )
    assert res_patch.status_code in (404, 405)

    # 3. Attempting to bypass self-approval by injecting 'requesting_user_id' in action payload
    res_bypass = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=headers,
        json={
            "status": "APPROVED",
            "review_comments": "Bypass attempt",
            "requesting_user_id": hr_user_id,  # Injection attempt
        },
    )
    # Must STILL fail with 403 because requesting_user_id is read from the persisted DB row!
    assert res_bypass.status_code == 403
    assert "Self-approval violation" in res_bypass.json()["detail"]

    # Verify that requesting_user_id in DB was NOT modified
    db = SessionLocal()
    try:
        app_after = db.query(AIApproval).filter(AIApproval.id == approval_id).first()
        assert app_after.requesting_user_id == founder_id
    finally:
        db.close()
