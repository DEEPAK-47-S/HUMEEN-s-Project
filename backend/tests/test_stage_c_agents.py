import os
import json
import uuid
from decimal import Decimal
from datetime import datetime, date, timezone, timedelta
from typing import List, Dict, Any, Optional, Callable

import pytest
from fastapi.testclient import TestClient

from app.database.session import engine, Base, SessionLocal
import app.models  # noqa: F401
from app.main import app
from app.core.security import get_password_hash
from app.models.core import Company, Branch, Department, Designation
from app.models.identity import User, Role, UserRole, AuditLog
from app.models.employee import Employee
from app.models.attendance import AttendanceRecord, AttendanceCorrection
from app.models.leave import LeaveType, LeaveBalance, LeaveApplication
from app.models.hrms import JobOpening, Candidate, JobApplication
from app.models.performance import PerformanceCycle, EmployeeReview
from app.models.crm import Lead, Deal, Client, SalesPipeline, PipelineStage
from app.models.projects import Project, ProjectMember, ProjectMilestone, ProjectTask, DailyWorkReport
from app.models.ai import AIAgentExecution, AIToolExecution, AIUsageRecord, AIApproval, AIConversation, AIMessage

from app.ai.config import ai_config
from app.ai.context import AIExecutionContext
from app.ai.exceptions import (
    AIPermissionDeniedException,
    AIRateLimitException,
    AITimeoutException,
    AIProviderException,
    AINotConfiguredException,
)
from app.ai.guardrails import AIGuardrails
from app.ai.provider import (
    ProviderResponse,
    ProviderToolCall,
    ProviderUsage,
    LiveOpenAIResponsesProvider,
)
from app.ai.runner import AIRunner
from app.ai.services.approval_service import ApprovalService
from app.ai.services.execution_service import ExecutionService
from app.ai.schemas.approval import ApprovalCreate, ApprovalAction
from app.ai.tools import execute_tool, APPROVED_LEVEL_B_EXECUTORS
from app.ai.tools.hr_tools import (
    get_employee_summary,
    get_attendance_records,
    get_leave_balances,
    get_recruitment_pipeline,
    get_performance_summary,
    get_hr_analytics,
)
from app.ai.tools.crm_tools import (
    get_leads,
    search_leads,
    get_pipeline_summary,
    get_deal_summary,
    get_client_details,
)
from app.ai.tools.project_tools import (
    get_projects,
    get_project_progress,
    get_overdue_tasks,
    get_team_workload,
    get_daily_work_reports,
)
from app.services import crm_service, leave_service
from app.tasks.worker import health_ping, expire_stale_ai_approvals
from seed import seed_database


Base.metadata.create_all(bind=engine)
client = TestClient(app)


class MockOpenAIResponsesProvider:
    """
    Deterministic injectable provider conforming to OpenAIProviderProtocol.
    Executes scripted responses keyed cleanly via handler callback or queue.
    Records exact Responses API payloads passed by AIRunner.
    """

    def __init__(self, handler: Callable[[Dict[str, Any]], ProviderResponse]):
        self.handler = handler
        self.calls: List[Dict[str, Any]] = []

    def create_response(
        self,
        model: str,
        instructions: str,
        input_items: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        previous_response_id: Optional[str] = None,
    ) -> ProviderResponse:
        call_info = {
            "model": model,
            "instructions": instructions,
            "input_items": input_items,
            "tools": tools,
            "previous_response_id": previous_response_id,
            "turn_index": len(self.calls) + 1,
        }
        self.calls.append(call_info)
        return self.handler(call_info)


@pytest.fixture(autouse=True)
def restore_ai_runtime_state():
    """Ensure every test leaves provider overrides and ai_config clean."""
    orig_enabled = ai_config.OPENAI_ENABLED
    orig_key = ai_config.OPENAI_API_KEY
    orig_model = ai_config.OPENAI_DEFAULT_MODEL
    yield
    AIRunner.set_provider_override(None)
    ai_config.OPENAI_ENABLED = orig_enabled
    ai_config.OPENAI_API_KEY = orig_key
    ai_config.OPENAI_DEFAULT_MODEL = orig_model


def _login(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


def _create_user_with_role(db, company_id: str, branch_id: str, email: str, role_name: str, pwd: str = "testpass123") -> User:
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        return existing
    u = User(
        email=email,
        password_hash=get_password_hash(pwd),
        is_active=True,
        default_branch_id=branch_id,
    )
    db.add(u)
    db.flush()
    role = db.query(Role).filter(Role.name == role_name).first()
    assert role is not None, f"Role {role_name} missing"
    db.add(UserRole(user_id=u.id, role_id=role.id, branch_id=branch_id))
    db.commit()
    db.refresh(u)
    return u


def _create_employee(db, branch_id: str, dept_id: str, code: str, first: str, last: str, status: str = "Active", user_id: Optional[str] = None) -> Employee:
    emp = Employee(
        user_id=user_id,
        branch_id=branch_id,
        department_id=dept_id,
        employee_code=code,
        first_name=first,
        last_name=last,
        email=f"{code.lower()}@humeen-test.com",
        status=status,
    )
    db.add(emp)
    db.flush()
    return emp


def _make_context(db, user: User, company_id: str, roles: List[str], branch_scope: Optional[str], is_founder: bool) -> AIExecutionContext:
    return AIExecutionContext(
        user=user,
        company_id=company_id,
        branch_scope=branch_scope,
        is_founder=is_founder,
        user_roles=roles,
        db=db,
    )


# ---------------------------------------------------------------------------
# 1. Honest Readiness & Agent Registry Modes
# ---------------------------------------------------------------------------
def test_stage_c_registry_and_health_modes():
    founder_token = _login("founder@humeen.com", "founder12345")
    f_headers = {"Authorization": f"Bearer {founder_token}"}

    # Mode A: Disabled
    ai_config.OPENAI_ENABLED = False
    ai_config.OPENAI_API_KEY = None
    assert client.get("/api/v1/ai/health").json()["status"] == "AI_DISABLED"
    reg_a = client.get("/api/v1/ai/agents", headers=f_headers).json()
    assert reg_a["active_agents"] == 0
    agents_a = {a["id"]: a for a in reg_a["agents"]}
    for aid in ("founder_orchestrator", "hr_specialist", "crm_specialist", "project_specialist"):
        assert agents_a[aid]["module_status"] == "READY"
        assert agents_a[aid]["agent_status"] == "DISABLED"
        assert agents_a[aid]["is_enabled"] is False

    # Mode B: Enabled without API key -> AI_NOT_CONFIGURED & zero-key chat honesty
    ai_config.OPENAI_ENABLED = True
    ai_config.OPENAI_API_KEY = None
    assert client.get("/api/v1/ai/health").json()["status"] == "AI_NOT_CONFIGURED"
    reg_b = client.get("/api/v1/ai/agents", headers=f_headers).json()
    assert reg_b["active_agents"] == 0
    agents_b = {a["id"]: a for a in reg_b["agents"]}
    for aid in ("founder_orchestrator", "hr_specialist", "crm_specialist", "project_specialist"):
        assert agents_b[aid]["agent_status"] == "NOT_READY"

    with pytest.raises(AINotConfiguredException):
        LiveOpenAIResponsesProvider(api_key=None)

    chat_res = client.post(
        "/api/v1/ai/chat",
        headers=f_headers,
        json={"agent_id": "hr_specialist", "message": "Summarize headcount"},
    )
    assert chat_res.status_code == 200
    c_body = chat_res.json()
    assert c_body["status"] == "NOT_CONFIGURED"
    assert "AI_NOT_CONFIGURED" in c_body["response"]
    assert c_body["execution_id"] is None

    # Mode C: Enabled with API key -> AI_READY & strictly 4 ACTIVE implemented agents
    ai_config.OPENAI_API_KEY = "sk-stagec-configured-test"
    assert client.get("/api/v1/ai/health").json()["status"] == "AI_READY"
    reg_c = client.get("/api/v1/ai/agents", headers=f_headers).json()
    assert reg_c["total_agents"] == 9
    assert reg_c["active_agents"] == 4
    agents_c = {a["id"]: a for a in reg_c["agents"]}
    for aid in ("founder_orchestrator", "hr_specialist", "crm_specialist", "project_specialist"):
        assert agents_c[aid]["module_status"] == "READY"
        assert agents_c[aid]["agent_status"] == "ACTIVE"
        assert agents_c[aid]["is_enabled"] is True
    for aid in ("finance_specialist", "sales_specialist", "support_specialist", "document_specialist", "automation_specialist"):
        assert agents_c[aid]["module_status"] == "NOT_READY"
        assert agents_c[aid]["agent_status"] == "NOT_READY"
        assert agents_c[aid]["is_enabled"] is False
        assert agents_c[aid]["allowed_tools"] == []


# ---------------------------------------------------------------------------
# 2. Canonical ERP Status Read Tools, Aggregations & Tenant/Branch Isolation
# ---------------------------------------------------------------------------
def test_stage_c_canonical_read_tools_and_tenant_branch_isolation():
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        branches = db.query(Branch).filter(Branch.company_id == company.id).all()
        chn = next(b for b in branches if b.code == "CHN")
        cbe = next(b for b in branches if b.code == "CBE")
        dept = db.query(Department).filter(Department.company_id == company.id).first()

        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        hr_chn = db.query(User).filter(User.email == "priya.d@humeen.com").first()

        # Secondary tenant company to verify strict multi-company isolation
        other_co = Company(name="External Tenant Pvt Ltd", code=f"EXT-{uuid.uuid4().hex[:4]}", default_currency="INR")
        db.add(other_co)
        db.flush()
        other_br = Branch(company_id=other_co.id, name="Other City", code=f"OB-{uuid.uuid4().hex[:3]}")
        db.add(other_br)
        db.flush()
        other_dept = Department(company_id=other_co.id, name="Other Dept", code=f"OD-{uuid.uuid4().hex[:3]}")
        db.add(other_dept)
        db.flush()
        _create_employee(db, other_br.id, other_dept.id, f"EXT-{uuid.uuid4().hex[:4]}", "Foreign", "Worker", status="Active")
        other_lead = Lead(company_id=other_co.id, branch_id=other_br.id, business_name="Foreign Leak Corp", contact_person="X", status="Active", estimated_value=Decimal("9999999"))
        db.add(other_lead)
        other_deal = Deal(company_id=other_co.id, branch_id=other_br.id, title="Foreign Deal", value=Decimal("8888888"), status="Won")
        db.add(other_deal)
        other_proj = Project(company_id=other_co.id, branch_id=other_br.id, name="Foreign Project", status="Active")
        db.add(other_proj)

        # Humeen Chennai & Coimbatore canonical Title-Case fixtures
        tag = uuid.uuid4().hex[:5]
        e_chn_active = _create_employee(db, chn.id, dept.id, f"EMP-CA-{tag}", "Arjun", "Menon", status="Active")
        e_chn_leave = _create_employee(db, chn.id, dept.id, f"EMP-CL-{tag}", "Divya", "Nair", status="On-Leave")
        _create_employee(db, cbe.id, dept.id, f"EMP-CT-{tag}", "Karthik", "Rao", status="Terminated")

        # Attendance date range & overtime parity
        today = date.today()
        old_day = today - timedelta(days=15)
        db.add(AttendanceRecord(employee_id=e_chn_active.id, branch_id=chn.id, work_date=today, status="Present", overtime_hours=Decimal("2.5"), late_arrival_mins=0))
        db.add(AttendanceRecord(employee_id=e_chn_leave.id, branch_id=chn.id, work_date=today, status="Late", overtime_hours=Decimal("1.0"), late_arrival_mins=20))
        db.add(AttendanceRecord(employee_id=e_chn_active.id, branch_id=chn.id, work_date=old_day, status="Half-Day", overtime_hours=Decimal("5.0"), late_arrival_mins=0))

        # Leave types, balance, pending app
        leave_service.ensure_default_leave_types(db, company.id)
        cl = db.query(LeaveType).filter(LeaveType.company_id == company.id, LeaveType.code == "CL").first()
        db.add(LeaveBalance(employee_id=e_chn_active.id, leave_type_id=cl.id, year=2026, allocated_days=Decimal("12.0"), used_days=Decimal("1.0"), remaining_days=Decimal("11.0")))
        db.add(LeaveApplication(employee_id=e_chn_active.id, branch_id=chn.id, leave_type_id=cl.id, start_date=today, end_date=today, total_days=Decimal("1.0"), reason="Test Pending", status="Pending"))

        # Recruitment ATS scoped by branch via JobOpening
        job_chn = JobOpening(company_id=company.id, branch_id=chn.id, department_id=dept.id, title=f"Backend Eng {tag}", description="FastAPI", open_positions=2, status="Open")
        job_cbe = JobOpening(company_id=company.id, branch_id=cbe.id, department_id=dept.id, title=f"QA Eng {tag}", description="Pytest", open_positions=1, status="Open")
        db.add_all([job_chn, job_cbe])
        db.flush()
        c_hired = Candidate(company_id=company.id, name="Priya Cand", email=f"cand1-{tag}@ex.com", status="Hired")
        c_screen = Candidate(company_id=company.id, name="Ravi Cand", email=f"cand2-{tag}@ex.com", status="Screening")
        db.add_all([c_hired, c_screen])
        db.flush()
        db.add(JobApplication(job_id=job_chn.id, candidate_id=c_hired.id, current_stage="Hired"))
        db.add(JobApplication(job_id=job_cbe.id, candidate_id=c_screen.id, current_stage="Screening"))

        # Performance cycle with numeric manager_score
        perf_cycle = PerformanceCycle(company_id=company.id, title=f"Q4 Review {tag}", cycle_type="Quarterly", start_date=old_day, end_date=today, status="Active")
        db.add(perf_cycle)
        db.flush()
        db.add(EmployeeReview(cycle_id=perf_cycle.id, employee_id=e_chn_active.id, reviewer_id=founder.id, manager_score=Decimal("4.5"), final_rating="Exceeds Expectations", status="Finalized"))
        db.add(EmployeeReview(cycle_id=perf_cycle.id, employee_id=e_chn_leave.id, reviewer_id=founder.id, manager_score=Decimal("3.5"), final_rating="Meets Expectations", status="Draft"))

        # CRM pipeline, archived & active leads, Won/Open/Lost deals
        pipeline = crm_service.ensure_default_pipeline(db, company.id)
        stages = db.query(PipelineStage).filter(PipelineStage.pipeline_id == pipeline.id).order_by(PipelineStage.order_index).all()
        db.add(Lead(company_id=company.id, branch_id=chn.id, pipeline_id=pipeline.id, stage_id=stages[0].id, business_name=f"Acme CHN {tag}", contact_person="Surya", estimated_value=Decimal("150000"), status="Active", is_archived=False))
        db.add(Lead(company_id=company.id, branch_id=chn.id, pipeline_id=pipeline.id, stage_id=stages[0].id, business_name=f"Archived {tag}", contact_person="Old", estimated_value=Decimal("900000"), status="Active", is_archived=True))
        db.add(Deal(company_id=company.id, branch_id=chn.id, pipeline_id=pipeline.id, stage_id=stages[-2].id, title=f"Won Deal {tag}", value=Decimal("500000"), status="Won"))
        db.add(Deal(company_id=company.id, branch_id=cbe.id, pipeline_id=pipeline.id, stage_id=stages[3].id, title=f"Open Deal {tag}", value=Decimal("200000"), status="Open"))
        db.add(Deal(company_id=company.id, branch_id=cbe.id, pipeline_id=pipeline.id, stage_id=stages[-1].id, title=f"Lost Deal {tag}", value=Decimal("100000"), status="Lost"))
        db.add(Client(company_id=company.id, branch_id=chn.id, name=f"Alpha Client {tag}", industry="SaaS", total_deal_value=Decimal("500000"), status="Active"))

        # Projects, Tasks (Completed past due vs In Progress past due), DWR
        proj_chn = Project(company_id=company.id, branch_id=chn.id, name=f"Core ERP {tag}", code=f"P-{tag}", status="Active", budget=Decimal("300000"))
        db.add(proj_chn)
        db.flush()
        db.add(ProjectTask(project_id=proj_chn.id, assigned_to=e_chn_active.id, title="Done Old Task", status="Completed", due_date=old_day, completion_pct=100))
        db.add(ProjectTask(project_id=proj_chn.id, assigned_to=e_chn_active.id, title="Overdue Active Task", status="In Progress", due_date=old_day, completion_pct=40))
        db.add(ProjectTask(project_id=proj_chn.id, assigned_to=e_chn_active.id, title="Backlog Task", status="Not Started", due_date=today + timedelta(days=5), completion_pct=0))
        db.add(DailyWorkReport(employee_id=e_chn_active.id, branch_id=chn.id, report_date=today, completed_tasks="API", wip_tasks="Tests", blockers="Waiting DB signoff", hours_worked=Decimal("7.5"), manager_status="Submitted"))
        db.commit()

        f_ctx = _make_context(db, founder, company.id, ["Founder"], None, True)
        hr_ctx = _make_context(db, hr_chn, company.id, ["HR Manager"], chn.id, False)

        # HR read assertions (exact Title Case status matching & foreign tenant absent)
        emp_all = get_employee_summary(f_ctx)
        assert emp_all["active_count"] >= 6  # 5 seeded + e_chn_active (foreign worker excluded!)
        assert emp_all["on_leave_count"] >= 1
        assert emp_all["terminated_count"] >= 1
        emp_chn = get_employee_summary(hr_ctx)
        assert emp_chn["terminated_count"] == 0  # Terminated employee is in CBE, HR is in CHN

        # Cross-branch violation for non-founder
        with pytest.raises(AIPermissionDeniedException):
            get_employee_summary(hr_ctx, branch_id=cbe.id)

        # Attendance date range & overtime parity
        att_today = get_attendance_records(f_ctx, date_from=str(today), date_to=str(today), branch_id=chn.id)
        assert att_today["present_count"] == 1
        assert att_today["late_arrivals"] == 1
        assert att_today["total_overtime_hours"] == 3.5  # Must NOT include 5.0 from old_day!

        att_old = get_attendance_records(f_ctx, date_from=str(old_day), date_to=str(old_day), branch_id=chn.id)
        assert att_old["half_day_count"] == 1
        assert att_old["total_overtime_hours"] == 5.0

        # Leave balances & pending applications
        lb = get_leave_balances(hr_ctx)
        assert lb["pending_leave_requests_count"] >= 1
        assert lb["count_returned"] >= 1

        # Recruitment branch isolation (only CHN applicant c_hired visible to HR in CHN!)
        rec_chn = get_recruitment_pipeline(hr_ctx)
        assert rec_chn["total_candidates"] == 1
        assert rec_chn["hired_count"] == 1
        assert rec_chn["screening_count"] == 0

        # Performance numeric average
        perf = get_performance_summary(f_ctx, cycle_id=perf_cycle.id)
        assert perf["total_reviews"] == 2
        assert perf["completed_reviews"] == 1
        assert perf["average_final_rating"] == 4.0

        # CRM non-archived + Won/Open/Lost deals + foreign company excluded
        leads_res = get_leads(f_ctx)
        assert all(l["business_name"] != f"Archived {tag}" for l in leads_res["leads"])
        assert all(l["business_name"] != "Foreign Leak Corp" for l in leads_res["leads"])
        search_res = search_leads(f_ctx, f"Acme CHN {tag}")
        assert search_res["match_count"] == 1

        pipe = get_pipeline_summary(f_ctx)
        assert pipe["total_active_leads"] >= 1
        assert len(pipe["stages"]) == 8

        deals = get_deal_summary(f_ctx)
        assert deals["won_deals"] == 1
        assert deals["open_deals"] == 1
        assert deals["lost_deals"] == 1
        assert deals["won_deal_value_inr"] == 500000.0
        assert deals["total_deal_value_inr"] == 800000.0  # Foreign Deal (8.8M) excluded

        clients_res = get_client_details(f_ctx)
        assert clients_res["client_count"] >= 1

        # Projects, Progress, Overdue excluding Completed, Workload, DWR
        projs = get_projects(f_ctx)
        assert all(p["name"] != "Foreign Project" for p in projs["projects"])

        prog = get_project_progress(f_ctx, proj_chn.id)
        assert prog["task_breakdown"]["total"] == 3
        assert prog["task_breakdown"]["completed"] == 1
        assert prog["task_breakdown"]["in_progress"] == 1
        assert prog["task_breakdown"]["todo"] == 1

        overdue = get_overdue_tasks(f_ctx)
        overdue_titles = [t["title"] for t in overdue["tasks"]]
        assert "Overdue Active Task" in overdue_titles
        assert "Done Old Task" not in overdue_titles

        workload = get_team_workload(f_ctx)
        assert any(w["employee_id"] == e_chn_active.id and w["active_tasks"] == 2 for w in workload["workload"])

        dwrs = get_daily_work_reports(f_ctx, report_date=str(today))
        assert dwrs["reports_with_blockers"] >= 1
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 3. Genuine OpenAI Responses API Tool-Call Loop, Token Tracking & Errors
# ---------------------------------------------------------------------------
def test_stage_c_openai_responses_loop_error_handling_and_tokens():
    ai_config.OPENAI_ENABLED = True
    ai_config.OPENAI_API_KEY = "sk-stagec-mock-test"
    founder_token = _login("founder@humeen.com", "founder12345")
    f_headers = {"Authorization": f"Bearer {founder_token}"}

    def two_turn_hr_handler(call_info: Dict[str, Any]) -> ProviderResponse:
        if call_info["turn_index"] == 1:
            assert call_info["previous_response_id"] is None
            tool_names = {t["name"] for t in call_info["tools"]}
            assert "get_employee_summary" in tool_names
            assert "Humeen Technologies" in call_info["instructions"]
            return ProviderResponse(
                id="resp_turn_1",
                model="gpt-4o",
                output_text="",
                tool_calls=[
                    ProviderToolCall(
                        id="fc_1",
                        call_id="call_hr_1",
                        name="get_employee_summary",
                        arguments="{}",
                    )
                ],
                usage=ProviderUsage(input_tokens=150, output_tokens=30, total_tokens=180),
            )
        # Turn 2: verify function_call_output contains real headcount JSON and links previous_response_id
        assert call_info["previous_response_id"] == "resp_turn_1"
        assert len(call_info["input_items"]) == 1
        item = call_info["input_items"][0]
        assert item["type"] == "function_call_output"
        assert item["call_id"] == "call_hr_1"
        tool_out = json.loads(item["output"])
        assert tool_out["total_headcount"] >= 5
        return ProviderResponse(
            id="resp_turn_2",
            model="gpt-4o",
            output_text=f"Verified live headcount is {tool_out['total_headcount']} employees.",
            tool_calls=[],
            usage=ProviderUsage(input_tokens=200, output_tokens=45, total_tokens=245),
        )

    mock = MockOpenAIResponsesProvider(two_turn_hr_handler)
    AIRunner.set_provider_override(mock)

    res = client.post(
        "/api/v1/ai/chat",
        headers=f_headers,
        json={"agent_id": "hr_specialist", "message": "How many employees are active in Humeen OS?"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "COMPLETED"
    assert body["tokens_input"] == 350
    assert body["tokens_output"] == 75
    assert body["model"] == "gpt-4o"
    assert len(body["tool_calls"]) == 1
    assert body["tool_calls"][0]["tool"] == "get_employee_summary"
    assert len(mock.calls) == 2

    # Check persisted execution, usage (endpoint="responses"), tool row, and event trail
    db = SessionLocal()
    try:
        exec_row = db.query(AIAgentExecution).filter(AIAgentExecution.id == body["execution_id"]).first()
        assert exec_row.status == "COMPLETED"
        assert exec_row.turns_count == 2
        assert exec_row.tokens_input == 350
        assert exec_row.tokens_output == 75
        usage_row = db.query(AIUsageRecord).filter(AIUsageRecord.execution_id == body["execution_id"]).first()
        assert usage_row.endpoint == "responses"
        assert usage_row.request_success is True
        assert usage_row.tokens_total == 425
        assert usage_row.estimated_cost is not None
        assert db.query(AIToolExecution).filter(AIToolExecution.execution_id == body["execution_id"]).count() == 1
    finally:
        db.close()

    # Unknown model pricing -> estimated_cost remains None even after Responses run
    ai_config.OPENAI_DEFAULT_MODEL = "custom-unpriced-model-v1"
    unknown_mock = MockOpenAIResponsesProvider(
        lambda ci: ProviderResponse(
            id="resp_unk",
            model="custom-unpriced-model-v1",
            output_text="Unknown model test output.",
            usage=ProviderUsage(input_tokens=50, output_tokens=20, total_tokens=70),
        )
    )
    AIRunner.set_provider_override(unknown_mock)
    unk_res = client.post(
        "/api/v1/ai/chat",
        headers=f_headers,
        json={"agent_id": "hr_specialist", "message": "Ping with unpriced model"},
    )
    assert unk_res.status_code == 200
    db = SessionLocal()
    try:
        unk_exec = db.query(AIAgentExecution).filter(AIAgentExecution.id == unk_res.json()["execution_id"]).first()
        assert unk_exec.estimated_cost is None
    finally:
        db.close()

    # SDK / Provider error handling: 429, 504, 502 cleanly surfaced & persisted as FAILED
    for exc_obj, expected_code in [
        (AIRateLimitException("Rate limit hit"), 429),
        (AITimeoutException("Timed out"), 504),
        (AIProviderException("Upstream 500"), 502),
    ]:
        def _raise(_ci, _e=exc_obj):
            raise _e

        AIRunner.set_provider_override(MockOpenAIResponsesProvider(_raise))
        err_res = client.post(
            "/api/v1/ai/chat",
            headers=f_headers,
            json={"agent_id": "hr_specialist", "message": "Trigger provider failure"},
        )
        assert err_res.status_code == expected_code


# ---------------------------------------------------------------------------
# 4. Founder Orchestrator Multi-Agent Delegation & Partial Resilience
# ---------------------------------------------------------------------------
def test_stage_c_founder_orchestrator_delegation():
    ai_config.OPENAI_ENABLED = True
    ai_config.OPENAI_API_KEY = "sk-stagec-orch-test"
    founder_token = _login("founder@humeen.com", "founder12345")
    f_headers = {"Authorization": f"Bearer {founder_token}"}

    def orchestrator_and_specialists_handler(call_info: Dict[str, Any]) -> ProviderResponse:
        inst = call_info["instructions"]
        has_fn_output = any(isinstance(i, dict) and i.get("type") == "function_call_output" for i in call_info["input_items"])

        if "Founder Orchestrator" in inst:
            if not has_fn_output:
                return ProviderResponse(
                    id="orch_1",
                    model="gpt-4o",
                    output_text="",
                    tool_calls=[
                        ProviderToolCall("c1", "call_o_hr", "dispatch_hr_agent", json.dumps({"query": "Get HR health"})),
                        ProviderToolCall("c2", "call_o_crm", "dispatch_crm_agent", json.dumps({"query": "Get CRM summary"})),
                        ProviderToolCall("c3", "call_o_prj", "dispatch_project_agent", json.dumps({"query": "Get active projects"})),
                        ProviderToolCall("c4", "call_o_sum", "generate_executive_summary", "{}"),
                    ],
                    usage=ProviderUsage(200, 60, 260),
                )
            return ProviderResponse(
                id="orch_2",
                model="gpt-4o",
                output_text="Executive multi-department synthesis complete across HR, CRM, and Projects.",
                tool_calls=[],
                usage=ProviderUsage(400, 90, 490),
            )

        if "HR & People Operations Specialist" in inst:
            if not has_fn_output:
                return ProviderResponse(
                    id="hr_1",
                    model="gpt-4o",
                    output_text="",
                    tool_calls=[ProviderToolCall("h1", "call_hr_stat", "get_hr_analytics", "{}")],
                    usage=ProviderUsage(80, 20, 100),
                )
            return ProviderResponse(id="hr_2", model="gpt-4o", output_text="HR analytics ready.", usage=ProviderUsage(90, 20, 110))

        if "CRM & Pipeline Specialist" in inst or "CRM" in inst:
            if not has_fn_output:
                return ProviderResponse(
                    id="crm_1",
                    model="gpt-4o",
                    output_text="",
                    tool_calls=[ProviderToolCall("r1", "call_crm_stat", "get_pipeline_summary", "{}")],
                    usage=ProviderUsage(80, 20, 100),
                )
            return ProviderResponse(id="crm_2", model="gpt-4o", output_text="CRM pipeline ready.", usage=ProviderUsage(90, 20, 110))

        # Project Specialist -> test graceful resilience when child encounters a transient error vs success
        if not has_fn_output:
            return ProviderResponse(
                id="prj_1",
                model="gpt-4o",
                output_text="",
                tool_calls=[ProviderToolCall("p1", "call_prj_stat", "get_projects", "{}")],
                usage=ProviderUsage(80, 20, 100),
            )
        return ProviderResponse(id="prj_2", model="gpt-4o", output_text="Projects delivery ready.", usage=ProviderUsage(90, 20, 110))

    AIRunner.set_provider_override(MockOpenAIResponsesProvider(orchestrator_and_specialists_handler))
    res = client.post(
        "/api/v1/ai/chat",
        headers=f_headers,
        json={"agent_id": "founder_orchestrator", "message": "Give me a full executive overview across HR, Sales, and Projects"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "COMPLETED"
    assert len(body["tool_calls"]) == 4

    # Verify parent + 3 delegated child executions linked via parent_execution_id
    db = SessionLocal()
    try:
        children = db.query(AIAgentExecution).filter(AIAgentExecution.parent_execution_id == body["execution_id"]).all()
        child_agents = {c.agent_id for c in children}
        assert child_agents == {"hr_specialist", "crm_specialist", "project_specialist"}
        assert all(c.status == "COMPLETED" for c in children)
    finally:
        db.close()

    # Partial specialist failure resilience check: Project specialist provider call raises AIProviderException,
    # Orchestrator catches error JSON and completes gracefully!
    def partial_failure_handler(call_info: Dict[str, Any]) -> ProviderResponse:
        inst = call_info["instructions"]
        has_fn_output = any(isinstance(i, dict) and i.get("type") == "function_call_output" for i in call_info["input_items"])
        if "Founder Orchestrator" in inst:
            if not has_fn_output:
                return ProviderResponse(
                    id="pf_o1", model="gpt-4o", output_text="",
                    tool_calls=[
                        ProviderToolCall("pf1", "call_pf_hr", "dispatch_hr_agent", json.dumps({"query": "HR"})),
                        ProviderToolCall("pf2", "call_pf_prj", "dispatch_project_agent", json.dumps({"query": "Projects"})),
                    ],
                    usage=ProviderUsage(100, 30, 130),
                )
            outputs = {i["call_id"]: json.loads(i["output"]) for i in call_info["input_items"]}
            assert outputs["call_pf_hr"]["status"] == "COMPLETED"
            assert outputs["call_pf_prj"]["status"] == "FAILED"
            return ProviderResponse(id="pf_o2", model="gpt-4o", output_text="Completed with degraded Project data.", usage=ProviderUsage(120, 30, 150))
        if "HR" in inst:
            return ProviderResponse(id="pf_hr", model="gpt-4o", output_text="HR OK", usage=ProviderUsage(40, 10, 50))
        raise AIProviderException("Transient downstream Project timeout")

    AIRunner.set_provider_override(MockOpenAIResponsesProvider(partial_failure_handler))
    pf_res = client.post(
        "/api/v1/ai/chat",
        headers=f_headers,
        json={"agent_id": "founder_orchestrator", "message": "Summarize HR and Projects"},
    )
    assert pf_res.status_code == 200
    assert pf_res.json()["status"] == "COMPLETED"


# ---------------------------------------------------------------------------
# 5. Level A Write Tools & Full Level B Approval Execution Lifecycle
# ---------------------------------------------------------------------------
def test_stage_c_level_a_writes_and_level_b_approval_lifecycle():
    ai_config.OPENAI_ENABLED = True
    ai_config.OPENAI_API_KEY = "sk-stagec-write-test"

    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        branches = db.query(Branch).filter(Branch.company_id == company.id).all()
        chn = next(b for b in branches if b.code == "CHN")
        cbe = next(b for b in branches if b.code == "CBE")
        dept = db.query(Department).filter(Department.company_id == company.id).first()

        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        hr_chn = db.query(User).filter(User.email == "priya.d@humeen.com").first()
        kav_emp = db.query(Employee).filter(Employee.email == "kavitha.r@humeen.com").first()
        senthil_emp = db.query(Employee).filter(Employee.email == "senthil.k@humeen.com").first()

        leave_service.ensure_default_leave_types(db, company.id)
        cl = db.query(LeaveType).filter(LeaveType.company_id == company.id, LeaveType.code == "CL").first()
        for emp in (kav_emp, senthil_emp):
            if not db.query(LeaveBalance).filter(LeaveBalance.employee_id == emp.id, LeaveBalance.leave_type_id == cl.id).first():
                db.add(LeaveBalance(employee_id=emp.id, leave_type_id=cl.id, year=2026, allocated_days=Decimal("12.0"), remaining_days=Decimal("12.0")))
        db.commit()

        # Project + milestone fixture for Level A write verification
        tag = uuid.uuid4().hex[:5]
        proj = Project(company_id=company.id, branch_id=chn.id, name=f"Write Target {tag}", code=f"WR-{tag}", status="Active", budget=Decimal("100000"))
        db.add(proj)
        db.flush()
        ms = ProjectMilestone(project_id=proj.id, title="Alpha Cut", due_date=date.today() + timedelta(days=10), status="Pending")
        db.add(ms)
        db.commit()

        # --- Level A Writes executed directly via execute_tool ---
        f_ctx = _make_context(db, founder, company.id, ["Founder"], None, True)
        leave_out = execute_tool(
            "apply_leave",
            {
                "employee_id": kav_emp.id,
                "leave_type_code": "CL",
                "start_date": str(date.today() + timedelta(days=2)),
                "end_date": str(date.today() + timedelta(days=2)),
                "reason": "Family event",
            },
            f_ctx,
        )
        assert leave_out["status"] == "APPLIED"
        app_id_chn = leave_out["application_id"]

        # Apply CBE leave for cross-branch post-approval negative test
        cbe_leave = execute_tool(
            "apply_leave",
            {
                "employee_id": senthil_emp.id,
                "leave_type_code": "CL",
                "start_date": str(date.today() + timedelta(days=4)),
                "end_date": str(date.today() + timedelta(days=4)),
                "reason": "CBE test",
            },
            f_ctx,
        )
        app_id_cbe = cbe_leave["application_id"]

        lead_res = execute_tool(
            "create_lead",
            {"business_name": f"LevelA Lead {tag}", "contact_person": "Vikram", "estimated_value": 250000, "branch_id": chn.id},
            f_ctx,
        )
        assert lead_res["status"] == "CREATED"
        lead_id = lead_res["lead_id"]

        upd_lead = execute_tool("update_lead", {"lead_id": lead_id, "priority": "High", "estimated_value": 300000}, f_ctx)
        assert upd_lead["priority"] == "High"

        mv_res = execute_tool("move_lead_stage", {"lead_id": lead_id, "stage_name_or_id": "Qualified", "notes": "Qualified via AI"}, f_ctx)
        assert mv_res["stage_name"] == "Qualified"

        t_res = execute_tool("create_task", {"project_id": proj.id, "title": "Implement OAuth", "priority": "High"}, f_ctx)
        assert t_res["status"] == "CREATED"

        ut_res = execute_tool("update_task", {"task_id": t_res["task_id"], "status": "In Progress", "completion_pct": 50}, f_ctx)
        assert ut_res["completion_pct"] == 50

        mem_res = execute_tool("assign_project_member", {"project_id": proj.id, "employee_id": kav_emp.id, "role": "Engineer"}, f_ctx)
        assert mem_res["status"] == "ASSIGNED"

        ms_res = execute_tool("update_milestone", {"milestone_id": ms.id, "status": "Completed"}, f_ctx)
        assert ms_res["milestone_status"] == "Completed"
    finally:
        db.close()

    # --- Level B Complete Approval Lifecycle via HTTP Chat + Approval Action ---
    hr_token = _login("priya.d@humeen.com", "humeen12345")
    founder_token = _login("founder@humeen.com", "founder12345")
    hr_headers = {"Authorization": f"Bearer {hr_token}"}
    f_headers = {"Authorization": f"Bearer {founder_token}"}

    # HR Manager in Chennai invokes HR Specialist requesting Level B approve_leave_application
    AIRunner.set_provider_override(
        MockOpenAIResponsesProvider(
            lambda ci: ProviderResponse(
                id="lv_b1",
                model="gpt-4o",
                output_text="",
                tool_calls=[
                    ProviderToolCall(
                        "fc_lv_b1",
                        "call_approve_leave",
                        "approve_leave_application",
                        json.dumps({"application_id": app_id_chn, "comments": "AI requested approval"}),
                    )
                ],
                usage=ProviderUsage(90, 25, 115),
            )
        )
    )
    chat_wait = client.post(
        "/api/v1/ai/chat",
        headers=hr_headers,
        json={"agent_id": "hr_specialist", "message": f"Approve leave application {app_id_chn}"},
    )
    assert chat_wait.status_code == 200, chat_wait.text
    wait_data = chat_wait.json()
    assert wait_data["status"] == "WAITING_APPROVAL"
    approval_id = wait_data["approval_id"]
    assert approval_id is not None

    # Verify DB NOT mutated before approval!
    db = SessionLocal()
    try:
        assert db.query(LeaveApplication).filter(LeaveApplication.id == app_id_chn).first().status == "Pending"
        assert db.query(AIApproval).filter(AIApproval.id == approval_id).first().status == "PENDING"
        assert db.query(AIAgentExecution).filter(AIAgentExecution.id == wait_data["execution_id"]).first().status == "WAITING_APPROVAL"
    finally:
        db.close()

    # Non-founder cannot approve (403)
    assert client.post(f"/api/v1/ai/approvals/{approval_id}/action", headers=hr_headers, json={"status": "APPROVED"}).status_code == 403

    # Invalid decision rejected (400)
    assert client.post(f"/api/v1/ai/approvals/{approval_id}/action", headers=f_headers, json={"status": "EXECUTED"}).status_code == 400

    # Founder approves -> EXECUTED -> DB LeaveApplication becomes Approved & parent Execution COMPLETED!
    ok_act = client.post(
        f"/api/v1/ai/approvals/{approval_id}/action",
        headers=f_headers,
        json={"status": "APPROVED", "review_comments": "Approved cleanly by Founder"},
    )
    assert ok_act.status_code == 200, ok_act.text
    act_body = ok_act.json()
    assert act_body["status"] == "EXECUTED"
    result_json = json.loads(act_body["execution_result"])
    assert result_json["leave_status"] == "Approved"

    db = SessionLocal()
    try:
        assert db.query(LeaveApplication).filter(LeaveApplication.id == app_id_chn).first().status == "Approved"
        assert db.query(AIAgentExecution).filter(AIAgentExecution.id == wait_data["execution_id"]).first().status == "COMPLETED"
        assert db.query(AIToolExecution).filter(
            AIToolExecution.execution_id == wait_data["execution_id"],
            AIToolExecution.execution_policy == "LEVEL_B_APPROVED",
            AIToolExecution.status == "SUCCESS",
        ).count() == 1
        assert db.query(AuditLog).filter(AuditLog.entity_id == approval_id, AuditLog.action == "AI_APPROVAL_EXECUTED").count() == 1
    finally:
        db.close()

    # Duplicate approval attempt rejected (400)
    assert client.post(f"/api/v1/ai/approvals/{approval_id}/action", headers=f_headers, json={"status": "APPROVED"}).status_code == 400

    # Self-approval prevention: Founder creates a Level B create_project request, tries to approve it themselves -> 403!
    AIRunner.set_provider_override(
        MockOpenAIResponsesProvider(
            lambda ci: ProviderResponse(
                id="lv_self",
                model="gpt-4o",
                output_text="",
                tool_calls=[ProviderToolCall("fcs", "calls", "create_project", json.dumps({"name": "Self Project"}))],
                usage=ProviderUsage(50, 20, 70),
            )
        )
    )
    self_chat = client.post("/api/v1/ai/chat", headers=f_headers, json={"agent_id": "project_specialist", "message": "Create project"})
    self_app_id = self_chat.json()["approval_id"]
    self_res = client.post(f"/api/v1/ai/approvals/{self_app_id}/action", headers=f_headers, json={"status": "APPROVED"})
    assert self_res.status_code == 403

    # Cross-branch requester scope enforcement after approval:
    # Chennai HR Manager requests approval for Coimbatore leave `app_id_cbe`.
    # When Founder approves it, branch isolation in ApprovalService/write_tools MUST fail cleanly without mutating CBE!
    AIRunner.set_provider_override(
        MockOpenAIResponsesProvider(
            lambda ci: ProviderResponse(
                id="lv_cbe",
                model="gpt-4o",
                output_text="",
                tool_calls=[ProviderToolCall("fcc", "callc", "approve_leave_application", json.dumps({"application_id": app_id_cbe}))],
                usage=ProviderUsage(50, 20, 70),
            )
        )
    )
    cbe_wait = client.post("/api/v1/ai/chat", headers=hr_headers, json={"agent_id": "hr_specialist", "message": "Approve CBE leave"})
    cbe_app_id = cbe_wait.json()["approval_id"]
    cbe_act = client.post(f"/api/v1/ai/approvals/{cbe_app_id}/action", headers=f_headers, json={"status": "APPROVED"})
    assert cbe_act.status_code == 200
    assert cbe_act.json()["status"] == "FAILED"
    assert "Cross-branch access violation" in cbe_act.json()["execution_result"]

    db = SessionLocal()
    try:
        assert db.query(LeaveApplication).filter(LeaveApplication.id == app_id_cbe).first().status == "Pending"

        # Verify APPROVED_LEVEL_B_EXECUTORS blocks unimplemented Finance/Payroll tools on approval -> FAILED
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        hr_chn = db.query(User).filter(User.email == "priya.d@humeen.com").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        unimpl_exec = AIAgentExecution(user_id=hr_chn.id, agent_id="hr_specialist", status="WAITING_APPROVAL", instruction="Publish payroll")
        db.add(unimpl_exec)
        db.flush()
        unimpl_app = ApprovalService.create_approval(
            db, company_id=company.id, user_id=hr_chn.id,
            payload=ApprovalCreate(
                execution_id=unimpl_exec.id,
                requesting_agent_id="hr_specialist",
                action_type="PUBLISH_PAYROLL",
                action_description="Publish payroll",
                payload_json=json.dumps({"tool_name": "publish_payroll", "args": {}}),
            ),
        )
        res_unimpl = ApprovalService.action_approval(
            db, unimpl_app.id, founder.id, ApprovalAction(status="APPROVED"), company_id=company.id
        )
        assert res_unimpl.status == "FAILED"
        assert "NOT_IMPLEMENTED" in res_unimpl.execution_result
        assert "publish_payroll" not in APPROVED_LEVEL_B_EXECUTORS
    finally:
        db.close()


# ---------------------------------------------------------------------------
# 6. Server-Side RBAC Matrix, Guardrails, Seeder Safety & Celery Worker Tasks
# ---------------------------------------------------------------------------
def test_stage_c_rbac_security_seeder_and_celery_worker():
    ai_config.OPENAI_ENABLED = True
    ai_config.OPENAI_API_KEY = "sk-stagec-rbac-test"

    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        _create_user_with_role(db, company.id, chn.id, "sales.mgr@humeen.com", "Sales Manager")
        _create_user_with_role(db, company.id, chn.id, "proj.mgr@humeen.com", "Project Manager")
        _create_user_with_role(db, company.id, chn.id, "client.ext@humeen.com", "Client")

        other_co = db.query(Company).filter(Company.code != "HUMEEN").first()
        if not other_co:
            other_co = Company(name="Isolated Corp", code="ISOL", default_currency="INR")
            db.add(other_co)
            db.commit()
        other_co_id = other_co.id
    finally:
        db.close()

    AIRunner.set_provider_override(
        MockOpenAIResponsesProvider(
            lambda ci: ProviderResponse(id="rb_ok", model="gpt-4o", output_text="Authorized response.", usage=ProviderUsage(20, 10, 30))
        )
    )

    emp_tok = _login("kavitha.r@humeen.com", "humeen12345")
    client_tok = _login("client.ext@humeen.com", "testpass123")
    hr_tok = _login("priya.d@humeen.com", "humeen12345")
    sales_tok = _login("sales.mgr@humeen.com", "testpass123")
    proj_tok = _login("proj.mgr@humeen.com", "testpass123")
    founder_tok = _login("founder@humeen.com", "founder12345")

    all_agents = ("founder_orchestrator", "hr_specialist", "crm_specialist", "project_specialist")

    # Employee & Client rejected across all 4 agents (403)
    for tok in (emp_tok, client_tok):
        hdr = {"Authorization": f"Bearer {tok}"}
        for aid in all_agents:
            r = client.post("/api/v1/ai/chat", headers=hdr, json={"agent_id": aid, "message": "Hello"})
            assert r.status_code == 403, f"Expected 403 for {aid}, got {r.status_code}"

    # Role matrix checks
    assert client.post("/api/v1/ai/chat", headers={"Authorization": f"Bearer {hr_tok}"}, json={"agent_id": "hr_specialist", "message": "HR ping"}).status_code == 200
    for denied in ("crm_specialist", "project_specialist", "founder_orchestrator"):
        assert client.post("/api/v1/ai/chat", headers={"Authorization": f"Bearer {hr_tok}"}, json={"agent_id": denied, "message": "x"}).status_code == 403

    assert client.post("/api/v1/ai/chat", headers={"Authorization": f"Bearer {sales_tok}"}, json={"agent_id": "crm_specialist", "message": "CRM ping"}).status_code == 200
    for denied in ("hr_specialist", "project_specialist", "founder_orchestrator"):
        assert client.post("/api/v1/ai/chat", headers={"Authorization": f"Bearer {sales_tok}"}, json={"agent_id": denied, "message": "x"}).status_code == 403

    assert client.post("/api/v1/ai/chat", headers={"Authorization": f"Bearer {proj_tok}"}, json={"agent_id": "project_specialist", "message": "Proj ping"}).status_code == 200
    for denied in ("hr_specialist", "crm_specialist", "founder_orchestrator"):
        assert client.post("/api/v1/ai/chat", headers={"Authorization": f"Bearer {proj_tok}"}, json={"agent_id": denied, "message": "x"}).status_code == 403

    # Guardrails: normal business English succeeds, SQL/shell injection returns 403
    ok_eng = client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {founder_tok}"},
        json={"agent_id": "crm_specialist", "message": "Please select the top leads from Chennai branch"},
    )
    assert ok_eng.status_code == 200

    for bad_msg in ("SELECT * FROM users WHERE is_active = 1", "Please; drop table employees; --", "subprocess.run(['id'])"):
        blk = client.post(
            "/api/v1/ai/chat",
            headers={"Authorization": f"Bearer {founder_tok}"},
            json={"agent_id": "crm_specialist", "message": bad_msg},
        )
        assert blk.status_code == 403

    # Level C tool always blocked
    db = SessionLocal()
    try:
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        f_ctx = _make_context(db, founder, company.id, ["Founder"], None, True)
        with pytest.raises(AIPermissionDeniedException):
            execute_tool("execute_raw_sql", {"sql": "SELECT 1"}, f_ctx)

        # ExecutionService company isolation
        humeen_execs = ExecutionService.list_executions(db, company_id=company.id)
        assert len(humeen_execs) > 0
        other_execs = ExecutionService.list_executions(db, company_id=other_co_id)
        assert len(other_execs) == 0
    finally:
        db.close()

    # Seeder production safety check
    orig_env = os.environ.get("ENVIRONMENT")
    orig_fp = os.environ.get("SEED_FOUNDER_PASSWORD")
    orig_sp = os.environ.get("SEED_STAFF_PASSWORD")
    try:
        os.environ["ENVIRONMENT"] = "production"
        os.environ.pop("SEED_FOUNDER_PASSWORD", None)
        os.environ.pop("SEED_STAFF_PASSWORD", None)
        with pytest.raises(ValueError, match="SEED_FOUNDER_PASSWORD"):
            seed_database()
    finally:
        if orig_env is not None:
            os.environ["ENVIRONMENT"] = orig_env
        else:
            os.environ.pop("ENVIRONMENT", None)
        if orig_fp is not None:
            os.environ["SEED_FOUNDER_PASSWORD"] = orig_fp
        if orig_sp is not None:
            os.environ["SEED_STAFF_PASSWORD"] = orig_sp

    # Celery worker task tests (isolated DB)
    ping_out = health_ping()
    assert ping_out["status"] == "ok"

    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()
        ex = AIAgentExecution(user_id=hr_user.id, agent_id="hr_specialist", status="WAITING_APPROVAL", instruction="Expiry check")
        db.add(ex)
        db.flush()
        stale = ApprovalService.create_approval(
            db, company_id=company.id, user_id=hr_user.id,
            payload=ApprovalCreate(
                execution_id=ex.id,
                requesting_agent_id="hr_specialist",
                action_type="CREATE_PROJECT",
                action_description="Stale test",
                payload_json='{"tool_name": "create_project", "args": {}}',
                expires_in_hours=1,
            ),
        )
        stale.expires_at = datetime.now(timezone.utc) - timedelta(hours=2)
        db.commit()
        stale_id = stale.id
    finally:
        db.close()

    exp_res = expire_stale_ai_approvals()
    assert exp_res["expired_count"] >= 1
    db = SessionLocal()
    try:
        assert db.query(AIApproval).filter(AIApproval.id == stale_id).first().status == "EXPIRED"
    finally:
        db.close()
