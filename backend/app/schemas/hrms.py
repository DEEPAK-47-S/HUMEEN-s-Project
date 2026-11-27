from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal

class JobOpeningCreate(BaseModel):
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    title: str
    description: str
    requirements: Optional[str] = None
    open_positions: int = 1

class JobOpeningResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    title: str
    description: str
    requirements: Optional[str] = None
    open_positions: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class CandidateCreate(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    resume_url: Optional[str] = None
    experience_years: Decimal = Decimal("0.0")
    current_company: Optional[str] = None
    job_opening_id: Optional[str] = None

class CandidateResponse(BaseModel):
    id: str
    name: str
    email: str
    phone: Optional[str] = None
    resume_url: Optional[str] = None
    experience_years: Decimal
    current_company: Optional[str] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class InterviewCreate(BaseModel):
    application_id: str
    interviewer_id: Optional[str] = None
    round_name: str = "Technical Round 1"
    scheduled_at: datetime
    meeting_link: Optional[str] = None

class InterviewResponse(BaseModel):
    id: str
    application_id: str
    interviewer_id: Optional[str] = None
    round_name: str
    scheduled_at: datetime
    status: str
    meeting_link: Optional[str] = None

    class Config:
        from_attributes = True

class InterviewFeedbackCreate(BaseModel):
    rating: int
    strengths: Optional[str] = None
    weaknesses: Optional[str] = None
    recommendation: str = "Hire"
    comments: Optional[str] = None

class CandidateConvertRequest(BaseModel):
    branch_id: str
    department_id: str
    designation_id: Optional[str] = None
    employee_code: str
    salary: Decimal
    date_of_joining: Optional[date] = None

class OnboardingTaskResponse(BaseModel):
    id: str
    checklist_id: str
    title: str
    category: str
    is_completed: bool

    class Config:
        from_attributes = True

class EmployeeEmergencyContactCreate(BaseModel):
    name: str
    relationship_type: str
    phone: str
    is_primary: bool = True

class EmployeeDocumentCreate(BaseModel):
    document_type: str
    document_name: str
    file_path: str
    expiry_date: Optional[date] = None

class EmployeeDocumentResponse(BaseModel):
    id: str
    employee_id: str
    document_type: str
    document_name: str
    file_path: str
    expiry_date: Optional[date] = None
    is_verified: bool

    class Config:
        from_attributes = True
