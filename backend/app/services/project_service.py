from sqlalchemy.orm import Session
from fastapi import HTTPException
from datetime import date
from decimal import Decimal
from typing import Optional, List, Dict, Any

from app.models.identity import AuditLog
from app.models.projects import (
    Project, ProjectMember, ProjectMilestone, ProjectTask, ProjectSubtask,
    TaskDependency, TaskComment, TaskTimeEntry, ProjectApproval,
    DailyWorkReport, ProjectBudget
)
from app.schemas.projects import ProjectCreate, TaskCreate, TaskUpdate, DailyWorkReportCreate, DailyWorkReportReview

def _log_audit(db: Session, user_id: Optional[str], action: str, entity_type: str, entity_id: str, details: str):
    db.add(AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details
    ))

def create_project(db: Session, company_id: str, user_id: str, branch_id: Optional[str], payload: ProjectCreate) -> Project:
    project = Project(
        company_id=company_id,
        branch_id=payload.branch_id or branch_id,
        department_id=payload.department_id,
        client_id=payload.client_id,
        manager_id=payload.manager_id,
        name=payload.name,
        code=payload.code,
        description=payload.description,
        category=payload.category,
        priority=payload.priority,
        status=payload.status,
        start_date=payload.start_date,
        deadline=payload.deadline,
        budget=payload.budget,
        progress=0
    )
    db.add(project)
    db.flush()

    # Budget record
    db.add(ProjectBudget(
        project_id=project.id,
        allocated_budget=payload.budget,
        revenue=payload.budget
    ))

    # Members
    for emp_id in payload.member_ids:
        db.add(ProjectMember(project_id=project.id, employee_id=emp_id, role="Member"))

    _log_audit(db, user_id, "PROJECT_CREATED", "project", project.id, f"Created project {project.name}")
    db.commit()
    db.refresh(project)
    return project

def recalculate_project_progress(db: Session, project_id: str):
    tasks = db.query(ProjectTask).filter(
        ProjectTask.project_id == project_id,
        ProjectTask.status != "Cancelled"
    ).all()
    if not tasks:
        return
    avg_pct = sum(t.completion_pct for t in tasks) // len(tasks)
    project = db.query(Project).filter(Project.id == project_id).first()
    if project:
        project.progress = avg_pct

def create_task(db: Session, project_id: str, user_id: str, payload: TaskCreate) -> ProjectTask:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    task = ProjectTask(
        project_id=project_id,
        milestone_id=payload.milestone_id,
        assigned_to=payload.assigned_to,
        assigned_by=user_id,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        status=payload.status,
        start_date=payload.start_date,
        due_date=payload.due_date,
        estimated_hours=payload.estimated_hours,
        requires_approval=payload.requires_approval,
        completion_pct=100 if payload.status in ("Completed", "Approved") else 0
    )
    db.add(task)
    db.flush()
    recalculate_project_progress(db, project_id)
    _log_audit(db, user_id, "TASK_CREATED", "task", task.id, f"Created task '{task.title}' in project {project.name}")
    db.commit()
    db.refresh(task)
    return task

def update_task(db: Session, task: ProjectTask, user_id: str, payload: TaskUpdate) -> ProjectTask:
    update_data = payload.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        setattr(task, k, v)

    if payload.status in ("Completed", "Approved") and payload.completion_pct is None:
        task.completion_pct = 100
    elif payload.status == "In Progress" and task.completion_pct == 0:
        task.completion_pct = 25

    db.flush()
    recalculate_project_progress(db, task.project_id)
    _log_audit(db, user_id, "TASK_UPDATED", "task", task.id, f"Updated task '{task.title}' (status={task.status})")
    db.commit()
    db.refresh(task)
    return task

def add_task_dependency(db: Session, task_id: str, depends_on_task_id: str, dependency_type: str = "FS") -> TaskDependency:
    if task_id == depends_on_task_id:
        raise HTTPException(status_code=400, detail="A task cannot depend on itself")

    # Prevent circular dependency (check if depends_on_task_id already depends on task_id)
    reverse = db.query(TaskDependency).filter(
        TaskDependency.task_id == depends_on_task_id,
        TaskDependency.depends_on_task_id == task_id
    ).first()
    if reverse:
        raise HTTPException(status_code=400, detail="Circular task dependency detected")

    existing = db.query(TaskDependency).filter(
        TaskDependency.task_id == task_id,
        TaskDependency.depends_on_task_id == depends_on_task_id
    ).first()
    if existing:
        return existing

    dep = TaskDependency(
        task_id=task_id,
        depends_on_task_id=depends_on_task_id,
        dependency_type=dependency_type
    )
    db.add(dep)
    db.commit()
    db.refresh(dep)
    return dep

def log_time_entry(db: Session, task: ProjectTask, employee_id: str, hours: Decimal, work_date: Optional[date], description: Optional[str]) -> TaskTimeEntry:
    entry = TaskTimeEntry(
        task_id=task.id,
        employee_id=employee_id,
        hours=hours,
        work_date=work_date or date.today(),
        description=description
    )
    db.add(entry)
    task.actual_hours = (task.actual_hours or Decimal("0.00")) + hours
    db.commit()
    db.refresh(entry)
    return entry

def get_gantt_data(db: Session, project_id: str) -> Dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    tasks = db.query(ProjectTask).filter(ProjectTask.project_id == project_id).order_by(ProjectTask.start_date, ProjectTask.created_at).all()
    task_ids = [t.id for t in tasks]
    deps = db.query(TaskDependency).filter(TaskDependency.task_id.in_(task_ids)).all() if task_ids else []

    return {
        "project": {
            "id": project.id,
            "name": project.name,
            "start_date": project.start_date,
            "deadline": project.deadline,
            "progress": project.progress
        },
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "start_date": t.start_date or project.start_date,
                "due_date": t.due_date or project.deadline,
                "status": t.status,
                "priority": t.priority,
                "completion_pct": t.completion_pct,
                "assigned_to": t.assigned_to
            }
            for t in tasks
        ],
        "dependencies": [
            {
                "id": d.id,
                "task_id": d.task_id,
                "depends_on_task_id": d.depends_on_task_id,
                "type": d.dependency_type
            }
            for d in deps
        ]
    }

def submit_daily_work_report(db: Session, employee_id: str, branch_id: Optional[str], user_id: str, payload: DailyWorkReportCreate) -> DailyWorkReport:
    report = DailyWorkReport(
        employee_id=employee_id,
        branch_id=branch_id,
        report_date=payload.report_date or date.today(),
        completed_tasks=payload.completed_tasks,
        wip_tasks=payload.wip_tasks,
        blockers=payload.blockers,
        hours_worked=payload.hours_worked,
        tomorrows_plan=payload.tomorrows_plan,
        manager_status="Submitted"
    )
    db.add(report)
    db.flush()
    _log_audit(db, user_id, "DWR_SUBMITTED", "daily_work_report", report.id, f"Submitted work report for {report.report_date}")
    db.commit()
    db.refresh(report)
    return report

def review_daily_work_report(db: Session, report: DailyWorkReport, reviewer_user_id: str, payload: DailyWorkReportReview) -> DailyWorkReport:
    report.manager_status = payload.manager_status
    report.manager_comment = payload.manager_comment
    report.reviewed_by = reviewer_user_id
    _log_audit(db, reviewer_user_id, "DWR_REVIEWED", "daily_work_report", report.id, f"Reviewed DWR: {payload.manager_status}")
    db.commit()
    db.refresh(report)
    return report
