from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal

class LeaveTypeCreate(BaseModel):
    name: str
    code: str
    annual_quota: Decimal = Decimal("12.0")
    is_carry_forward: bool = False
    is_paid: bool = True

class LeaveTypeResponse(BaseModel):
    id: str
    company_id: str
    name: str
    code: str
    annual_quota: Decimal
    is_carry_forward: bool
    is_paid: bool

    class Config:
        from_attributes = True

class LeaveBalanceResponse(BaseModel):
    id: str
    employee_id: str
    leave_type_id: str
    leave_type_name: Optional[str] = None
    leave_type_code: Optional[str] = None
    year: int
    allocated_days: Decimal
    used_days: Decimal
    pending_days: Decimal
    remaining_days: Decimal

    class Config:
        from_attributes = True

class LeaveApplicationCreate(BaseModel):
    leave_type_id: str
    start_date: date
    end_date: date
    is_half_day: bool = False
    reason: str

class LeaveApplicationResponse(BaseModel):
    id: str
    employee_id: str
    branch_id: Optional[str] = None
    leave_type_id: str
    start_date: date
    end_date: date
    total_days: Decimal
    is_half_day: bool
    reason: str
    status: str
    rejection_reason: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class LeaveApprovalAction(BaseModel):
    action: str  # Approved, Rejected
    comments: Optional[str] = None
    rejection_reason: Optional[str] = None
