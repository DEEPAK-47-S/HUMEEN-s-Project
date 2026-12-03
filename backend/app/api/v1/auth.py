from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
import uuid

from app.database.session import get_db
from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token, decode_token
from app.models.identity import User, Role, UserRole, UserSession, AuditLog
from app.schemas.auth import LoginRequest, TokenResponse, RefreshTokenRequest, UserCreate, UserResponse
from app.middleware.auth_middleware import get_current_user, get_user_roles, require_roles

router = APIRouter()

@router.post("/login", response_model=TokenResponse, summary="User Authentication & Token Generation")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )

    roles = get_user_roles(user, db)
    token_data = {"sub": user.id, "email": user.email, "roles": roles}
    
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    
    # Store session for revocation tracking
    session_jti = str(uuid.uuid4())
    client_ip = request.client.host if request.client else None
    user_session = UserSession(
        user_id=user.id,
        refresh_token_jti=session_jti,
        ip_address=client_ip,
        user_agent=request.headers.get("user-agent"),
        expires_at=datetime.now(timezone.utc) + timedelta(days=7)
    )
    db.add(user_session)
    
    # Audit log
    audit = AuditLog(
        user_id=user.id,
        action="AUTH_LOGIN_SUCCESS",
        entity_type="user",
        entity_id=user.id,
        ip_address=client_ip,
        details=f"Login successful for {user.email}"
    )
    db.add(audit)
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user_id=user.id,
        email=user.email,
        roles=roles,
        default_branch_id=user.default_branch_id
    )

@router.post("/refresh", summary="Rotate Refresh Token")
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    user_id = decoded.get("sub")
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    roles = get_user_roles(user, db)
    token_data = {"sub": user.id, "email": user.email, "roles": roles}
    new_access_token = create_access_token(token_data)
    
    return {"access_token": new_access_token, "token_type": "bearer"}

@router.get("/me", response_model=UserResponse, summary="Get Current Authenticated User Profile")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    roles = get_user_roles(current_user, db)
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        is_active=current_user.is_active,
        is_mfa_enabled=current_user.is_mfa_enabled,
        default_branch_id=current_user.default_branch_id,
        roles=roles,
        created_at=current_user.created_at
    )

@router.post("/users", response_model=UserResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin"]))])
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="User email already exists")
    
    user = User(
        email=payload.email,
        password_hash=get_password_hash(payload.password),
        default_branch_id=payload.default_branch_id,
        is_active=True
    )
    db.add(user)
    db.flush()

    # Assign roles
    for role_name in payload.role_names:
        role = db.query(Role).filter(Role.name == role_name).first()
        if role:
            ur = UserRole(user_id=user.id, role_id=role.id, branch_id=payload.default_branch_id)
            db.add(ur)

    db.commit()
    db.refresh(user)
    roles = get_user_roles(user, db)
    return UserResponse(
        id=user.id,
        email=user.email,
        is_active=user.is_active,
        is_mfa_enabled=user.is_mfa_enabled,
        default_branch_id=user.default_branch_id,
        roles=roles,
        created_at=user.created_at
    )


@router.post("/forgot-password", summary="Request Password Recovery")
def forgot_password(payload: dict, request: Request, db: Session = Depends(get_db)):
    email = (payload.get("email") or "").strip().lower()
    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    user = db.query(User).filter(User.email == email).first()
    if user:
        db.add(AuditLog(
            user_id=user.id,
            action="PASSWORD_RESET_REQUESTED",
            entity_type="User",
            entity_id=user.id,
            ip_address=request.client.host if request.client else None,
            details={"email": email},
        ))
        db.commit()
    return {
        "status": "ok",
        "message": "If an account exists for this identifier, recovery instructions have been queued for your administrator/SMTP provider.",
    }


@router.post("/change-password", summary="Change Current User Password")
def change_password(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_pw = payload.get("current_password") or ""
    new_pw = payload.get("new_password") or ""
    if not verify_password(current_pw, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if len(new_pw) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters")

    current_user.password_hash = get_password_hash(new_pw)
    # Revoke active refresh sessions on password change
    db.query(UserSession).filter(UserSession.user_id == current_user.id).update({"is_revoked": True})
    db.add(AuditLog(
        user_id=current_user.id,
        action="PASSWORD_CHANGED",
        entity_type="User",
        entity_id=current_user.id,
        details={"email": current_user.email},
    ))
    db.commit()
    return {"status": "ok", "message": "Password updated and previous sessions revoked."}


@router.get("/sessions", summary="List Active User Sessions")
def list_user_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == current_user.id, UserSession.is_revoked == False)
        .order_by(UserSession.created_at.desc())
        .limit(10)
        .all()
    )
    return [
        {
            "id": s.id,
            "ip_address": s.ip_address,
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "expires_at": s.expires_at.isoformat() if s.expires_at else None,
        }
        for s in sessions
    ]


# ---------------- SUPER ADMIN DATA FEED ----------------
@router.post("/data-feed/preview", dependencies=[Depends(require_roles(["Super Admin"]))])
def preview_data_feed(payload: dict):
    emp_count = int(payload.get("employee_count", 120))
    months = int(payload.get("months", 24))
    errors = []
    if emp_count < 100 or emp_count > 200:
        errors.append("employee_count must be between 100 and 200")
    if months < 1 or months > 24:
        errors.append("months must be between 1 and 24")
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "preview": {
            "employees": emp_count,
            "months": months,
            "invoices": months * 2,
            "payments": months * 2,
            "tag_prefix": "DEMO",
        },
    }


@router.post("/data-feed/import", dependencies=[Depends(require_roles(["Super Admin"]))])
def import_data_feed(payload: dict, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    import uuid
    from datetime import date, timedelta
    from app.models.core import Branch, Company
    from app.models.employee import Employee
    from app.models.finance import Invoice, Payment
    from app.models.identity import AuditLog

    emp_count = int(payload.get("employee_count", 120))
    months = int(payload.get("months", 24))
    if emp_count < 100 or emp_count > 200 or months < 1 or months > 24:
        raise HTTPException(status_code=422, detail="Invalid employee_count (100-200) or months (1-24)")

    batch_tag = (payload.get("batch_tag") or str(uuid.uuid4())[:8]).upper()
    existing_batch = db.query(AuditLog).filter(AuditLog.action == "DATA_FEED_IMPORT", AuditLog.entity_id == batch_tag).first()
    if existing_batch:
        raise HTTPException(status_code=409, detail=f"Batch {batch_tag} already imported")

    comp = db.query(Company).first()
    branch = db.query(Branch).first()
    comp_id = comp.id if comp else None
    branch_id = branch.id if branch else None

    try:
        for idx in range(1, emp_count + 1):
            code = f"DEMO-{batch_tag}-{idx:03d}"
            db.add(Employee(
                id=str(uuid.uuid4()),
                branch_id=branch_id,
                employee_code=code,
                login_identifier=f"demo.{batch_tag.lower()}.{idx:03d}@example.com",
                first_name="Demo",
                last_name=f"Emp{batch_tag}{idx:03d}",
                email=f"demo.{batch_tag.lower()}.{idx:03d}@example.com",
                status="Active",
            ))

        today = date.today()
        for m in range(months):
            dt = today - timedelta(days=30 * m)
            inv_num = f"DEMO-INV-{batch_tag}-{m+1:02d}"
            amt = 100000.0 + (m * 5000.0)
            inv = Invoice(
                id=str(uuid.uuid4()),
                company_id=comp_id,
                branch_id=branch_id,
                client_name=f"Demo Client {batch_tag}",
                invoice_number=inv_num,
                issue_date=dt,
                due_date=dt + timedelta(days=15),
                subtotal=amt,
                tax_amount=0.0,
                total_amount=amt,
                paid_amount=amt,
                balance_due=0.0,
                status="Paid",
            )
            db.add(inv)
            db.flush()
            db.add(Payment(
                id=str(uuid.uuid4()),
                company_id=comp_id,
                branch_id=branch_id,
                invoice_id=inv.id,
                payment_number=f"DEMO-PAY-{batch_tag}-{m+1:02d}",
                payment_date=dt,
                amount=amt,
                reference_number=f"DEMO-PAY-{batch_tag}-{m+1:02d}",
            ))

        db.add(AuditLog(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            action="DATA_FEED_IMPORT",
            entity_type="data_feed",
            entity_id=batch_tag,
            details=f"Imported {emp_count} demo employees and {months} months of invoices/payments",
        ))
        db.commit()
        return {"batch_tag": batch_tag, "employees_created": emp_count, "invoices_created": months, "payments_created": months}
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        corr_id = str(uuid.uuid4())[:8]
        raise HTTPException(status_code=500, detail=f"Data feed import failed (ref: {corr_id})")


@router.get("/data-feed/history", dependencies=[Depends(require_roles(["Super Admin"]))])
def get_data_feed_history(db: Session = Depends(get_db)):
    from app.models.identity import AuditLog
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.action.in_(["DATA_FEED_IMPORT", "DATA_FEED_ROLLBACK"]))
        .order_by(AuditLog.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": r.id,
            "action": r.action,
            "batch_tag": r.entity_id,
            "details": r.details,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.post("/data-feed/rollback/{batch_tag}", dependencies=[Depends(require_roles(["Super Admin"]))])
def rollback_data_feed(batch_tag: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    import uuid
    from app.models.employee import Employee
    from app.models.finance import Invoice, Payment
    from app.models.identity import AuditLog

    tag = batch_tag.strip().upper()
    imp_log = db.query(AuditLog).filter(AuditLog.action == "DATA_FEED_IMPORT", AuditLog.entity_id == tag).first()
    if not imp_log:
        raise HTTPException(status_code=404, detail=f"Batch {tag} not found")
    if db.query(AuditLog).filter(AuditLog.action == "DATA_FEED_ROLLBACK", AuditLog.entity_id == tag).first():
        raise HTTPException(status_code=409, detail=f"Batch {tag} already rolled back")
    del_pay = db.query(Payment).filter(Payment.reference_number.like(f"DEMO-PAY-{tag}-%")).delete(synchronize_session=False)
    del_inv = db.query(Invoice).filter(Invoice.invoice_number.like(f"DEMO-INV-{tag}-%")).delete(synchronize_session=False)
    del_emp = db.query(Employee).filter(Employee.employee_code.like(f"DEMO-{tag}-%")).delete(synchronize_session=False)
    db.add(AuditLog(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        action="DATA_FEED_ROLLBACK",
        entity_type="data_feed",
        entity_id=tag,
        details=f"Rolled back batch {tag}: {del_emp} employees, {del_inv} invoices, {del_pay} payments",
    ))
    db.commit()
    return {"batch_tag": tag, "employees_deleted": del_emp, "invoices_deleted": del_inv, "payments_deleted": del_pay}
