from fastapi import Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from typing import Optional, List
from app.database.session import get_db
from app.core.security import decode_token
from app.models.identity import User, UserRole, Role, RolePermission, Permission

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials or token expired",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_token(token)
    if payload is None or payload.get("type") != "access":
        raise credentials_exception
    user_id: str = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    
    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive or disabled"
        )
    return user

def get_user_roles(user: User, db: Session) -> List[str]:
    user_roles = db.query(Role.name).join(UserRole, Role.id == UserRole.role_id).filter(UserRole.user_id == user.id).all()
    return [r[0] for r in user_roles]

def require_roles(allowed_roles: List[str]):
    def role_checker(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
        roles = get_user_roles(current_user, db)
        # DEMO_VIEWER is strictly restricted from administrative and destructive actions
        if "DEMO_VIEWER" in roles and "Founder" not in roles and "Super Admin" not in roles:
            # DEMO_VIEWER is read-only and cannot perform operations requiring privileged roles
            privileged_roles = ["Founder", "Super Admin", "HR Manager", "Finance Manager", "Sales Manager", "Branch Manager"]
            if any(role in privileged_roles for role in allowed_roles) and "DEMO_VIEWER" not in allowed_roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Access denied: DEMO_VIEWER account has restricted read-only permissions"
                )

        # Founder has global access to all features
        if "Founder" in roles or "Super Admin" in roles:
            return current_user
        
        has_role = any(role in allowed_roles for role in roles)
        if not has_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Requires one of roles {allowed_roles}"
            )
        return current_user
    return role_checker

def require_founder_only(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    roles = get_user_roles(current_user, db)
    if "Founder" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Strictly restricted: Founder AI Command Center access only"
        )
    return current_user

def get_branch_scope(
    x_branch_id: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Optional[str]:
    """
    Branch-scoping resolution:
    If user is Founder, they can switch to any branch or "ALL".
    If normal employee, branch is strictly locked to their default_branch_id.
    """
    roles = get_user_roles(current_user, db)
    if "Founder" in roles or "Super Admin" in roles or "DEMO_VIEWER" in roles:
        if x_branch_id and x_branch_id.upper() != "ALL":
            return x_branch_id
        return None # None means All Branches
    
    # Enforce assigned branch for regular staff
    return current_user.default_branch_id
