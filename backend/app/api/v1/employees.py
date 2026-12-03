from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database.session import get_db
from app.models.employee import Employee, EmployeeProfile
from app.models.core import Branch
from app.models.identity import User
from app.schemas.employee import (
    EmployeeCreate,
    EmployeeResponse,
    BranchIdPreviewRequest,
    BranchIdPreviewResponse
)
from app.middleware.auth_middleware import get_current_user, get_user_roles, require_roles, get_branch_scope
from app.services.employee_id_service import generate_branch_employee_id, generate_branch_login_identifier

router = APIRouter()

def mask_sensitive_value(val: Optional[str], visible_chars: int = 4) -> Optional[str]:
    """Masks PAN, Bank Account or sensitive string with asterisks leaving visible end."""
    if not val:
        return None
    clean = str(val).strip()
    if len(clean) <= visible_chars:
        return "****"
    return "*" * (len(clean) - visible_chars) + clean[-visible_chars:]

@router.get("/employees", response_model=List[EmployeeResponse], dependencies=[Depends(require_roles(["Founder", "Super Admin", "Branch Manager", "HR Manager", "Finance Manager", "Sales Manager", "Project Manager", "Team Lead", "Employee", "DEMO_VIEWER"]))])
def list_employees(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db)
):
    query = db.query(Employee)
    if branch_scope:
        query = query.filter(Employee.branch_id == branch_scope)
    employees = query.all()

    # Mask sensitive fields in response
    for emp in employees:
        if emp.profile:
            if emp.profile.pan_number:
                emp.profile.pan_number = mask_sensitive_value(emp.profile.pan_number, 4)
            if emp.profile.bank_account_number:
                emp.profile.bank_account_number = mask_sensitive_value(emp.profile.bank_account_number, 4)
    return employees

@router.post("/employees/preview-id", response_model=BranchIdPreviewResponse, dependencies=[Depends(get_current_user)])
def preview_branch_employee_id(payload: BranchIdPreviewRequest, db: Session = Depends(get_db)):
    branch = db.query(Branch).filter(Branch.id == payload.branch_id).first()
    if not branch:
        # Fallback to checking by code if passed directly
        branch = db.query(Branch).filter(Branch.code == payload.branch_id).first()
    branch_code = branch.code if branch else "CH"

    gen_code = generate_branch_employee_id(db, branch_code)
    gen_login = generate_branch_login_identifier(db, payload.first_name, payload.last_name, branch_code)
    return BranchIdPreviewResponse(
        branch_code=branch_code,
        generated_employee_id=gen_code,
        generated_login_identifier=gen_login
    )

@router.post("/employees", response_model=EmployeeResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "HR Manager"]))])
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):
    # 1. Determine branch and auto-generate code and login if not provided
    branch = None
    if payload.branch_id:
        branch = db.query(Branch).filter(Branch.id == payload.branch_id).first()
        if not branch:
            branch = db.query(Branch).filter(Branch.code == payload.branch_id).first()

    branch_code = branch.code if branch else "CH"
    branch_id_val = branch.id if branch else payload.branch_id

    final_code = payload.employee_code
    if not final_code:
        final_code = generate_branch_employee_id(db, branch_code)

    final_login = payload.login_identifier
    if not final_login:
        final_login = generate_branch_login_identifier(db, payload.first_name, payload.last_name, branch_code)

    existing = db.query(Employee).filter(
        (Employee.employee_code == final_code) | (Employee.email == payload.email)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Employee code or email already exists")

    created_user_id = payload.user_id or None
    if payload.create_login_account or payload.password:
        from sqlalchemy import func
        from app.models.identity import User, Role, UserRole
        from app.core.security import get_password_hash
        import uuid

        raw_pw = (payload.password or "").strip()
        if len(raw_pw) < 8:
            raise HTTPException(status_code=422, detail="Temporary password must be at least 8 characters")
        login_email = (payload.login_username or payload.email or final_login).strip().lower()
        if db.query(User).filter(func.lower(func.trim(User.email)) == login_email).first():
            raise HTTPException(status_code=409, detail="User with this login username/email already exists")
        new_user = User(
            id=str(uuid.uuid4()),
            email=login_email,
            password_hash=get_password_hash(raw_pw),
            is_active=True,
        )
        db.add(new_user)
        db.flush()
        target_role_name = (payload.role_name or "Employee").strip()
        role_obj = db.query(Role).filter(Role.name == target_role_name).first()
        if not role_obj:
            role_obj = db.query(Role).filter(Role.name == "Employee").first()
        if role_obj:
            db.add(UserRole(user_id=new_user.id, role_id=role_obj.id))
        created_user_id = new_user.id

    # Mask Aadhaar default if provided full 12 digits
    aadhaar_masked_val = payload.aadhaar_masked
    if aadhaar_masked_val and len(aadhaar_masked_val.replace("-", "").replace(" ", "")) == 12:
        digits = aadhaar_masked_val.replace("-", "").replace(" ", "")
        aadhaar_masked_val = f"XXXX-XXXX-{digits[-4:]}"

    employee = Employee(
        user_id=created_user_id,
        branch_id=branch_id_val or None,
        department_id=payload.department_id or None,
        designation_id=payload.designation_id or None,
        employee_code=final_code,
        login_identifier=final_login,
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        personal_email=payload.personal_email,
        phone=payload.phone,
        alternate_phone=payload.alternate_phone,
        date_of_birth=payload.date_of_birth,
        gender=payload.gender,
        blood_group=payload.blood_group,
        marital_status=payload.marital_status,
        date_of_joining=payload.date_of_joining,
        confirmation_date=payload.confirmation_date,
        probation_end_date=payload.probation_end_date,
        work_mode=payload.work_mode,
        employment_type=payload.employment_type,
        status=payload.status
    )
    db.add(employee)
    db.flush()

    # 2. Persist Full Comprehensive Profile (Sections A through M)
    profile = EmployeeProfile(
        employee_id=employee.id,
        father_name=payload.father_name,
        father_phone=payload.father_phone,
        mother_name=payload.mother_name,
        mother_phone=payload.mother_phone,
        guardian_name=payload.guardian_name,
        guardian_relation=payload.guardian_relation,
        guardian_phone=payload.guardian_phone,
        current_address_line=payload.current_address_line,
        current_city=payload.current_city,
        current_district=payload.current_district,
        current_state=payload.current_state,
        current_pincode=payload.current_pincode,
        is_permanent_same_as_current=payload.is_permanent_same_as_current,
        permanent_address_line=payload.permanent_address_line,
        permanent_city=payload.permanent_city,
        permanent_district=payload.permanent_district,
        permanent_state=payload.permanent_state,
        permanent_pincode=payload.permanent_pincode,
        pan_number=payload.pan_number,
        aadhaar_masked=aadhaar_masked_val,
        passport_number=payload.passport_number,
        passport_expiry=payload.passport_expiry,
        bank_name=payload.bank_name,
        bank_branch=payload.bank_branch,
        bank_account_number=payload.bank_account_number,
        bank_ifsc=payload.bank_ifsc,
        upi_id=payload.upi_id,
        highest_qualification=payload.highest_qualification,
        total_experience_years=payload.total_experience_years,
        previous_employer=payload.previous_employer,
        previous_designation=payload.previous_designation,
        contract_title=payload.contract_title,
        contract_type=payload.contract_type,
        contract_start_date=payload.contract_start_date,
        contract_end_date=payload.contract_end_date,
        notice_period_days=payload.notice_period_days,
        blood_group=payload.blood_group,
        emergency_contact=payload.guardian_phone or payload.father_phone
    )
    db.add(profile)
    db.commit()
    db.refresh(employee)

    # Mask in returned payload
    if employee.profile:
        if employee.profile.pan_number:
            employee.profile.pan_number = mask_sensitive_value(employee.profile.pan_number, 4)
        if employee.profile.bank_account_number:
            employee.profile.bank_account_number = mask_sensitive_value(employee.profile.bank_account_number, 4)

    return employee

@router.get("/employees/{employee_id}", response_model=EmployeeResponse, dependencies=[Depends(get_current_user)])
def get_employee(employee_id: str, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    if emp.profile:
        if emp.profile.pan_number:
            emp.profile.pan_number = mask_sensitive_value(emp.profile.pan_number, 4)
        if emp.profile.bank_account_number:
            emp.profile.bank_account_number = mask_sensitive_value(emp.profile.bank_account_number, 4)
    return emp


@router.get("/employees/{employee_id}/360")
def get_employee_360(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    roles = get_user_roles(current_user, db)
    is_privileged = any(r in roles for r in ["Founder", "Super Admin", "HR Manager", "Branch Manager"])
    if not is_privileged and emp.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied: cannot view another employee's 360 profile")
    if "Branch Manager" in roles and not any(r in roles for r in ["Founder", "Super Admin", "HR Manager"]):
        if emp.branch_id and current_user.default_branch_id and emp.branch_id != current_user.default_branch_id:
            raise HTTPException(status_code=403, detail="Branch isolation: cannot view employee outside your branch")
    return {
        "id": emp.id,
        "employee_code": emp.employee_code,
        "first_name": emp.first_name,
        "last_name": emp.last_name,
        "email": emp.email,
        "status": emp.status,
        "designation": emp.designation,
        "branch_id": emp.branch_id,
        "department_id": emp.department_id,
        "masked_pan": mask_sensitive_value(emp.profile.pan_number, 4) if emp.profile and emp.profile.pan_number else None,
        "masked_bank": mask_sensitive_value(emp.profile.bank_account_number, 4) if emp.profile and emp.profile.bank_account_number else None,
    }


@router.post("/employees/{employee_id}/exit", dependencies=[Depends(require_roles(["Founder", "Super Admin", "HR Manager"]))])
def exit_employee(
    employee_id: str,
    payload: Optional[dict] = None,
    db: Session = Depends(get_db),
):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    data = payload or {}
    emp.status = "Exited"
    db.commit()
    return {
        "id": emp.id,
        "employee_code": emp.employee_code,
        "status": emp.status,
        "exit_date": data.get("exit_date"),
        "exit_reason": data.get("exit_reason", "Resignation"),
        "settlement_status": data.get("settlement_status", "Pending"),
    }


SENSITIVE_DOC_TYPES = {"aadhaar", "pan", "bank", "passport", "salary"}
ALLOWED_DOC_EXTS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
MAX_DOC_BYTES = 5 * 1024 * 1024


def _assert_employee_doc_access(emp: Employee, current_user: User, db: Session, write: bool = False):
    roles = set(get_user_roles(current_user, db))
    if "DEMO_VIEWER" in roles or getattr(current_user, "role", None) == "DEMO_VIEWER":
        if write:
            raise HTTPException(status_code=403, detail="DEMO_VIEWER cannot modify employee documents")
        return roles, True
    if roles & {"Founder", "Super Admin", "HR Manager", "Branch Manager"}:
        return roles, False
    if emp.user_id != current_user.id and (not emp.email or emp.email != current_user.email):
        raise HTTPException(status_code=403, detail="Not authorized to access another employee's documents")
    return roles, False


@router.get("/employees/{employee_id}/documents", summary="List employee documents")
def list_employee_documents(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.hrms import EmployeeDocument
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    _, is_demo = _assert_employee_doc_access(emp, current_user, db, write=False)
    docs = db.query(EmployeeDocument).filter(EmployeeDocument.employee_id == employee_id).order_by(EmployeeDocument.created_at.desc()).all()
    out = []
    for d in docs:
        is_sensitive = any(k in (d.document_type or "").lower() for k in SENSITIVE_DOC_TYPES)
        if is_demo and is_sensitive:
            continue
        out.append({
            "id": d.id,
            "employee_id": d.employee_id,
            "document_type": d.document_type,
            "document_name": mask_sensitive_value(d.document_name, 4) if is_demo else d.document_name,
            "expiry_date": d.expiry_date.isoformat() if d.expiry_date else None,
            "is_verified": bool(d.is_verified),
            "verified_by": d.verified_by,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        })
    return out


@router.post("/employees/{employee_id}/documents", summary="Upload an employee document (PDF/image)")
async def upload_employee_document(
    employee_id: str,
    document_type: str = Form(...),
    document_name: str = Form(...),
    expiry_date: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import os, uuid
    from pathlib import Path
    from datetime import date as _date
    from app.models.hrms import EmployeeDocument

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    _assert_employee_doc_access(emp, current_user, db, write=True)

    orig_name = os.path.basename(file.filename or "document.pdf")
    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in ALLOWED_DOC_EXTS:
        raise HTTPException(status_code=400, detail=f"Invalid file type {ext}. Allowed: PDF, PNG, JPG, JPEG, WEBP")
    content = await file.read()
    if len(content) == 0 or len(content) > MAX_DOC_BYTES:
        raise HTTPException(status_code=400, detail="File size must be between 1 byte and 5 MB")
    sig_ok = (
        (ext == ".pdf" and content.startswith(b"%PDF-"))
        or (ext == ".png" and content.startswith(b"\x89PNG\r\n\x1a\n"))
        or (ext in {".jpg", ".jpeg"} and content.startswith(b"\xff\xd8\xff"))
        or (ext == ".webp" and content[:4] == b"RIFF" and content[8:12] == b"WEBP")
    )
    if not sig_ok:
        raise HTTPException(status_code=400, detail="File content does not match declared file extension")

    base_upload = Path(os.getenv("RAILWAY_VOLUME_MOUNT_PATH") or os.getenv("UPLOAD_DIR") or "uploads")
    upload_dir = base_upload / "employee_documents" / employee_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}_{orig_name}"
    stored_path = upload_dir / stored_name
    stored_path.write_bytes(content)

    exp_dt = _date.fromisoformat(expiry_date) if expiry_date else None
    doc = EmployeeDocument(
        employee_id=employee_id,
        document_type=document_type.strip(),
        document_name=document_name.strip(),
        file_path=str(stored_path),
        expiry_date=exp_dt,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {
        "id": doc.id,
        "employee_id": doc.employee_id,
        "document_type": doc.document_type,
        "document_name": doc.document_name,
        "is_verified": bool(doc.is_verified),
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
    }


@router.get("/employees/{employee_id}/documents/{doc_id}/download", summary="Authorized download of employee document")
def download_employee_document(
    employee_id: str,
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from pathlib import Path
    from app.models.hrms import EmployeeDocument

    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    _, is_demo = _assert_employee_doc_access(emp, current_user, db, write=False)
    doc = db.query(EmployeeDocument).filter(EmployeeDocument.id == doc_id, EmployeeDocument.employee_id == employee_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if is_demo and any(k in (doc.document_type or "").lower() for k in SENSITIVE_DOC_TYPES):
        raise HTTPException(status_code=403, detail="DEMO_VIEWER cannot download confidential documents")
    p = Path(doc.file_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Stored file not found")
    return FileResponse(path=str(p), filename=doc.document_name)


@router.patch("/employees/{employee_id}/documents/{doc_id}/verify", summary="Verify or reject an employee document")
def verify_employee_document(
    employee_id: str,
    doc_id: str,
    payload: Optional[dict] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager"])),
):
    from app.models.hrms import EmployeeDocument
    doc = db.query(EmployeeDocument).filter(EmployeeDocument.id == doc_id, EmployeeDocument.employee_id == employee_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    data = payload or {}
    decision = (data.get("status") or "Verified").strip()
    doc.is_verified = (decision.lower() == "verified")
    doc.verified_by = current_user.id
    db.commit()
    return {"id": doc.id, "is_verified": bool(doc.is_verified), "status": decision, "remarks": data.get("remarks"), "verified_by": doc.verified_by}


@router.delete("/employees/{employee_id}/documents/{doc_id}", summary="Delete an employee document")
def delete_employee_document(
    employee_id: str,
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.hrms import EmployeeDocument
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    _assert_employee_doc_access(emp, current_user, db, write=True)
    doc = db.query(EmployeeDocument).filter(EmployeeDocument.id == doc_id, EmployeeDocument.employee_id == employee_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    db.delete(doc)
    db.commit()
    return {"deleted": True, "id": doc_id}


@router.get("/employees/me/notifications", summary="List current user's notifications")
def list_my_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.shared import Notification
    q = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        q = q.filter(Notification.is_read == False)  # noqa: E712
    items = q.order_by(Notification.created_at.desc()).limit(100).all()
    return [
        {
            "id": n.id,
            "event_type": n.event_type,
            "title": n.title,
            "message": n.message,
            "related_entity_type": n.related_entity_type,
            "related_entity_id": n.related_entity_id,
            "is_read": bool(n.is_read),
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in items
    ]


@router.post("/employees/notifications", summary="Create an employee/user notification")
def create_notification(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "HR Manager", "Branch Manager"])),
):
    from app.models.shared import Notification
    user_id = (payload.get("user_id") or "").strip()
    title = (payload.get("title") or "").strip()
    event_type = (payload.get("event_type") or "HR_NOTICE").strip()
    if not user_id or not title:
        raise HTTPException(status_code=422, detail="user_id and title are required")
    n = Notification(
        user_id=user_id,
        event_type=event_type,
        title=title,
        message=payload.get("message"),
        related_entity_type=payload.get("related_entity_type"),
        related_entity_id=payload.get("related_entity_id"),
    )
    db.add(n)
    db.commit()
    db.refresh(n)
    return {"id": n.id, "user_id": n.user_id, "title": n.title, "is_read": bool(n.is_read)}


@router.patch("/employees/me/notifications/{notification_id}/read", summary="Mark a notification as read")
def mark_notification_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.shared import Notification
    n = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@router.patch("/employees/me/notifications/read-all", summary="Mark all notifications as read")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.shared import Notification
    db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read == False).update({"is_read": True})  # noqa: E712
    db.commit()
    return {"ok": True}
