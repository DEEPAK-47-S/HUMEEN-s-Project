import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.ai.context import AIExecutionContext
from app.ai.guardrails import AIGuardrails
from app.models.employee import Employee
from app.models.core import Department, Designation, Branch
from app.models.attendance import AttendanceRecord
from app.models.leave import LeaveBalance, LeaveApplication, LeaveType
from app.models.hrms import JobOpening, JobApplication, Candidate
from app.models.performance import PerformanceCycle, EmployeeReview

logger = logging.getLogger("humeen.ai.tools.hr")


def _resolve_branch_filter(context: AIExecutionContext, branch_id: Optional[str]) -> Optional[str]:
    """Helper to enforce branch isolation rules."""
    if branch_id:
        AIGuardrails.validate_branch_access(context, branch_id)
        return branch_id
    if not context.is_founder:
        return context.branch_scope
    return None


def get_employee_summary(
    context: AIExecutionContext,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves aggregated employee counts, department breakdown, and status metrics.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = _resolve_branch_filter(context, branch_id)

    query = db.query(Employee)
    if effective_branch:
        query = query.filter(Employee.branch_id == effective_branch)

    total_employees = query.count()
    active_employees = query.filter(Employee.status == "ACTIVE").count()
    on_leave_employees = query.filter(Employee.status == "ON_LEAVE").count()
    terminated_employees = query.filter(Employee.status == "TERMINATED").count()

    # Department breakdown
    dept_query = (
        db.query(Department.name, func.count(Employee.id))
        .join(Employee, Employee.department_id == Department.id, isouter=True)
    )
    if effective_branch:
        dept_query = dept_query.filter(Employee.branch_id == effective_branch)
    dept_counts = dict(dept_query.group_by(Department.name).all())

    # Branch list / info
    branch_info = "Universal (All Branches)" if not effective_branch else f"Branch {effective_branch}"

    return {
        "scope": branch_info,
        "total_headcount": total_employees,
        "active_count": active_employees,
        "on_leave_count": on_leave_employees,
        "terminated_count": terminated_employees,
        "department_distribution": dept_counts
    }


def get_attendance_records(
    context: AIExecutionContext,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves attendance statistics, late arrivals, and work hours within a date range.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = _resolve_branch_filter(context, branch_id)

    query = db.query(AttendanceRecord)
    if effective_branch:
        query = query.filter(AttendanceRecord.branch_id == effective_branch)
    if date_from:
        d_from = datetime.strptime(date_from, "%Y-%m-%d").date()
        query = query.filter(AttendanceRecord.work_date >= d_from)
    if date_to:
        d_to = datetime.strptime(date_to, "%Y-%m-%d").date()
        query = query.filter(AttendanceRecord.work_date <= d_to)

    total_records = query.count()
    present_count = query.filter(AttendanceRecord.status == "PRESENT").count()
    late_count = query.filter(AttendanceRecord.late_arrival_mins > 0).count()
    half_day_count = query.filter(AttendanceRecord.status == "HALF_DAY").count()
    absent_count = query.filter(AttendanceRecord.status == "ABSENT").count()

    total_ot = db.query(func.coalesce(func.sum(AttendanceRecord.overtime_hours), 0.0))
    if effective_branch:
        total_ot = total_ot.filter(AttendanceRecord.branch_id == effective_branch)
    ot_hours = float(total_ot.scalar() or 0.0)

    return {
        "scope": effective_branch or "Universal",
        "total_records": total_records,
        "present_count": present_count,
        "late_arrivals": late_count,
        "half_day_count": half_day_count,
        "absent_count": absent_count,
        "total_overtime_hours": ot_hours
    }


def get_leave_balances(
    context: AIExecutionContext,
    employee_id: Optional[str] = None,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves leave balances and quota allocations.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = _resolve_branch_filter(context, branch_id)

    query = (
        db.query(
            Employee.employee_code,
            Employee.first_name,
            Employee.last_name,
            LeaveType.name.label("leave_type"),
            LeaveBalance.allocated_days,
            LeaveBalance.used_days,
            LeaveBalance.remaining_days
        )
        .join(Employee, LeaveBalance.employee_id == Employee.id)
        .join(LeaveType, LeaveBalance.leave_type_id == LeaveType.id)
    )

    if effective_branch:
        query = query.filter(Employee.branch_id == effective_branch)
    if employee_id:
        query = query.filter(LeaveBalance.employee_id == employee_id)

    records = []
    for r in query.limit(50).all():
        records.append({
            "employee_code": r.employee_code,
            "employee_name": f"{r.first_name} {r.last_name}".strip(),
            "leave_type": r.leave_type,
            "allocated_days": float(r.allocated_days or 0),
            "used_days": float(r.used_days or 0),
            "remaining_days": float(r.remaining_days or 0)
        })

    # Also pending leave applications
    app_query = db.query(LeaveApplication).filter(LeaveApplication.status == "PENDING")
    if effective_branch:
        app_query = app_query.filter(LeaveApplication.branch_id == effective_branch)
    pending_leaves = app_query.count()

    return {
        "scope": effective_branch or "Universal",
        "pending_leave_requests_count": pending_leaves,
        "balances_sample": records,
        "count_returned": len(records)
    }


def get_recruitment_pipeline(
    context: AIExecutionContext,
    status: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves active job openings and recruitment candidate stages.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = _resolve_branch_filter(context, None)

    jobs_q = db.query(JobOpening)
    if effective_branch:
        jobs_q = jobs_q.filter(JobOpening.branch_id == effective_branch)
    if status:
        jobs_q = jobs_q.filter(JobOpening.status == status)

    openings = []
    for j in jobs_q.all():
        app_count = db.query(JobApplication).filter(JobApplication.job_id == j.id).count()
        openings.append({
            "job_id": j.id,
            "title": j.title,
            "open_positions": j.open_positions,
            "status": j.status,
            "applicant_count": app_count
        })

    cand_q = db.query(Candidate)
    total_candidates = cand_q.count()
    hired_candidates = cand_q.filter(Candidate.status == "HIRED").count()
    screening_candidates = cand_q.filter(Candidate.status == "SCREENING").count()

    return {
        "scope": effective_branch or "Universal",
        "active_job_openings": openings,
        "total_candidates": total_candidates,
        "hired_count": hired_candidates,
        "screening_count": screening_candidates
    }


def get_performance_summary(
    context: AIExecutionContext,
    cycle_id: Optional[str] = None,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves appraisal cycle status, review progress, and average ratings.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = _resolve_branch_filter(context, branch_id)

    cycle_q = db.query(PerformanceCycle)
    if cycle_id:
        cycle_q = cycle_q.filter(PerformanceCycle.id == cycle_id)
    latest_cycle = cycle_q.order_by(PerformanceCycle.created_at.desc()).first()

    if not latest_cycle:
        return {
            "status": "NO_ACTIVE_CYCLE",
            "message": "No performance cycles found in the system."
        }

    rev_q = db.query(EmployeeReview).filter(EmployeeReview.cycle_id == latest_cycle.id)
    if effective_branch:
        rev_q = rev_q.join(Employee, EmployeeReview.employee_id == Employee.id).filter(Employee.branch_id == effective_branch)

    total_reviews = rev_q.count()
    completed_reviews = rev_q.filter(EmployeeReview.status == "COMPLETED").count()
    avg_score = db.query(func.avg(EmployeeReview.final_rating)).filter(EmployeeReview.cycle_id == latest_cycle.id)
    if effective_branch:
        avg_score = avg_score.join(Employee, EmployeeReview.employee_id == Employee.id).filter(Employee.branch_id == effective_branch)
    average_rating = float(avg_score.scalar() or 0.0)

    return {
        "cycle_title": latest_cycle.title,
        "cycle_type": latest_cycle.cycle_type,
        "total_reviews": total_reviews,
        "completed_reviews": completed_reviews,
        "average_final_rating": round(average_rating, 2),
        "completion_rate_pct": round((completed_reviews / total_reviews * 100), 1) if total_reviews > 0 else 0.0
    }


def get_hr_analytics(
    context: AIExecutionContext,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    High-level HR health executive briefing combining headcount, attendance, and leave.
    Level A - Read-Only tool.
    """
    emp_summary = get_employee_summary(context, branch_id=branch_id)
    att_summary = get_attendance_records(context, branch_id=branch_id)
    rec_summary = get_recruitment_pipeline(context)

    return {
        "executive_hr_briefing": {
            "headcount": emp_summary["total_headcount"],
            "active_workforce": emp_summary["active_count"],
            "today_present": att_summary["present_count"],
            "late_arrivals": att_summary["late_arrivals"],
            "total_open_job_postings": len(rec_summary.get("active_job_openings", [])),
            "department_breakdown": emp_summary["department_distribution"]
        }
    }
