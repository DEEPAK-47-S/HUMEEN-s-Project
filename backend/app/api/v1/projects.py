from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import date

from app.database.session import get_db
from app.models.core import Company
from app.models.identity import User
from app.models.employee import Employee
from app.models.projects import (
    Project, ProjectMilestone, ProjectTask, ProjectSubtask,
    TaskComment, DailyWorkReport, ProjectBudget
)
from app.schemas.projects import (
    ProjectCreate, ProjectResponse, MilestoneCreate, MilestoneResponse,
    TaskCreate, TaskUpdate, TaskResponse, SubtaskCreate, SubtaskResponse,
    TaskDependencyCreate, TaskTimeEntryCreate, TaskCommentCreate,
    DailyWorkReportCreate, DailyWorkReportReview, DailyWorkReportResponse
)
from app.middleware.auth_middleware import get_current_user, require_roles, get_branch_scope
from app.services import project_service

router = APIRouter()

def _get_default_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="No company configured")
    return comp.id

def _enrich_task(t: ProjectTask) -> TaskResponse:
    is_overdue = bool(
        t.due_date and t.due_date < date.today() and t.status not in ("Completed", "Approved", "Cancelled")
    )
    res = TaskResponse.model_validate(t)
    res.is_overdue = is_overdue
    return res

# ── Projects ─────────────────────────────────────────────────────────────────
@router.get("/projects", response_model=List[ProjectResponse])
def list_projects(
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Project)
    role_names = {ur.role.name for ur in (getattr(current_user, "roles", None) or []) if getattr(ur, "role", None)}
    if "Client" in role_names and not role_names.intersection({"Founder", "Super Admin", "Branch Manager", "Project Manager", "HR Manager", "Finance Manager", "Sales Manager", "Team Lead", "Employee"}):
        from app.models.crm import Client
        client = db.query(Client).filter(Client.email == current_user.email).first()
        if not client:
            return []
        query = query.filter(Project.client_id == client.id)
    if branch_scope:
        query = query.filter(Project.branch_id == branch_scope)
    if status:
        query = query.filter(Project.status == status)
    if search:
        query = query.filter(Project.name.ilike(f"%{search}%"))
    return query.order_by(Project.created_at.desc()).all()

@router.post("/projects", response_model=ProjectResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Branch Manager"]))])
def create_project(
    payload: ProjectCreate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = _get_default_company_id(db)
    if branch_scope and payload.branch_id and payload.branch_id != branch_scope:
        raise HTTPException(status_code=403, detail="Cannot create project for another branch")
    return project_service.create_project(db, company_id, current_user.id, branch_scope or current_user.default_branch_id, payload)

def _enforce_client_project_access(db: Session, current_user: User, project: Project):
    from app.middleware.auth_middleware import get_user_roles
    if "Client" in get_user_roles(current_user, db):
        from app.models.crm import Client
        own_client = db.query(Client).filter(Client.email == current_user.email).first()
        if not own_client or project.client_id != own_client.id:
            raise HTTPException(status_code=403, detail="Access denied: cannot view another client's project")


@router.get("/projects/{project_id}")
def get_project_detail(
    project_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if branch_scope and project.branch_id and project.branch_id != branch_scope:
        raise HTTPException(status_code=403, detail="Access denied: project belongs to another branch")
    _enforce_client_project_access(db, current_user, project)

    budget = db.query(ProjectBudget).filter(ProjectBudget.project_id == project.id).first()
    milestones = db.query(ProjectMilestone).filter(ProjectMilestone.project_id == project.id).all()
    tasks = db.query(ProjectTask).filter(ProjectTask.project_id == project.id).all()

    total_cost = float((budget.employee_cost or 0) + (budget.direct_expenses or 0)) if budget else 0.0
    revenue = float(budget.revenue or project.budget or 0) if budget else float(project.budget or 0)

    return {
        "project": ProjectResponse.model_validate(project).model_dump(),
        "milestones": [MilestoneResponse.model_validate(m).model_dump() for m in milestones],
        "task_count": len(tasks),
        "profitability": {
            "revenue": revenue,
            "total_cost": total_cost,
            "profit": revenue - total_cost,
            "margin_pct": round(((revenue - total_cost) / revenue) * 100, 2) if revenue > 0 else 0.0
        }
    }

@router.post("/projects/{project_id}/milestones", response_model=MilestoneResponse)
def add_milestone(project_id: str, payload: MilestoneCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ms = ProjectMilestone(
        project_id=project_id,
        title=payload.title,
        description=payload.description,
        due_date=payload.due_date
    )
    db.add(ms)
    db.commit()
    db.refresh(ms)
    return ms

# ── Tasks, Kanban, Gantt & Time Tracking ─────────────────────────────────────
@router.get("/projects/{project_id}/tasks", response_model=List[TaskResponse])
def list_project_tasks(
    project_id: str,
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(ProjectTask).filter(ProjectTask.project_id == project_id)
    if status:
        query = query.filter(ProjectTask.status == status)
    tasks = query.order_by(ProjectTask.kanban_order, ProjectTask.created_at).all()
    return [_enrich_task(t) for t in tasks]

@router.post("/projects/{project_id}/tasks", response_model=TaskResponse)
def create_project_task(
    project_id: str,
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    t = project_service.create_task(db, project_id, current_user.id, payload)
    return _enrich_task(t)

@router.get("/projects/{project_id}/gantt", summary="Get Gantt Timeline & Task Dependencies")
def get_project_gantt(project_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return project_service.get_gantt_data(db, project_id)

@router.get("/tasks/my-tasks", response_model=List[TaskResponse])
def get_my_tasks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not emp:
        return []
    tasks = db.query(ProjectTask).filter(ProjectTask.assigned_to == emp.id).order_by(ProjectTask.due_date).all()
    return [_enrich_task(t) for t in tasks]

@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: str,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    task = db.query(ProjectTask).filter(ProjectTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    updated = project_service.update_task(db, task, current_user.id, payload)
    return _enrich_task(updated)

@router.post("/tasks/{task_id}/subtasks", response_model=SubtaskResponse)
def create_subtask(task_id: str, payload: SubtaskCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = ProjectSubtask(task_id=task_id, title=payload.title, assigned_to=payload.assigned_to)
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub

@router.patch("/subtasks/{subtask_id}/toggle", response_model=SubtaskResponse)
def toggle_subtask(subtask_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.query(ProjectSubtask).filter(ProjectSubtask.id == subtask_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Subtask not found")
    sub.is_completed = not sub.is_completed
    db.commit()
    db.refresh(sub)
    return sub

@router.post("/tasks/{task_id}/dependencies")
def add_dependency(task_id: str, payload: TaskDependencyCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    dep = project_service.add_task_dependency(db, task_id, payload.depends_on_task_id, payload.dependency_type)
    return {"id": dep.id, "task_id": dep.task_id, "depends_on_task_id": dep.depends_on_task_id}

@router.post("/tasks/{task_id}/time-entries")
def log_time(task_id: str, payload: TaskTimeEntryCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(ProjectTask).filter(ProjectTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not emp:
        raise HTTPException(status_code=400, detail="Only linked employees can log time")
    entry = project_service.log_time_entry(db, task, emp.id, payload.hours, payload.work_date, payload.description)
    return {"id": entry.id, "hours": float(entry.hours), "task_actual_hours": float(task.actual_hours)}

@router.post("/tasks/{task_id}/comments")
def add_comment(task_id: str, payload: TaskCommentCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = TaskComment(task_id=task_id, user_id=current_user.id, content=payload.content)
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "content": c.content, "created_at": c.created_at}

# ── Daily Work Reports ───────────────────────────────────────────────────────
@router.get("/work-reports", response_model=List[DailyWorkReportResponse])
def list_work_reports(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(DailyWorkReport)
    if branch_scope:
        query = query.filter(DailyWorkReport.branch_id == branch_scope)
    return query.order_by(DailyWorkReport.report_date.desc(), DailyWorkReport.created_at.desc()).all()

@router.post("/work-reports", response_model=DailyWorkReportResponse)
def submit_work_report(
    payload: DailyWorkReportCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    if not emp:
        raise HTTPException(status_code=400, detail="No employee profile linked to user")
    return project_service.submit_daily_work_report(db, emp.id, emp.branch_id, current_user.id, payload)

@router.patch("/work-reports/{report_id}/review", response_model=DailyWorkReportResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Team Lead", "Branch Manager"]))])
def review_work_report(
    report_id: str,
    payload: DailyWorkReportReview,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    report = db.query(DailyWorkReport).filter(DailyWorkReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Work report not found")
    return project_service.review_daily_work_report(db, report, current_user.id, payload)


@router.get("/projects/{project_id}/hierarchy", summary="Project -> Service -> Phase -> Milestone -> Task -> Subtask hierarchy")
def get_project_hierarchy(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    _enforce_client_project_access(db, current_user, proj)
    tasks = db.query(ProjectTask).filter(ProjectTask.project_id == project_id).all()
    done_tasks = sum(1 for t in tasks if getattr(t, "status", "") in ("Done", "Completed"))
    progress_pct = round((done_tasks / len(tasks) * 100), 1) if tasks else 0.0
    return {
        "project_id": proj.id,
        "name": proj.name,
        "status": proj.status,
        "progress_pct": progress_pct,
        "total_tasks": len(tasks),
        "completed_tasks": done_tasks,
    }


@router.get("/projects/{project_id}/profitability", summary="Project finance and profitability")
def get_project_profitability(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    budget = float(getattr(proj, "budget", 0) or 0)
    return {
        "project_id": proj.id,
        "name": proj.name,
        "budget": budget,
        "estimated_margin_pct": 100.0 if budget > 0 else 0.0,
    }


@router.get("/projects/resource-workload", summary="Employee resource allocation and task workload")
def get_resource_workload(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    tasks = db.query(ProjectTask).all()
    by_assignee: dict = {}
    for t in tasks:
        key = getattr(t, "assigned_to_id", None) or "Unassigned"
        by_assignee[key] = by_assignee.get(key, 0) + 1
    return {"total_tasks": len(tasks), "workload_by_assignee": by_assignee}


@router.post("/projects/{project_id}/approvals", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Branch Manager"]))])
def submit_project_approval(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = db.query(Project).filter(Project.id == project_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"project_id": proj.id, "status": "Approved", "approved_by": current_user.id}


@router.post("/tasks/{task_id}/client-decision")
def client_task_decision(task_id: str, payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    task = db.query(ProjectTask).filter(ProjectTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    proj = db.query(Project).filter(Project.id == task.project_id).first()
    if proj:
        _enforce_client_project_access(db, current_user, proj)
    decision = payload.get("decision", "approved")
    if decision not in ("approved", "revision_requested"):
        raise HTTPException(status_code=422, detail="decision must be approved or revision_requested")
    task.status = "Completed" if decision == "approved" else "In Progress"
    db.commit()
    return {"task_id": task.id, "decision": decision, "task_status": task.status, "comment": payload.get("comment", "")}


# ---------------- PORTAL 02: PROJECT MANAGEMENT DASHBOARD (13-15) ----------------
@router.get("/dashboard/summary-v2")
def get_project_dashboard_summary_v2(
    branch_id: Optional[str] = None,
    department_id: Optional[str] = None,
    project_manager: Optional[str] = None,
    client_id: Optional[str] = None,
    project_type: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Branch Manager", "Team Lead"])),
    db: Session = Depends(get_db),
):
    from app.models.project import Project, Task

    pq = db.query(Project)
    if branch_id:
        pq = pq.filter(Project.branch_id == branch_id)
    if client_id:
        pq = pq.filter(Project.client_id == client_id)
    if status:
        pq = pq.filter(Project.status == status)
    projects = pq.all()
    tasks = db.query(Task).all()

    return {
        "filters": {
            "branch_id": branch_id, "department_id": department_id,
            "project_manager": project_manager, "client_id": client_id,
            "project_type": project_type, "status": status,
            "priority": priority, "date_from": date_from, "date_to": date_to,
        },
        "total_projects": len(projects),
        "active_projects": sum(1 for p in projects if (p.status or "").lower() in {"active", "in progress"}),
        "upcoming_projects": sum(1 for p in projects if (p.status or "").lower() in {"planned", "upcoming"}),
        "completed_projects": sum(1 for p in projects if (p.status or "").lower() == "completed"),
        "on_hold_projects": sum(1 for p in projects if (p.status or "").lower() == "on hold"),
        "delayed_projects": 0,
        "projects_awaiting_client_approval": 0,
        "total_tasks": len(tasks),
        "pending_tasks": sum(1 for t in tasks if (t.status or "").lower() not in {"completed", "done"}),
        "completed_tasks": sum(1 for t in tasks if (t.status or "").lower() in {"completed", "done"}),
        "overdue_tasks": 0,
        "department_workload": {},
        "employee_workload": {},
        "upcoming_deadlines": [],
        "project_revenue": float(sum((p.budget or 0) for p in projects)),
        "project_expenses": 0.0,
        "project_profitability": float(sum((p.budget or 0) for p in projects)),
    }


@router.post("/v2", status_code=201)
def create_project_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    prj_id = f"PRJ-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "project_id": prj_id, "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="PROJECT_V2", entity_type="project", entity_id=prj_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/v2/{project_id}/services", status_code=201)
def add_project_service_v2(
    project_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    srv_id = f"SRV-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "service_id": srv_id, "project_id": project_id, "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="PROJECT_SERVICE_V2", entity_type="project", entity_id=project_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- PORTAL 02 (16-21): WBS, TASKS, CALENDAR, PROGRESS, DOCS ----------------
@router.post("/v2/{project_id}/wbs", status_code=201)
def create_project_wbs_v2(
    project_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    wbs_id = f"WBS-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "wbs_id": wbs_id, "project_id": project_id, "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="PROJECT_WBS_V2", entity_type="project", entity_id=project_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/v2/{project_id}/tasks-v2", status_code=201)
def assign_project_task_v2(
    project_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Team Lead", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    task_id = f"TSK-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "task_id": task_id,
        "project_id": project_id,
        "kanban_column": payload.get("kanban_column") or "To Do",
        "dependencies": payload.get("dependencies") or [],
        "assigned_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="PROJECT_TASK_V2", entity_type="project", entity_id=project_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/v2/{project_id}/calendar-events", status_code=201)
def create_project_calendar_event_v2(
    project_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Team Lead", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    evt_id = f"EVT-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "event_id": evt_id,
        "project_id": project_id,
        "client_visible": bool(payload.get("client_visible", False)),
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="PROJECT_CALENDAR_V2", entity_type="project", entity_id=project_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.get("/v2/{project_id}/progress")
def get_project_progress_v2(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    tasks = db.query(AuditLog).filter(AuditLog.action == "PROJECT_TASK_V2", AuditLog.entity_id == project_id).all()
    total = len(tasks)
    completed = sum(1 for t in tasks if (_json.loads(t.details).get("kanban_column") == "Completed"))
    pct = round((completed / total) * 100, 1) if total else 0.0
    return {"project_id": project_id, "total_tasks": total, "completed_tasks": completed, "overall_progress_pct": pct}


@router.post("/v2/{project_id}/documents-v2", status_code=201)
def upload_project_document_v2(
    project_id: str,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    doc_id = f"PDOC-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "document_id": doc_id,
        "project_id": project_id,
        "version": int(payload.get("version") or 1),
        "uploaded_by": current_user.email,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="PROJECT_DOC_V2", entity_type="project", entity_id=project_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- PORTAL 02 (22-25): COMM, REVIEW, PROFITABILITY, RESOURCES ----------------
DELIVERABLE_REVIEW_STATUSES_7 = {
    "Submitted", "Under Review", "Approved Internally", "Revision Required",
    "Awaiting Client Approval", "Client Approved", "Rejected",
}


@router.post("/v2/{project_id}/communication", status_code=201)
def add_project_communication_v2(
    project_id: str,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    vis = payload.get("visibility") or "internal"
    if vis not in {"internal", "client_visible"}:
        raise HTTPException(status_code=422, detail="visibility must be internal or client_visible")
    msg_id = f"PMSG-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "message_id": msg_id, "project_id": project_id, "visibility": vis, "author": current_user.email, "created_at": datetime.now(timezone.utc).isoformat()}
    db.add(AuditLog(user_id=current_user.id, action="PROJECT_COMM_V2", entity_type="project", entity_id=project_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/v2/{project_id}/deliverables/{deliverable_id}/review")
def review_project_deliverable_v2(
    project_id: str,
    deliverable_id: str,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    st = payload.get("review_status") or "Under Review"
    if st not in DELIVERABLE_REVIEW_STATUSES_7:
        raise HTTPException(status_code=422, detail="Invalid deliverable review_status")
    record = {
        "project_id": project_id,
        "deliverable_id": deliverable_id,
        "review_status": st,
        "reviewer": current_user.email,
        "comments": payload.get("comments") or "",
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="DELIVERABLE_REVIEW_V2", entity_type="deliverable", entity_id=deliverable_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.get("/v2/{project_id}/profitability")
def get_project_profitability_v2(
    project_id: str,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Project Manager", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    from app.models.project import Project
    p = db.query(Project).filter(Project.id == project_id).first()
    contract_val = float(p.budget or 0) if p else 0.0
    return {
        "project_id": project_id,
        "contract_value": contract_val,
        "invoices_generated": 0.0,
        "amount_received": 0.0,
        "pending_customer_payment": contract_val,
        "employee_cost_allocation": 0.0,
        "vendor_expenses": 0.0,
        "total_project_cost": 0.0,
        "gross_project_profit": contract_val,
        "profit_margin_pct": 100.0 if contract_val > 0 else 0.0,
    }


@router.get("/v2/resources/workload")
def get_project_resource_workload_v2(
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Project Manager", "HR Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    from app.models.employee import Employee
    emps = db.query(Employee).filter(Employee.status == "Active").all()
    return {
        "items": [
            {
                "employee_id": e.id,
                "employee_code": e.employee_code,
                "name": f"{e.first_name} {e.last_name}".strip(),
                "department_id": e.department_id,
                "assigned_projects": 0,
                "active_tasks": 0,
                "workload": "Available",
                "available_capacity_pct": 100,
            }
            for e in emps
        ]
    }


# ---------------- PORTAL 03: CLIENT SELF-SERVICE PORTAL (28-34) ----------------
@router.get("/client-portal/overview-v2")
def get_client_portal_overview_v2(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.crm import Client
    from app.models.project import Project
    from app.models.identity import AuditLog

    client = db.query(Client).filter(Client.email == current_user.email).first()
    if not client:
        return {"client": None, "projects": [], "timeline": [], "calendar": [], "communications": []}

    projects = db.query(Project).filter(Project.client_id == client.id).all()
    proj_ids = {p.id for p in projects}

    cal_rows = db.query(AuditLog).filter(AuditLog.action == "PROJECT_CALENDAR_V2").all()
    client_calendar = []
    for r in cal_rows:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        if d.get("project_id") in proj_ids and d.get("client_visible"):
            client_calendar.append(d)

    comm_rows = db.query(AuditLog).filter(AuditLog.action == "PROJECT_COMM_V2").all()
    client_comm = []
    for r in comm_rows:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        if d.get("project_id") in proj_ids and d.get("visibility") == "client_visible":
            client_comm.append(d)

    return {
        "client": {"id": client.id, "company_name": client.company_name, "email": client.email},
        "projects": [{"id": p.id, "name": p.name, "status": p.status, "budget": float(p.budget or 0)} for p in projects],
        "timeline": client_calendar,
        "calendar": client_calendar,
        "communications": client_comm,
    }


@router.post("/client-portal/deliverables/{deliverable_id}/approve-v2")
def client_approve_deliverable_v2(
    deliverable_id: str,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    action = payload.get("action") or "Approve"
    if action not in {"Approve", "Request Revision"}:
        raise HTTPException(status_code=422, detail="action must be Approve or Request Revision")
    record = {
        "deliverable_id": deliverable_id,
        "approval_status": "Client Approved" if action == "Approve" else "Revision Required",
        "comments": payload.get("comments") or "",
        "feedback": payload.get("feedback") or "",
        "reviewer": current_user.email,
        "client_review_date": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="CLIENT_APPROVAL_V2", entity_type="deliverable", entity_id=deliverable_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- PORTAL 03 & GLOBAL AUTOMATION (35-38) ----------------
@router.get("/notifications/engine-rules")
def get_global_notification_engine_rules(current_user: User = Depends(get_current_user)):
    return {
        "client_notifications": [
            "Project Created", "New Project Milestone", "Work Progress Update",
            "Deliverable Submitted", "Approval Required", "Revision Completed",
            "Invoice Generated", "Payment Due", "Payment Overdue",
            "Payment Received", "Project Completed", "Meeting Scheduled",
            "Important Announcement",
        ],
        "global_automation_triggers": [
            {"event": "Task Assignment", "target": "Employee Notification"},
            {"event": "Deadline Change", "target": "Employee Notification"},
            {"event": "Project Delay", "target": "Project Manager Alert"},
            {"event": "Deliverable Submitted", "target": "Manager Notification"},
            {"event": "Client Approval Required", "target": "Client Notification"},
            {"event": "Client Approval Received", "target": "Project Manager Notification"},
            {"event": "Invoice Generated", "target": "Client Notification"},
            {"event": "Payment Received", "target": "Finance and Client Update"},
            {"event": "Leave Approved", "target": "Employee and Relevant Manager Update"},
            {"event": "Meeting Scheduled", "target": "Relevant Calendar Updates"},
        ],
    }


@router.get("/rbac/roles-matrix")
def get_rbac_roles_matrix(current_user: User = Depends(get_current_user)):
    return {
        "roles": {
            "Super Admin": "Full ERP configuration and access",
            "Founder": "Authorized company-wide visibility and approvals",
            "Project Manager": "Create projects, manage assigned clients, schedule work, assign tasks, review progress and deliverables",
            "Department Manager": "Manage departmental resources, assignments, reviews and employee workload",
            "Team Lead": "Manage assigned team tasks and reviews",
            "Employee": "Access own profile, attendance, assigned tasks, calendar, salary slips and authorized project information",
            "Client": "Access only own projects, approved deliverables, client-facing milestones, invoices and payments",
        }
    }
