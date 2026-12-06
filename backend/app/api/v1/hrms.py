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
    if not (user_roles & privileged):
        from app.models.identity import AuditLog
        import json
        pub_rows = db.query(AuditLog).filter(AuditLog.action == "PAYSLIP_PUBLISHED").all()
        is_published = any(
            (json.loads(r.details) if isinstance(r.details, str) else (r.details or {})).get("month") == month
            and (json.loads(r.details) if isinstance(r.details, str) else (r.details or {})).get("user_id") in {current_user.id, "ALL"}
            for r in pub_rows
        )
        if not is_published:
            raise HTTPException(status_code=403, detail="Payslip not yet published for this period")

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


# ---------------- EMPLOYER-CONTROLLED PAYROLL LIFECYCLE ----------------
@router.post("/payroll/cycles", status_code=201)
def create_payroll_cycle(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Finance Manager"])),
):
    import json, uuid
    from app.models.identity import AuditLog
    month = (payload.get("month") or "").strip()
    if not month:
        raise HTTPException(status_code=422, detail="Payroll month is required")
    cid = f"pay-{uuid.uuid4().hex[:8]}"
    details = {"month": month, "status": "DRAFT", "created_by": current_user.email, "utr": None}
    db.add(AuditLog(user_id=current_user.id, action="PAYROLL_CYCLE", entity_type="payroll_cycle", entity_id=cid, details=json.dumps(details)))
    db.commit()
    return {"id": cid, **details}


@router.get("/payroll/cycles")
def list_payroll_cycles(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Finance Manager", "Branch Manager"])),
):
    import json
    from app.models.identity import AuditLog
    rows = db.query(AuditLog).filter(AuditLog.action == "PAYROLL_CYCLE").order_by(AuditLog.created_at.desc()).all()
    return {"items": [{"id": r.entity_id, **(json.loads(r.details) if isinstance(r.details, str) else (r.details or {}))} for r in rows]}


@router.post("/payroll/cycles/{cycle_id}/transition")
def transition_payroll_cycle(
    cycle_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Finance Manager"])),
):
    import json
    from app.models.identity import AuditLog
    row = db.query(AuditLog).filter(AuditLog.action == "PAYROLL_CYCLE", AuditLog.entity_id == cycle_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Payroll cycle not found")
    d = json.loads(row.details) if isinstance(row.details, str) else (row.details or {})
    target = (payload.get("target_status") or "").upper()
    allowed_next = {
        "DRAFT": {"UNDER_HR_REVIEW"},
        "UNDER_HR_REVIEW": {"UNDER_FINANCE_REVIEW", "REJECTED"},
        "UNDER_FINANCE_REVIEW": {"APPROVED", "REJECTED"},
        "APPROVED": {"PAID", "REJECTED"},
        "PAID": {"PAYSLIPS_PUBLISHED"},
        "REJECTED": {"DRAFT"},
    }
    cur = d.get("status", "DRAFT")
    if target not in allowed_next.get(cur, set()):
        raise HTTPException(status_code=422, detail=f"Invalid payroll transition from {cur} to {target}")
    if target == "PAID" and not (payload.get("utr") or "").strip():
        raise HTTPException(status_code=422, detail="Payment UTR / transaction reference is required before marking PAID")
    d["status"] = target
    if payload.get("utr"):
        d["utr"] = payload["utr"].strip()
    row.details = json.dumps(d)
    if target == "PAYSLIPS_PUBLISHED":
        db.add(AuditLog(user_id=current_user.id, action="PAYSLIP_PUBLISHED", entity_type="payroll_cycle", entity_id=cycle_id, details=json.dumps({"month": d["month"], "user_id": "ALL", "published_by": current_user.email})))
    db.commit()
    return {"id": cycle_id, **d}


@router.get("/payroll/my-payslips")
def list_my_published_payslips(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import json
    from app.models.identity import AuditLog
    rows = db.query(AuditLog).filter(AuditLog.action == "PAYSLIP_PUBLISHED").order_by(AuditLog.created_at.desc()).all()
    items = []
    for r in rows:
        d = json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        if d.get("user_id") in {current_user.id, "ALL"}:
            items.append({"cycle_id": r.entity_id, "month": d.get("month"), "status": "PUBLISHED", "published_at": str(r.created_at)})
    return {"items": items}
