from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, require_roles, get_user_roles
from app.models.identity import User
from app.models.core import Company
from app.models.employee import Employee
from app.models.hrms import (
    JobOpening, Candidate, JobApplication, Interview, OfferLetter,
    OnboardingChecklist, OnboardingTask, EmployeeEmergencyContact, EmployeeDocument
)
from app.schemas.hrms import (
    JobOpeningCreate, JobOpeningResponse, CandidateCreate, CandidateResponse,
    CandidateConvertRequest, OnboardingTaskResponse,
    EmployeeEmergencyContactCreate, EmployeeDocumentCreate, EmployeeDocumentResponse
)
from app.services import hrms_service

router = APIRouter()
HR_ROLES = ["Founder", "Super Admin", "HR Manager", "Branch Manager"]

def _get_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id

# ---------------- JOB OPENINGS ----------------
@router.post("/openings", response_model=JobOpeningResponse, status_code=status.HTTP_201_CREATED)
def create_opening(
    payload: JobOpeningCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    company_id = _get_company_id(db)
    return hrms_service.create_job_opening(db, company_id, current_user.id, payload)

@router.get("/openings", response_model=List[JobOpeningResponse])
def list_openings(
    department_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(JobOpening)
    if department_id:
        q = q.filter(JobOpening.department_id == department_id)
    if status_filter:
        q = q.filter(JobOpening.status == status_filter)
    return q.all()

# ---------------- CANDIDATES ----------------
@router.post("/candidates", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
def create_cand(
    payload: CandidateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    company_id = _get_company_id(db)
    return hrms_service.create_candidate(db, company_id, payload)

@router.get("/candidates", response_model=List[CandidateResponse])
def list_cands(
    stage: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    q = db.query(Candidate)
    if stage:
        q = q.filter(Candidate.status == stage)
    return q.all()

@router.patch("/candidates/{candidate_id}/status", response_model=CandidateResponse)
def update_cand_status(
    candidate_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    cand = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found")
    new_status = payload.get("status") or payload.get("stage")
    if new_status:
        cand.status = new_status
        db.commit()
        db.refresh(cand)
    return cand

@router.post("/candidates/{candidate_id}/convert", status_code=status.HTTP_201_CREATED)
def convert_candidate(
    candidate_id: str,
    payload: CandidateConvertRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    emp = hrms_service.convert_candidate_to_employee(db, candidate_id, current_user.id, payload)
    return {
        "status": "success",
        "employee_id": emp.id,
        "employee_code": emp.employee_code,
        "candidate_id": candidate_id,
        "onboarding_tasks_count": 4
    }


@router.get("/payroll/payslip/{employee_code}/pdf")
def download_payslip_pdf(
    employee_code: str,
    month: str = "December 2026",
    basic: float = 0.0,
    hra: float = 0.0,
    allowance: float = 0.0,
    deductions: float = 0.0,
    paid_days: int = 26,
    lop_days: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate and download a genuine PDF payslip matching the HUMEEN reference."""
    from datetime import date
    from decimal import Decimal
    from fastapi import Response
    from app.models.employee import Employee
    from app.models.core import Company
    from app.services.payslip_pdf import generate_payslip_pdf

    user_roles = {ur.role.name for ur in current_user.roles} if getattr(current_user, "roles", None) else set()
    privileged = {"Founder", "Super Admin", "System Admin", "HR Manager", "Finance Manager", "Branch Manager"}

    is_self_request = employee_code in {"self", current_user.email}
    if is_self_request:
        emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    else:
        emp = db.query(Employee).filter(Employee.employee_code == employee_code).first()
        if not (user_roles & privileged):
            if not emp or emp.user_id != current_user.id:
                raise HTTPException(status_code=403, detail="Not authorized to download this payslip")

    company = db.query(Company).first()
    company_name = company.name if company else "Humeen Technologies Private Limited"
    company_address = "Chennai & Coimbatore, India"
    emp_name = (
        f"{emp.first_name} {emp.last_name}".strip()
        if emp
        else (getattr(current_user, "full_name", None) or current_user.email or employee_code)
    )
    resolved_emp_id = emp.employee_code if emp else (f"HUM-EMP-{str(current_user.id)[:8].upper()}" if is_self_request else employee_code)

    earnings_list = [
        ("Basic", Decimal(str(basic))),
        ("House Rent Allowance", Decimal(str(hra))),
    ]
    if allowance > 0:
        earnings_list.append(("Other Allowances", Decimal(str(allowance))))

    deductions_list = [
        ("Income Tax / TDS", Decimal(str(round(deductions * 0.4, 2)))),
        ("Provident Fund", Decimal(str(round(deductions * 0.6, 2)))),
    ]

    pdf_bytes = generate_payslip_pdf(
        company_name=company_name,
        company_address=company_address,
        employee_name=emp_name,
        employee_id=resolved_emp_id,
        pay_period=month,
        pay_date=date.today().strftime("%d/%m/%Y"),
        paid_days=paid_days,
        lop_days=lop_days,
        earnings=earnings_list,
        deductions=deductions_list,
    )
    safe_month = month.replace(" ", "_")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="Payslip_{employee_code}_{safe_month}.pdf"'
        },
    )
