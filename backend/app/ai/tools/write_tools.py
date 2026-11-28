import logging
from datetime import datetime, date
from decimal import Decimal
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session

from app.ai.context import AIExecutionContext
from app.ai.guardrails import AIGuardrails
from app.ai.tools.common import resolve_branch_filter
from app.models.core import Branch, Department, Designation
from app.models.employee import Employee
from app.models.attendance import AttendanceCorrection
from app.models.leave import LeaveType, LeaveApplication
from app.models.crm import Lead, Client, Deal, PipelineStage
from app.models.projects import Project, ProjectMember, ProjectMilestone, ProjectTask
from app.models.hrms import EmployeeHistory
from app.models.identity import AuditLog

from app.schemas.leave import LeaveApplicationCreate
from app.schemas.crm import LeadCreate
from app.schemas.projects import ProjectCreate, TaskCreate, TaskUpdate
from app.services import leave_service, attendance_service, crm_service, project_service

logger = logging.getLogger("humeen.ai.tools.write")


def _audit(db: Session, user_id: str, action: str, entity_type: str, entity_id: str, details: str):
    db.add(AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
    ))


# =============================================================================
# HR WRITE TOOLS
# =============================================================================

def apply_leave(
    context: AIExecutionContext,
    leave_type_code: str,
    start_date: str,
    end_date: str,
    reason: str,
    is_half_day: bool = False,
    employee_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Applies for leave via `leave_service.apply_leave`.
    Enforces company & branch boundaries and leave balance validation.
    LEVEL_A for authorized HR/user.
    """
    db: Session = context.db
    leave_service.ensure_default_leave_types(db, context.company_id)

    if employee_id:
        target_emp = (
            db.query(Employee)
            .join(Branch, Employee.branch_id == Branch.id)
            .filter(Employee.id == employee_id, Branch.company_id == context.company_id)
            .first()
        )
    else:
        target_emp = (
            db.query(Employee)
            .join(Branch, Employee.branch_id == Branch.id)
            .filter(Employee.user_id == context.user.id, Branch.company_id == context.company_id)
            .first()
        )

    if not target_emp:
        raise ValueError("Target employee profile not found in this company.")

    if target_emp.branch_id:
        AIGuardrails.validate_branch_access(context, target_emp.branch_id)

    lt = (
        db.query(LeaveType)
        .filter(
            LeaveType.company_id == context.company_id,
            (LeaveType.code == leave_type_code) | (LeaveType.id == leave_type_code) | (LeaveType.name == leave_type_code),
        )
        .first()
    )
    if not lt:
        raise ValueError(f"Leave type '{leave_type_code}' not found for company.")

    payload = LeaveApplicationCreate(
        leave_type_id=lt.id,
        start_date=datetime.strptime(start_date, "%Y-%m-%d").date(),
        end_date=datetime.strptime(end_date, "%Y-%m-%d").date(),
        is_half_day=is_half_day,
        reason=reason,
    )
    app = leave_service.apply_leave(
        db=db,
        employee_id=target_emp.id,
        branch_id=target_emp.branch_id,
        user_id=context.user.id,
        payload=payload,
    )
    return {
        "status": "APPLIED",
        "application_id": app.id,
        "employee_id": app.employee_id,
        "leave_type": lt.code,
        "total_days": float(app.total_days),
        "leave_status": app.status,
    }


def approve_leave_application(
    context: AIExecutionContext,
    application_id: str,
    comments: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Approves a pending leave application via `leave_service.process_leave_approval`.
    LEVEL_B (Requires explicit Founder approval before executing).
    """
    db: Session = context.db
    app_row = (
        db.query(LeaveApplication)
        .join(Employee, LeaveApplication.employee_id == Employee.id)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(LeaveApplication.id == application_id, Branch.company_id == context.company_id)
        .first()
    )
    if not app_row:
        raise ValueError(f"Leave application '{application_id}' not found in this company.")
    if app_row.branch_id:
        AIGuardrails.validate_branch_access(context, app_row.branch_id)

    updated = leave_service.process_leave_approval(
        db=db,
        application_id=application_id,
        approver_user_id=context.user.id,
        action="Approved",
        comments=comments or "Approved via HUMEEN OS AI Governance Workflow",
    )
    return {
        "status": "APPROVED",
        "application_id": updated.id,
        "employee_id": updated.employee_id,
        "leave_status": updated.status,
    }


def reject_leave_application(
    context: AIExecutionContext,
    application_id: str,
    reason: str,
) -> Dict[str, Any]:
    """
    Rejects a pending leave application via `leave_service.process_leave_approval`.
    LEVEL_B (Requires explicit Founder approval before executing).
    """
    db: Session = context.db
    app_row = (
        db.query(LeaveApplication)
        .join(Employee, LeaveApplication.employee_id == Employee.id)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(LeaveApplication.id == application_id, Branch.company_id == context.company_id)
        .first()
    )
    if not app_row:
        raise ValueError(f"Leave application '{application_id}' not found in this company.")
    if app_row.branch_id:
        AIGuardrails.validate_branch_access(context, app_row.branch_id)

    updated = leave_service.process_leave_approval(
        db=db,
        application_id=application_id,
        approver_user_id=context.user.id,
        action="Rejected",
        comments=reason,
        rejection_reason=reason,
    )
    return {
        "status": "REJECTED",
        "application_id": updated.id,
        "employee_id": updated.employee_id,
        "leave_status": updated.status,
    }


def approve_attendance_correction(
    context: AIExecutionContext,
    correction_id: str,
    action: str = "Approved",
    manager_comment: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Reviews an attendance regularization request via `attendance_service.review_attendance_correction`.
    LEVEL_B (Requires explicit Founder approval before executing).
    """
    if action not in ("Approved", "Rejected"):
        raise ValueError("action must be 'Approved' or 'Rejected'.")

    db: Session = context.db
    corr = (
        db.query(AttendanceCorrection)
        .join(Employee, AttendanceCorrection.employee_id == Employee.id)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(AttendanceCorrection.id == correction_id, Branch.company_id == context.company_id)
        .first()
    )
    if not corr:
        raise ValueError(f"Attendance correction '{correction_id}' not found in company.")
    corr_branch = corr.record.branch_id if corr.record else None
    if corr_branch:
        AIGuardrails.validate_branch_access(context, corr_branch)

    updated = attendance_service.review_attendance_correction(
        db=db,
        correction_id=correction_id,
        reviewer_user_id=context.user.id,
        action=action,
        manager_comment=manager_comment,
    )
    return {
        "status": updated.status,
        "correction_id": updated.id,
        "attendance_record_id": updated.attendance_record_id,
    }


def update_employee_record(
    context: AIExecutionContext,
    employee_id: str,
    phone: Optional[str] = None,
    department_id: Optional[str] = None,
    designation_id: Optional[str] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Updates non-compensation fields on an employee profile with full audit history.
    LEVEL_B (Requires explicit Founder approval). Termination/salary changes remain NOT_IMPLEMENTED.
    """
    allowed_statuses = {"Active", "Probation", "On-Leave"}
    if status and status not in allowed_statuses:
        raise ValueError(f"Unsupported status '{status}'. Termination/Resignation workflows are not enabled for AI.")

    db: Session = context.db
    emp = (
        db.query(Employee)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(Employee.id == employee_id, Branch.company_id == context.company_id)
        .first()
    )
    if not emp:
        raise ValueError(f"Employee '{employee_id}' not found in company.")
    if emp.branch_id:
        AIGuardrails.validate_branch_access(context, emp.branch_id)

    changes = []
    if phone is not None:
        changes.append(f"phone:{emp.phone}->{phone}")
        emp.phone = phone
    if department_id is not None:
        dept = db.query(Department).filter(Department.id == department_id, Department.company_id == context.company_id).first()
        if not dept:
            raise ValueError(f"Department '{department_id}' not found in company.")
        changes.append(f"department:{emp.department_id}->{department_id}")
        emp.department_id = department_id
    if designation_id is not None:
        desig = db.query(Designation).join(Department).filter(
            Designation.id == designation_id, Department.company_id == context.company_id
        ).first()
        if not desig:
            raise ValueError(f"Designation '{designation_id}' not found in company.")
        changes.append(f"designation:{emp.designation_id}->{designation_id}")
        emp.designation_id = designation_id
    if status is not None:
        changes.append(f"status:{emp.status}->{status}")
        emp.status = status

    if changes:
        db.add(EmployeeHistory(
            employee_id=emp.id,
            event_type="ProfileUpdated",
            description="Updated via approved AI action: " + ", ".join(changes),
            effective_date=date.today(),
        ))
        _audit(db, context.user.id, "HR_EMPLOYEE_UPDATED", "employee", emp.id, "; ".join(changes))
        db.commit()
        db.refresh(emp)

    return {
        "status": "UPDATED",
        "employee_id": emp.id,
        "employee_code": emp.employee_code,
        "employee_status": emp.status,
        "changes": changes,
    }


# =============================================================================
# CRM WRITE TOOLS
# =============================================================================

def create_lead(
    context: AIExecutionContext,
    business_name: str,
    contact_person: str,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    estimated_value: float = 0.0,
    priority: str = "Medium",
    industry: Optional[str] = None,
    branch_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Creates a CRM lead in the default pipeline via `crm_service.create_lead`. LEVEL_A."""
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)
    if effective_branch:
        br = db.query(Branch).filter(Branch.id == effective_branch, Branch.company_id == context.company_id).first()
        if not br:
            raise ValueError(f"Branch '{effective_branch}' not found in company.")

    payload = LeadCreate(
        branch_id=effective_branch or context.user.default_branch_id,
        business_name=business_name,
        contact_person=contact_person,
        email=email,
        phone=phone,
        industry=industry,
        estimated_value=Decimal(str(estimated_value)),
        priority=priority,
    )
    lead = crm_service.create_lead(
        db=db,
        company_id=context.company_id,
        user_id=context.user.id,
        branch_id=effective_branch or context.user.default_branch_id,
        payload=payload,
    )
    return {
        "status": "CREATED",
        "lead_id": lead.id,
        "business_name": lead.business_name,
        "branch_id": lead.branch_id,
        "estimated_value": float(lead.estimated_value or 0),
    }


def update_lead(
    context: AIExecutionContext,
    lead_id: str,
    contact_person: Optional[str] = None,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    estimated_value: Optional[float] = None,
    priority: Optional[str] = None,
    requirements: Optional[str] = None,
) -> Dict[str, Any]:
    """Updates fields on an existing company/branch-scoped Lead with audit log. LEVEL_A."""
    db: Session = context.db
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.company_id == context.company_id).first()
    if not lead:
        raise ValueError(f"Lead '{lead_id}' not found in company.")
    if lead.branch_id:
        AIGuardrails.validate_branch_access(context, lead.branch_id)

    if contact_person is not None:
        lead.contact_person = contact_person
    if email is not None:
        lead.email = email
    if phone is not None:
        lead.phone = phone
    if estimated_value is not None:
        lead.estimated_value = Decimal(str(estimated_value))
    if priority is not None:
        lead.priority = priority
    if requirements is not None:
        lead.requirements = requirements

    _audit(db, context.user.id, "CRM_LEAD_UPDATED", "lead", lead.id, f"AI updated lead {lead.business_name}")
    db.commit()
    db.refresh(lead)
    return {
        "status": "UPDATED",
        "lead_id": lead.id,
        "business_name": lead.business_name,
        "estimated_value": float(lead.estimated_value or 0),
        "priority": lead.priority,
    }


def move_lead_stage(
    context: AIExecutionContext,
    lead_id: str,
    stage_name_or_id: str,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Moves a Lead across the 8-stage CRM pipeline via `crm_service.move_lead_stage`. LEVEL_A."""
    db: Session = context.db
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.company_id == context.company_id).first()
    if not lead:
        raise ValueError(f"Lead '{lead_id}' not found in company.")
    if lead.branch_id:
        AIGuardrails.validate_branch_access(context, lead.branch_id)

    pipeline = crm_service.ensure_default_pipeline(db, context.company_id)
    stage = (
        db.query(PipelineStage)
        .filter(
            PipelineStage.pipeline_id == (lead.pipeline_id or pipeline.id),
            (PipelineStage.id == stage_name_or_id) | (PipelineStage.name.ilike(stage_name_or_id)),
        )
        .first()
    )
    if not stage:
        raise ValueError(f"Pipeline stage '{stage_name_or_id}' not found in company pipeline.")

    updated = crm_service.move_lead_stage(db, lead, stage.id, context.user.id, notes=notes)
    return {
        "status": "STAGE_MOVED",
        "lead_id": updated.id,
        "stage_id": stage.id,
        "stage_name": stage.name,
        "lead_status": updated.status,
    }


def create_deal(
    context: AIExecutionContext,
    title: str,
    value: float,
    branch_id: Optional[str] = None,
    lead_id: Optional[str] = None,
    client_id: Optional[str] = None,
    expected_close_date: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Creates a commercial CRM Deal linked to company/branch.
    LEVEL_B (Requires explicit Founder approval before executing).
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)
    final_branch = effective_branch or context.user.default_branch_id

    if lead_id:
        lead = db.query(Lead).filter(Lead.id == lead_id, Lead.company_id == context.company_id).first()
        if not lead:
            raise ValueError(f"Lead '{lead_id}' not found in company.")
    if client_id:
        cl = db.query(Client).filter(Client.id == client_id, Client.company_id == context.company_id).first()
        if not cl:
            raise ValueError(f"Client '{client_id}' not found in company.")

    pipeline = crm_service.ensure_default_pipeline(db, context.company_id)
    first_stage = db.query(PipelineStage).filter(
        PipelineStage.pipeline_id == pipeline.id
    ).order_by(PipelineStage.order_index).first()

    deal = Deal(
        company_id=context.company_id,
        branch_id=final_branch,
        lead_id=lead_id,
        client_id=client_id,
        pipeline_id=pipeline.id,
        stage_id=first_stage.id if first_stage else None,
        owner_id=context.user.id,
        title=title,
        value=Decimal(str(value)),
        expected_close_date=datetime.strptime(expected_close_date, "%Y-%m-%d").date() if expected_close_date else None,
        status="Open",
    )
    db.add(deal)
    db.flush()
    _audit(db, context.user.id, "CRM_DEAL_CREATED", "deal", deal.id, f"Created deal {deal.title} (value={deal.value})")
    db.commit()
    db.refresh(deal)
    return {
        "status": "CREATED",
        "deal_id": deal.id,
        "title": deal.title,
        "value": float(deal.value),
        "deal_status": deal.status,
    }


# =============================================================================
# PROJECT WRITE TOOLS
# =============================================================================

def create_project(
    context: AIExecutionContext,
    name: str,
    code: Optional[str] = None,
    description: Optional[str] = None,
    priority: str = "Medium",
    budget: float = 0.0,
    branch_id: Optional[str] = None,
    start_date: Optional[str] = None,
    deadline: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Creates an engineering project + budget record via `project_service.create_project`.
    LEVEL_B (Requires explicit Founder approval).
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)
    final_branch = effective_branch or context.user.default_branch_id

    payload = ProjectCreate(
        branch_id=final_branch,
        name=name,
        code=code,
        description=description,
        priority=priority,
        budget=Decimal(str(budget)),
        start_date=datetime.strptime(start_date, "%Y-%m-%d").date() if start_date else None,
        deadline=datetime.strptime(deadline, "%Y-%m-%d").date() if deadline else None,
    )
    proj = project_service.create_project(db, context.company_id, context.user.id, final_branch, payload)
    return {
        "status": "CREATED",
        "project_id": proj.id,
        "name": proj.name,
        "code": proj.code,
        "budget": float(proj.budget or 0),
    }


def create_task(
    context: AIExecutionContext,
    project_id: str,
    title: str,
    description: Optional[str] = None,
    priority: str = "Medium",
    assigned_to_employee_id: Optional[str] = None,
    due_date: Optional[str] = None,
    estimated_hours: float = 0.0,
) -> Dict[str, Any]:
    """Creates a project task via `project_service.create_task` with tenant validation. LEVEL_A."""
    db: Session = context.db
    proj = db.query(Project).filter(Project.id == project_id, Project.company_id == context.company_id).first()
    if not proj:
        raise ValueError(f"Project '{project_id}' not found in company.")
    if proj.branch_id:
        AIGuardrails.validate_branch_access(context, proj.branch_id)

    if assigned_to_employee_id:
        emp = (
            db.query(Employee)
            .join(Branch, Employee.branch_id == Branch.id)
            .filter(Employee.id == assigned_to_employee_id, Branch.company_id == context.company_id)
            .first()
        )
        if not emp:
            raise ValueError(f"Employee '{assigned_to_employee_id}' not found in company.")

    payload = TaskCreate(
        title=title,
        description=description,
        priority=priority,
        assigned_to=assigned_to_employee_id,
        due_date=datetime.strptime(due_date, "%Y-%m-%d").date() if due_date else None,
        estimated_hours=Decimal(str(estimated_hours)),
    )
    task = project_service.create_task(db, project_id, context.user.id, payload)
    return {
        "status": "CREATED",
        "task_id": task.id,
        "project_id": task.project_id,
        "title": task.title,
        "task_status": task.status,
    }


def update_task(
    context: AIExecutionContext,
    task_id: str,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    assigned_to_employee_id: Optional[str] = None,
    completion_pct: Optional[int] = None,
) -> Dict[str, Any]:
    """Updates task state via `project_service.update_task` with tenant/branch validation. LEVEL_A."""
    db: Session = context.db
    row = (
        db.query(ProjectTask, Project)
        .join(Project, ProjectTask.project_id == Project.id)
        .filter(ProjectTask.id == task_id, Project.company_id == context.company_id)
        .first()
    )
    if not row:
        raise ValueError(f"Task '{task_id}' not found in company.")
    task, proj = row
    if proj.branch_id:
        AIGuardrails.validate_branch_access(context, proj.branch_id)

    if assigned_to_employee_id:
        emp = (
            db.query(Employee)
            .join(Branch, Employee.branch_id == Branch.id)
            .filter(Employee.id == assigned_to_employee_id, Branch.company_id == context.company_id)
            .first()
        )
        if not emp:
            raise ValueError(f"Employee '{assigned_to_employee_id}' not found in company.")

    payload = TaskUpdate(
        status=status,
        priority=priority,
        assigned_to=assigned_to_employee_id,
        completion_pct=completion_pct,
    )
    updated = project_service.update_task(db, task, context.user.id, payload)
    return {
        "status": "UPDATED",
        "task_id": updated.id,
        "task_status": updated.status,
        "completion_pct": updated.completion_pct,
    }


def assign_project_member(
    context: AIExecutionContext,
    project_id: str,
    employee_id: str,
    role: str = "Member",
) -> Dict[str, Any]:
    """Assigns a verified company employee to a branch-authorized project. LEVEL_A."""
    db: Session = context.db
    proj = db.query(Project).filter(Project.id == project_id, Project.company_id == context.company_id).first()
    if not proj:
        raise ValueError(f"Project '{project_id}' not found in company.")
    if proj.branch_id:
        AIGuardrails.validate_branch_access(context, proj.branch_id)

    emp = (
        db.query(Employee)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(Employee.id == employee_id, Branch.company_id == context.company_id)
        .first()
    )
    if not emp:
        raise ValueError(f"Employee '{employee_id}' not found in company.")

    existing = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.employee_id == employee_id,
    ).first()
    if existing:
        existing.role = role
        db.commit()
        return {"status": "ALREADY_ASSIGNED", "project_id": project_id, "employee_id": employee_id, "role": role}

    member = ProjectMember(project_id=project_id, employee_id=employee_id, role=role)
    db.add(member)
    _audit(db, context.user.id, "PROJECT_MEMBER_ASSIGNED", "project", project_id, f"Assigned employee {employee_id} as {role}")
    db.commit()
    return {"status": "ASSIGNED", "project_id": project_id, "employee_id": employee_id, "role": role}


def update_milestone(
    context: AIExecutionContext,
    milestone_id: str,
    status: Optional[str] = None,
    due_date: Optional[str] = None,
    title: Optional[str] = None,
) -> Dict[str, Any]:
    """Updates a project milestone with company/branch verification. LEVEL_A."""
    db: Session = context.db
    row = (
        db.query(ProjectMilestone, Project)
        .join(Project, ProjectMilestone.project_id == Project.id)
        .filter(ProjectMilestone.id == milestone_id, Project.company_id == context.company_id)
        .first()
    )
    if not row:
        raise ValueError(f"Milestone '{milestone_id}' not found in company.")
    ms, proj = row
    if proj.branch_id:
        AIGuardrails.validate_branch_access(context, proj.branch_id)

    if status is not None:
        if status not in ("Pending", "Completed"):
            raise ValueError("Milestone status must be 'Pending' or 'Completed'.")
        ms.status = status
    if due_date is not None:
        ms.due_date = datetime.strptime(due_date, "%Y-%m-%d").date()
    if title is not None:
        ms.title = title

    _audit(db, context.user.id, "PROJECT_MILESTONE_UPDATED", "project_milestone", ms.id, f"Updated milestone {ms.title} ({ms.status})")
    db.commit()
    db.refresh(ms)
    return {
        "status": "UPDATED",
        "milestone_id": ms.id,
        "title": ms.title,
        "milestone_status": ms.status,
    }
