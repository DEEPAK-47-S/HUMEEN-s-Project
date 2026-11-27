import uuid
from datetime import datetime, date, timezone
from decimal import Decimal
from sqlalchemy import Column, String, DateTime, Date, Boolean, ForeignKey, Text, Integer, Numeric, Time
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now

class Shift(Base):
    __tablename__ = "shifts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(50), nullable=False)  # General Shift, Night Shift, Morning Shift
    start_time = Column(String(8), default="09:30:00")  # HH:MM:SS
    end_time = Column(String(8), default="18:30:00")
    grace_period_mins = Column(Integer, default=15)
    half_day_hours = Column(Numeric(4, 2), default=4.0)
    full_day_hours = Column(Numeric(4, 2), default=8.0)
    is_active = Column(Boolean, default=True)

class ShiftAssignment(Base):
    __tablename__ = "shift_assignments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    shift_id = Column(String(36), ForeignKey("shifts.id", ondelete="CASCADE"), nullable=False)
    effective_from = Column(Date, default=date.today)
    effective_to = Column(Date, nullable=True)

    shift = relationship("Shift")

class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    shift_id = Column(String(36), ForeignKey("shifts.id", ondelete="SET NULL"), nullable=True)
    work_date = Column(Date, default=date.today, nullable=False, index=True)

    first_check_in = Column(DateTime, nullable=True)
    last_check_out = Column(DateTime, nullable=True)
    total_work_hours = Column(Numeric(5, 2), default=0.0)
    break_duration_mins = Column(Integer, default=0)
    overtime_hours = Column(Numeric(5, 2), default=0.0)
    late_arrival_mins = Column(Integer, default=0)
    early_departure_mins = Column(Integer, default=0)

    # Present, Half-Day, Late, Absent, On-Leave
    status = Column(String(30), default="Present", index=True)
    # Approved, Pending Correction
    approval_status = Column(String(30), default="Approved")
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    events = relationship("AttendanceEvent", back_populates="record", cascade="all, delete-orphan")
    corrections = relationship("AttendanceCorrection", back_populates="record", cascade="all, delete-orphan")

class AttendanceEvent(Base):
    __tablename__ = "attendance_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    attendance_record_id = Column(String(36), ForeignKey("attendance_records.id", ondelete="CASCADE"), nullable=False, index=True)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    event_type = Column(String(30), nullable=False)  # CHECK_IN, CHECK_OUT, BREAK_START, BREAK_END
    timestamp = Column(DateTime, default=utc_now, nullable=False)
    location_lat = Column(Numeric(9, 6), nullable=True)
    location_lng = Column(Numeric(9, 6), nullable=True)
    verification_method = Column(String(30), default="Web")  # Web, Mobile, GPS, Wi-Fi, Biometric
    ip_address = Column(String(45), nullable=True)

    record = relationship("AttendanceRecord", back_populates="events")

class AttendanceCorrection(Base):
    __tablename__ = "attendance_corrections"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    attendance_record_id = Column(String(36), ForeignKey("attendance_records.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    requested_check_in = Column(DateTime, nullable=True)
    requested_check_out = Column(DateTime, nullable=True)
    reason = Column(Text, nullable=False)
    status = Column(String(30), default="Pending")  # Pending, Approved, Rejected
    reviewed_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    manager_comment = Column(Text, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    record = relationship("AttendanceRecord", back_populates="corrections")

class Holiday(Base):
    __tablename__ = "holidays"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(100), nullable=False)
    holiday_date = Column(Date, nullable=False, index=True)
    is_optional = Column(Boolean, default=False)
    year = Column(Integer, default=2026)
