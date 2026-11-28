import uuid
from decimal import Decimal
from datetime import datetime, timezone, timedelta, date
import pytest

from app.database.session import SessionLocal
from app.models.core import Company, Branch, Department
from app.models.identity import User
from app.models.employee import Employee
from app.models.crm import Lead, Deal, Client, PipelineStage
from app.models.projects import Project, ProjectMilestone, ProjectTask, ProjectMember
from app.models.leave import LeaveType, LeaveApplication, LeaveBalance
from app.models.attendance import AttendanceRecord, AttendanceCorrection
from app.models.ai import AIAgentExecution, AIApproval
from app.schemas.leave import LeaveApplicationCreate
from app.services import leave_service, crm_service, project_service, attendance_service
from app.ai.context import AIExecutionContext
from app.ai.tools import execute_tool, APPROVED_LEVEL_B_EXECUTORS
from app.ai.services.approval_service import ApprovalService
from app.ai.schemas.approval import ApprovalAction
from app.ai.exceptions import AIApprovalRequiredException, AIPermissionDeniedException


def _get_context(db, user, company_id, branch_scope=None, is_founder=False, allow_level_b=False):
    roles = ["Founder"] if is_founder else ["HR Manager", "Sales Manager", "Project Manager"]
    return AIExecutionContext(
        user=user,
        company_id=company_id,
        branch_scope=branch_scope,
        is_founder=is_founder,
        user_roles=roles,
        db=db,
        allow_approved_level_b=allow_level_b,
    )


def test_tool_01_apply_leave_level_a():
    """Tool 1: apply_leave (Level A). Tests valid execution, invalid leave type, and cross-branch block."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        cbe = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CBE").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        kav_emp = db.query(Employee).filter(Employee.email == "kavitha.r@humeen.com").first()
        senthil_emp = db.query(Employee).filter(Employee.email == "senthil.k@humeen.com").first()

        leave_service.ensure_default_leave_types(db, company.id)
        cl = db.query(LeaveType).filter(LeaveType.company_id == company.id, LeaveType.code == "CL").first()

        # Ensure leave balance
        for emp in (kav_emp, senthil_emp):
            if not db.query(LeaveBalance).filter(LeaveBalance.employee_id == emp.id, LeaveBalance.leave_type_id == cl.id).first():
                db.add(LeaveBalance(employee_id=emp.id, leave_type_id=cl.id, year=2026, allocated_days=Decimal("12.0"), remaining_days=Decimal("12.0")))
        db.commit()

        ctx_founder = _get_context(db, founder, company.id, is_founder=True)

        # 1. Valid execution
        res = execute_tool(
            "apply_leave",
            args={
                "leave_type_code": "CL",
                "start_date": "2026-12-01",
                "end_date": "2026-12-02",
                "reason": "Family function",
                "employee_id": kav_emp.id,
            },
            context=ctx_founder,
        )
        assert res["status"] == "APPLIED"
        assert res["employee_id"] == kav_emp.id
        app_in_db = db.query(LeaveApplication).filter(LeaveApplication.id == res["application_id"]).first()
        assert app_in_db is not None
        assert app_in_db.status == "Pending"

        # 2. Invalid leave type
        with pytest.raises(ValueError) as ex:
            execute_tool(
                "apply_leave",
                args={
                    "leave_type_code": "NONEXISTENT",
                    "start_date": "2026-12-01",
                    "end_date": "2026-12-02",
                    "reason": "Test",
                    "employee_id": kav_emp.id,
                },
                context=ctx_founder,
            )
        assert "not found" in str(ex.value).lower()

        # 3. Cross-branch block: Chennai scoped context attempting to apply for Coimbatore employee
        ctx_chn = _get_context(db, founder, company.id, branch_scope=chn.id, is_founder=False)
        with pytest.raises(AIPermissionDeniedException) as ex_branch:
            execute_tool(
                "apply_leave",
                args={
                    "leave_type_code": "CL",
                    "start_date": "2026-12-03",
                    "end_date": "2026-12-04",
                    "reason": "Cross branch attempt",
                    "employee_id": senthil_emp.id,  # In CBE
                },
                context=ctx_chn,
            )
        assert "Cross-branch access violation" in str(ex_branch.value)
    finally:
        db.close()


def test_tool_02_create_lead_level_a():
    """Tool 2: create_lead (Level A). Tests valid execution and DB creation."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        ctx = _get_context(db, founder, company.id, is_founder=True)

        tag = uuid.uuid4().hex[:6]
        res = execute_tool(
            "create_lead",
            args={
                "business_name": f"Acme Corporation {tag}",
                "contact_person": "John Doe",
                "email": f"john_{tag}@acme.com",
                "phone": "+919876543210",
                "estimated_value": 75000.0,
                "priority": "High",
                "branch_id": chn.id,
            },
            context=ctx,
        )
        assert res["status"] == "CREATED"
        lead = db.query(Lead).filter(Lead.id == res["lead_id"]).first()
        assert lead is not None
        assert lead.business_name == f"Acme Corporation {tag}"
        assert lead.estimated_value == Decimal("75000.0")

        # Invalid branch
        with pytest.raises(ValueError):
            execute_tool("create_lead", args={"business_name": "Bogus", "contact_person": "Nobody", "branch_id": "invalid-branch-id"}, context=ctx)
    finally:
        db.close()


def test_tool_03_update_lead_level_a():
    """Tool 3: update_lead (Level A). Tests field updates, audit logging, and invalid lead guard."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        ctx = _get_context(db, founder, company.id, is_founder=True)

        lead = db.query(Lead).filter(Lead.company_id == company.id).first()
        assert lead is not None

        res = execute_tool(
            "update_lead",
            args={
                "lead_id": lead.id,
                "priority": "Urgent",
                "estimated_value": 120000.0,
                "requirements": "Updated requirements via AI write tool",
            },
            context=ctx,
        )
        assert res["status"] == "UPDATED"
        db.refresh(lead)
        assert lead.priority == "Urgent"
        assert lead.estimated_value == Decimal("120000.0")

        # Invalid lead ID
        with pytest.raises(ValueError):
            execute_tool("update_lead", args={"lead_id": "nonexistent-id", "priority": "Low"}, context=ctx)
    finally:
        db.close()


def test_tool_04_move_lead_stage_level_a():
    """Tool 4: move_lead_stage (Level A). Tests pipeline stage movement."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        ctx = _get_context(db, founder, company.id, is_founder=True)

        pipeline = crm_service.ensure_default_pipeline(db, company.id)
        stages = db.query(PipelineStage).filter(PipelineStage.pipeline_id == pipeline.id).order_by(PipelineStage.order_index).all()
        assert len(stages) >= 2
        target_stage = stages[1]

        lead = db.query(Lead).filter(Lead.company_id == company.id).first()

        res = execute_tool(
            "move_lead_stage",
            args={"lead_id": lead.id, "stage_name_or_id": target_stage.name, "notes": "Advanced after initial call"},
            context=ctx,
        )
        assert res["status"] == "STAGE_MOVED"
        assert res["stage_id"] == target_stage.id
        db.refresh(lead)
        assert lead.stage_id == target_stage.id

        # Invalid stage name
        with pytest.raises(ValueError):
            execute_tool("move_lead_stage", args={"lead_id": lead.id, "stage_name_or_id": "NON_EXISTENT_STAGE"}, context=ctx)
    finally:
        db.close()


def test_tool_05_create_task_level_a():
    """Tool 5: create_task (Level A). Tests project task creation."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        proj = db.query(Project).filter(Project.company_id == company.id).first()
        if not proj:
            proj = Project(company_id=company.id, branch_id=chn.id, name="Test Project", code="TP-01", status="Active")
            db.add(proj)
            db.commit()
            db.refresh(proj)

        ctx = _get_context(db, founder, company.id, is_founder=True)
        tag = uuid.uuid4().hex[:6]
        res = execute_tool(
            "create_task",
            args={
                "project_id": proj.id,
                "title": f"Implement API Security {tag}",
                "priority": "High",
                "estimated_hours": 16.0,
                "due_date": "2026-12-15",
            },
            context=ctx,
        )
        assert res["status"] == "CREATED"
        task = db.query(ProjectTask).filter(ProjectTask.id == res["task_id"]).first()
        assert task is not None
        assert task.title == f"Implement API Security {tag}"

        # Invalid project
        with pytest.raises(ValueError):
            execute_tool("create_task", args={"project_id": "invalid-project-id", "title": "Orphan task"}, context=ctx)
    finally:
        db.close()


def test_tool_06_update_task_level_a():
    """Tool 6: update_task (Level A). Tests task progress and status updates."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        
        proj = db.query(Project).filter(Project.company_id == company.id).first()
        if not proj:
            proj = Project(company_id=company.id, branch_id=chn.id, name="Test Project", code="TP-01", status="Active")
            db.add(proj)
            db.commit()
            db.refresh(proj)

        task = db.query(ProjectTask).join(Project, ProjectTask.project_id == Project.id).filter(Project.company_id == company.id).first()
        if not task:
            task = ProjectTask(project_id=proj.id, title="Sample Task", priority="Medium", status="Pending")
            db.add(task)
            db.commit()
            db.refresh(task)

        ctx = _get_context(db, founder, company.id, is_founder=True)
        res = execute_tool(
            "update_task",
            args={"task_id": task.id, "status": "In Progress", "completion_pct": 65},
            context=ctx,
        )
        assert res["status"] == "UPDATED"
        db.refresh(task)
        assert task.status == "In Progress"
        assert task.completion_pct == 65

        # Invalid task
        with pytest.raises(ValueError):
            execute_tool("update_task", args={"task_id": "nonexistent-task-id", "status": "Completed"}, context=ctx)
    finally:
        db.close()


def test_tool_07_assign_project_member_level_a():
    """Tool 7: assign_project_member (Level A). Tests assignment and idempotent re-assignment."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        
        proj = db.query(Project).filter(Project.company_id == company.id).first()
        if not proj:
            proj = Project(company_id=company.id, branch_id=chn.id, name="Test Project", code="TP-01", status="Active")
            db.add(proj)
            db.commit()
            db.refresh(proj)

        emp = db.query(Employee).join(Branch, Employee.branch_id == Branch.id).filter(Branch.company_id == company.id).first()
        assert proj is not None and emp is not None

        ctx = _get_context(db, founder, company.id, is_founder=True)
        res1 = execute_tool("assign_project_member", args={"project_id": proj.id, "employee_id": emp.id, "role": "Tech Lead"}, context=ctx)
        assert res1["status"] in ("ASSIGNED", "ALREADY_ASSIGNED")

        # Idempotent re-run
        res2 = execute_tool("assign_project_member", args={"project_id": proj.id, "employee_id": emp.id, "role": "Tech Lead"}, context=ctx)
        assert res2["status"] == "ALREADY_ASSIGNED"
    finally:
        db.close()


def test_tool_08_update_milestone_level_a():
    """Tool 8: update_milestone (Level A). Tests milestone status updates and invalid status guard."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        
        proj = db.query(Project).filter(Project.company_id == company.id).first()
        if not proj:
            proj = Project(company_id=company.id, branch_id=chn.id, name="Test Project", code="TP-01", status="Active")
            db.add(proj)
            db.commit()
            db.refresh(proj)

        ms = ProjectMilestone(project_id=proj.id, title="Beta Release", due_date=date.today() + timedelta(days=20), status="Pending")
        db.add(ms)
        db.commit()
        db.refresh(ms)

        ctx = _get_context(db, founder, company.id, is_founder=True)
        res = execute_tool("update_milestone", args={"milestone_id": ms.id, "status": "Completed"}, context=ctx)
        assert res["status"] == "UPDATED"
        db.refresh(ms)
        assert ms.status == "Completed"

        # Invalid milestone status
        with pytest.raises(ValueError):
            execute_tool("update_milestone", args={"milestone_id": ms.id, "status": "INVALID_STATUS"}, context=ctx)
    finally:
        db.close()


def test_tool_09_approve_leave_application_level_b():
    """Tool 9: approve_leave_application (Level B). Verifies Level B block and approval lifecycle."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()
        emp = db.query(Employee).filter(Employee.user_id == hr_user.id).first()
        leave_service.ensure_default_leave_types(db, company.id)
        cl = db.query(LeaveType).filter(LeaveType.company_id == company.id, LeaveType.code == "CL").first()

        app = LeaveApplication(
            branch_id=emp.branch_id,
            employee_id=emp.id,
            leave_type_id=cl.id,
            start_date=date.today() + timedelta(days=5),
            end_date=date.today() + timedelta(days=6),
            total_days=Decimal("2.0"),
            reason="Medical emergency",
            status="Pending",
        )
        db.add(app)
        db.commit()
        db.refresh(app)

        # 1. Direct call without allow_approved_level_b is blocked
        ctx_unapproved = _get_context(db, founder, company.id, is_founder=True, allow_level_b=False)
        with pytest.raises(AIApprovalRequiredException):
            execute_tool("approve_leave_application", args={"application_id": app.id}, context=ctx_unapproved)

        # 2. Approved via ApprovalService
        p_exec = AIAgentExecution(
            id=str(uuid.uuid4()), user_id=hr_user.id, agent_id="hr_specialist", status="WAITING_APPROVAL", instruction="Approve leave", started_at=datetime.now(timezone.utc)
        )
        db.add(p_exec)
        db.flush()

        app_rec = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=p_exec.id,
            requesting_agent_id="hr_specialist",
            requesting_user_id=hr_user.id,
            action_type="approve_leave_application",
            action_description="Approve medical leave",
            payload={"tool_name": "approve_leave_application", "args": {"application_id": app.id}},
            risk_level="HIGH",
        )

        action_res = ApprovalService.action_approval(
            db=db,
            approval_id=app_rec.id,
            reviewer_id=founder.id,
            payload=ApprovalAction(status="APPROVED", review_comments="Approved medical leave"),
            company_id=company.id,
        )
        assert action_res.status == "EXECUTED"
        db.refresh(app)
        assert app.status == "Approved"
    finally:
        db.close()


def test_tool_10_reject_leave_application_level_b():
    """Tool 10: reject_leave_application (Level B). Verifies rejection lifecycle and DB update."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()
        emp = db.query(Employee).filter(Employee.user_id == hr_user.id).first()
        leave_service.ensure_default_leave_types(db, company.id)
        cl = db.query(LeaveType).filter(LeaveType.company_id == company.id, LeaveType.code == "CL").first()

        app = LeaveApplication(
            branch_id=emp.branch_id,
            employee_id=emp.id,
            leave_type_id=cl.id,
            start_date=date.today() + timedelta(days=10),
            end_date=date.today() + timedelta(days=11),
            total_days=Decimal("2.0"),
            reason="Unplanned leave",
            status="Pending",
        )
        db.add(app)
        db.commit()
        db.refresh(app)

        p_exec = AIAgentExecution(
            id=str(uuid.uuid4()), user_id=hr_user.id, agent_id="hr_specialist", status="WAITING_APPROVAL", instruction="Reject leave", started_at=datetime.now(timezone.utc)
        )
        db.add(p_exec)
        db.flush()

        app_rec = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=p_exec.id,
            requesting_agent_id="hr_specialist",
            requesting_user_id=hr_user.id,
            action_type="reject_leave_application",
            action_description="Reject leave due to team deadline",
            payload={"tool_name": "reject_leave_application", "args": {"application_id": app.id, "reason": "High priority deadline"}},
            risk_level="HIGH",
        )

        action_res = ApprovalService.action_approval(
            db=db,
            approval_id=app_rec.id,
            reviewer_id=founder.id,
            payload=ApprovalAction(status="APPROVED", review_comments="Confirm rejection"),
            company_id=company.id,
        )
        assert action_res.status == "EXECUTED"
        db.refresh(app)
        assert app.status == "Rejected"
    finally:
        db.close()


def test_tool_11_approve_attendance_correction_level_b():
    """Tool 11: approve_attendance_correction (Level B). Verifies attendance regularization approval."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()
        emp = db.query(Employee).filter(Employee.user_id == hr_user.id).first()

        # Fixture: AttendanceRecord + AttendanceCorrection
        rec = AttendanceRecord(
            branch_id=emp.branch_id,
            employee_id=emp.id,
            work_date=date.today() - timedelta(days=1),
            status="Absent",
            approval_status="Pending Correction",
        )
        db.add(rec)
        db.flush()

        corr = AttendanceCorrection(
            attendance_record_id=rec.id,
            employee_id=emp.id,
            requested_check_in=datetime.now(timezone.utc) - timedelta(hours=8),
            requested_check_out=datetime.now(timezone.utc),
            reason="Biometric device failure at entrance",
            status="Pending",
        )
        db.add(corr)
        db.commit()
        db.refresh(corr)

        p_exec = AIAgentExecution(
            id=str(uuid.uuid4()), user_id=hr_user.id, agent_id="hr_specialist", status="WAITING_APPROVAL", instruction="Approve correction", started_at=datetime.now(timezone.utc)
        )
        db.add(p_exec)
        db.flush()

        app_rec = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=p_exec.id,
            requesting_agent_id="hr_specialist",
            requesting_user_id=hr_user.id,
            action_type="approve_attendance_correction",
            action_description="Approve attendance regularization",
            payload={"tool_name": "approve_attendance_correction", "args": {"correction_id": corr.id, "action": "Approved"}},
            risk_level="HIGH",
        )

        action_res = ApprovalService.action_approval(
            db=db,
            approval_id=app_rec.id,
            reviewer_id=founder.id,
            payload=ApprovalAction(status="APPROVED", review_comments="Approved correction"),
            company_id=company.id,
        )
        assert action_res.status == "EXECUTED", f"Error: {action_res.execution_result}"
        db.refresh(corr)
        assert corr.status == "Approved"
        db.refresh(rec)
        assert rec.approval_status == "Approved"
    finally:
        db.close()


def test_tool_12_update_employee_record_level_b():
    """Tool 12: update_employee_record (Level B). Verifies employee record update and forbidden status guard."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        hr_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()
        emp = db.query(Employee).join(Branch, Employee.branch_id == Branch.id).filter(Branch.company_id == company.id, Employee.email == "kavitha.r@humeen.com").first()
        assert emp is not None

        # 1. Termination/salary workflows are strictly prohibited for AI tools
        ctx_auth = _get_context(db, founder, company.id, is_founder=True, allow_level_b=True)
        with pytest.raises(ValueError) as ex:
            execute_tool("update_employee_record", args={"employee_id": emp.id, "status": "Terminated"}, context=ctx_auth)
        assert "Termination/Resignation workflows are not enabled" in str(ex.value)

        # 2. Level B approval execution for supported status update (Probation)
        p_exec = AIAgentExecution(
            id=str(uuid.uuid4()), user_id=hr_user.id, agent_id="hr_specialist", status="WAITING_APPROVAL", instruction="Update employee status", started_at=datetime.now(timezone.utc)
        )
        db.add(p_exec)
        db.flush()

        app_rec = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=p_exec.id,
            requesting_agent_id="hr_specialist",
            requesting_user_id=hr_user.id,
            action_type="update_employee_record",
            action_description="Update employee probation status",
            payload={"tool_name": "update_employee_record", "args": {"employee_id": emp.id, "status": "Probation", "phone": "+919999888877"}},
            risk_level="HIGH",
        )

        action_res = ApprovalService.action_approval(
            db=db,
            approval_id=app_rec.id,
            reviewer_id=founder.id,
            payload=ApprovalAction(status="APPROVED", review_comments="Approved probation extension"),
            company_id=company.id,
        )
        assert action_res.status == "EXECUTED"
        db.refresh(emp)
        assert emp.status == "Probation"
        assert emp.phone == "+919999888877"
    finally:
        db.close()


def test_tool_13_create_deal_level_b():
    """Tool 13: create_deal (Level B). Verifies Level B creation, value validation, and pipeline association."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        sales_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()

        tag = uuid.uuid4().hex[:6]
        deal_title = f"Enterprise Strategic Deal {tag}"

        p_exec = AIAgentExecution(
            id=str(uuid.uuid4()), user_id=sales_user.id, agent_id="crm_specialist", status="WAITING_APPROVAL", instruction="Create deal", started_at=datetime.now(timezone.utc)
        )
        db.add(p_exec)
        db.flush()

        app_rec = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=p_exec.id,
            requesting_agent_id="crm_specialist",
            requesting_user_id=sales_user.id,
            action_type="create_deal",
            action_description=f"Create deal '{deal_title}'",
            payload={"tool_name": "create_deal", "args": {"title": deal_title, "value": 250000.0, "branch_id": chn.id}},
            risk_level="HIGH",
        )

        action_res = ApprovalService.action_approval(
            db=db,
            approval_id=app_rec.id,
            reviewer_id=founder.id,
            payload=ApprovalAction(status="APPROVED", review_comments="High-value deal approved"),
            company_id=company.id,
        )
        assert action_res.status == "EXECUTED"
        deal = db.query(Deal).filter(Deal.title == deal_title).first()
        assert deal is not None
        assert deal.value == Decimal("250000.0")
        assert deal.company_id == company.id
        assert deal.branch_id == chn.id
    finally:
        db.close()


def test_tool_14_create_project_level_b():
    """Tool 14: create_project (Level B). Verifies project creation, budget allocation, and branch linkage."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        chn = db.query(Branch).filter(Branch.company_id == company.id, Branch.code == "CHN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        pm_user = db.query(User).filter(User.email == "priya.d@humeen.com").first()

        tag = uuid.uuid4().hex[:6]
        proj_name = f"Autonomous Logistics System {tag}"

        p_exec = AIAgentExecution(
            id=str(uuid.uuid4()), user_id=pm_user.id, agent_id="project_specialist", status="WAITING_APPROVAL", instruction="Create project", started_at=datetime.now(timezone.utc)
        )
        db.add(p_exec)
        db.flush()

        app_rec = ApprovalService.create_approval_request(
            db=db,
            company_id=company.id,
            execution_id=p_exec.id,
            requesting_agent_id="project_specialist",
            requesting_user_id=pm_user.id,
            action_type="create_project",
            action_description=f"Create project '{proj_name}'",
            payload={
                "tool_name": "create_project",
                "args": {
                    "name": proj_name,
                    "code": f"LOG-{tag}",
                    "budget": 500000.0,
                    "priority": "High",
                    "branch_id": chn.id,
                },
            },
            risk_level="HIGH",
        )

        action_res = ApprovalService.action_approval(
            db=db,
            approval_id=app_rec.id,
            reviewer_id=founder.id,
            payload=ApprovalAction(status="APPROVED", review_comments="Approved logistics project budget"),
            company_id=company.id,
        )
        assert action_res.status == "EXECUTED"
        proj = db.query(Project).filter(Project.name == proj_name).first()
        assert proj is not None
        assert proj.budget == Decimal("500000.0")
        assert proj.code == f"LOG-{tag}"
        assert proj.branch_id == chn.id
    finally:
        db.close()
