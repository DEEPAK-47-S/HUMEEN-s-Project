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
