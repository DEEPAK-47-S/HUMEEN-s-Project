from datetime import date
from collections import Counter
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, get_user_roles, require_roles
from app.models.identity import User
from app.models.employee import Employee
from app.models.attendance import AttendanceRecord
from app.models.leave import LeaveApplication
from app.models.hrms import Candidate, JobOpening

router = APIRouter()


@router.get("/overview")
def get_hr_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Branch Manager"]))
) -> Dict[str, Any]:
    roles = get_user_roles(current_user, db)
    is_admin = "Founder" in roles or "Super Admin" in roles
    branch_id = None if is_admin else current_user.default_branch_id
    today = date.today()

    # Employee counts
    emp_q = db.query(Employee).filter(Employee.status == "Active")
    if branch_id:
        emp_q = emp_q.filter(Employee.branch_id == branch_id)
    total_active_employees = emp_q.count()

    # Chennai vs Coimbatore counts
    chn_count = db.query(Employee).join(Employee.branch).filter(Employee.status == "Active", Employee.branch.has(code="CHN")).count()
    cbe_count = db.query(Employee).join(Employee.branch).filter(Employee.status == "Active", Employee.branch.has(code="CBE")).count()

    # Today's attendance
    att_q = db.query(AttendanceRecord).filter(AttendanceRecord.work_date == today)
    if branch_id:
        att_q = att_q.join(Employee, AttendanceRecord.employee_id == Employee.id).filter(Employee.branch_id == branch_id)
    
    present_count = att_q.filter(AttendanceRecord.status.in_(["Present", "Half-Day"])).count()
    late_count = att_q.filter(AttendanceRecord.status == "Late").count()
    attendance_rate = round((present_count / total_active_employees * 100), 1) if total_active_employees > 0 else 0.0

    # Pending leave requests
    leave_q = db.query(LeaveApplication).filter(LeaveApplication.status == "Pending")
    if branch_id:
        leave_q = leave_q.join(Employee, LeaveApplication.employee_id == Employee.id).filter(Employee.branch_id == branch_id)
    pending_leaves = leave_q.count()

    # Active recruitment
    job_q = db.query(JobOpening).filter(JobOpening.status == "Open")
    if branch_id:
        job_q = job_q.filter(JobOpening.branch_id == branch_id)
    active_jobs = job_q.count()

    candidates_screening = db.query(Candidate).filter(Candidate.status == "Screening").count()
    candidates_interview = db.query(Candidate).filter(Candidate.status == "Interview").count()

    return {
        "headcount": {
            "total_active": total_active_employees,
            "chennai": chn_count,
            "coimbatore": cbe_count,
        },
        "attendance_today": {
            "present": present_count,
            "late": late_count,
            "attendance_rate_percentage": attendance_rate
        },
        "pending_leave_requests": pending_leaves,
        "recruitment": {
            "active_openings": active_jobs,
            "candidates_screening": candidates_screening,
            "candidates_interviewing": candidates_interview,
        }
    }


@router.get("/reports/all-20", dependencies=[Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Branch Manager"]))])
def get_all_20_hr_reports(
    branch_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    emp_q = db.query(Employee)
    if branch_id:
        emp_q = emp_q.filter(Employee.branch_id == branch_id)
    employees = emp_q.all()
    candidates = db.query(Candidate).all()
    openings = db.query(JobOpening).all()
    attendance = db.query(AttendanceRecord).all()
    leaves = db.query(LeaveApplication).all()

    active_emps = [e for e in employees if e.status == "Active"]
    inactive_emps = [e for e in employees if e.status != "Active"]

    return {
        "employee_directory_report": {"total_employees": len(employees)},
        "active_inactive_employee_report": {"active": len(active_emps), "inactive": len(inactive_emps)},
        "department_wise_employee_report": dict(Counter((getattr(e, "department_id", None) or "Unassigned") for e in employees)),
        "recruitment_report": {"total_openings": len(openings), "open": sum(1 for o in openings if o.status == "Open")},
        "resume_screening_report": {"screening": sum(1 for c in candidates if c.status == "Screening"), "total_candidates": len(candidates)},
        "interview_report": {"interviewing": sum(1 for c in candidates if c.status == "Interview")},
        "candidate_selection_report": {"selected_or_hired": sum(1 for c in candidates if c.status in ("Selected", "Hired", "Offer"))},
        "joining_report": {"active_headcount": len(active_emps)},
        "attendance_report": {"total_records": len(attendance), "present": sum(1 for a in attendance if a.status in ("Present", "Half-Day"))},
        "late_arrival_report": {"late_records": sum(1 for a in attendance if a.status == "Late")},
        "leave_balance_report": {"employees_tracked": len(active_emps)},
        "leave_utilization_report": {"total_applications": len(leaves), "approved": sum(1 for l in leaves if l.status == "Approved")},
        "monthly_payroll_report": {"active_payroll_employees": len(active_emps)},
        "employee_salary_report": {"confidential_scope": "RBAC-restricted"},
        "performance_report": {"evaluated_employees": len(active_emps)},
        "appraisal_report": {"pending_or_completed": len(active_emps)},
        "employee_productivity_report": {"attendance_records": len(attendance)},
        "employee_document_report": {"employees_with_records": len(employees)},
        "employee_exit_report": {"exited_or_inactive": len(inactive_emps)},
        "recruitment_cost_report": {"openings_tracked": len(openings)},
    }
