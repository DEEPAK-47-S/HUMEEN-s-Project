from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal

class ShiftCreate(BaseModel):
    name: str
    start_time: str = "09:30:00"
    end_time: str = "18:30:00"
    grace_period_mins: int = 15
    half_day_hours: Decimal = Decimal("4.00")
    full_day_hours: Decimal = Decimal("8.00")

class ShiftResponse(BaseModel):
    id: str
    company_id: str
    name: str
    start_time: str
    end_time: str
    grace_period_mins: int
    half_day_hours: Decimal
    full_day_hours: Decimal
    is_active: bool

    class Config:
        from_attributes = True

class PunchRequest(BaseModel):
    event_type: str  # CHECK_IN, CHECK_OUT, BREAK_START, BREAK_END
    location_lat: Optional[Decimal] = None
    location_lng: Optional[Decimal] = None
    verification_method: str = "Web"

class AttendanceRecordResponse(BaseModel):
    id: str
    employee_id: str
    branch_id: Optional[str] = None
    work_date: date
    first_check_in: Optional[datetime] = None
    last_check_out: Optional[datetime] = None
    total_work_hours: Decimal
    break_duration_mins: int
    overtime_hours: Decimal
    late_arrival_mins: int
    early_departure_mins: int
    status: str
    approval_status: str

    class Config:
        from_attributes = True

class AttendanceCorrectionRequest(BaseModel):
    requested_check_in: Optional[datetime] = None
    requested_check_out: Optional[datetime] = None
    reason: str

class HolidayCreate(BaseModel):
    branch_id: Optional[str] = None
    name: str
    holiday_date: date
    is_optional: bool = False
    year: int = 2026

class HolidayResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    name: str
    holiday_date: date
    is_optional: bool
    year: int

    class Config:
        from_attributes = True


class AttendanceCorrectionResponse(BaseModel):
    id: str
    attendance_record_id: str
    requested_check_in: Optional[datetime] = None
    requested_check_out: Optional[datetime] = None
    reason: str
    status: str

    class Config:
        from_attributes = True
