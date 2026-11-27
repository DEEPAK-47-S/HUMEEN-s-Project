from sqlalchemy.orm import Session
from fastapi import HTTPException
from datetime import datetime, date, timezone, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Any

from app.models.identity import AuditLog
from app.models.employee import Employee
from app.models.attendance import AttendanceRecord
from app.models.leave import (
    LeaveType, LeaveBalance, LeaveApplication, LeaveApproval
)
from app.schemas.leave import LeaveApplicationCreate, LeaveApprovalAction

def _log_audit(db: Session, user_id: Optional[str], action: str, entity_type: str, entity_id: str, details: str):
    db.add(AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details
    ))

def ensure_default_leave_types(db: Session, company_id: str):
    defaults = [
        ("Casual Leave", "CL", Decimal("12.0"), False, True),
        ("Sick Leave", "SL", Decimal("12.0"), False, True),
        ("Earned Leave", "EL", Decimal("15.0"), True, True),
        ("Work From Home", "WFH", Decimal("24.0"), False, True),
        ("Permission (Half-Day)", "PERM", Decimal("6.0"), False, True),
        ("Leave Without Pay", "LOP", Decimal("0.0"), False, False)
    ]
    for name, code, quota, carry, paid in defaults:
        lt = db.query(LeaveType).filter(LeaveType.company_id == company_id, LeaveType.code == code).first()
        if not lt:
            db.add(LeaveType(
                company_id=company_id,
                name=name,
                code=code,
                annual_quota=quota,
                is_carry_forward=carry,
                is_paid=paid
            ))
    db.commit()

def apply_leave(
    db: Session,
    employee_id: str,
    branch_id: Optional[str],
    user_id: str,
    payload: LeaveApplicationCreate
) -> LeaveApplication:
    """
    Transactional leave application:
    - Verifies start and end dates.
    - Calculates total working days.
    - Locks and validates leave balance.
    - Moves days to pending_days and deducts remaining_days atomically.
    """
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="End date cannot be earlier than start date")

    # Calculate days
    if payload.is_half_day:
        total_days = Decimal("0.5")
    else:
        delta = (payload.end_date - payload.start_date).days + 1
        total_days = Decimal(str(delta))

    year = payload.start_date.year

    # Check and lock LeaveBalance
    balance = db.query(LeaveBalance).filter(
        LeaveBalance.employee_id == employee_id,
        LeaveBalance.leave_type_id == payload.leave_type_id,
        LeaveBalance.year == year
    ).with_for_update().first()

    leave_type = db.query(LeaveType).filter(LeaveType.id == payload.leave_type_id).first()
    if not leave_type:
        raise HTTPException(status_code=404, detail="Leave type not found")

    # If not LOP, check sufficient balance
    if leave_type.code != "LOP":
        if not balance or (balance.remaining_days or Decimal("0.0")) < total_days:
            avail = balance.remaining_days if balance else Decimal("0.0")
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient leave balance for {leave_type.name}. Requested: {total_days}, Available: {avail}"
            )
        # Deduct balance into pending hold
        balance.pending_days = (balance.pending_days or Decimal("0.0")) + total_days
        balance.remaining_days = balance.remaining_days - total_days

    application = LeaveApplication(
        employee_id=employee_id,
        branch_id=branch_id,
        leave_type_id=payload.leave_type_id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        total_days=total_days,
        is_half_day=payload.is_half_day,
        reason=payload.reason,
        status="Pending"
    )
    db.add(application)
    db.flush()

    # Create initial Approval step
    approval = LeaveApproval(
        application_id=application.id,
        step_order=1,
        status="Pending"
    )
    db.add(approval)

    _log_audit(db, user_id, "LEAVE_APPLIED", "leave_application", application.id, f"Applied {total_days} day(s) {leave_type.name}")
    db.commit()
    db.refresh(application)
    return application

def process_leave_approval(
    db: Session,
    application_id: str,
    approver_user_id: str,
    action: str,  # Approved / Rejected
    comments: Optional[str] = None,
    rejection_reason: Optional[str] = None
) -> LeaveApplication:
    """
    Atomic approval/rejection:
    - Prevents double-processing via with_for_update.
    - If Approved: shifts pending_days -> used_days, creates/updates AttendanceRecords as On-Leave.
    - If Rejected: restores pending_days back to remaining_days.
    """
    app = db.query(LeaveApplication).filter(LeaveApplication.id == application_id).with_for_update().first()
    if not app:
        raise HTTPException(status_code=404, detail="Leave application not found")
    if app.status != "Pending":
        raise HTTPException(status_code=400, detail=f"Leave application is already {app.status}")

    year = app.start_date.year
    balance = db.query(LeaveBalance).filter(
        LeaveBalance.employee_id == app.employee_id,
        LeaveBalance.leave_type_id == app.leave_type_id,
        LeaveBalance.year == year
    ).with_for_update().first()

    now_utc = datetime.now(timezone.utc)

    if action == "Approved":
        app.status = "Approved"
        if balance:
            balance.pending_days = max(Decimal("0.0"), (balance.pending_days or Decimal("0.0")) - app.total_days)
            balance.used_days = (balance.used_days or Decimal("0.0")) + app.total_days

        # Auto-reflect in Attendance roster for each date of the leave
        curr_dt = app.start_date
        while curr_dt <= app.end_date:
            att = db.query(AttendanceRecord).filter(
                AttendanceRecord.employee_id == app.employee_id,
                AttendanceRecord.work_date == curr_dt
            ).first()
            if not att:
                att = AttendanceRecord(
                    employee_id=app.employee_id,
                    branch_id=app.branch_id,
                    work_date=curr_dt,
                    status="On-Leave",
                    approval_status="Approved"
                )
                db.add(att)
            else:
                att.status = "On-Leave"
            curr_dt += timedelta(days=1)

    elif action == "Rejected":
        app.status = "Rejected"
        app.rejection_reason = rejection_reason or comments
        if balance:
            # Restore hold
            balance.pending_days = max(Decimal("0.0"), (balance.pending_days or Decimal("0.0")) - app.total_days)
            balance.remaining_days = (balance.remaining_days or Decimal("0.0")) + app.total_days

    # Update approval step
    step = db.query(LeaveApproval).filter(
        LeaveApproval.application_id == app.id,
        LeaveApproval.status == "Pending"
    ).first()
    if step:
        step.status = action
        step.approver_id = approver_user_id
        step.comments = comments
        step.action_date = now_utc

    _log_audit(db, approver_user_id, f"LEAVE_{action.upper()}", "leave_application", app.id, f"{action} leave for employee {app.employee_id}")
    db.commit()
    db.refresh(app)
    return app
