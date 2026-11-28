from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.orm import Session
from datetime import date

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, require_roles, get_user_roles
from app.models.identity import User
from app.models.core import Company
from app.models.employee import Employee
from app.models.leave import LeaveType, LeaveBalance, LeaveApplication
from app.schemas.leave import (
    LeaveTypeCreate, LeaveTypeResponse, LeaveBalanceResponse,
    LeaveApplicationCreate, LeaveApplicationResponse, LeaveApprovalAction
)
from app.services import leave_service

router = APIRouter()
HR_ROLES = ["Founder", "Super Admin", "HR Manager", "Branch Manager"]

def _get_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id

# ---------------- LEAVE TYPES ----------------
@router.post("/types", response_model=LeaveTypeResponse, status_code=status.HTTP_201_CREATED)
def create_type(
    payload: LeaveTypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    comp_id = _get_company_id(db)
    lt = LeaveType(
        company_id=comp_id,
        name=payload.name,
        code=payload.code,
        annual_quota=payload.annual_quota,
        is_carry_forward=payload.is_carry_forward,
        is_paid=payload.is_paid
    )
    db.add(lt)
    db.commit()
    db.refresh(lt)
    return lt

@router.get("/types", response_model=List[LeaveTypeResponse])
def list_types(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    comp_id = _get_company_id(db)
    leave_service.ensure_default_leave_types(db, comp_id)
    return db.query(LeaveType).filter(LeaveType.company_id == comp_id).all()

# ---------------- LEAVE BALANCES ----------------
@router.get("/balances", response_model=List[LeaveBalanceResponse])
def get_balances(
    employee_id: Optional[str] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    comp_id = _get_company_id(db)
    leave_service.ensure_default_leave_types(db, comp_id)
    
    curr_emp_id = current_user.employee.id if current_user.employee else None
    target_emp_id = employee_id or curr_emp_id
    if not target_emp_id:
        emp = db.query(Employee).first()
        target_emp_id = emp.id if emp else None

    if not target_emp_id:
        return []

    y = year or date.today().year
    balances = db.query(LeaveBalance).filter(
        LeaveBalance.employee_id == target_emp_id,
        LeaveBalance.year == y
    ).all()

    # If no balances yet initialized for this employee, initialize with default leave types
    if not balances:
        all_types = db.query(LeaveType).filter(LeaveType.company_id == comp_id).all()
        for lt in all_types:
            b = LeaveBalance(
                employee_id=target_emp_id,
                leave_type_id=lt.id,
                year=y,
                allocated_days=lt.annual_quota,
                remaining_days=lt.annual_quota,
                used_days=0,
                pending_days=0
            )
            db.add(b)
        db.commit()
        balances = db.query(LeaveBalance).filter(
            LeaveBalance.employee_id == target_emp_id,
            LeaveBalance.year == y
        ).all()

    return balances

# ---------------- LEAVE APPLICATIONS ----------------
@router.post("/apply", response_model=LeaveApplicationResponse, status_code=status.HTTP_201_CREATED)
def apply_leave(
    payload: LeaveApplicationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    emp_id = current_user.employee.id if current_user.employee else None
    if not emp_id:
        emp = db.query(Employee).first()
        emp_id = emp.id if emp else None

    if not emp_id:
        raise HTTPException(status_code=400, detail="No employee profile linked")

    return leave_service.apply_leave(
        db, emp_id, current_user.default_branch_id, current_user.id, payload
    )

@router.get("/applications", response_model=List[LeaveApplicationResponse])
def list_applications(
    employee_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    roles = get_user_roles(current_user, db)
    is_admin = "Founder" in roles or "Super Admin" in roles or "HR Manager" in roles
    curr_emp_id = current_user.employee.id if current_user.employee else None
    target_emp_id = employee_id if (is_admin and employee_id) else (curr_emp_id or employee_id)

    q = db.query(LeaveApplication)
    if target_emp_id:
        q = q.filter(LeaveApplication.employee_id == target_emp_id)
    if status_filter:
        q = q.filter(LeaveApplication.status == status_filter)
    return q.order_by(LeaveApplication.created_at.desc()).all()

@router.post("/applications/{application_id}/action", response_model=LeaveApplicationResponse)
def action_application(
    application_id: str,
    payload: LeaveApprovalAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    return leave_service.process_leave_approval(
        db, application_id, current_user.id, payload.action, payload.comments
    )
