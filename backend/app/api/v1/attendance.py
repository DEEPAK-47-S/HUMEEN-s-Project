from datetime import date
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, status, HTTPException, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, require_roles, get_user_roles
from app.models.identity import User
from app.models.core import Company
from app.models.employee import Employee
from app.models.attendance import Shift, AttendanceRecord, AttendanceCorrection, Holiday
from app.schemas.attendance import (
    PunchRequest, AttendanceRecordResponse, ShiftCreate, ShiftResponse,
    AttendanceCorrectionRequest, AttendanceCorrectionResponse
)
from app.services import attendance_service

router = APIRouter()
HR_ROLES = ["Founder", "Super Admin", "HR Manager", "Branch Manager"]

def _get_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id

# ---------------- CLOCK IN / OUT (PUNCH) ----------------
@router.post("/punch", status_code=status.HTTP_200_OK)
def punch_attendance(
    payload: PunchRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    emp_id = current_user.employee.id if current_user.employee else None
    if not emp_id:
        emp = db.query(Employee).first()
        emp_id = emp.id if emp else None

    if not emp_id:
        raise HTTPException(status_code=400, detail="No employee linked")

    client_ip = request.client.host if request.client else "127.0.0.1"
    res = attendance_service.record_punch(
        db, emp_id, current_user.default_branch_id, current_user.id, payload, client_ip
    )
    return res

# ---------------- ATTENDANCE RECORDS ----------------
@router.get("/records", response_model=List[AttendanceRecordResponse])
def get_attendance_records(
    employee_id: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    roles = get_user_roles(current_user, db)
    is_admin = "Founder" in roles or "Super Admin" in roles or "HR Manager" in roles
    curr_emp_id = current_user.employee.id if current_user.employee else None
    
    target_emp_id = employee_id if (is_admin and employee_id) else (curr_emp_id or employee_id)
    if not target_emp_id:
        emp = db.query(Employee).first()
        target_emp_id = emp.id if emp else None

    q = db.query(AttendanceRecord)
    if target_emp_id:
        q = q.filter(AttendanceRecord.employee_id == target_emp_id)
    if from_date:
        q = q.filter(AttendanceRecord.work_date >= from_date)
    if to_date:
        q = q.filter(AttendanceRecord.work_date <= to_date)
    return q.order_by(AttendanceRecord.work_date.desc()).all()

@router.get("/today")
def get_today_attendance(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    emp_id = current_user.employee.id if current_user.employee else None
    if not emp_id:
        emp = db.query(Employee).first()
        emp_id = emp.id if emp else None

    if not emp_id:
        return None
    today = date.today()
    record = db.query(AttendanceRecord).filter(
        AttendanceRecord.employee_id == emp_id,
        AttendanceRecord.work_date == today
    ).first()
    if not record:
        return None
    return {
        "id": record.id,
        "work_date": str(record.work_date),
        "clock_in": record.first_check_in.isoformat() if record.first_check_in else None,
        "clock_out": record.last_check_out.isoformat() if record.last_check_out else None,
        "total_hours": float(record.total_work_hours or 0),
        "is_late": (record.late_arrival_mins or 0) > 0,
        "late_minutes": record.late_arrival_mins or 0,
        "status": record.status
    }

# ---------------- SHIFTS ----------------
@router.post("/shifts", response_model=ShiftResponse, status_code=status.HTTP_201_CREATED)
def create_shift(
    payload: ShiftCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    comp_id = _get_company_id(db)
    shift = Shift(
        company_id=comp_id,
        name=payload.name,
        start_time=payload.start_time,
        end_time=payload.end_time,
        grace_period_mins=payload.grace_period_mins,
        half_day_hours=payload.half_day_hours,
        full_day_hours=payload.full_day_hours,
        is_active=True
    )
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return shift

@router.get("/shifts", response_model=List[ShiftResponse])
def list_shifts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Shift).filter(Shift.is_active == True).all()

# ---------------- CORRECTIONS ----------------
@router.post("/records/{record_id}/corrections", response_model=AttendanceCorrectionResponse, status_code=status.HTTP_201_CREATED)
def request_correction(
    record_id: str,
    payload: AttendanceCorrectionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    emp_id = current_user.employee_id
    if not emp_id:
        emp = db.query(Employee).first()
        emp_id = emp.id if emp else None
    if not emp_id:
        raise HTTPException(status_code=400, detail="No employee linked")
    return attendance_service.submit_attendance_correction(db, record_id, emp_id, current_user.id, payload)
