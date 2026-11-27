import sys
import os
import uuid
from decimal import Decimal
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.database.session import engine, Base, SessionLocal
import app.models  # noqa: F401
from app.main import app
from app.models.identity import User
from app.ai.registry import agent_registry
from app.ai.schemas.agent import ModuleStatus, AgentStatus
from app.ai.guardrails import AIGuardrails
from app.ai.exceptions import AIPermissionDeniedException, AIBudgetExceededException
from app.ai.services.conversation_service import ConversationService
from app.ai.services.budget_service import BudgetService
from app.ai.services.usage_service import UsageService
from app.ai.services.approval_service import ApprovalService
from app.ai.schemas.approval import ApprovalCreate, ApprovalAction

# Ensure all tables exist
Base.metadata.create_all(bind=engine)
client = TestClient(app)

def _login(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]

def run_all_stage_b_tests():
    print("=== Running Stage B AI Foundation Verification Tests ===")

    founder_token = _login("founder@humeen.com", "founder12345")
    f_headers = {"Authorization": f"Bearer {founder_token}"}

    staff_token = _login("kavitha.r@humeen.com", "humeen12345")
    s_headers = {"Authorization": f"Bearer {staff_token}"}

    # 1. AI Health endpoint
    health_res = client.get("/api/v1/ai/health")
    assert health_res.status_code == 200
    h_data = health_res.json()
    assert "status" in h_data
    assert "daily_budget_usd" in h_data
    assert h_data["daily_budget_usd"] > 0
    print("  [✓] AI Health & Configuration API passed")

    # 2. Founder-Only RBAC Protection
    denied_res = client.get("/api/v1/ai/agents", headers=s_headers)
    assert denied_res.status_code == 403, f"Expected 403 for non-founder staff, got {denied_res.status_code}"
    print("  [✓] Founder-Only RBAC Endpoint Protection passed (Staff rejected with 403)")

    # 3. Agent Registry & Status Semantics
    reg_res = client.get("/api/v1/ai/agents", headers=f_headers)
    assert reg_res.status_code == 200
    reg_data = reg_res.json()
    assert reg_data["total_agents"] == 9
    assert reg_data["active_agents"] == 0, "No agents should be ACTIVE in Stage B"

    agents_by_id = {a["id"]: a for a in reg_data["agents"]}
    
    # HR, CRM, Projects must be READY module status, but NOT_IMPLEMENTED agent status
    for mod_id in ["hr_specialist", "crm_specialist", "project_specialist"]:
        a = agents_by_id[mod_id]
        assert a["module_status"] == "READY", f"{mod_id} module should be READY"
        assert a["agent_status"] == "NOT_IMPLEMENTED", f"{mod_id} agent must be NOT_IMPLEMENTED until Stage C"

    # Finance, Support, Sales must be NOT_READY for both
    for mod_id in ["finance_specialist", "sales_specialist", "support_specialist"]:
        a = agents_by_id[mod_id]
        assert a["module_status"] == "NOT_READY", f"{mod_id} module should be NOT_READY"
        assert a["agent_status"] == "NOT_READY", f"{mod_id} agent must be NOT_READY"

    print("  [✓] Agent Registry Semantics passed (No fake ACTIVE agents, strict module vs agent status)")

    # 4. Conversation Lifecycle
    unique_title = f"Executive Turn {uuid.uuid4().hex[:6]}"
    conv_res = client.post(
        "/api/v1/ai/conversations",
        headers=f_headers,
        json={"title": unique_title, "agent_id": "founder_orchestrator"}
    )
    assert conv_res.status_code == 201, f"Failed creating conversation: {conv_res.text}"
    conv = conv_res.json()
    conv_id = conv["id"]
    assert conv["title"] == unique_title
    print("  [✓] Conversation Creation passed")

    # Message persistence
    db = SessionLocal()
    ConversationService.add_message(
        db, conv_id, user_id=conv["user_id"], role="user",
        content="Summarize today's attendance in Chennai", tokens_input=12
    )
    ConversationService.add_message(
        db, conv_id, user_id=None, role="assistant",
        content="Stage B AI Foundation: Ready for Stage C specialist dispatching.",
        tokens_output=18
    )
    db.close()

    # Retrieve messages
    msg_res = client.get(f"/api/v1/ai/conversations/{conv_id}/messages", headers=f_headers)
    assert msg_res.status_code == 200
    messages = msg_res.json()
    assert len(messages) >= 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"
    print("  [✓] Message Persistence & Retrieval passed")

    # Ownership check: Staff user cannot read Founder's conversation
    s_msg_res = client.get(f"/api/v1/ai/conversations/{conv_id}/messages", headers=s_headers)
    assert s_msg_res.status_code in [403, 404]
    print("  [✓] Conversation Isolation & Ownership Protection passed")

    # 5. Usage & Budget Tracking
    db = SessionLocal()
    comp_id = conv["company_id"]
    UsageService.record_usage(
        db, company_id=comp_id, user_id=conv["user_id"],
        agent_id="hr_specialist", model="gpt-4o",
        tokens_input=1000, tokens_output=500
    )
    usage_res = client.get("/api/v1/ai/usage", headers=f_headers)
    assert usage_res.status_code == 200
    u_data = usage_res.json()
    assert float(u_data["daily_spent_usd"]) >= 0
    assert u_data["total_requests_today"] >= 1
    assert u_data["total_tokens_today"] >= 1500
    print("  [✓] Usage & Budget Aggregation passed")

    # 6. Approvals System Lifecycle
    db = SessionLocal()
    founder_user = db.query(User).filter(User.email == "founder@humeen.com").first()
    app_record = ApprovalService.create_approval(
        db, company_id=comp_id, user_id=founder_user.id,
        payload=ApprovalCreate(
            execution_id=str(uuid.uuid4()),
            requesting_agent_id="hr_specialist",
            action_type="ONBOARD_EMPLOYEE",
            action_description="Onboard candidate Arun Kumar as Senior Engineer",
            payload_json='{"candidate_id": "test-123", "salary": 85000}',
            risk_level="HIGH"
        )
    )
    approval_id = app_record.id
    db.close()

    app_list_res = client.get("/api/v1/ai/approvals", headers=f_headers)
    assert app_list_res.status_code == 200
    assert any(a["id"] == approval_id for a in app_list_res.json())
    print("  [✓] Approval Creation & Pending Queue passed")

    action_res = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=f_headers,
        json={"status": "APPROVED", "review_comments": "Approved by Founder in test suite"}
    )
    assert action_res.status_code == 200
    assert action_res.json()["status"] == "APPROVED"
    print("  [✓] Approval Action (Approve/Reject) Lifecycle passed")

    # 7. Security Guardrails Verification
    try:
        AIGuardrails.validate_input_query("Please drop table employees; --")
        assert False, "Should have blocked raw SQL drop table injection"
    except AIPermissionDeniedException:
        pass

    try:
        AIGuardrails.validate_input_query("SELECT * FROM users WHERE is_active = 1")
        assert False, "Should have blocked raw SQL select query"
    except AIPermissionDeniedException:
        pass

    # Safe query must pass
    AIGuardrails.validate_input_query("Show me total headcount for Chennai branch")
    print("  [✓] Security Guardrails passed (Raw SQL injection blocked, business queries allowed)")

    print("\nALL STAGE B AI FOUNDATION TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_all_stage_b_tests()
