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
