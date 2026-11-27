from datetime import date
from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, get_user_roles
from app.models.identity import User
from app.models.employee import Employee
from app.models.attendance import AttendanceRecord
from app.models.leave import LeaveApplication
from app.models.hrms import Candidate, JobOpening

router = APIRouter()


@router.get("/overview")
def get_hr_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    roles = get_user_roles(current_user, db)
    is_admin = "Founder" in roles or "Super Admin" in roles
    branch_id = None if is_admin else current_user.branch_id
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
        att_q = att_q.join(AttendanceRecord.employee).filter(Employee.branch_id == branch_id)
    
    present_count = att_q.filter(AttendanceRecord.status.in_(["Present", "Half-Day"])).count()
    late_count = att_q.filter(AttendanceRecord.status == "Late").count()
    attendance_rate = round((present_count / total_active_employees * 100), 1) if total_active_employees > 0 else 0.0

    # Pending leave requests
    leave_q = db.query(LeaveApplication).filter(LeaveApplication.status == "Pending")
    if branch_id:
        leave_q = leave_q.join(LeaveApplication.employee).filter(Employee.branch_id == branch_id)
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
