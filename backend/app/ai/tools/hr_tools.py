import logging
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.ai.context import AIExecutionContext
from app.ai.tools.common import (
    resolve_branch_filter,
    in_ci,
    EMPLOYEE_ACTIVE_STATUSES,
    EMPLOYEE_ON_LEAVE_STATUSES,
    EMPLOYEE_TERMINATED_STATUSES,
    ATTENDANCE_PRESENT_STATUSES,
    ATTENDANCE_HALF_DAY_STATUSES,
    ATTENDANCE_ABSENT_STATUSES,
    ATTENDANCE_LATE_STATUSES,
    LEAVE_PENDING_STATUSES,
    CANDIDATE_HIRED_STATUSES,
    CANDIDATE_SCREENING_STATUSES,
    REVIEW_COMPLETED_STATUSES,
)
from app.models.employee import Employee
from app.models.core import Department, Branch
from app.models.attendance import AttendanceRecord
from app.models.leave import LeaveBalance, LeaveApplication, LeaveType
from app.models.hrms import JobOpening, JobApplication, Candidate
from app.models.performance import PerformanceCycle, EmployeeReview

logger = logging.getLogger("humeen.ai.tools.hr")


def get_employee_summary(
    context: AIExecutionContext,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves company- and branch-scoped employee counts and department breakdown.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    base_q = (
        db.query(Employee)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(Branch.company_id == context.company_id)
    )
    if effective_branch:
        base_q = base_q.filter(Employee.branch_id == effective_branch)

    total_employees = base_q.count()
    active_employees = base_q.filter(in_ci(Employee.status, EMPLOYEE_ACTIVE_STATUSES)).count()
    on_leave_employees = base_q.filter(in_ci(Employee.status, EMPLOYEE_ON_LEAVE_STATUSES)).count()
    terminated_employees = base_q.filter(in_ci(Employee.status, EMPLOYEE_TERMINATED_STATUSES)).count()

    # Conditional outer join scoped to company (and branch when constrained)
    emp_sub = (
        db.query(Employee.department_id, func.count(Employee.id).label("cnt"))
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(Branch.company_id == context.company_id)
    )
    if effective_branch:
        emp_sub = emp_sub.filter(Employee.branch_id == effective_branch)
    emp_sub = emp_sub.group_by(Employee.department_id).subquery()

    dept_rows = (
        db.query(Department.name, func.coalesce(emp_sub.c.cnt, 0))
        .outerjoin(emp_sub, Department.id == emp_sub.c.department_id)
        .filter(Department.company_id == context.company_id)
        .all()
    )
    dept_counts = {name: int(cnt) for name, cnt in dept_rows}

    branch_info = "Universal (All Branches)" if not effective_branch else f"Branch {effective_branch}"

    return {
        "scope": branch_info,
        "total_headcount": total_employees,
        "active_count": active_employees,
        "on_leave_count": on_leave_employees,
        "terminated_count": terminated_employees,
        "department_distribution": dept_counts,
    }


def get_attendance_records(
    context: AIExecutionContext,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves attendance statistics, late arrivals, and overtime within a date range.
    Enforces company, branch, and identical date bounds on both counts and overtime.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    filters = [Branch.company_id == context.company_id]
    if effective_branch:
        filters.append(AttendanceRecord.branch_id == effective_branch)
    if date_from:
        d_from = datetime.strptime(date_from, "%Y-%m-%d").date()
        filters.append(AttendanceRecord.work_date >= d_from)
    if date_to:
        d_to = datetime.strptime(date_to, "%Y-%m-%d").date()
        filters.append(AttendanceRecord.work_date <= d_to)

    query = (
        db.query(AttendanceRecord)
        .join(Employee, AttendanceRecord.employee_id == Employee.id)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(*filters)
    )

    total_records = query.count()
    present_count = query.filter(in_ci(AttendanceRecord.status, ATTENDANCE_PRESENT_STATUSES)).count()
    late_count = query.filter(
        (AttendanceRecord.late_arrival_mins > 0)
        | in_ci(AttendanceRecord.status, ATTENDANCE_LATE_STATUSES)
    ).count()
    half_day_count = query.filter(in_ci(AttendanceRecord.status, ATTENDANCE_HALF_DAY_STATUSES)).count()
    absent_count = query.filter(in_ci(AttendanceRecord.status, ATTENDANCE_ABSENT_STATUSES)).count()

    ot_q = (
        db.query(func.coalesce(func.sum(AttendanceRecord.overtime_hours), 0.0))
        .select_from(AttendanceRecord)
        .join(Employee, AttendanceRecord.employee_id == Employee.id)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(*filters)
    )
    ot_hours = float(ot_q.scalar() or 0.0)

    return {
        "scope": effective_branch or "Universal",
        "total_records": total_records,
        "present_count": present_count,
        "late_arrivals": late_count,
        "half_day_count": half_day_count,
        "absent_count": absent_count,
        "total_overtime_hours": round(ot_hours, 2),
    }


def get_leave_balances(
    context: AIExecutionContext,
    employee_id: Optional[str] = None,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves company- and branch-scoped leave balances and pending application counts.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    query = (
        db.query(
            Employee.employee_code,
            Employee.first_name,
            Employee.last_name,
            LeaveType.name.label("leave_type"),
            LeaveBalance.allocated_days,
            LeaveBalance.used_days,
            LeaveBalance.remaining_days,
        )
        .join(Employee, LeaveBalance.employee_id == Employee.id)
        .join(Branch, Employee.branch_id == Branch.id)
        .join(LeaveType, LeaveBalance.leave_type_id == LeaveType.id)
        .filter(
            Branch.company_id == context.company_id,
            LeaveType.company_id == context.company_id,
        )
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
            "remaining_days": float(r.remaining_days or 0),
        })

    app_query = (
        db.query(LeaveApplication)
        .join(Employee, LeaveApplication.employee_id == Employee.id)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(
            Branch.company_id == context.company_id,
            in_ci(LeaveApplication.status, LEAVE_PENDING_STATUSES),
        )
    )
    if effective_branch:
        app_query = app_query.filter(Employee.branch_id == effective_branch)
    pending_leaves = app_query.count()

    return {
        "scope": effective_branch or "Universal",
        "pending_leave_requests_count": pending_leaves,
        "balances_sample": records,
        "count_returned": len(records),
    }


def get_recruitment_pipeline(
    context: AIExecutionContext,
    status: Optional[str] = None,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves job openings and candidate ATS stages strictly scoped by company and branch.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    jobs_q = db.query(JobOpening).filter(JobOpening.company_id == context.company_id)
    if effective_branch:
        jobs_q = jobs_q.filter(JobOpening.branch_id == effective_branch)
    if status:
        jobs_q = jobs_q.filter(func.lower(JobOpening.status) == status.lower())

    openings = []
    for j in jobs_q.all():
        app_count = db.query(JobApplication).filter(JobApplication.job_id == j.id).count()
        openings.append({
            "job_id": j.id,
            "title": j.title,
            "open_positions": j.open_positions,
            "status": j.status,
            "branch_id": j.branch_id,
            "applicant_count": app_count,
        })

    cand_q = db.query(Candidate).filter(Candidate.company_id == context.company_id)
    if effective_branch:
        # Restrict candidates exclusively to applications linked to this branch's job openings
        cand_q = (
            cand_q.join(JobApplication, JobApplication.candidate_id == Candidate.id)
            .join(JobOpening, JobApplication.job_id == JobOpening.id)
            .filter(
                JobOpening.company_id == context.company_id,
                JobOpening.branch_id == effective_branch,
            )
            .distinct()
        )

    all_cands = cand_q.all()
    total_candidates = len(all_cands)
    hired_candidates = sum(1 for c in all_cands if (c.status or "").lower() in [s.lower() for s in CANDIDATE_HIRED_STATUSES])
    screening_candidates = sum(1 for c in all_cands if (c.status or "").lower() in [s.lower() for s in CANDIDATE_SCREENING_STATUSES])

    return {
        "scope": effective_branch or "Universal",
        "active_job_openings": openings,
        "total_candidates": total_candidates,
        "hired_count": hired_candidates,
        "screening_count": screening_candidates,
    }


def get_performance_summary(
    context: AIExecutionContext,
    cycle_id: Optional[str] = None,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves appraisal cycle status, completion rates, and average numeric manager score.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    cycle_q = db.query(PerformanceCycle).filter(PerformanceCycle.company_id == context.company_id)
    if cycle_id:
        cycle_q = cycle_q.filter(PerformanceCycle.id == cycle_id)
    latest_cycle = cycle_q.order_by(PerformanceCycle.created_at.desc()).first()

    if not latest_cycle:
        return {
            "status": "NO_ACTIVE_CYCLE",
            "message": "No performance cycles found for this company.",
        }

    rev_q = (
        db.query(EmployeeReview)
        .join(Employee, EmployeeReview.employee_id == Employee.id)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(
            EmployeeReview.cycle_id == latest_cycle.id,
            Branch.company_id == context.company_id,
        )
    )
    if effective_branch:
        rev_q = rev_q.filter(Employee.branch_id == effective_branch)

    total_reviews = rev_q.count()
    completed_reviews = rev_q.filter(in_ci(EmployeeReview.status, REVIEW_COMPLETED_STATUSES)).count()

    avg_q = (
        db.query(func.avg(EmployeeReview.manager_score))
        .select_from(EmployeeReview)
        .join(Employee, EmployeeReview.employee_id == Employee.id)
        .join(Branch, Employee.branch_id == Branch.id)
        .filter(
            EmployeeReview.cycle_id == latest_cycle.id,
            Branch.company_id == context.company_id,
        )
    )
    if effective_branch:
        avg_q = avg_q.filter(Employee.branch_id == effective_branch)
    average_rating = float(avg_q.scalar() or 0.0)

    return {
        "scope": effective_branch or "Universal",
        "cycle_title": latest_cycle.title,
        "cycle_type": latest_cycle.cycle_type,
        "total_reviews": total_reviews,
        "completed_reviews": completed_reviews,
        "average_final_rating": round(average_rating, 2),
        "completion_rate_pct": round((completed_reviews / total_reviews * 100), 1) if total_reviews > 0 else 0.0,
    }


def get_hr_analytics(
    context: AIExecutionContext,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    High-level HR health executive briefing combining headcount, attendance, and recruitment.
    Level A - Read-Only tool.
    """
    emp_summary = get_employee_summary(context, branch_id=branch_id)
    att_summary = get_attendance_records(context, branch_id=branch_id)
    rec_summary = get_recruitment_pipeline(context, branch_id=branch_id)

    return {
        "executive_hr_briefing": {
            "scope": emp_summary["scope"],
            "headcount": emp_summary["total_headcount"],
            "active_workforce": emp_summary["active_count"],
            "today_present": att_summary["present_count"],
            "late_arrivals": att_summary["late_arrivals"],
            "total_open_job_postings": len(rec_summary.get("active_job_openings", [])),
            "department_breakdown": emp_summary["department_distribution"],
        }
    }
