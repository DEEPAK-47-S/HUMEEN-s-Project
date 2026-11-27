import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.ai.context import AIExecutionContext
from app.ai.guardrails import AIGuardrails
from app.models.projects import Project, ProjectTask, DailyWorkReport, ProjectMilestone
from app.models.employee import Employee

logger = logging.getLogger("humeen.ai.tools.projects")


def _resolve_branch_filter(context: AIExecutionContext, branch_id: Optional[str]) -> Optional[str]:
    """Helper to enforce branch isolation rules for Projects."""
    if branch_id:
        AIGuardrails.validate_branch_access(context, branch_id)
        return branch_id
    if not context.is_founder:
        return context.branch_scope
    return None


def get_projects(
    context: AIExecutionContext,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    branch_id: Optional[str] = None,
    limit: int = 20
) -> Dict[str, Any]:
    """
    Retrieves engineering and delivery projects with timeline, progress, and budget.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = _resolve_branch_filter(context, branch_id)

    query = db.query(Project)
    if effective_branch:
        query = query.filter(Project.branch_id == effective_branch)
    if status:
        query = query.filter(Project.status == status)
    if priority:
        query = query.filter(Project.priority == priority)

    total_projects = query.count()
    projects = query.order_by(Project.created_at.desc()).limit(limit).all()

    project_list = []
    for p in projects:
        project_list.append({
            "id": p.id,
            "code": p.code,
            "name": p.name,
            "category": p.category,
            "priority": p.priority,
            "status": p.status,
            "progress_pct": float(p.progress or 0.0),
            "start_date": str(p.start_date) if p.start_date else None,
            "deadline": str(p.deadline) if p.deadline else None,
            "budget": float(p.budget or 0.0),
            "branch_id": p.branch_id
        })

    return {
        "scope": effective_branch or "Universal",
        "total_projects": total_projects,
        "returned_count": len(project_list),
        "projects": project_list
    }


def get_project_progress(
    context: AIExecutionContext,
    project_id: str
) -> Dict[str, Any]:
    """
    Detailed progress breakdown of a specific project, including tasks and milestones.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return {"error": f"Project with ID '{project_id}' not found."}

    # Verify branch access
    if project.branch_id:
        AIGuardrails.validate_branch_access(context, project.branch_id)

    tasks_q = db.query(ProjectTask).filter(ProjectTask.project_id == project_id)
    total_tasks = tasks_q.count()
    completed_tasks = tasks_q.filter(ProjectTask.status == "COMPLETED").count()
    in_progress_tasks = tasks_q.filter(ProjectTask.status == "IN_PROGRESS").count()
    todo_tasks = tasks_q.filter(ProjectTask.status == "TODO").count()

    milestones_q = db.query(ProjectMilestone).filter(ProjectMilestone.project_id == project_id)
    milestones = []
    for m in milestones_q.all():
        milestones.append({
            "id": m.id,
            "title": m.title,
            "due_date": str(m.due_date) if m.due_date else None,
            "status": m.status
        })

    calc_progress = round((completed_tasks / total_tasks * 100), 1) if total_tasks > 0 else float(project.progress or 0.0)

    return {
        "project_id": project.id,
        "name": project.name,
        "code": project.code,
        "overall_status": project.status,
        "progress_pct": calc_progress,
        "deadline": str(project.deadline) if project.deadline else None,
        "task_breakdown": {
            "total": total_tasks,
            "completed": completed_tasks,
            "in_progress": in_progress_tasks,
            "todo": todo_tasks
        },
        "milestones": milestones
    }


def get_overdue_tasks(
    context: AIExecutionContext,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves all tasks that have exceeded their deadline and are not yet completed.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = _resolve_branch_filter(context, branch_id)

    today = date.today()
    query = (
        db.query(ProjectTask, Project.name.label("project_name"))
        .join(Project, ProjectTask.project_id == Project.id)
        .filter(ProjectTask.due_date < today)
        .filter(ProjectTask.status != "COMPLETED")
    )

    if effective_branch:
        query = query.filter(Project.branch_id == effective_branch)

    overdue_records = []
    for task, proj_name in query.limit(25).all():
        overdue_records.append({
            "task_id": task.id,
            "title": task.title,
            "project_name": proj_name,
            "priority": task.priority,
            "status": task.status,
            "due_date": str(task.due_date),
            "completion_pct": float(task.completion_pct or 0.0)
        })

    return {
        "scope": effective_branch or "Universal",
        "overdue_count": len(overdue_records),
        "tasks": overdue_records
    }


def get_team_workload(
    context: AIExecutionContext,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Aggregates active task allocations per team member to identify bottlenecks.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = _resolve_branch_filter(context, branch_id)

    query = (
        db.query(
            Employee.id,
            Employee.first_name,
            Employee.last_name,
            Employee.employee_code,
            func.count(ProjectTask.id).label("task_count")
        )
        .join(ProjectTask, ProjectTask.assigned_to == Employee.id)
        .filter(ProjectTask.status != "COMPLETED")
    )

    if effective_branch:
        query = query.filter(Employee.branch_id == effective_branch)

    results = query.group_by(Employee.id, Employee.first_name, Employee.last_name, Employee.employee_code).all()

    workload = []
    for r in results:
        workload.append({
            "employee_id": r.id,
            "employee_code": r.employee_code,
            "name": f"{r.first_name} {r.last_name}".strip(),
            "active_tasks": r.task_count
        })

    return {
        "scope": effective_branch or "Universal",
        "team_size_with_active_tasks": len(workload),
        "workload": workload
    }


def get_daily_work_reports(
    context: AIExecutionContext,
    report_date: Optional[str] = None,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves developer Daily Work Reports (DWR) including WIP tasks, blockers, and hours.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = _resolve_branch_filter(context, branch_id)

    query = (
        db.query(DailyWorkReport, Employee.first_name, Employee.last_name)
        .join(Employee, DailyWorkReport.employee_id == Employee.id)
    )

    if effective_branch:
        query = query.filter(DailyWorkReport.branch_id == effective_branch)
    if report_date:
        d = datetime.strptime(report_date, "%Y-%m-%d").date()
        query = query.filter(DailyWorkReport.report_date == d)

    reports = query.order_by(DailyWorkReport.created_at.desc()).limit(20).all()

    report_list = []
    blockers_count = 0
    for r, f_name, l_name in reports:
        has_blocker = bool(r.blockers and r.blockers.strip() and r.blockers.lower() != "none")
        if has_blocker:
            blockers_count += 1

        report_list.append({
            "id": r.id,
            "employee_name": f"{f_name} {l_name}".strip(),
            "report_date": str(r.report_date),
            "hours_worked": float(r.hours_worked or 0.0),
            "completed_tasks": r.completed_tasks,
            "wip_tasks": r.wip_tasks,
            "blockers": r.blockers,
            "manager_status": r.manager_status
        })

    return {
        "scope": effective_branch or "Universal",
        "total_reports": len(report_list),
        "reports_with_blockers": blockers_count,
        "reports": report_list
    }
