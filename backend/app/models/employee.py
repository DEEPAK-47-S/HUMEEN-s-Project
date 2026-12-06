import uuid
from datetime import datetime, date, timezone
from sqlalchemy import Column, String, DateTime, Date, ForeignKey, Text, Boolean, Integer, Numeric
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now

class SalaryStructure(Base):
    __tablename__ = "salary_structures"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    employee_code = Column(String(30), nullable=False, index=True)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True)
    basic = Column(Numeric(12, 2), nullable=False)
    hra = Column(Numeric(12, 2), nullable=False, default=0)
    allowance = Column(Numeric(12, 2), nullable=False, default=0)
    special_allowance = Column(Numeric(12, 2), nullable=False, default=0)
    variable_pay = Column(Numeric(12, 2), nullable=False, default=0)
    bonus = Column(Numeric(12, 2), nullable=False, default=0)
    deductions = Column(Numeric(12, 2), nullable=False, default=0)
    employer_contribution = Column(Numeric(12, 2), nullable=False, default=0)
    currency = Column(String(10), nullable=False, default="INR")
    effective_from = Column(Date, nullable=False, index=True)
    effective_to = Column(Date, nullable=True)
    approval_status = Column(String(30), nullable=False, default="APPROVED")
    created_by = Column(String(120), nullable=True)
    approved_by = Column(String(120), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class Employee(Base):
    __tablename__ = "employees"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, unique=True)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    designation_id = Column(String(36), ForeignKey("designations.id", ondelete="SET NULL"), nullable=True)
    
    employee_code = Column(String(30), unique=True, nullable=False, index=True)
    login_identifier = Column(String(120), unique=True, nullable=True, index=True)
    personal_email = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    phone = Column(String(20), nullable=True)
    alternate_phone = Column(String(20), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    gender = Column(String(20), nullable=True)
    blood_group = Column(String(10), nullable=True)
    marital_status = Column(String(20), nullable=True)
    date_of_joining = Column(Date, default=date.today)
    confirmation_date = Column(Date, nullable=True)
    probation_end_date = Column(Date, nullable=True)
    work_mode = Column(String(30), default="On-site") # On-site, Hybrid, Remote
    employment_type = Column(String(30), default="Full-Time") # Full-Time, Contract, Intern
    status = Column(String(30), default="Active") # Active, Probation, Resigned, Terminated
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="employee")
    branch = relationship("Branch", back_populates="employees")
    department = relationship("Department", back_populates="employees")
    designation = relationship("Designation", back_populates="employees")
    profile = relationship("EmployeeProfile", back_populates="employee", uselist=False, cascade="all, delete-orphan")

class EmployeeProfile(Base):
    __tablename__ = "employee_profiles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, unique=True)
    
    # Section A & B: Parents, Guardian & Personal Details
    father_name = Column(String(100), nullable=True)
    father_phone = Column(String(30), nullable=True)
    mother_name = Column(String(100), nullable=True)
    mother_phone = Column(String(30), nullable=True)
    guardian_name = Column(String(100), nullable=True)
    guardian_relation = Column(String(50), nullable=True)
    guardian_phone = Column(String(30), nullable=True)
    
    # Section C: Addresses
    current_address_line = Column(Text, nullable=True)
    current_city = Column(String(100), nullable=True)
    current_district = Column(String(100), nullable=True)
    current_state = Column(String(100), default="Tamil Nadu")
    current_pincode = Column(String(20), nullable=True)
    is_permanent_same_as_current = Column(Boolean, default=True)
    permanent_address_line = Column(Text, nullable=True)
    permanent_city = Column(String(100), nullable=True)
    permanent_district = Column(String(100), nullable=True)
    permanent_state = Column(String(100), default="Tamil Nadu")
    permanent_pincode = Column(String(20), nullable=True)

    # Section D: Government Identity (Protected / Masked DPDP compliant)
    pan_number = Column(String(50), nullable=True) # Masked/Encrypted
    pan_verified = Column(Boolean, default=False)
    aadhaar_masked = Column(String(30), nullable=True) # e.g. XXXX-XXXX-1234 (Aadhaar optional)
    aadhaar_verified = Column(Boolean, default=False)
    passport_number = Column(String(50), nullable=True)
    passport_expiry = Column(Date, nullable=True)

    # Section E: Bank Details
    bank_name = Column(String(100), nullable=True)
    bank_branch = Column(String(100), nullable=True)
    bank_account_number = Column(String(100), nullable=True) # Masked/Encrypted
    bank_ifsc = Column(String(30), nullable=True)
    upi_id = Column(String(100), nullable=True)
    bank_verified = Column(Boolean, default=False)

    # Section F & G: Education & Experience metadata
    highest_qualification = Column(String(100), nullable=True)
    total_experience_years = Column(Numeric(4, 1), default=0.0)
    previous_employer = Column(String(150), nullable=True)
    previous_designation = Column(String(100), nullable=True)

    # Section K: Contract / Bond Reference
    contract_title = Column(String(150), nullable=True)
    contract_type = Column(String(50), default="Employment Agreement")
    contract_start_date = Column(Date, nullable=True)
    contract_end_date = Column(Date, nullable=True)
    notice_period_days = Column(Integer, default=30)
    is_contract_signed = Column(Boolean, default=False)

    emergency_contact = Column(String(50), nullable=True)
    blood_group = Column(String(10), nullable=True)
    address = Column(Text, nullable=True)

    employee = relationship("Employee", back_populates="profile")
