from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class LoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    roles: List[str]
    default_branch_id: Optional[str] = None

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class UserCreate(BaseModel):
    email: str
    password: str
    default_branch_id: Optional[str] = None
    role_names: List[str] = ["Employee"]

class UserResponse(BaseModel):
    id: str
    email: str
    is_active: bool
    is_mfa_enabled: bool
    default_branch_id: Optional[str] = None
    roles: List[str] = []
    created_at: datetime

    class Config:
        from_attributes = True
