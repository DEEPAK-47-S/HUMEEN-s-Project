from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal

class EmployeeCreate(BaseModel):
    user_id: Optional[str] = None
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    designation_id: Optional[str] = None
    employee_code: Optional[str] = None  # Auto-generated if omitted: CH-000001 or CBE-000001
    login_identifier: Optional[str] = None # Auto-generated: user@humeench.com / user@humeencbe.com
    first_name: str
    last_name: str
    email: str
    personal_email: Optional[str] = None
    create_login_account: bool = False
    login_username: Optional[str] = None
    password: Optional[str] = None
    role_name: Optional[str] = "Employee"
    phone: Optional[str] = None
    alternate_phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    marital_status: Optional[str] = None
    date_of_joining: Optional[date] = None
    confirmation_date: Optional[date] = None
    probation_end_date: Optional[date] = None
    work_mode: str = "On-site"
    employment_type: str = "Full-Time"
    status: str = "Active"

    # Profile Section Fields
    father_name: Optional[str] = None
    father_phone: Optional[str] = None
    mother_name: Optional[str] = None
    mother_phone: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_relation: Optional[str] = None
    guardian_phone: Optional[str] = None

    current_address_line: Optional[str] = None
    current_city: Optional[str] = None
    current_district: Optional[str] = None
    current_state: Optional[str] = "Tamil Nadu"
    current_pincode: Optional[str] = None
    is_permanent_same_as_current: bool = True
    permanent_address_line: Optional[str] = None
    permanent_city: Optional[str] = None
    permanent_district: Optional[str] = None
    permanent_state: Optional[str] = "Tamil Nadu"
    permanent_pincode: Optional[str] = None

    pan_number: Optional[str] = None
    aadhaar_masked: Optional[str] = None  # Optional & 8-digit masked per UIDAI regulations
    passport_number: Optional[str] = None
    passport_expiry: Optional[date] = None

    bank_name: Optional[str] = None
    bank_branch: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_ifsc: Optional[str] = None
    upi_id: Optional[str] = None

    highest_qualification: Optional[str] = None
    total_experience_years: Optional[Decimal] = Decimal("0.0")
    previous_employer: Optional[str] = None
    previous_designation: Optional[str] = None

    contract_title: Optional[str] = "Employment Agreement"
    contract_type: Optional[str] = "Full-Time Agreement"
    contract_start_date: Optional[date] = None
    contract_end_date: Optional[date] = None
    notice_period_days: Optional[int] = 30

class EmployeeProfileResponse(BaseModel):
    id: str
    father_name: Optional[str] = None
    mother_name: Optional[str] = None
    guardian_name: Optional[str] = None
    current_address_line: Optional[str] = None
    current_city: Optional[str] = None
    current_state: Optional[str] = None
    current_pincode: Optional[str] = None
    pan_number: Optional[str] = None  # Masked when returned via API
    pan_verified: bool = False
    aadhaar_masked: Optional[str] = None
    aadhaar_verified: bool = False
    passport_number: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account_number: Optional[str] = None # Masked
    bank_ifsc: Optional[str] = None
    highest_qualification: Optional[str] = None
    total_experience_years: Optional[Decimal] = None
    contract_title: Optional[str] = None
    is_contract_signed: bool = False

    class Config:
        from_attributes = True

class EmployeeResponse(BaseModel):
    id: str
    user_id: Optional[str] = None
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    designation_id: Optional[str] = None
    employee_code: str
    login_identifier: Optional[str] = None
    first_name: str
    last_name: str
    email: str
    personal_email: Optional[str] = None
    create_login_account: bool = False
    login_username: Optional[str] = None
    password: Optional[str] = None
    role_name: Optional[str] = "Employee"
    phone: Optional[str] = None
    alternate_phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    marital_status: Optional[str] = None
    date_of_joining: Optional[date] = None
    work_mode: Optional[str] = "On-site"
    employment_type: Optional[str] = "Full-Time"
    status: str
    created_at: datetime
    profile: Optional[EmployeeProfileResponse] = None

    class Config:
        from_attributes = True

class BranchIdPreviewRequest(BaseModel):
    branch_id: str
    first_name: str
    last_name: str

class BranchIdPreviewResponse(BaseModel):
    branch_code: str
    generated_employee_id: str
    generated_login_identifier: str
