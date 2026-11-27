import uuid
from datetime import datetime, date, timezone
from decimal import Decimal
from sqlalchemy import Column, String, DateTime, Date, Boolean, ForeignKey, Text, Integer, Numeric
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now

class LeaveType(Base):
    __tablename__ = "leave_types"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)  # Casual Leave, Sick Leave, Earned Leave, WFH, Permission, LOP
    code = Column(String(20), nullable=False)  # CL, SL, EL, WFH, PERM, LOP
    annual_quota = Column(Numeric(5, 1), default=12.0)
    is_carry_forward = Column(Boolean, default=False)
    is_paid = Column(Boolean, default=True)

class LeavePolicy(Base):
    __tablename__ = "leave_policies"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    leave_type_id = Column(String(36), ForeignKey("leave_types.id", ondelete="CASCADE"), nullable=False)
    max_consecutive_days = Column(Integer, default=5)
    requires_document_proof = Column(Boolean, default=False)
    min_service_days_required = Column(Integer, default=0)

class LeaveBalance(Base):
    __tablename__ = "leave_balances"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    leave_type_id = Column(String(36), ForeignKey("leave_types.id", ondelete="CASCADE"), nullable=False)
    year = Column(Integer, default=2026)
    allocated_days = Column(Numeric(5, 1), default=12.0)
    used_days = Column(Numeric(5, 1), default=0.0)
    pending_days = Column(Numeric(5, 1), default=0.0)
    remaining_days = Column(Numeric(5, 1), default=12.0)

    leave_type = relationship("LeaveType")

class LeaveApplication(Base):
    __tablename__ = "leave_applications"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    leave_type_id = Column(String(36), ForeignKey("leave_types.id", ondelete="CASCADE"), nullable=False)

    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    total_days = Column(Numeric(4, 1), nullable=False)
    is_half_day = Column(Boolean, default=False)
    reason = Column(Text, nullable=False)
    status = Column(String(30), default="Pending", index=True)  # Pending, Approved, Rejected, Cancelled
    rejection_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    leave_type = relationship("LeaveType")
    approvals = relationship("LeaveApproval", back_populates="application", cascade="all, delete-orphan")

class LeaveApproval(Base):
    __tablename__ = "leave_approvals"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("leave_applications.id", ondelete="CASCADE"), nullable=False)
    approver_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    step_order = Column(Integer, default=1)
    status = Column(String(30), default="Pending")  # Pending, Approved, Rejected
    comments = Column(Text, nullable=True)
    action_date = Column(DateTime, nullable=True)

    application = relationship("LeaveApplication", back_populates="approvals")

class LeaveAccrual(Base):
    __tablename__ = "leave_accruals"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    leave_type_id = Column(String(36), ForeignKey("leave_types.id", ondelete="CASCADE"), nullable=False)
    accrual_month = Column(String(7), nullable=False)  # YYYY-MM
    days_accrued = Column(Numeric(4, 1), default=1.0)
    created_at = Column(DateTime, default=utc_now)
