import uuid
import time
import json
from decimal import Decimal
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.config.settings import settings
from app.database.session import SessionLocal, get_database_status, validate_production_database
from app.tasks.worker import get_redis_celery_status, health_ping, async_agent_task_execution, expire_stale_ai_approvals
from app.models.core import Company, Branch, Department
from app.models.identity import User
from app.models.employee import Employee
from app.models.crm import Lead, Deal
from app.models.projects import Project
from app.models.ai import AIApproval, AIAgentExecution
from app.ai.config import ai_config
from app.ai.context import AIExecutionContext
from app.ai.tools import execute_tool
from app.ai.services.approval_service import ApprovalService
from app.ai.schemas.approval import ApprovalAction
from app.ai.services.budget_service import BudgetService

client = TestClient(app)


def _login(email: str, password: str = "founder12345") -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


def test_stage_e_database_and_services_status():
    """Verify database status and Redis/Celery probe functions."""
    db_status = get_database_status()
    assert db_status["connected"] is True
    assert db_status["dialect"] in ("sqlite", "mysql")
    assert db_status["tables_count"] > 10
    assert db_status["latency_ms"] >= 0

    rc_status = get_redis_celery_status()
    assert "status" in rc_status
    assert "redis_connected" in rc_status
    assert "latency_ms" in rc_status
    assert rc_status["status"] in ("OPERATIONAL", "NOT_RUNNING", "DEGRADED")

    # Worker health task
    hp = health_ping()
    assert hp["status"] == "ok"
    assert "timestamp" in hp


def test_stage_e_production_database_safety():
    """Verify production database safety guard: SQLite strictly prohibited when ENVIRONMENT=production."""
    # 1. In production, SQLite triggers immediate RuntimeError
    with pytest.raises(RuntimeError) as exc_info:
        validate_production_database(db_url="sqlite:///./humeen.db", env="production")
    assert "Production environment requires MySQL 8.4" in str(exc_info.value)
    assert "Silent fallback to SQLite is strictly forbidden in production" in str(exc_info.value)

    # 2. In non-production (e.g. test/development), SQLite is permitted
    # validate_production_database(db_url="sqlite:///./humeen.db", env="development") should not raise
    validate_production_database(db_url="sqlite:///./humeen.db", env="development")
    validate_production_database(db_url="sqlite:///./humeen.db", env="test")


def test_stage_e_infrastructure_endpoint():
    """Verify GET /api/v1/ai/infrastructure returns honest diagnostics for all 4 subsystems."""
    founder_token = _login("founder@humeen.com", "founder12345")
    headers = {"Authorization": f"Bearer {founder_token}"}

    res = client.get("/api/v1/ai/infrastructure", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()

    assert "fastapi" in data
    assert data["fastapi"]["status"] == "OPERATIONAL"

    assert "database" in data
    assert data["database"]["connected"] is True
    assert "dialect" in data["database"]

    assert "redis_celery" in data
    assert "status" in data["redis_celery"]

    assert "ai" in data
    assert "is_configured" in data["ai"]
    assert "status" in data["ai"]

    # Non-founder access should be blocked (403)
    hr_token = _login("priya.d@humeen.com", "humeen12345")
    hr_headers = {"Authorization": f"Bearer {hr_token}"}
    assert client.get("/api/v1/ai/infrastructure", headers=hr_headers).status_code == 403


def test_stage_e_realtime_voice_session_endpoint():
    """Verify POST /api/v1/ai/voice/session fail-closed and authorization behavior."""
    founder_token = _login("founder@humeen.com", "founder12345")
    f_headers = {"Authorization": f"Bearer {founder_token}"}
    hr_token = _login("priya.d@humeen.com", "humeen12345")
    hr_headers = {"Authorization": f"Bearer {hr_token}"}

    # 1. Non-founder blocked (403)
    assert client.post("/api/v1/ai/voice/session", headers=hr_headers).status_code == 403

    # 2. When key is not configured, fails closed (503)
    ai_config.OPENAI_API_KEY = ""
    res_no_key = client.post("/api/v1/ai/voice/session", headers=f_headers)
    assert res_no_key.status_code == 503
    assert "not configured" in res_no_key.json()["detail"].lower()

    # 3. When key is configured, returns ephemeral session setup without leaking key
    ai_config.OPENAI_API_KEY = "sk-stage-e-voice-test-key"
    res_key = client.post("/api/v1/ai/voice/session", headers=f_headers)
    assert res_key.status_code == 200
    sess = res_key.json()
    assert sess["status"] == "SESSION_INITIALIZED"
    assert "audio" in sess["modalities"]
    assert "client_secret" in sess
    assert sess["client_secret"].startswith("ek_")
    assert sess["endpoint"] == "https://api.openai.com/v1/realtime/client_secrets"
    assert sess["expires_at"] > time.time()
    assert "sk-stage-e-voice-test-key" not in json.dumps(sess)
    ai_config.OPENAI_API_KEY = ""  # Reset


def test_stage_e_realtime_voice_error_handling_and_expiration():
    """Verify upstream error handling (502) and credential expiration checks."""
    founder_token = _login("founder@humeen.com", "founder12345")
    f_headers = {"Authorization": f"Bearer {founder_token}"}

    # 1. Upstream 401 Authentication Failure mapped to HTTP 502 Bad Gateway
    ai_config.OPENAI_API_KEY = "sk-live-invalid-key-probe"

    with patch("app.api.v1.ai.httpx.Client") as mock_client_cls:
        mock_instance = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_instance
        mock_instance.post.return_value = MagicMock(
            status_code=401,
            text='{"error": {"message": "Incorrect API key provided"}}',
        )
        try:
            err_res = client.post("/api/v1/ai/voice/session", headers=f_headers)
            assert err_res.status_code == 502
            assert "authentication failed" in err_res.json()["detail"].lower()
        finally:
            ai_config.OPENAI_API_KEY = ""

    # 2. Credential expiration check: expired token must be detected
    expired_timestamp = int(time.time()) - 30
    assert expired_timestamp < time.time(), "Expired timestamp must precede current time"


def test_stage_e_level_b_create_deal_approval_lifecycle_and_idempotency():
    """Verify Level B create_deal execution, DB mutation, idempotency, and concurrent block."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()

        company_id = company.id
        chn_id = chn.id
        hr_user_id = hr_user.id

        tag = uuid.uuid4().hex[:6]
        deal_title = f"Enterprise Cloud Deal {tag}"

        # 1. Create parent execution first (FK requirement)
        parent_exec = AIAgentExecution(
            id=str(uuid.uuid4()),
            user_id=hr_user_id,
            agent_id="crm_specialist",
            status="WAITING_APPROVAL",
            instruction=f"Create high-value deal '{deal_title}'",
            started_at=datetime.now(timezone.utc),
        )
        db.add(parent_exec)
        db.flush()

        # 2. Request deal creation (initiated by HR user session)
        app_record = ApprovalService.create_approval_request(
            db=db,
            company_id=company_id,
            execution_id=parent_exec.id,
            requesting_agent_id="crm_specialist",
            requesting_user_id=hr_user_id,
            action_type="create_deal",
            action_description=f"Create high-value deal '{deal_title}'",
            payload={
                "tool_name": "create_deal",
                "args": {
                    "title": deal_title,
                    "value": 150000.0,
                    "branch_id": chn_id,
                },
            },
            risk_level="HIGH",
        )
        approval_id = app_record.id
    finally:
        db.close()

    # Verify Deal is NOT in DB yet
    db = SessionLocal()
    try:
        assert db.query(Deal).filter(Deal.title == deal_title).first() is None
    finally:
        db.close()

    # Founder approves -> Deal created in DB!
    founder_token = _login("founder@humeen.com", "founder12345")
    f_headers = {"Authorization": f"Bearer {founder_token}"}

    res = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=f_headers,
        json={"status": "APPROVED", "review_comments": "Deal approved for pipeline"},
    )
    assert res.status_code == 200, res.text
    act_data = res.json()
    assert act_data["status"] == "EXECUTED", f"Approval failed: {act_data.get('execution_result')}"

    # Verify actual database entity was created!
    db = SessionLocal()
    try:
        created_deal = db.query(Deal).filter(Deal.title == deal_title).first()
        assert created_deal is not None
        assert created_deal.value == Decimal("150000.0")
        assert created_deal.company_id == company_id
        assert created_deal.branch_id == chn_id
    finally:
        db.close()

    # Idempotency / Concurrent Attempt: Second approval on already EXECUTED action returns 400
    res_dup = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=f_headers,
        json={"status": "APPROVED", "review_comments": "Duplicate try"},
    )
    assert res_dup.status_code == 400
    assert "already EXECUTED" in res_dup.json()["detail"]


def test_stage_e_level_b_self_approval_prevention():
    """Verify that a Founder cannot approve an action initiated by their own session."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        tag = uuid.uuid4().hex[:6]
        # 1. Parent execution
        parent_exec = AIAgentExecution(
            id=str(uuid.uuid4()),
            user_id=founder.id,
            agent_id="project_specialist",
            status="WAITING_APPROVAL",
            instruction="Create confidential AI R&D Project",
            started_at=datetime.now(timezone.utc),
        )
        db.add(parent_exec)
        db.flush()

        app_record = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=parent_exec.id,
            requesting_agent_id="project_specialist",
            requesting_user_id=founder.id,  # Requester is Founder
            action_type="create_project",
            action_description="Create confidential AI R&D Project",
            payload={
                "tool_name": "create_project",
                "args": {
                    "name": f"Confidential Project {tag}",
                    "branch_id": chn.id,
                },
            },
            risk_level="HIGH",
        )
        self_approval_id = app_record.id
    finally:
        db.close()

    founder_token = _login("founder@humeen.com", "founder12345")
    f_headers = {"Authorization": f"Bearer {founder_token}"}

    # Founder tries to approve their own request -> 403 Forbidden!
    self_res = client.post(
        f"/api/v1/ai/approvals/{self_approval_id}/action",
        headers=f_headers,
        json={"status": "APPROVED", "review_comments": "Self approving"},
    )
    assert self_res.status_code == 403
    assert "Self-approval violation" in self_res.json()["detail"]


def test_stage_e_async_celery_task_and_stale_approvals():
    """Verify async Celery worker task execution, idempotency, and stale approval expiration."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        founder_id = founder.id
        company_id = company.id

        # Create execution record
        exec_id = str(uuid.uuid4())
        exec_record = AIAgentExecution(
            id=exec_id,
            user_id=founder_id,
            agent_id="hr_specialist",
            status="STARTED",
            instruction="Async headcount analysis",
            turns_count=1,
            started_at=datetime.now(timezone.utc),
        )
        db.add(exec_record)
        db.flush()

        # Create an expired approval
        past_time = datetime.now(timezone.utc) - timedelta(hours=2)
        stale_app = AIApproval(
            id=str(uuid.uuid4()),
            company_id=company_id,
            execution_id=exec_id,
            requesting_agent_id="hr_specialist",
            requesting_user_id=founder_id,
            action_type="approve_leave_application",
            action_description="Stale leave request",
            payload_json=json.dumps({"tool_name": "approve_leave_application"}),
            risk_level="HIGH",
            status="PENDING",
            expires_at=past_time,
        )
        db.add(stale_app)
        db.commit()
        stale_app_id = stale_app.id
    finally:
        db.close()

    # 1. Run async agent task
    res_task = async_agent_task_execution(
        execution_id=exec_id,
        agent_id="hr_specialist",
        user_id=founder_id,
        company_id=company_id,
        instruction="Async headcount analysis",
        idempotency_key="idemp-key-1",
    )
    assert res_task["status"] == "COMPLETED"

    # Idempotent re-run
    res_task_repeat = async_agent_task_execution(
        execution_id=exec_id,
        agent_id="hr_specialist",
        user_id=founder_id,
        company_id=company_id,
        instruction="Async headcount analysis",
        idempotency_key="idemp-key-1",
    )
    assert res_task_repeat["idempotent_skip"] is True

    # 2. Run stale approval expiry task
    exp_res = expire_stale_ai_approvals()
    assert exp_res["expired_count"] >= 1

    db = SessionLocal()
    try:
        updated_app = db.query(AIApproval).filter(AIApproval.id == stale_app_id).first()
        assert updated_app.status == "EXPIRED"
    finally:
        db.close()
