import uuid
from datetime import datetime, date, timezone
from decimal import Decimal
from sqlalchemy import Column, String, DateTime, Date, Boolean, ForeignKey, Text, Integer, Numeric
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now

class JobOpening(Base):
    __tablename__ = "job_openings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    requirements = Column(Text, nullable=True)
    open_positions = Column(Integer, default=1)
    status = Column(String(30), default="Open")  # Open, Closed, On Hold
    created_at = Column(DateTime, default=utc_now)

    applications = relationship("JobApplication", back_populates="job", cascade="all, delete-orphan")

class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=False, index=True)
    phone = Column(String(30), nullable=True)
    resume_url = Column(String(500), nullable=True)
    experience_years = Column(Numeric(4, 1), default=0.0)
    current_company = Column(String(100), nullable=True)
    status = Column(String(30), default="Applied")  # Applied, Screening, Interview, Offered, Hired, Rejected
    created_at = Column(DateTime, default=utc_now)

    applications = relationship("JobApplication", back_populates="candidate", cascade="all, delete-orphan")

class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    job_id = Column(String(36), ForeignKey("job_openings.id", ondelete="CASCADE"), nullable=False)
    candidate_id = Column(String(36), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    current_stage = Column(String(50), default="Screening")
    applied_at = Column(DateTime, default=utc_now)

    job = relationship("JobOpening", back_populates="applications")
    candidate = relationship("Candidate", back_populates="applications")
    interviews = relationship("Interview", back_populates="application", cascade="all, delete-orphan")

class Interview(Base):
    __tablename__ = "interviews"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    application_id = Column(String(36), ForeignKey("job_applications.id", ondelete="CASCADE"), nullable=False)
    interviewer_id = Column(String(36), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    round_name = Column(String(50), default="Technical Round 1")
    scheduled_at = Column(DateTime, nullable=False)
    status = Column(String(30), default="Scheduled")  # Scheduled, Completed, Cancelled
    meeting_link = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utc_now)

    application = relationship("JobApplication", back_populates="interviews")
    feedback = relationship("InterviewFeedback", back_populates="interview", uselist=False, cascade="all, delete-orphan")

class InterviewFeedback(Base):
    __tablename__ = "interview_feedback"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    interview_id = Column(String(36), ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, unique=True)
    interviewer_id = Column(String(36), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    rating = Column(Integer, default=3)  # 1 to 5
    strengths = Column(Text, nullable=True)
    weaknesses = Column(Text, nullable=True)
    recommendation = Column(String(30), default="Hire")  # Strong Hire, Hire, On Hold, No Hire
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    interview = relationship("Interview", back_populates="feedback")

class OfferLetter(Base):
    __tablename__ = "offer_letters"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    candidate_id = Column(String(36), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True)
    designation_id = Column(String(36), ForeignKey("designations.id", ondelete="SET NULL"), nullable=True)
    salary_offered = Column(Numeric(14, 2), nullable=False)
    joining_date = Column(Date, nullable=False)
    status = Column(String(30), default="Draft")  # Draft, Sent, Accepted, Declined
    created_at = Column(DateTime, default=utc_now)

class OnboardingChecklist(Base):
    __tablename__ = "onboarding_checklists"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, unique=True)
    status = Column(String(30), default="In Progress")  # In Progress, Completed
    created_at = Column(DateTime, default=utc_now)

    tasks = relationship("OnboardingTask", back_populates="checklist", cascade="all, delete-orphan")

class OnboardingTask(Base):
    __tablename__ = "onboarding_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    checklist_id = Column(String(36), ForeignKey("onboarding_checklists.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(150), nullable=False)
    category = Column(String(50), default="IT")  # IT Setup, HR Paperwork, Asset, Introduction
    is_completed = Column(Boolean, default=False)
    assigned_to = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    completed_at = Column(DateTime, nullable=True)

    checklist = relationship("OnboardingChecklist", back_populates="tasks")

class EmployeeEmergencyContact(Base):
    __tablename__ = "employee_emergency_contacts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    relationship_type = Column(String(50), nullable=False)  # Spouse, Parent, Sibling, Friend
    phone = Column(String(30), nullable=False)
    is_primary = Column(Boolean, default=True)

class EmployeeDocument(Base):
    __tablename__ = "employee_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    document_type = Column(String(50), nullable=False)  # Aadhaar, PAN, Degree Certificate, Offer Letter, Relieving Letter
    document_name = Column(String(150), nullable=False)
    file_path = Column(String(500), nullable=False)
    expiry_date = Column(Date, nullable=True)
    is_verified = Column(Boolean, default=False)
    verified_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)

class EmployeeHistory(Base):
    __tablename__ = "employee_history"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)  # Joined, Promoted, Transferred, SalaryRevision, Confirmed, Resigned
    description = Column(String(255), nullable=False)
    old_value = Column(String(100), nullable=True)
    new_value = Column(String(100), nullable=True)
    effective_date = Column(Date, default=date.today)
    created_at = Column(DateTime, default=utc_now)
