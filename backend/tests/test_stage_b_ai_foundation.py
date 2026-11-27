import sys
import os
import uuid
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.database.session import engine, Base, SessionLocal
import app.models  # noqa: F401
from app.main import app
from app.models.identity import User
from app.models.ai import AIAgentExecution
from app.ai.config import ai_config
from app.ai.guardrails import AIGuardrails
from app.ai.exceptions import AIPermissionDeniedException
from app.ai.services.conversation_service import ConversationService
from app.ai.services.usage_service import UsageService
from app.ai.services.approval_service import ApprovalService
from app.ai.schemas.approval import ApprovalCreate

Base.metadata.create_all(bind=engine)
client = TestClient(app)


def _login(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


def run_all_stage_b_tests():
    print("=== Running Stage B AI Foundation Verification Tests ===")

    # Ensure zero-key disabled state for Stage B readiness baseline
    orig_enabled = ai_config.OPENAI_ENABLED
    orig_key = ai_config.OPENAI_API_KEY
    ai_config.OPENAI_ENABLED = False
    ai_config.OPENAI_API_KEY = None

    try:
        founder_token = _login("founder@humeen.com", "founder12345")
        f_headers = {"Authorization": f"Bearer {founder_token}"}

        staff_token = _login("kavitha.r@humeen.com", "humeen12345")
        s_headers = {"Authorization": f"Bearer {staff_token}"}

        # 1. AI Health endpoint
        health_res = client.get("/api/v1/ai/health")
        assert health_res.status_code == 200
        h_data = health_res.json()
        assert h_data["status"] == "AI_DISABLED"
        assert h_data["daily_budget_usd"] > 0
        print("  [✓] AI Health & Configuration API passed")

        # 2. Founder-Only RBAC Protection
        denied_res = client.get("/api/v1/ai/agents", headers=s_headers)
        assert denied_res.status_code == 403, f"Expected 403 for non-founder staff, got {denied_res.status_code}"
        print("  [✓] Founder-Only RBAC Endpoint Protection passed (Staff rejected with 403)")

        # 3. Strict Agent Registry & Status Semantics (0 ACTIVE when unconfigured/disabled)
        reg_res = client.get("/api/v1/ai/agents", headers=f_headers)
        assert reg_res.status_code == 200
        reg_data = reg_res.json()
        assert reg_data["total_agents"] == 9
        assert reg_data["active_agents"] == 0, f"Expected strictly 0 active agents when disabled, got {reg_data['active_agents']}"

        agents_by_id = {a["id"]: a for a in reg_data["agents"]}
        for mod_id in ["founder_orchestrator", "hr_specialist", "crm_specialist", "project_specialist"]:
            a = agents_by_id[mod_id]
            assert a["module_status"] == "READY"
            assert a["agent_status"] == "DISABLED"

        for mod_id in ["finance_specialist", "sales_specialist", "support_specialist", "document_specialist", "automation_specialist"]:
            a = agents_by_id[mod_id]
            assert a["module_status"] == "NOT_READY"
            assert a["agent_status"] == "NOT_READY"
        print("  [✓] Strict Agent Registry Semantics passed (0 ACTIVE without operational config)")

        # 4. Conversation Lifecycle
        unique_title = f"Executive Turn {uuid.uuid4().hex[:6]}"
        conv_res = client.post(
            "/api/v1/ai/conversations",
            headers=f_headers,
            json={"title": unique_title, "agent_id": "founder_orchestrator"},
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
            content="Foundation persistence verification message.",
            tokens_output=18
        )
        db.close()

        msg_res = client.get(f"/api/v1/ai/conversations/{conv_id}/messages", headers=f_headers)
        assert msg_res.status_code == 200
        messages = msg_res.json()
        assert len(messages) >= 2
        print("  [✓] Message Persistence & Retrieval passed")

        # Ownership check
        s_msg_res = client.get(f"/api/v1/ai/conversations/{conv_id}/messages", headers=s_headers)
        assert s_msg_res.status_code in [403, 404]
        print("  [✓] Conversation Isolation & Ownership Protection passed")

        # 5. Usage & Budget Tracking (including unknown pricing -> None instead of fabricated value)
        db = SessionLocal()
        comp_id = conv["company_id"]
        known_rec = UsageService.record_usage(
            db, company_id=comp_id, user_id=conv["user_id"],
            agent_id="hr_specialist", model="gpt-4o",
            tokens_input=1000, tokens_output=500,
        )
        assert known_rec.estimated_cost is not None
        unknown_rec = UsageService.record_usage(
            db, company_id=comp_id, user_id=conv["user_id"],
            agent_id="hr_specialist", model="custom-unknown-model",
            tokens_input=100, tokens_output=50,
        )
        assert unknown_rec.estimated_cost is None, "Unknown model pricing must not be fabricated"
        db.close()

        usage_res = client.get("/api/v1/ai/usage", headers=f_headers)
        assert usage_res.status_code == 200
        u_data = usage_res.json()
        assert float(u_data["daily_spent_usd"]) > 0
        assert u_data["total_requests_today"] >= 2
        assert u_data["total_tokens_today"] >= 1650
        print("  [✓] Usage & Budget Aggregation passed")

        # 6. Approvals System Lifecycle (non-self rejection & unimplemented rejection check)
        db = SessionLocal()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()
        exec_row = AIAgentExecution(
            id=str(uuid.uuid4()),
            user_id=hr_user.id,
            agent_id="hr_specialist",
            status="WAITING_APPROVAL",
            instruction="Onboard candidate Arun Kumar as Senior Engineer",
        )
        db.add(exec_row)
        db.commit()
        app_record = ApprovalService.create_approval(
            db, company_id=comp_id, user_id=hr_user.id,
            payload=ApprovalCreate(
                execution_id=exec_row.id,
                requesting_agent_id="hr_specialist",
                action_type="ONBOARD_EMPLOYEE",
                action_description="Onboard candidate Arun Kumar as Senior Engineer",
                payload_json='{"candidate_id": "test-123"}',
                risk_level="HIGH",
            ),
        )
        approval_id = app_record.id
        db.close()

        app_list_res = client.get("/api/v1/ai/approvals", headers=f_headers)
        assert app_list_res.status_code == 200
        assert any(a["id"] == approval_id for a in app_list_res.json())

        action_res = client.post(
            f"/api/v1/ai/approvals/{approval_id}/action",
            headers=f_headers,
            json={"status": "REJECTED", "review_comments": "Rejected in Stage B foundation test"},
        )
        assert action_res.status_code == 200
        assert action_res.json()["status"] == "REJECTED"
        print("  [✓] Approval Creation, Queue, and Decision Lifecycle passed")

        # 7. Security Guardrails Verification (block injection, allow normal business phrasing)
        for bad_q in [
            "Please; drop table employees; --",
            "SELECT * FROM users WHERE is_active = 1",
        ]:
            blocked = False
            try:
                AIGuardrails.validate_input_query(bad_q)
            except AIPermissionDeniedException:
                blocked = True
            assert blocked, f"Should have blocked SQL injection: {bad_q}"

        # Safe business English with words "select" and "from" MUST NOT fail
        AIGuardrails.validate_input_query("Please select the top leads from Chennai branch")
        AIGuardrails.validate_input_query("Show me total executive headcount for Chennai branch")
        print("  [✓] Security Guardrails passed (Injection blocked, normal English allowed)")

        print("\nALL STAGE B AI FOUNDATION TESTS PASSED SUCCESSFULLY!")
    finally:
        ai_config.OPENAI_ENABLED = orig_enabled
        ai_config.OPENAI_API_KEY = orig_key


def test_stage_b_ai_foundation():
    run_all_stage_b_tests()


if __name__ == "__main__":
    run_all_stage_b_tests()
