import sys
import os
import uuid
from decimal import Decimal
from datetime import datetime, date, timezone
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.database.session import engine, Base, SessionLocal
import app.models  # noqa: F401
from app.main import app
from app.models.identity import User
from app.models.core import Company, Branch, Department, Designation
from app.models.employee import Employee
from app.models.crm import Lead, Deal, Client, PipelineStage
from app.models.projects import Project, ProjectTask, DailyWorkReport
from app.models.attendance import AttendanceRecord
from app.models.leave import LeaveBalance, LeaveType
from app.models.hrms import JobOpening, Candidate
from app.models.performance import PerformanceCycle, EmployeeReview
from app.models.ai import AIAgentExecution, AIToolExecution, AIUsageRecord, AIApproval

from app.ai.registry import agent_registry
from app.ai.schemas.agent import AgentStatus, ModuleStatus
from app.ai.context import AIExecutionContext
from app.ai.guardrails import AIGuardrails
from app.ai.exceptions import AIPermissionDeniedException
from app.ai.config import ai_config

from app.ai.tools.hr_tools import (
    get_employee_summary,
    get_attendance_records,
    get_leave_balances,
    get_recruitment_pipeline,
    get_performance_summary,
    get_hr_analytics
)
from app.ai.tools.crm_tools import (
    get_leads,
    search_leads,
    get_pipeline_summary,
    get_deal_summary,
    get_client_details
)
from app.ai.tools.project_tools import (
    get_projects,
    get_project_progress,
    get_overdue_tasks,
    get_team_workload,
    get_daily_work_reports
)
from app.ai.orchestrator import FounderOrchestrator
from app.ai.runner import AIRunner

# Ensure DB schema is ready
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def _login(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


def run_all_stage_c_tests():
    print("=== Running Stage C Real AI Agents & Orchestrator Verification ===")
    db = SessionLocal()

    try:
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        staff = db.query(User).filter(User.email == "kavitha.r@humeen.com").first()
        assert founder is not None, "Founder user must exist"
        assert staff is not None, "Staff user must exist"

        company = db.query(Company).first()
        branches = db.query(Branch).all()
        chennai_branch = next((b for b in branches if "chennai" in b.name.lower() or b.code == "CHN"), branches[0])
        coimbatore_branch = next((b for b in branches if "coimbatore" in b.name.lower() or b.code == "CBE"), branches[-1])

        founder_token = _login("founder@humeen.com", "founder12345")
        f_headers = {"Authorization": f"Bearer {founder_token}"}

        staff_token = _login("kavitha.r@humeen.com", "humeen12345")
        s_headers = {"Authorization": f"Bearer {staff_token}"}

        # ---------------------------------------------------------------------
        # 1. Verify Agent Registry Status in Stage C
        # ---------------------------------------------------------------------
        print("\n--- 1. Agent Registry Status in Stage C ---")
        agents_res = client.get("/api/v1/ai/agents", headers=f_headers)
        assert agents_res.status_code == 200
        a_data = agents_res.json()
        assert a_data["total_agents"] == 9
        assert a_data["active_agents"] == 4, f"Expected 4 active agents, got {a_data['active_agents']}"

        agent_map = {a["id"]: a for a in a_data["agents"]}
        assert agent_map["founder_orchestrator"]["agent_status"] == "ACTIVE"
        assert agent_map["hr_specialist"]["agent_status"] == "ACTIVE"
        assert agent_map["crm_specialist"]["agent_status"] == "ACTIVE"
        assert agent_map["project_specialist"]["agent_status"] == "ACTIVE"
        assert agent_map["finance_specialist"]["agent_status"] == "NOT_READY"
        print("  [✓] Registry verified: exactly 4 active agents (Founder Orchestrator, HR, CRM, Projects), remaining NOT_READY")

        # ---------------------------------------------------------------------
        # 2. Verify HR Tools with Real ERP DB Records
        # ---------------------------------------------------------------------
        print("\n--- 2. HR Tools Execution against Real Database ---")
        founder_ctx = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=None,
            is_founder=True,
            db=db
        )

        emp_summary = get_employee_summary(founder_ctx)
        assert "total_headcount" in emp_summary
        assert emp_summary["total_headcount"] > 0
        assert "department_distribution" in emp_summary
        print(f"  [✓] HR Tool 'get_employee_summary' passed: Headcount = {emp_summary['total_headcount']}")

        att_summary = get_attendance_records(founder_ctx)
        assert "total_records" in att_summary
        assert "present_count" in att_summary
        print(f"  [✓] HR Tool 'get_attendance_records' passed: Total = {att_summary['total_records']}, Present = {att_summary['present_count']}")

        leave_summary = get_leave_balances(founder_ctx)
        assert "pending_leave_requests_count" in leave_summary
        print(f"  [✓] HR Tool 'get_leave_balances' passed: Pending Leaves = {leave_summary['pending_leave_requests_count']}")

        rec_summary = get_recruitment_pipeline(founder_ctx)
        assert "active_job_openings" in rec_summary
        assert "total_candidates" in rec_summary
        print(f"  [✓] HR Tool 'get_recruitment_pipeline' passed: Openings = {len(rec_summary['active_job_openings'])}, Candidates = {rec_summary['total_candidates']}")

        perf_summary = get_performance_summary(founder_ctx)
        assert "total_reviews" in perf_summary or perf_summary.get("status") == "NO_ACTIVE_CYCLE"
        print(f"  [✓] HR Tool 'get_performance_summary' passed")

        hr_analytics = get_hr_analytics(founder_ctx)
        assert "executive_hr_briefing" in hr_analytics
        print(f"  [✓] HR Tool 'get_hr_analytics' passed")

        # ---------------------------------------------------------------------
        # 3. Verify CRM Tools with Real ERP DB Records
        # ---------------------------------------------------------------------
        print("\n--- 3. CRM Tools Execution against Real Database ---")
        leads_data = get_leads(founder_ctx, limit=10)
        assert "total_count" in leads_data
        assert "leads" in leads_data
        print(f"  [✓] CRM Tool 'get_leads' passed: Total Leads = {leads_data['total_count']}")

        search_res = search_leads(founder_ctx, "Enterprise")
        assert "matches" in search_res
        print(f"  [✓] CRM Tool 'search_leads' passed: Matches = {search_res['match_count']}")

        pipeline_res = get_pipeline_summary(founder_ctx)
        assert "total_active_leads" in pipeline_res
        assert "total_pipeline_value_inr" in pipeline_res
        assert len(pipeline_res["stages"]) >= 1
        print(f"  [✓] CRM Tool 'get_pipeline_summary' passed: Pipeline Value = ₹{pipeline_res['total_pipeline_value_inr']:,.2f}")

        deals_res = get_deal_summary(founder_ctx)
        assert "total_deals" in deals_res
        assert "total_deal_value_inr" in deals_res
        print(f"  [✓] CRM Tool 'get_deal_summary' passed: Total Deals = {deals_res['total_deals']}")

        clients_res = get_client_details(founder_ctx)
        assert "client_count" in clients_res
        print(f"  [✓] CRM Tool 'get_client_details' passed: Clients = {clients_res['client_count']}")

        # ---------------------------------------------------------------------
        # 4. Verify Project Tools with Real ERP DB Records
        # ---------------------------------------------------------------------
        print("\n--- 4. Project Tools Execution against Real Database ---")
        projects_data = get_projects(founder_ctx, limit=10)
        assert "total_projects" in projects_data
        assert "projects" in projects_data
        print(f"  [✓] Project Tool 'get_projects' passed: Total Projects = {projects_data['total_projects']}")

        if projects_data["projects"]:
            first_p_id = projects_data["projects"][0]["id"]
            progress_res = get_project_progress(founder_ctx, first_p_id)
            assert "progress_pct" in progress_res
            assert "task_breakdown" in progress_res
            print(f"  [✓] Project Tool 'get_project_progress' passed for {projects_data['projects'][0]['name']}")

        overdue_res = get_overdue_tasks(founder_ctx)
        assert "overdue_count" in overdue_res
        assert "tasks" in overdue_res
        print(f"  [✓] Project Tool 'get_overdue_tasks' passed: Overdue Count = {overdue_res['overdue_count']}")

        workload_res = get_team_workload(founder_ctx)
        assert "team_size_with_active_tasks" in workload_res
        print(f"  [✓] Project Tool 'get_team_workload' passed: Engineers with tasks = {workload_res['team_size_with_active_tasks']}")

        dwr_res = get_daily_work_reports(founder_ctx)
        assert "total_reports" in dwr_res
        print(f"  [✓] Project Tool 'get_daily_work_reports' passed: Reports = {dwr_res['total_reports']}")

        # ---------------------------------------------------------------------
        # 5. Verify Branch Isolation in Tools and Guardrails
        # ---------------------------------------------------------------------
        print("\n--- 5. Branch Isolation & Security Guardrails ---")
        staff_ctx = AIExecutionContext(
            user=staff,
            company_id=company.id,
            branch_scope=chennai_branch.id,
            is_founder=False,
            db=db
        )

        # Staff querying their own branch succeeds
        staff_emp = get_employee_summary(staff_ctx, branch_id=chennai_branch.id)
        assert staff_emp["total_headcount"] >= 0

        # Staff attempting cross-branch access to Coimbatore MUST be blocked
        blocked = False
        try:
            get_employee_summary(staff_ctx, branch_id=coimbatore_branch.id)
        except AIPermissionDeniedException:
            blocked = True
        assert blocked, "Cross-branch access violation was not blocked!"
        print("  [✓] Cross-branch isolation verified: Staff attempting to query unauthorized branch is blocked")

        # SQL Injection in AI runner prompt MUST be blocked
        sql_blocked = False
        try:
            AIRunner.execute_agent(
                db=db,
                context=founder_ctx,
                agent_id="hr_specialist",
                message="SELECT * FROM users WHERE 1=1"
            )
        except AIPermissionDeniedException:
            sql_blocked = True
        assert sql_blocked, "Raw SQL prompt injection was not blocked!"
        print("  [✓] Raw SQL prompt injection guardrail verified")

        # ---------------------------------------------------------------------
        # 6. Verify Zero-Key Safe Degradation
        # ---------------------------------------------------------------------
        print("\n--- 6. Zero-Key Safe Degradation Mode ---")
        # Ensure key is unset for this test
        orig_key = ai_config.OPENAI_API_KEY
        orig_enabled = ai_config.OPENAI_ENABLED
        ai_config.OPENAI_API_KEY = None
        ai_config.OPENAI_ENABLED = True

        zero_res = client.post(
            "/api/v1/ai/chat",
            headers=f_headers,
            json={"agent_id": "hr_specialist", "message": "Show headcount"}
        )
        assert zero_res.status_code == 200
        z_data = zero_res.json()
        assert z_data["status"] == "NOT_CONFIGURED"
        assert "AI_NOT_CONFIGURED" in z_data["response"]
        print("  [✓] Zero-key safe mode verified: API returns 200 OK with status NOT_CONFIGURED without crashing ERP")

        # Now configure test mock key and enable AI for remaining Stage C tests
        ai_config.OPENAI_ENABLED = True
        ai_config.OPENAI_API_KEY = "sk-mock-humeen-test-key-stage-c"

        # ---------------------------------------------------------------------
        # 7. Verify Founder-Only Protection on Founder Orchestrator
        # ---------------------------------------------------------------------
        print("\n--- 7. Founder Orchestrator RBAC Protection ---")
        # Staff invoking Founder Orchestrator must be rejected with 403
        fo_staff_res = client.post(
            "/api/v1/ai/chat",
            headers=s_headers,
            json={"agent_id": "founder_orchestrator", "message": "Give me company summary"}
        )
        assert fo_staff_res.status_code == 403, f"Expected 403 for non-founder orchestrator, got {fo_staff_res.status_code}"
        print("  [✓] Staff invocation of Founder Orchestrator rejected with 403 Forbidden")

        # Founder invoking Founder Orchestrator must succeed with 200 OK
        fo_founder_res = client.post(
            "/api/v1/ai/chat",
            headers=f_headers,
            json={"agent_id": "founder_orchestrator", "message": "Provide an executive overview of company operations"}
        )
        assert fo_founder_res.status_code == 200, f"Founder Orchestrator failed: {fo_founder_res.text}"
        fo_data = fo_founder_res.json()
        assert fo_data["status"] == "COMPLETED"
        assert fo_data["agent_id"] == "founder_orchestrator"
        assert len(fo_data["response"]) > 0
        assert len(fo_data["tool_calls"]) > 0
        print(f"  [✓] Founder Orchestrator execution passed: Returned {len(fo_data['tool_calls'])} synthesized tool results in {fo_data['duration_ms']}ms")

        # ---------------------------------------------------------------------
        # 8. Verify Multi-Agent Specialist Chat Execution Endpoints
        # ---------------------------------------------------------------------
        print("\n--- 8. Specialist Agent Chat Execution Endpoints ---")
        # HR Specialist Chat
        hr_chat_res = client.post(
            "/api/v1/ai/chat",
            headers=f_headers,
            json={"agent_id": "hr_specialist", "message": "What is our current employee headcount and attendance?"}
        )
        assert hr_chat_res.status_code == 200
        hr_chat = hr_chat_res.json()
        assert hr_chat["status"] == "COMPLETED"
        assert "Headcount" in hr_chat["response"] or "Attendance" in hr_chat["response"]
        assert len(hr_chat["tool_calls"]) >= 1
        print("  [✓] HR Specialist Agent chat passed")

        # CRM Specialist Chat
        crm_chat_res = client.post(
            "/api/v1/ai/chat",
            headers=f_headers,
            json={"agent_id": "crm_specialist", "message": "Show me the 8-stage sales pipeline summary and active leads"}
        )
        assert crm_chat_res.status_code == 200
        crm_chat = crm_chat_res.json()
        assert crm_chat["status"] == "COMPLETED"
        assert "Pipeline" in crm_chat["response"] or "Leads" in crm_chat["response"]
        assert len(crm_chat["tool_calls"]) >= 1
        print("  [✓] CRM Specialist Agent chat passed")

        # Project Specialist Chat
        proj_chat_res = client.post(
            "/api/v1/ai/chat",
            headers=f_headers,
            json={"agent_id": "project_specialist", "message": "Do we have any overdue tasks or delayed projects?"}
        )
        assert proj_chat_res.status_code == 200
        proj_chat = proj_chat_res.json()
        assert proj_chat["status"] == "COMPLETED"
        assert "Tasks" in proj_chat["response"] or "Projects" in proj_chat["response"]
        assert len(proj_chat["tool_calls"]) >= 1
        print("  [✓] Project Specialist Agent chat passed")

        # ---------------------------------------------------------------------
        # 9. Verify Level B Human-in-the-Loop Interception
        # ---------------------------------------------------------------------
        print("\n--- 9. Level B Human-in-the-Loop Interception ---")
        level_b_res = client.post(
            "/api/v1/ai/chat",
            headers=f_headers,
            json={"agent_id": "hr_specialist", "message": "Please approve leave application for John"}
        )
        assert level_b_res.status_code == 200
        b_data = level_b_res.json()
        assert b_data["status"] == "WAITING_APPROVAL"
        assert "Action Requires Executive Approval" in b_data["response"]

        # Verify approval is now present in queue
        approvals_res = client.get("/api/v1/ai/approvals", headers=f_headers)
        assert approvals_res.status_code == 200
        pending_list = approvals_res.json()
        matching = [a for a in pending_list if a["action_type"] == "APPROVE_LEAVE"]
        assert len(matching) >= 1, "Level B approval was not queued in AI Approvals!"
        print(f"  [✓] Level B Human-in-the-loop interceptor verified: Execution moved to WAITING_APPROVAL, queued in Approvals (ID: {matching[0]['id']})")

        # ---------------------------------------------------------------------
        # 10. Verify Token Usage Ledger and Tracing Records
        # ---------------------------------------------------------------------
        print("\n--- 10. Tracing and Token Usage Ledger ---")
        execs_res = client.get("/api/v1/ai/executions", headers=f_headers)
        assert execs_res.status_code == 200
        exec_list = execs_res.json()
        assert len(exec_list) >= 4, f"Expected multiple execution records, got {len(exec_list)}"

        usage_res = client.get("/api/v1/ai/usage", headers=f_headers)
        assert usage_res.status_code == 200
        u_data = usage_res.json()
        assert u_data["total_tokens_today"] > 0
        assert u_data["total_requests_today"] > 0
        print(f"  [✓] Token usage tracked: {u_data['total_tokens_today']} tokens logged across {u_data['total_requests_today']} requests")

        # Restore original config
        ai_config.OPENAI_API_KEY = orig_key
        ai_config.OPENAI_ENABLED = orig_enabled

    finally:
        db.close()

    print("\n==================================================================")
    print("ALL STAGE C REAL AI AGENTS & ORCHESTRATOR TESTS PASSED!")
    print("==================================================================")


if __name__ == "__main__":
    run_all_stage_c_tests()
