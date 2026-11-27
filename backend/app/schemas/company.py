from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class CompanyCreate(BaseModel):
    name: str
    code: str
    default_currency: str = "INR"

class CompanyResponse(BaseModel):
    id: str
    name: str
    code: str
    default_currency: str
    created_at: datetime

    class Config:
        from_attributes = True

class BranchCreate(BaseModel):
    company_id: str
    name: str # Chennai, Coimbatore
    code: str # CHN, CBE
    address: Optional[str] = None
    manager_id: Optional[str] = None

class BranchResponse(BaseModel):
    id: str
    company_id: str
    name: str
    code: str
    address: Optional[str] = None
    manager_id: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class DepartmentCreate(BaseModel):
    company_id: str
    branch_id: Optional[str] = None
    name: str
    code: str

class DepartmentResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    name: str
    code: str
    created_at: datetime

    class Config:
        from_attributes = True

class DesignationCreate(BaseModel):
    department_id: str
    title: str
    level: str = "Junior"

class DesignationResponse(BaseModel):
    id: str
    department_id: str
    title: str
    level: str
    created_at: datetime

    class Config:
        from_attributes = True
