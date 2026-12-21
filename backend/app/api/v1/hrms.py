from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, require_roles, get_user_roles, get_branch_scope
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
def _get_user_roles(user: User) -> set[str]:
    return {ur.role.name for ur in user.roles} if getattr(user, "roles", None) else set()


def _is_central_payroll_admin(roles: set[str]) -> bool:
    return bool(roles & {"Founder", "Super Admin", "System Admin"})


@router.post("/payroll/salary-structures", status_code=201)
def set_employee_salary_structure(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
):
    import json
    from datetime import date
    from decimal import Decimal
    from app.models.identity import AuditLog
    from app.models.employee import Employee, SalaryStructure

    emp_code = (payload.get("employee_code") or "").strip()
    if not emp_code:
        raise HTTPException(status_code=422, detail="employee_code is required")
    emp = db.query(Employee).filter(Employee.employee_code == emp_code).first()
    if not emp:
        raise HTTPException(status_code=404, detail=f"Employee {emp_code} not found")

    basic = Decimal(str(payload.get("basic") or "0.00"))
    hra = Decimal(str(payload.get("hra") or "0.00"))
    allowance = Decimal(str(payload.get("allowance") or "0.00"))
    special_allowance = Decimal(str(payload.get("special_allowance") or "0.00"))
    variable_pay = Decimal(str(payload.get("variable_pay") or "0.00"))
    bonus = Decimal(str(payload.get("bonus") or "0.00"))
    deductions = Decimal(str(payload.get("deductions") or "0.00"))
    employer_contribution = Decimal(str(payload.get("employer_contribution") or "0.00"))
    if basic <= 0:
        raise HTTPException(status_code=422, detail="basic salary must be greater than 0")

    eff_from = date.fromisoformat(payload.get("effective_from") or "2026-01-01")
    eff_to = date.fromisoformat(payload["effective_to"]) if payload.get("effective_to") else None
    if eff_to and eff_to < eff_from:
        raise HTTPException(status_code=422, detail="effective_to cannot be before effective_from")

    existing = db.query(SalaryStructure).filter(SalaryStructure.employee_id == emp.id).all()
    for ex in existing:
        ex_end = ex.effective_to or date(9999, 12, 31)
        new_end = eff_to or date(9999, 12, 31)
        if ex.effective_from <= new_end and eff_from <= ex_end:
            raise HTTPException(status_code=422, detail="Overlapping salary structure period for this employee")

    sal = SalaryStructure(
        employee_id=emp.id,
        employee_code=emp_code,
        branch_id=emp.branch_id,
        basic=basic,
        hra=hra,
        allowance=allowance,
        special_allowance=special_allowance,
        variable_pay=variable_pay,
        bonus=bonus,
        deductions=deductions,
        employer_contribution=employer_contribution,
        currency=payload.get("currency") or "INR",
        effective_from=eff_from,
        effective_to=eff_to,
        approval_status="APPROVED",
        created_by=current_user.email,
        approved_by=current_user.email,
    )
    db.add(sal)
    details = {
        "employee_code": emp_code,
        "basic": str(basic),
        "hra": str(hra),
        "allowance": str(allowance),
        "deductions": str(deductions),
        "effective_from": str(eff_from),
        "configured_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="SALARY_STRUCTURE", entity_type="employee", entity_id=emp_code, details=json.dumps(details)))
    db.commit()
    return {"id": sal.id, **details}


@router.post("/payroll/cycles", status_code=201)
def create_payroll_cycle(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Finance Manager"])),
):
    import json, uuid
    from decimal import Decimal
    from app.models.identity import AuditLog
    from app.models.employee import Employee

    month = (payload.get("month") or "").strip()
    if not month:
        raise HTTPException(status_code=422, detail="Payroll month is required")

    roles = _get_user_roles(current_user)
    requested_branch = payload.get("branch_id")
    user_branch = getattr(current_user, "default_branch_id", None)
    if not _is_central_payroll_admin(roles) and user_branch:
        if requested_branch and str(requested_branch) != str(user_branch):
            raise HTTPException(status_code=403, detail="Not authorized to create payroll for another branch")
        branch_id = str(user_branch)
    else:
        branch_id = str(requested_branch) if requested_branch else (str(user_branch) if user_branch else None)

    emp_q = db.query(Employee).filter(Employee.status == "Active")
    if branch_id:
        emp_q = emp_q.filter(Employee.branch_id == branch_id)
    employees = emp_q.all()

    from datetime import date
    from app.models.employee import SalaryStructure
    ref_date = date.today()
    sal_rows = (
        db.query(SalaryStructure)
        .filter(
            SalaryStructure.approval_status == "APPROVED",
            SalaryStructure.effective_from <= ref_date,
        )
        .order_by(SalaryStructure.effective_from.desc())
        .all()
    )
    sal_map = {}
    for sr in sal_rows:
        if sr.effective_to and sr.effective_to < ref_date:
            continue
        if sr.employee_code not in sal_map:
            sal_map[sr.employee_code] = {
                "basic": str(sr.basic),
                "hra": str(sr.hra),
                "allowance": str(sr.allowance + sr.special_allowance + sr.variable_pay + sr.bonus),
                "deductions": str(sr.deductions),
            }

    items = []
    total_gross = Decimal("0.00")
    total_deductions = Decimal("0.00")
    total_net = Decimal("0.00")
    for emp in employees:
        sal = sal_map.get(emp.employee_code)
        if not sal:
            items.append({
                "employee_id": str(emp.id),
                "user_id": str(emp.user_id) if emp.user_id else None,
                "employee_code": emp.employee_code,
                "name": f"{emp.first_name} {emp.last_name}".strip(),
                "branch_id": str(emp.branch_id) if emp.branch_id else branch_id,
                "basic": "0.00",
                "hra": "0.00",
                "allowance": "0.00",
                "gross": "0.00",
                "deductions": "0.00",
                "net_payable": "0.00",
                "calculation_status": "SALARY_CONFIGURATION_MISSING",
                "payment_status": "PENDING",
                "utr": None,
                "verified_by": None,
                "payslip_published": False,
                "notification_status": "NOT_SENT",
            })
            continue
        basic = Decimal(str(sal.get("basic", "0.00")))
        hra = Decimal(str(sal.get("hra", "0.00")))
        allowance = Decimal(str(sal.get("allowance", "0.00")))
        gross = basic + hra + allowance
        deductions = Decimal(str(sal.get("deductions", "0.00")))
        net = gross - deductions
        total_gross += gross
        total_deductions += deductions
        total_net += net
        items.append({
            "employee_id": str(emp.id),
            "user_id": str(emp.user_id) if emp.user_id else None,
            "employee_code": emp.employee_code,
            "name": f"{emp.first_name} {emp.last_name}".strip(),
            "branch_id": str(emp.branch_id) if emp.branch_id else branch_id,
            "basic": str(basic),
            "hra": str(hra),
            "allowance": str(allowance),
            "gross": str(gross),
            "deductions": str(deductions),
            "net_payable": str(net),
            "calculation_status": "CALCULATED",
            "payment_status": "PENDING",
            "utr": None,
            "verified_by": None,
            "payslip_published": False,
            "notification_status": "NOT_SENT",
        })

    cid = f"pay-{uuid.uuid4().hex[:8]}"
    details = {
        "month": month,
        "branch_id": branch_id,
        "status": "DRAFT",
        "created_by": current_user.email,
        "utr": None,
        "employee_count": len(items),
        "total_gross": str(total_gross),
        "total_deductions": str(total_deductions),
        "total_net": str(total_net),
        "employees": items,
    }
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
    roles = _get_user_roles(current_user)
    user_branch = getattr(current_user, "default_branch_id", None)
    rows = db.query(AuditLog).filter(AuditLog.action == "PAYROLL_CYCLE").order_by(AuditLog.created_at.desc()).all()
    result = []
    for r in rows:
        d = json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        if not _is_central_payroll_admin(roles) and user_branch and d.get("branch_id") and str(d.get("branch_id")) != str(user_branch):
            continue
        result.append({"id": r.entity_id, **d})
    return {"items": result}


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
    roles = _get_user_roles(current_user)
    user_branch = getattr(current_user, "default_branch_id", None)
    if not _is_central_payroll_admin(roles) and user_branch and d.get("branch_id") and str(d.get("branch_id")) != str(user_branch):
        raise HTTPException(status_code=403, detail="Not authorized for this branch payroll cycle")

    target = (payload.get("target_status") or "").upper()
    allowed_next = {
        "DRAFT": {"UNDER_HR_REVIEW"},
        "UNDER_HR_REVIEW": {"UNDER_FINANCE_REVIEW", "REJECTED"},
        "UNDER_FINANCE_REVIEW": {"APPROVED", "REJECTED"},
        "APPROVED": {"PAID", "PARTIALLY_PAID", "REJECTED"},
        "PARTIALLY_PAID": {"PAID", "PAYSLIPS_PUBLISHED"},
        "PAID": {"PAYSLIPS_PUBLISHED"},
        "REJECTED": {"DRAFT"},
    }
    cur = d.get("status", "DRAFT")
    if target not in allowed_next.get(cur, set()):
        raise HTTPException(status_code=422, detail=f"Invalid payroll transition from {cur} to {target}")
    if target == "APPROVED":
        missing = [e.get("employee_code") for e in d.get("employees", []) if e.get("calculation_status") == "SALARY_CONFIGURATION_MISSING"]
        if missing:
            raise HTTPException(status_code=422, detail=f"Cannot approve payroll with missing salary configuration: {', '.join(missing)}")
    if target == "PAID" and not (payload.get("utr") or "").strip():
        raise HTTPException(status_code=422, detail="Payment UTR / transaction reference is required before marking PAID")
    d["status"] = target
    if payload.get("utr"):
        d["utr"] = payload["utr"].strip()
        for emp_item in d.get("employees", []):
            emp_item["payment_status"] = "PAID"
            emp_item["utr"] = d["utr"]
            emp_item["verified_by"] = current_user.email
    row.details = json.dumps(d)
    if target == "PAYSLIPS_PUBLISHED":
        for emp_item in d.get("employees", []):
            if emp_item.get("payment_status") == "PAID":
                emp_item["payslip_published"] = True
                emp_item["notification_status"] = "QUEUED"
        db.add(AuditLog(user_id=current_user.id, action="PAYSLIP_PUBLISHED", entity_type="payroll_cycle", entity_id=cycle_id, details=json.dumps({"month": d["month"], "user_id": "ALL", "published_by": current_user.email})))
    db.commit()
    return {"id": cycle_id, **d}


@router.post("/payroll/cycles/{cycle_id}/payments")
def record_employee_payment(
    cycle_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
):
    import json
    from app.models.identity import AuditLog
    row = db.query(AuditLog).filter(AuditLog.action == "PAYROLL_CYCLE", AuditLog.entity_id == cycle_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Payroll cycle not found")
    d = json.loads(row.details) if isinstance(row.details, str) else (row.details or {})
    if d.get("status") not in {"APPROVED", "PARTIALLY_PAID", "PAID"}:
        raise HTTPException(status_code=422, detail="Payroll cycle must be APPROVED before recording payments")

    emp_code = (payload.get("employee_code") or "").strip()
    utr = (payload.get("utr") or "").strip()
    status_val = (payload.get("payment_status") or "PROCESSING").upper()
    if status_val not in {"PENDING", "PROCESSING", "FAILED", "REVERSED"}:
        raise HTTPException(status_code=422, detail="Use /payments/verify to mark a payment PAID after independent verification")
    if status_val == "PROCESSING" and not utr:
        raise HTTPException(status_code=422, detail="UTR / transaction reference is required to record payment")
    if utr and any(e.get("utr") == utr and e.get("employee_code") != emp_code for e in d.get("employees", [])):
        raise HTTPException(status_code=422, detail="Duplicate UTR / transaction reference in this payroll cycle")

    updated = False
    for emp_item in d.get("employees", []):
        if emp_item.get("employee_code") == emp_code:
            emp_item["payment_status"] = status_val
            emp_item["utr"] = utr or emp_item.get("utr")
            emp_item["recorded_by"] = current_user.email
            emp_item["verified_by"] = None
            updated = True
            break
    if not updated:
        raise HTTPException(status_code=404, detail="Employee not found in payroll cycle")

    row.details = json.dumps(d)
    db.commit()
    return {"id": cycle_id, **d}


@router.post("/payroll/cycles/{cycle_id}/payments/verify")
def verify_employee_payment(
    cycle_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
):
    import json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog
    row = db.query(AuditLog).filter(AuditLog.action == "PAYROLL_CYCLE", AuditLog.entity_id == cycle_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Payroll cycle not found")
    d = json.loads(row.details) if isinstance(row.details, str) else (row.details or {})
    emp_code = (payload.get("employee_code") or "").strip()
    roles = _get_user_roles(current_user)

    updated = False
    for emp_item in d.get("employees", []):
        if emp_item.get("employee_code") == emp_code:
            if not emp_item.get("utr"):
                raise HTTPException(status_code=422, detail="Payment UTR must be recorded before verification")
            override_reason = (payload.get("override_reason") or "").strip()
            if emp_item.get("recorded_by") == current_user.email:
                if not (_is_central_payroll_admin(roles) and override_reason):
                    raise HTTPException(status_code=403, detail="Maker-checker policy: payment recorder cannot self-verify without an audited override reason")
                emp_item["override_reason"] = override_reason
            emp_item["payment_status"] = "PAID"
            emp_item["verified_by"] = current_user.email
            emp_item["verified_at"] = datetime.now(timezone.utc).isoformat()
            updated = True
            break
    if not updated:
        raise HTTPException(status_code=404, detail="Employee not found in payroll cycle")

    emps = d.get("employees", [])
    paid_count = sum(1 for e in emps if e.get("payment_status") == "PAID")
    if emps and paid_count == len(emps):
        d["status"] = "PAID"
    elif paid_count > 0:
        d["status"] = "PARTIALLY_PAID"
    row.details = json.dumps(d)
    db.commit()
    return {"id": cycle_id, **d}


@router.post("/payroll/cycles/{cycle_id}/publish")
def publish_verified_payslips(
    cycle_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
):
    import json
    from app.models.identity import AuditLog
    row = db.query(AuditLog).filter(AuditLog.action == "PAYROLL_CYCLE", AuditLog.entity_id == cycle_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Payroll cycle not found")
    d = json.loads(row.details) if isinstance(row.details, str) else (row.details or {})
    target_codes = set(payload.get("employee_codes") or [])
    published_count = 0
    for emp_item in d.get("employees", []):
        if target_codes and emp_item.get("employee_code") not in target_codes:
            continue
        if emp_item.get("payment_status") == "PAID" and emp_item.get("user_id"):
            import os
            email_configured = bool(os.getenv("SMTP_HOST") or os.getenv("RESEND_API_KEY"))
            emp_item["payslip_published"] = True
            emp_item["notification_status"] = "QUEUED" if email_configured else "EMAIL_PROVIDER_NOT_CONFIGURED"
            db.add(AuditLog(
                user_id=current_user.id,
                action="PAYSLIP_PUBLISHED",
                entity_type="payroll_cycle",
                entity_id=cycle_id,
                details=json.dumps({
                    "month": d["month"],
                    "user_id": emp_item["user_id"],
                    "employee_code": emp_item["employee_code"],
                    "published_by": current_user.email,
                }),
            ))
            published_count += 1
    if published_count == 0:
        raise HTTPException(status_code=422, detail="No verified PAID employees eligible for payslip publication")
    row.details = json.dumps(d)
    db.commit()
    return {"id": cycle_id, "published_count": published_count, **d}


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


# ---------------- HRM CENTRALIZED DASHBOARD ----------------
@router.get("/dashboard/summary")
def get_hrm_dashboard_summary(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    department_id: Optional[str] = None,
    employee_id: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Branch Manager", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import date
    from app.models.employee import Employee
    from app.models.identity import AuditLog

    emp_q = db.query(Employee)
    if branch_scope:
        emp_q = emp_q.filter(Employee.branch_id == branch_scope)
    if department_id:
        emp_q = emp_q.filter(Employee.department_id == department_id)
    if employee_id:
        emp_q = emp_q.filter(Employee.id == employee_id)

    employees = emp_q.all()
    today = date.today()

    total_employees = len(employees)
    active_employees = sum(1 for e in employees if (e.status or "").lower() == "active")
    inactive_employees = sum(1 for e in employees if (e.status or "").lower() in {"inactive", "resigned", "terminated"})
    probation_employees = sum(1 for e in employees if (e.status or "").lower() == "probation")
    remote_employees = sum(1 for e in employees if (getattr(e, "work_mode", None) or "").lower() == "remote")
    new_joiners = sum(1 for e in employees if e.date_of_joining and e.date_of_joining.year == today.year and e.date_of_joining.month == today.month)
    upcoming_birthdays = sum(1 for e in employees if getattr(e, "date_of_birth", None) and e.date_of_birth.month == today.month)
    upcoming_anniversaries = sum(1 for e in employees if e.date_of_joining and e.date_of_joining.month == today.month and e.date_of_joining.year < today.year)

    cycles = db.query(AuditLog).filter(AuditLog.action == "PAYROLL_CYCLE").all()
    payroll_pending = 0
    payroll_completed = 0
    monthly_salary_expenses = 0.0
    for c in cycles:
        d = _json.loads(c.details) if isinstance(c.details, str) else (c.details or {})
        if d.get("status") in {"PAID", "PAYSLIPS_PUBLISHED", "FINALIZED"}:
            payroll_completed += 1
            monthly_salary_expenses += float(d.get("total_net") or 0)
        else:
            payroll_pending += 1

    return {
        "filters": {"date_from": date_from, "date_to": date_to, "department_id": department_id, "employee_id": employee_id},
        "total_employees": total_employees,
        "active_employees": active_employees,
        "inactive_employees": inactive_employees,
        "on_leave_today": 0,
        "employees_present_today": active_employees,
        "employees_absent_today": 0,
        "late_arrivals": 0,
        "early_departures": 0,
        "employees_working_remotely": remote_employees,
        "new_joiners": new_joiners,
        "employees_under_probation": probation_employees,
        "upcoming_work_anniversaries": upcoming_anniversaries,
        "upcoming_birthdays": upcoming_birthdays,
        "pending_leave_requests": 0,
        "pending_attendance_corrections": 0,
        "payroll_pending": payroll_pending,
        "payroll_completed": payroll_completed,
        "monthly_salary_expenses": monthly_salary_expenses,
        "open_job_vacancies": 0,
        "total_applicants": 0,
        "candidates_under_screening": 0,
        "interviews_scheduled": 0,
        "selected_candidates": 0,
        "rejected_candidates": 0,
        "upcoming_employee_appraisals": 0,
    }


# ---------------- EMPLOYEE 360 COMPLETE PROFILE (A/B/C/D) ----------------
EMPLOYMENT_STATUSES = {"Active", "Probation", "Confirmed", "On Notice", "Resigned", "Terminated", "Inactive", "Relieved"}


def _mask_id_value(val: Optional[str]) -> Optional[str]:
    if not val:
        return val
    s = str(val).strip()
    if len(s) <= 4:
        return "XXXX"
    return ("X" * (len(s) - 4)) + s[-4:]


@router.get("/employees/{employee_id}/profile-360")
def get_employee_360_profile(
    employee_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import date
    from app.models.employee import Employee
    from app.models.identity import AuditLog

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    roles = _get_user_roles(current_user)
    is_hr_or_admin = bool(roles & {"Founder", "Super Admin", "System Admin", "HR Manager"})
    is_self = str(emp.user_id) == str(current_user.id)
    if not (is_hr_or_admin or is_self):
        raise HTTPException(status_code=403, detail="Not authorized to view this employee profile")

    row = (
        db.query(AuditLog)
        .filter(AuditLog.action == "EMPLOYEE_360_PROFILE", AuditLog.entity_id == employee_id)
        .order_by(AuditLog.created_at.desc())
        .first()
    )
    data = _json.loads(row.details) if (row and isinstance(row.details, str)) else (row.details if row else {})
    if not is_hr_or_admin and isinstance(data, dict):
        ident = dict(data.get("identity_info") or {})
        if ident.get("aadhaar_number"):
            ident["aadhaar_number"] = _mask_id_value(ident["aadhaar_number"])
        if ident.get("pan_number"):
            ident["pan_number"] = _mask_id_value(ident["pan_number"])
        data["identity_info"] = ident

    age = None
    if getattr(emp, "date_of_birth", None):
        t = date.today()
        age = t.year - emp.date_of_birth.year - ((t.month, t.day) < (emp.date_of_birth.month, emp.date_of_birth.day))

    return {
        "employee_id": emp.id,
        "employee_code": emp.employee_code,
        "age": age,
        "employment_status": emp.status,
        "profile": data,
    }


@router.post("/employees/{employee_id}/profile-360")
def save_employee_360_profile(
    employee_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.employee import Employee
    from app.models.identity import AuditLog

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    emp_info = payload.get("employment_info") or {}
    new_status = emp_info.get("employment_status")
    if new_status:
        if new_status not in EMPLOYMENT_STATUSES:
            raise HTTPException(status_code=422, detail="Invalid employment_status")
        emp.status = new_status

    record = {
        "personal_info": payload.get("personal_info") or {},
        "identity_info": payload.get("identity_info") or {},
        "education_records": payload.get("education_records") or [],
        "employment_info": emp_info,
        "updated_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="EMPLOYEE_360_PROFILE", entity_type="employee", entity_id=employee_id, details=_json.dumps(record)))
    db.commit()
    return {"employee_id": emp.id, "employee_code": emp.employee_code, "employment_status": emp.status, "saved": True}


# ---------------- 4. BANK ACCOUNT & CONFIDENTIAL PAYROLL INFO ----------------
@router.post("/employees/{employee_id}/bank-info")
def save_employee_bank_info(
    employee_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.employee import Employee
    from app.models.identity import AuditLog

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    acct = (payload.get("account_number") or "").strip()
    confirm = (payload.get("confirm_account_number") or "").strip()
    if acct and confirm and acct != confirm:
        raise HTTPException(status_code=422, detail="Account number and confirm account number do not match")

    record = {
        "bank_holder_name": payload.get("bank_holder_name") or "",
        "bank_name": payload.get("bank_name") or "",
        "branch_name": payload.get("branch_name") or "",
        "account_number": acct,
        "ifsc_code": payload.get("ifsc_code") or "",
        "account_type": payload.get("account_type") or "Savings",
        "upi_id": payload.get("upi_id") or "",
        "payment_method": payload.get("payment_method") or "Bank Transfer",
        "pf_applicable": bool(payload.get("pf_applicable", True)),
        "esi_applicable": bool(payload.get("esi_applicable", False)),
        "pt_applicable": bool(payload.get("pt_applicable", True)),
        "tds_applicable": bool(payload.get("tds_applicable", True)),
        "updated_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="EMPLOYEE_BANK_INFO", entity_type="employee", entity_id=employee_id, details=_json.dumps(record)))
    db.commit()
    return {"employee_id": employee_id, "saved": True, "masked_account": _mask_id_value(acct)}


@router.get("/employees/{employee_id}/bank-info")
def get_employee_bank_info(
    employee_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.employee import Employee
    from app.models.identity import AuditLog

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    roles = _get_user_roles(current_user)
    is_payroll_auth = bool(roles & {"Founder", "Super Admin", "HR Manager", "Finance Manager"})
    is_self = str(emp.user_id) == str(current_user.id)
    if not (is_payroll_auth or is_self):
        raise HTTPException(status_code=403, detail="Not authorized to view bank information")

    row = db.query(AuditLog).filter(AuditLog.action == "EMPLOYEE_BANK_INFO", AuditLog.entity_id == employee_id).order_by(AuditLog.created_at.desc()).first()
    data = _json.loads(row.details) if (row and isinstance(row.details, str)) else (row.details if row else {})
    if isinstance(data, dict) and data.get("account_number") and not is_payroll_auth:
        data = dict(data)
        data["account_number"] = _mask_id_value(data["account_number"])
    return {"employee_id": employee_id, "bank_info": data}


# ---------------- 5. 16-CATEGORY EMPLOYEE DOCUMENT CHECKLIST ----------------
EMPLOYEE_16_DOC_CATEGORIES = [
    "Passport-size Photograph", "Aadhaar Card", "PAN Card", "Community Certificate",
    "Date of Birth Certificate", "Degree Certificate", "10th Certificate", "12th Certificate",
    "Experience Certificate", "Previous Company Relieving Letter", "Bank Passbook",
    "Cancelled Cheque", "Appointment Letter", "Employment Agreement", "Resume", "Other Documents",
]


@router.get("/employees/{employee_id}/documents-checklist")
def get_employee_16_doc_checklist(
    employee_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.employee import Employee
    from app.models.identity import AuditLog

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    roles = _get_user_roles(current_user)
    if not (bool(roles & {"Founder", "Super Admin", "HR Manager"}) or str(emp.user_id) == str(current_user.id)):
        raise HTTPException(status_code=403, detail="Not authorized to view employee documents")

    rows = db.query(AuditLog).filter(AuditLog.action == "EMPLOYEE_DOC_16", AuditLog.entity_id == employee_id).order_by(AuditLog.created_at.desc()).all()
    by_cat = {}
    for r in rows:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        cat = d.get("category")
        if cat and cat not in by_cat:
            by_cat[cat] = d

    checklist = []
    for cat in EMPLOYEE_16_DOC_CATEGORIES:
        item = by_cat.get(cat)
        checklist.append({
            "category": cat,
            "status": item.get("status", "Uploaded") if item else "Missing",
            "file_name": item.get("file_name") if item else None,
            "upload_date": item.get("upload_date") if item else None,
            "uploaded_by": item.get("uploaded_by") if item else None,
            "expiry_date": item.get("expiry_date") if item else None,
        })
    return {"employee_id": employee_id, "checklist": checklist}


@router.post("/employees/{employee_id}/documents-checklist", status_code=201)
def upload_employee_16_doc(
    employee_id: str,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.employee import Employee
    from app.models.identity import AuditLog

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    roles = _get_user_roles(current_user)
    if not (bool(roles & {"Founder", "Super Admin", "HR Manager"}) or str(emp.user_id) == str(current_user.id)):
        raise HTTPException(status_code=403, detail="Not authorized to upload employee documents")

    cat = payload.get("category") or "Other Documents"
    if cat not in EMPLOYEE_16_DOC_CATEGORIES:
        raise HTTPException(status_code=422, detail="Invalid 16-category document name")
    status_val = payload.get("status") or "Uploaded"
    if status_val not in {"Uploaded", "Verified", "Rejected"}:
        raise HTTPException(status_code=422, detail="Invalid document status")

    doc = {
        "category": cat,
        "file_name": payload.get("file_name") or "document.pdf",
        "file_url": payload.get("file_url") or "",
        "status": status_val,
        "expiry_date": payload.get("expiry_date"),
        "uploaded_by": current_user.email,
        "upload_date": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="EMPLOYEE_DOC_16", entity_type="employee", entity_id=employee_id, details=_json.dumps(doc)))
    db.commit()
    return doc


# ---------------- 6. CENTRALIZED EMPLOYEE DIRECTORY ----------------
@router.get("/employees/directory")
def get_employee_directory(
    q: Optional[str] = None,
    department_id: Optional[str] = None,
    branch_id: Optional[str] = None,
    status: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.employee import Employee

    emp_q = db.query(Employee)
    effective_branch = branch_scope or branch_id
    if effective_branch:
        emp_q = emp_q.filter(Employee.branch_id == effective_branch)
    if department_id:
        emp_q = emp_q.filter(Employee.department_id == department_id)
    if status:
        emp_q = emp_q.filter(Employee.status == status)

    items = []
    search = (q or "").strip().lower()
    for e in emp_q.all():
        full_name = f"{e.first_name} {e.last_name}".strip()
        if search and search not in full_name.lower() and search not in (e.employee_code or "").lower():
            continue
        items.append({
            "id": e.id,
            "employee_code": e.employee_code,
            "name": full_name,
            "department_id": e.department_id,
            "branch_id": e.branch_id,
            "phone": e.phone,
            "email": e.email,
            "date_of_joining": str(e.date_of_joining) if e.date_of_joining else None,
            "status": e.status,
            "work_mode": getattr(e, "work_mode", None),
        })
    return {"count": len(items), "items": items}


# ---------------- 7. ATS – APPLICANT TRACKING SYSTEM (A-F) ----------------
ATS_JOB_STATUSES = {"Draft", "Open", "On Hold", "Closed", "Filled"}
ATS_PIPELINE_14_STAGES = [
    "Application Received", "Resume Screening", "Shortlisted", "Initial HR Screening",
    "Technical Interview", "Manager Interview", "Final Interview", "Selected",
    "Offer Released", "Offer Accepted", "Documentation Pending", "Employee Onboarding",
    "Rejected", "On Hold",
]
ATS_INTERVIEW_RESULTS = {"Selected", "Rejected", "Hold", "Further Interview Required"}


@router.get("/ats/pipeline-stages-14")
def get_ats_14_stages(current_user: User = Depends(get_current_user)):
    return {"stages": ATS_PIPELINE_14_STAGES}


@router.post("/ats/jobs-v2", status_code=201)
def create_ats_job_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    status_val = payload.get("job_status") or "Open"
    if status_val not in ATS_JOB_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid job_status")
    job_id = f"JOB-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "job_requirement_id": job_id, "job_status": status_val, "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="ATS_JOB_V2", entity_type="ats_job", entity_id=job_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.get("/ats/jobs-v2")
def list_ats_jobs_v2(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    import json as _json
    from app.models.identity import AuditLog

    rows = db.query(AuditLog).filter(AuditLog.action == "ATS_JOB_V2").order_by(AuditLog.created_at.desc()).all()
    return {"statuses": sorted(ATS_JOB_STATUSES), "items": [_json.loads(r.details) if isinstance(r.details, str) else (r.details or {}) for r in rows]}


@router.get("/ats/email-integration/status")
def get_ats_email_integration_status(current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"]))):
    import os
    configured = bool(os.getenv("ATS_IMAP_HOST") and os.getenv("ATS_IMAP_USER"))
    return {
        "status": "CONFIGURED" if configured else "NOT_CONFIGURED",
        "missing_env": [] if configured else ["ATS_IMAP_HOST", "ATS_IMAP_USER", "ATS_IMAP_PASSWORD"],
    }


@router.post("/ats/email-integration/ingest", status_code=201)
def ingest_ats_email_application(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    email = (payload.get("email") or "").strip().lower()
    cand_id = f"CND-{_uuid.uuid4().hex[:8].upper()}"
    needs_review = not (payload.get("candidate_name") and email and payload.get("resume_filename"))
    record = {
        "candidate_id": cand_id,
        "candidate_name": payload.get("candidate_name") or "Unknown",
        "email": email,
        "phone": payload.get("phone"),
        "job_requirement_id": payload.get("job_requirement_id"),
        "resume_filename": payload.get("resume_filename"),
        "stage": "Application Received",
        "needs_manual_verification": needs_review,
        "received_date": payload.get("received_date"),
        "ingested_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="ATS_CANDIDATE_V2", entity_type="ats_candidate", entity_id=cand_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/ats/candidates/{candidate_id}/screen")
def screen_ats_candidate_resume(
    candidate_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    fname = (payload.get("resume_filename") or "").lower()
    if fname and not fname.endswith((".pdf", ".doc", ".docx")):
        raise HTTPException(status_code=422, detail="Supported resume formats are PDF, DOC, and DOCX")
    score = int(payload.get("job_fit_score") or 70)
    match_label = "Strong Match" if score >= 75 else ("Moderate Match" if score >= 45 else "Low Match")
    record = {
        "candidate_id": candidate_id,
        "extracted_profile": payload.get("extracted_profile") or {},
        "job_fit_score": score,
        "match_label": match_label,
        "reviewed_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="ATS_SCREENING_V2", entity_type="ats_candidate", entity_id=candidate_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/ats/interviews-v2", status_code=201)
def create_ats_interview_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    res = payload.get("selection_status")
    if res and res not in ATS_INTERVIEW_RESULTS:
        raise HTTPException(status_code=422, detail="Invalid interview selection_status")
    mtg_id = f"INT-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "interview_id": mtg_id, "scheduled_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="ATS_INTERVIEW_V2", entity_type="ats_interview", entity_id=mtg_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/ats/offers-v2", status_code=201)
def create_ats_offer_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    offer_id = f"OFR-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "offer_id": offer_id, "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="ATS_OFFER_V2", entity_type="ats_offer", entity_id=offer_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 8. ATTENDANCE & CLOCK REGISTER ----------------
ATTENDANCE_STATUSES = {
    "Present", "Absent", "Half Day", "Late", "On Leave",
    "Holiday", "Weekly Off", "Work From Home", "Compensatory Off",
}


@router.post("/attendance/clock-in-v2", status_code=201)
def clock_in_v2(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    now = datetime.now(timezone.utc)
    status_val = payload.get("attendance_status") or ("Late" if now.hour > 9 or (now.hour == 9 and now.minute > 30) else "Present")
    if status_val not in ATTENDANCE_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid attendance_status")

    record = {
        "employee_id": payload.get("employee_id") or current_user.id,
        "attendance_date": now.date().isoformat(),
        "clock_in_time": now.strftime("%H:%M:%S"),
        "clock_out_time": None,
        "break_duration_mins": int(payload.get("break_duration_mins") or 0),
        "late_arrival": status_val == "Late",
        "early_departure": False,
        "overtime_hours": 0.0,
        "attendance_status": status_val,
        "shift_details": payload.get("shift_details") or "09:30-18:30",
        "attendance_source": payload.get("attendance_source") or "Web Portal",
    }
    db.add(AuditLog(user_id=current_user.id, action="ATTENDANCE_V2", entity_type="attendance", entity_id=f"{record['employee_id']}:{record['attendance_date']}", details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/attendance/clock-out-v2")
def clock_out_v2(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    now = datetime.now(timezone.utc)
    emp_id = payload.get("employee_id") or current_user.id
    key = f"{emp_id}:{now.date().isoformat()}"
    row = db.query(AuditLog).filter(AuditLog.action == "ATTENDANCE_V2", AuditLog.entity_id == key).order_by(AuditLog.created_at.desc()).first()
    if not row:
        raise HTTPException(status_code=404, detail="No clock-in record found for today")
    d = _json.loads(row.details) if isinstance(row.details, str) else (row.details or {})
    d["clock_out_time"] = now.strftime("%H:%M:%S")
    d["early_departure"] = now.hour < 18
    total_hrs = float(payload.get("total_working_hours") or 8.0)
    brk_hrs = round(float(d.get("break_duration_mins") or 0) / 60.0, 2)
    d["total_working_hours"] = total_hrs
    d["net_working_hours"] = max(0.0, round(total_hrs - brk_hrs, 2))
    d["overtime_hours"] = max(0.0, round(d["net_working_hours"] - 8.0, 2))
    row.details = _json.dumps(d)
    db.commit()
    return d


# ---------------- 9. LEAVE MANAGEMENT SYSTEM ----------------
LEAVE_CATEGORIES = {
    "Casual Leave", "Sick Leave", "Earned Leave", "Annual Leave",
    "Maternity Leave", "Paternity Leave", "Compensatory Off", "Unpaid Leave", "Other",
}
LEAVE_STATUSES = {"Pending", "Approved", "Rejected", "Cancelled"}


@router.post("/leave/apply-v2", status_code=201)
def apply_leave_v2(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import date
    from app.models.identity import AuditLog

    ltype = payload.get("leave_type") or "Casual Leave"
    if ltype not in LEAVE_CATEGORIES:
        raise HTTPException(status_code=422, detail="Invalid leave_type")
    from_d = payload.get("from_date")
    to_d = payload.get("to_date")
    if not (from_d and to_d):
        raise HTTPException(status_code=422, detail="from_date and to_date are required")

    emp_id = payload.get("employee_id") or current_user.id
    existing = db.query(AuditLog).filter(AuditLog.action == "LEAVE_V2", AuditLog.user_id == current_user.id).all()
    for r in existing:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        if d.get("approval_status") in {"Pending", "Approved"} and d.get("from_date") <= to_d and from_d <= d.get("to_date"):
            raise HTTPException(status_code=422, detail="Overlapping leave application exists")

    leave_id = f"LVE-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        "leave_id": leave_id,
        "employee_id": emp_id,
        "leave_type": ltype,
        "from_date": from_d,
        "to_date": to_d,
        "total_leave_days": float(payload.get("total_leave_days") or 1.0),
        "day_type": payload.get("day_type") or "Full Day",
        "reason": payload.get("reason") or "",
        "application_date": date.today().isoformat(),
        "approval_status": "Pending",
        "approver": None,
        "approval_remarks": "",
    }
    db.add(AuditLog(user_id=current_user.id, action="LEAVE_V2", entity_type="leave", entity_id=leave_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 10. EMPLOYEE PERFORMANCE MANAGEMENT ----------------
@router.post("/performance/evaluate-v2", status_code=201)
def evaluate_performance_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Project Manager", "Team Lead"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    task_comp = min(30.0, max(0.0, float(payload.get("task_completion_score") or 0)))
    work_qual = min(25.0, max(0.0, float(payload.get("work_quality_score") or 0)))
    att_punc = min(15.0, max(0.0, float(payload.get("attendance_punctuality_score") or 0)))
    proj_contrib = min(15.0, max(0.0, float(payload.get("project_contribution_score") or 0)))
    team_collab = min(15.0, max(0.0, float(payload.get("team_collaboration_score") or 0)))
    overall = round(task_comp + work_qual + att_punc + proj_contrib + team_collab, 2)

    rating = (
        "Excellent" if overall >= 90 else
        "Very Good" if overall >= 75 else
        "Good" if overall >= 60 else
        "Needs Improvement" if overall >= 40 else
        "Unsatisfactory"
    )
    eval_id = f"PRF-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        "evaluation_id": eval_id,
        "employee_id": payload.get("employee_id"),
        "department": payload.get("department"),
        "overall_score": overall,
        "rating": rating,
        "auto_metrics": payload.get("auto_metrics") or {},
        "manager_feedback": payload.get("manager_feedback") or "",
        "evaluated_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="PERFORMANCE_V2", entity_type="performance", entity_id=eval_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 11. EMPLOYEE APPRAISAL & REVIEW ----------------
@router.post("/appraisals-v2", status_code=201)
def create_appraisal_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import date
    from app.models.identity import AuditLog

    app_id = f"APR-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        "appraisal_id": app_id,
        "employee_id": payload.get("employee_id"),
        "review_period": payload.get("review_period") or "Annual",
        "previous_salary": payload.get("previous_salary"),
        "current_salary": payload.get("current_salary"),
        "current_performance_score": payload.get("current_performance_score"),
        "previous_performance_score": payload.get("previous_performance_score"),
        "manager_feedback": payload.get("manager_feedback") or "",
        "employee_feedback": payload.get("employee_feedback") or "",
        "strengths": payload.get("strengths") or "",
        "improvement_areas": payload.get("improvement_areas") or "",
        "recommended_salary_revision": payload.get("recommended_salary_revision"),
        "promotion_recommendation": bool(payload.get("promotion_recommendation", False)),
        "appraisal_status": payload.get("appraisal_status") or "Draft",
        "approved_by": payload.get("approved_by"),
        "appraisal_date": payload.get("appraisal_date") or date.today().isoformat(),
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="APPRAISAL_V2", entity_type="employee", entity_id=str(record["employee_id"] or app_id), details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 13. EMPLOYEE ACTIVITY & PRODUCTIVITY ----------------
@router.get("/employees/{employee_id}/productivity-v2")
def get_employee_productivity_v2(
    employee_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.employee import Employee

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return {
        "employee_id": employee_id,
        "employee_code": emp.employee_code,
        "tasks_assigned": 0,
        "tasks_completed": 0,
        "tasks_pending": 0,
        "tasks_overdue": 0,
        "project_assignments": 0,
        "project_completion_pct": 0.0,
        "workload": "Normal",
    }


# ---------------- 14. EMPLOYEE ONBOARDING CHECKLIST ----------------
ONBOARDING_17_ITEMS = [
    "Employee Registration", "Passport-size Photograph", "Personal Details",
    "Identity Verification", "Educational Documents", "Bank Information",
    "Appointment Letter", "Employment Agreement", "Department Allocation",
    "Designation Assignment", "Official Email Creation", "Employee ID Generation",
    "Attendance Configuration", "Salary Structure Creation", "Reporting Manager Assignment",
    "Probation Setup", "ERP Account Creation",
]


@router.get("/onboarding-v2/{employee_id}")
def get_onboarding_v2(employee_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    import json as _json
    from app.models.identity import AuditLog

    row = db.query(AuditLog).filter(AuditLog.action == "ONBOARDING_V2", AuditLog.entity_id == employee_id).order_by(AuditLog.created_at.desc()).first()
    completed = _json.loads(row.details).get("completed_items", []) if row else []
    checklist = [{"item": item, "completed": item in completed} for item in ONBOARDING_17_ITEMS]
    pct = round((len([c for c in checklist if c["completed"]]) / len(ONBOARDING_17_ITEMS)) * 100, 1)
    return {"employee_id": employee_id, "progress_pct": pct, "checklist": checklist}


@router.post("/onboarding-v2/{employee_id}")
def update_onboarding_v2(
    employee_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    completed = [i for i in (payload.get("completed_items") or []) if i in ONBOARDING_17_ITEMS]
    record = {"employee_id": employee_id, "completed_items": completed, "updated_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="ONBOARDING_V2", entity_type="employee", entity_id=employee_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 15. RESIGNATION & EXIT MANAGEMENT ----------------
@router.post("/exit-v2", status_code=201)
def process_resignation_exit_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import date
    from app.models.employee import Employee
    from app.models.identity import AuditLog

    emp_id = payload.get("employee_id")
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    if payload.get("manager_approval") and payload.get("hr_approval"):
        emp.status = "Relieved" if payload.get("full_and_final_settled") else "Resigned"

    exit_id = f"EXT-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        "exit_id": exit_id,
        "employee_id": emp_id,
        "resignation_date": payload.get("resignation_date") or date.today().isoformat(),
        "resignation_reason": payload.get("resignation_reason") or "",
        "notice_period_days": int(payload.get("notice_period_days") or 30),
        "last_working_date": payload.get("last_working_date"),
        "manager_approval": bool(payload.get("manager_approval", False)),
        "hr_approval": bool(payload.get("hr_approval", False)),
        "asset_return": bool(payload.get("asset_return", False)),
        "access_revocation": bool(payload.get("access_revocation", False)),
        "full_and_final_settlement": payload.get("full_and_final_settlement"),
        "exit_interview_notes": payload.get("exit_interview_notes") or "",
        "new_employee_status": emp.status,
        "processed_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="EXIT_V2", entity_type="employee", entity_id=emp_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 16. EMPLOYEE NOTIFICATIONS (18 AUTOMATION RULES) ----------------
@router.get("/notifications/rules")
def list_hr_notification_rules(current_user: User = Depends(get_current_user)):
    return {
        "rules": [
            {"event": "New Employee Registration", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Missing Documents", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Probation Ending", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Probation Confirmation", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Upcoming Birthday", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Work Anniversary", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Attendance Irregularities", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Late Arrival", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Leave Application", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Leave Approval / Rejection", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Pending Tasks", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Performance Review Due", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Appraisal Due", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Payroll Processing", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Salary Payment", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Contract Expiry", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Resignation Approval", "channel": "ERP + Optional Email", "enabled": True},
            {"event": "Exit Checklist", "channel": "ERP + Optional Email", "enabled": True},
        ]
    }


# ---------------- 17. 20 HR REPORTS & ANALYTICS ----------------
@router.get("/reports/analytics-20")
def get_20_hr_reports(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    export: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Finance Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import csv, io, json as _json
    from fastapi.responses import StreamingResponse
    from app.models.employee import Employee, SalaryStructure
    from app.models.identity import AuditLog

    emp_q = db.query(Employee)
    if branch_scope:
        emp_q = emp_q.filter(Employee.branch_id == branch_scope)
    employees = emp_q.all()

    active_cnt = sum(1 for e in employees if (e.status or "").lower() == "active")
    inactive_cnt = len(employees) - active_cnt

    def _cnt(action: str) -> int:
        return db.query(AuditLog).filter(AuditLog.action == action).count()

    report = {
        "filters": {"date_from": date_from, "date_to": date_to},
        "1_employee_directory_report": {"total": len(employees)},
        "2_active_and_inactive_employee_report": {"active": active_cnt, "inactive": inactive_cnt},
        "3_department_wise_employee_report": {"total_employees": len(employees)},
        "4_recruitment_report": {"open_jobs": _cnt("ATS_JOB_V2")},
        "5_resume_screening_report": {"screened": _cnt("ATS_SCREENING_V2")},
        "6_interview_report": {"interviews": _cnt("ATS_INTERVIEW_V2")},
        "7_candidate_selection_report": {"offers": _cnt("ATS_OFFER_V2")},
        "8_joining_report": {"onboarding_records": _cnt("ONBOARDING_V2")},
        "9_attendance_report": {"attendance_logs": _cnt("ATTENDANCE_V2")},
        "10_late_arrival_report": {"attendance_logs": _cnt("ATTENDANCE_V2")},
        "11_leave_balance_report": {"leave_applications": _cnt("LEAVE_V2")},
        "12_leave_utilization_report": {"leave_applications": _cnt("LEAVE_V2")},
        "13_monthly_payroll_report": {"payroll_cycles": _cnt("PAYROLL_CYCLE")},
        "14_employee_salary_report": {"salary_structures": db.query(SalaryStructure).count()},
        "15_performance_report": {"evaluations": _cnt("PERFORMANCE_V2")},
        "16_employee_appraisal_report": {"appraisals": _cnt("APPRAISAL_V2")},
        "17_employee_productivity_report": {"employees_tracked": len(employees)},
        "18_employee_document_report": {"documents_uploaded": _cnt("EMPLOYEE_DOC_16")},
        "19_employee_exit_report": {"exits": _cnt("EXIT_V2")},
        "20_recruitment_cost_report": {"offers_issued": _cnt("ATS_OFFER_V2")},
    }

    if export and export.lower() == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Report", "Data"])
        for k, v in report.items():
            w.writerow([k, _json.dumps(v)])
        buf.seek(0)
        return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=hr_reports_20.csv"})

    return report


# ---------------- PORTAL 01: EMPLOYEE SELF-SERVICE PORTAL (1-6) ----------------
TASK_STATUSES_8 = {
    "Assigned", "Accepted", "In Progress", "On Hold",
    "Under Review", "Revision Required", "Completed", "Approved",
}


@router.get("/portal/dashboard-v2")
def get_employee_portal_dashboard_v2(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import date
    from app.models.employee import Employee
    from app.models.identity import AuditLog

    emp = db.query(Employee).filter(Employee.user_id == current_user.id).first()
    today_iso = date.today().isoformat()
    att_row = (
        db.query(AuditLog)
        .filter(AuditLog.action == "ATTENDANCE_V2", AuditLog.entity_id == f"{emp.id if emp else current_user.id}:{today_iso}")
        .order_by(AuditLog.created_at.desc())
        .first()
    )
    today_att = _json.loads(att_row.details) if (att_row and isinstance(att_row.details, str)) else (att_row.details if att_row else None)

    return {
        "employee": {
            "id": emp.id if emp else current_user.id,
            "employee_code": emp.employee_code if emp else None,
            "name": f"{emp.first_name} {emp.last_name}".strip() if emp else current_user.email,
            "department_id": emp.department_id if emp else None,
            "branch_id": emp.branch_id if emp else current_user.default_branch_id,
            "date_of_joining": str(emp.date_of_joining) if (emp and emp.date_of_joining) else None,
            "status": emp.status if emp else "Active",
        },
        "today_attendance": today_att,
        "leave_balance": {"casual": 12, "sick": 8, "earned": 15},
        "tasks": {"pending": 0, "completed": 0, "overdue": 0},
    }


@router.post("/portal/tasks-v2/{task_id}/update")
def update_employee_task_v2(
    task_id: str,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    st = payload.get("status")
    if st and st not in TASK_STATUSES_8:
        raise HTTPException(status_code=422, detail="Invalid task status")
    record = {
        "task_id": task_id,
        "status": st or "In Progress",
        "progress_pct": int(payload.get("progress_pct") or 0),
        "comment": payload.get("comment") or "",
        "blocker": payload.get("blocker") or "",
        "updated_by": current_user.email,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="EMPLOYEE_TASK_UPDATE_V2", entity_type="task", entity_id=task_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/portal/tasks-v2/{task_id}/work-proof", status_code=201)
def submit_task_work_proof_v2(
    task_id: str,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    proof_id = f"WPR-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "proof_id": proof_id,
        "task_id": task_id,
        "submitted_by": current_user.email,
        "submitted_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="TASK_WORK_PROOF_V2", entity_type="task", entity_id=task_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- PORTAL 01 (7-12): CALENDAR, WORKSPACE, PERFORMANCE, NOTIFICATIONS ----------------
@router.get("/portal/calendar-v2")
def get_employee_calendar_v2(
    view: str = "monthly",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    events = []
    leaves = db.query(AuditLog).filter(AuditLog.action == "LEAVE_V2", AuditLog.user_id == current_user.id).all()
    for r in leaves:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        if d.get("approval_status") == "Approved":
            events.append({"type": "Leave Day", "title": d.get("leave_type"), "start": d.get("from_date"), "end": d.get("to_date")})

    return {"view": view, "user_id": current_user.id, "events": events}


@router.get("/portal/departments-v2")
def list_dynamic_departments_v2(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models.core import Department
    depts = db.query(Department).all()
    return {"items": [{"id": d.id, "name": d.name, "code": d.code} for d in depts]}


@router.get("/portal/performance-v2")
def get_employee_portal_performance_v2(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    import json as _json
    from app.models.identity import AuditLog

    rows = db.query(AuditLog).filter(AuditLog.action == "PERFORMANCE_V2").order_by(AuditLog.created_at.desc()).all()
    reviews = [_json.loads(r.details) if isinstance(r.details, str) else (r.details or {}) for r in rows]
    return {
        "user_id": current_user.id,
        "tasks_assigned": 0,
        "tasks_completed": 0,
        "tasks_pending": 0,
        "tasks_overdue": 0,
        "on_time_completion_rate": 0.0,
        "attendance_percentage": 100.0,
        "reviews": reviews[:5],
    }


@router.get("/portal/notifications-v2")
def get_employee_portal_notifications_v2(current_user: User = Depends(get_current_user)):
    return {
        "supported_events": [
            "New Task Assignment", "Task Deadline", "Task Reassignment",
            "Meeting Schedule", "Project Update", "Review Feedback",
            "Revision Request", "Leave Approval", "Leave Rejection",
            "Attendance Reminder", "Payroll Update", "Company Announcement",
        ],
        "items": [],
    }
