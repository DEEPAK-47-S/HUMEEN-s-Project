from sqlalchemy.orm import Session
from fastapi import HTTPException
from datetime import datetime, date, timezone, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Any

from app.models.identity import User, UserRole, Role, AuditLog
from app.models.employee import Employee, EmployeeProfile
from app.models.hrms import (
    JobOpening, Candidate, JobApplication, Interview, InterviewFeedback,
    OfferLetter, OnboardingChecklist, OnboardingTask, EmployeeEmergencyContact,
    EmployeeDocument, EmployeeHistory
)
from app.models.leave import LeaveType, LeaveBalance
from app.schemas.hrms import JobOpeningCreate, CandidateCreate, CandidateConvertRequest
from app.core.security import get_password_hash

def _log_audit(db: Session, user_id: Optional[str], action: str, entity_type: str, entity_id: str, details: str):
    db.add(AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details
    ))

def create_job_opening(db: Session, company_id: str, user_id: str, payload: JobOpeningCreate) -> JobOpening:
    job = JobOpening(
        company_id=company_id,
        branch_id=payload.branch_id,
        department_id=payload.department_id,
        title=payload.title,
        description=payload.description,
        requirements=payload.requirements,
        open_positions=payload.open_positions,
        status="Open"
    )
    db.add(job)
    db.flush()
    _log_audit(db, user_id, "HR_JOB_OPENING_CREATED", "job_opening", job.id, f"Created opening: {job.title}")
    db.commit()
    db.refresh(job)
    return job

def create_candidate(db: Session, company_id: str, payload: CandidateCreate) -> Candidate:
    cand = Candidate(
        company_id=company_id,
        name=payload.name,
        email=payload.email,
        phone=payload.phone,
        resume_url=payload.resume_url,
        experience_years=payload.experience_years,
        current_company=payload.current_company,
        status="Applied"
    )
    db.add(cand)
    db.flush()

    if payload.job_opening_id:
        app = JobApplication(
            job_id=payload.job_opening_id,
            candidate_id=cand.id,
            current_stage="Screening"
        )
        db.add(app)

    db.commit()
    db.refresh(cand)
    return cand

def convert_candidate_to_employee(db: Session, candidate_id: str, user_id: str, payload: CandidateConvertRequest) -> Employee:
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    if candidate.status == "Hired":
        raise HTTPException(status_code=409, detail="Candidate already hired as employee")

    # Check email duplicate
    existing_emp = db.query(Employee).filter(
        (Employee.email == candidate.email) | (Employee.employee_code == payload.employee_code)
    ).first()
    if existing_emp:
        raise HTTPException(status_code=409, detail="Employee with this email or code already exists")

    # 1. Create User account
    system_user = db.query(User).filter(User.email == candidate.email).first()
    if not system_user:
        system_user = User(
            email=candidate.email,
            password_hash=get_password_hash("humeen12345"),
            default_branch_id=payload.branch_id,
            is_active=True
        )
        db.add(system_user)
        db.flush()
        
        emp_role = db.query(Role).filter(Role.name == "Employee").first()
        if emp_role:
            db.add(UserRole(user_id=system_user.id, role_id=emp_role.id, branch_id=payload.branch_id))

    # 2. Split names
    parts = candidate.name.strip().split(" ", 1)
    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else ""

    # 3. Create Employee
    emp = Employee(
        user_id=system_user.id,
        branch_id=payload.branch_id,
        department_id=payload.department_id,
        designation_id=payload.designation_id,
        employee_code=payload.employee_code,
        first_name=first_name,
        last_name=last_name,
        email=candidate.email,
        phone=candidate.phone,
        date_of_joining=payload.date_of_joining or date.today(),
        status="Active"
    )
    db.add(emp)
    db.flush()

    # 4. Create EmployeeProfile
    db.add(EmployeeProfile(employee_id=emp.id))

    # 5. Create Onboarding Checklist & Tasks
    checklist = OnboardingChecklist(employee_id=emp.id, status="In Progress")
    db.add(checklist)
    db.flush()

    default_tasks = [
        ("IT Setup: Laptop allocation & email provision", "IT"),
        ("HR Paperwork: ID & statutory document submission", "HR Paperwork"),
        ("Asset Signoff: Access badge & welcome kit", "Asset"),
        ("Team Introduction & Buddy Assignment", "Introduction")
    ]
    for task_title, cat in default_tasks:
        db.add(OnboardingTask(
            checklist_id=checklist.id,
            title=task_title,
            category=cat,
            assigned_to=user_id,
            is_completed=False
        ))

    # 6. Initialize default Leave Balances (CL, SL, EL)
    leave_types = db.query(LeaveType).filter(LeaveType.company_id == candidate.company_id).all()
    current_year = date.today().year
    for lt in leave_types:
        existing_bal = db.query(LeaveBalance).filter(
            LeaveBalance.employee_id == emp.id,
            LeaveBalance.leave_type_id == lt.id,
            LeaveBalance.year == current_year
        ).first()
        if not existing_bal:
            db.add(LeaveBalance(
                employee_id=emp.id,
                leave_type_id=lt.id,
                year=current_year,
                allocated_days=lt.annual_quota,
                remaining_days=lt.annual_quota
            ))

    # 7. Record History
    db.add(EmployeeHistory(
        employee_id=emp.id,
        event_type="Joined",
        description=f"Joined Humeen Technologies as {payload.employee_code}",
        effective_date=emp.date_of_joining
    ))

    candidate.status = "Hired"
    _log_audit(db, user_id, "HR_CANDIDATE_CONVERTED", "employee", emp.id, f"Converted candidate {candidate.name} to employee {emp.employee_code}")
    db.commit()
    db.refresh(emp)
    return emp
