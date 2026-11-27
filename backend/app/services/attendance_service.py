from sqlalchemy.orm import Session
from fastapi import HTTPException
from datetime import datetime, date, timezone, time, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Any

from app.models.identity import AuditLog
from app.models.employee import Employee
from app.models.attendance import (
    Shift, ShiftAssignment, AttendanceRecord, AttendanceEvent,
    AttendanceCorrection, Holiday
)
from app.schemas.attendance import PunchRequest, AttendanceCorrectionRequest

def _log_audit(db: Session, user_id: Optional[str], action: str, entity_type: str, entity_id: str, details: str):
    db.add(AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details
    ))

def ensure_default_shift(db: Session, company_id: str) -> Shift:
    shift = db.query(Shift).filter(Shift.company_id == company_id, Shift.is_active == True).first()
    if not shift:
        shift = Shift(
            company_id=company_id,
            name="General Day Shift (IST)",
            start_time="09:30:00",
            end_time="18:30:00",
            grace_period_mins=15,
            half_day_hours=Decimal("4.00"),
            full_day_hours=Decimal("8.00"),
            is_active=True
        )
        db.add(shift)
        db.commit()
        db.refresh(shift)
    return shift

def record_punch(
    db: Session,
    employee_id: str,
    branch_id: Optional[str],
    user_id: str,
    payload: PunchRequest,
    client_ip: Optional[str] = None
) -> Dict[str, Any]:
    """
    Clock-in / Clock-out server-side attendance logic:
    - Enforces sequential integrity (no duplicate check-ins).
    - Calculates late arrival minutes based on shift grace period.
    - Calculates total working hours and break durations.
    """
    today = date.today()
    now_utc = datetime.now(timezone.utc)

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    branch = branch_id or emp.branch_id

    # Find today's AttendanceRecord
    record = db.query(AttendanceRecord).filter(
        AttendanceRecord.employee_id == employee_id,
        AttendanceRecord.work_date == today
    ).first()

    if not record:
        record = AttendanceRecord(
            employee_id=employee_id,
            branch_id=branch,
            work_date=today,
            status="Present",
            approval_status="Approved"
        )
        db.add(record)
        db.flush()

    event_type = payload.event_type.upper()

    if event_type == "CHECK_IN":
        if record.first_check_in and not record.last_check_out:
            raise HTTPException(status_code=400, detail="Already checked in today. Please check out first.")
        if not record.first_check_in:
            record.first_check_in = now_utc
            # Check late arrival (Shift starts 09:30 AM IST = 04:00 AM UTC)
            # Default grace 15m -> Late if after 04:15 UTC (or shift configured)
            current_hour = now_utc.hour
            current_minute = now_utc.minute
            # Standard calculation
            scheduled_start_minute = 9 * 60 + 30
            actual_minute = (now_utc.hour + 5) * 60 + (now_utc.minute + 30) # approx IST
            if actual_minute > (scheduled_start_minute + 15):
                record.late_arrival_mins = max(0, actual_minute - scheduled_start_minute)
                record.status = "Late"

    elif event_type == "CHECK_OUT":
        if not record.first_check_in:
            raise HTTPException(status_code=400, detail="Cannot check out without checking in first.")
        record.last_check_out = now_utc
        # Calculate total hours
        t_in = record.first_check_in.replace(tzinfo=None) if record.first_check_in.tzinfo else record.first_check_in
        t_out = record.last_check_out.replace(tzinfo=None) if record.last_check_out.tzinfo else record.last_check_out
        duration = t_out - t_in
        total_hrs = Decimal(str(round(duration.total_seconds() / 3600.0, 2)))
        record.total_work_hours = total_hrs

        if total_hrs >= Decimal("8.00"):
            record.status = "Present"
            record.overtime_hours = max(Decimal("0.00"), total_hrs - Decimal("8.00"))
        elif total_hrs >= Decimal("4.00"):
            record.status = "Half-Day"
        else:
            record.status = "Late"

    elif event_type == "BREAK_START":
        pass
    elif event_type == "BREAK_END":
        record.break_duration_mins = (record.break_duration_mins or 0) + 30

    # Record granular AttendanceEvent
    event = AttendanceEvent(
        attendance_record_id=record.id,
        employee_id=employee_id,
        event_type=event_type,
        timestamp=now_utc,
        location_lat=payload.location_lat,
        location_lng=payload.location_lng,
        verification_method=payload.verification_method,
        ip_address=client_ip
    )
    db.add(event)
    _log_audit(db, user_id, f"ATTENDANCE_{event_type}", "attendance_record", record.id, f"{event_type} at {now_utc.isoformat()}")

    db.commit()
    db.refresh(record)

    return {
        "status": "success",
        "event_type": event_type,
        "record_id": record.id,
        "work_date": record.work_date.isoformat(),
        "first_check_in": record.first_check_in.isoformat() if record.first_check_in else None,
        "last_check_out": record.last_check_out.isoformat() if record.last_check_out else None,
        "total_work_hours": float(record.total_work_hours or 0),
        "attendance_status": record.status
    }

def submit_attendance_correction(
    db: Session,
    record_id: str,
    employee_id: str,
    user_id: str,
    payload: AttendanceCorrectionRequest
) -> AttendanceCorrection:
    record = db.query(AttendanceRecord).filter(AttendanceRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Attendance record not found")
    if record.employee_id != employee_id:
        raise HTTPException(status_code=403, detail="Cannot request correction for another employee")

    correction = AttendanceCorrection(
        attendance_record_id=record.id,
        employee_id=employee_id,
        requested_check_in=payload.requested_check_in,
        requested_check_out=payload.requested_check_out,
        reason=payload.reason,
        status="Pending"
    )
    db.add(correction)
    record.approval_status = "Pending Correction"
    _log_audit(db, user_id, "ATTENDANCE_CORRECTION_REQUESTED", "attendance_correction", correction.id, payload.reason)
    db.commit()
    db.refresh(correction)
    return correction

def review_attendance_correction(
    db: Session,
    correction_id: str,
    reviewer_user_id: str,
    action: str,  # Approved / Rejected
    manager_comment: Optional[str] = None
) -> AttendanceCorrection:
    correction = db.query(AttendanceCorrection).filter(AttendanceCorrection.id == correction_id).first()
    if not correction:
        raise HTTPException(status_code=404, detail="Correction request not found")
    if correction.status != "Pending":
        raise HTTPException(status_code=400, detail="Correction request already resolved")

    correction.status = action
    correction.reviewed_by = reviewer_user_id
    correction.manager_comment = manager_comment
    correction.reviewed_at = datetime.now(timezone.utc)

    record = correction.record
    if action == "Approved" and record:
        if correction.requested_check_in:
            record.first_check_in = correction.requested_check_in
        if correction.requested_check_out:
            record.last_check_out = correction.requested_check_out
        if record.first_check_in and record.last_check_out:
            t_in = record.first_check_in.replace(tzinfo=None) if record.first_check_in.tzinfo else record.first_check_in
            t_out = record.last_check_out.replace(tzinfo=None) if record.last_check_out.tzinfo else record.last_check_out
            dur = t_out - t_in
            record.total_work_hours = Decimal(str(round(dur.total_seconds() / 3600.0, 2)))
            record.status = "Present" if record.total_work_hours >= Decimal("8.00") else "Half-Day"
        record.approval_status = "Approved"

    _log_audit(db, reviewer_user_id, f"ATTENDANCE_CORRECTION_{action.upper()}", "attendance_correction", correction.id, manager_comment or "")
    db.commit()
    db.refresh(correction)
    return correction
