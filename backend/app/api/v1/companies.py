from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database.session import get_db
from app.models.core import Company, Branch, Department, Designation
from app.schemas.company import (
    CompanyCreate, CompanyResponse,
    BranchCreate, BranchResponse,
    DepartmentCreate, DepartmentResponse,
    DesignationCreate, DesignationResponse
)
from app.middleware.auth_middleware import get_current_user, require_roles, get_branch_scope

router = APIRouter()

# ── Companies ────────────────────────────────────────────────────────────────
@router.get("/companies", response_model=List[CompanyResponse], dependencies=[Depends(get_current_user)])
def list_companies(db: Session = Depends(get_db)):
    return db.query(Company).all()

@router.post("/companies", response_model=CompanyResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin"]))])
def create_company(payload: CompanyCreate, db: Session = Depends(get_db)):
    existing = db.query(Company).filter(Company.code == payload.code).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Company with code '{payload.code}' already exists")
    company = Company(name=payload.name, code=payload.code, default_currency=payload.default_currency)
    db.add(company)
    db.commit()
    db.refresh(company)
    return company

# ── Branches (Chennai, Coimbatore, etc.) ────────────────────────────────────
@router.get("/branches", response_model=List[BranchResponse])
def list_branches(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from app.middleware.auth_middleware import get_user_roles
    roles = get_user_roles(current_user, db)
    query = db.query(Branch).filter(Branch.is_active == True)
    if "Founder" not in roles and "Super Admin" not in roles:
        query = query.filter(Branch.id == current_user.default_branch_id)
    return query.all()

@router.post("/branches", response_model=BranchResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin"]))])
def create_branch(payload: BranchCreate, db: Session = Depends(get_db)):
    existing = db.query(Branch).filter(Branch.code == payload.code, Branch.company_id == payload.company_id).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Branch code '{payload.code}' already exists for this company")
    branch = Branch(
        company_id=payload.company_id,
        name=payload.name,
        code=payload.code,
        address=payload.address,
        manager_id=payload.manager_id,
        is_active=True
    )
    db.add(branch)
    db.commit()
    db.refresh(branch)
    return branch

# ── Departments ──────────────────────────────────────────────────────────────
@router.get("/departments", response_model=List[DepartmentResponse], dependencies=[Depends(get_current_user)])
def list_departments(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db)
):
    query = db.query(Department)
    if branch_scope:
        query = query.filter((Department.branch_id == branch_scope) | (Department.branch_id == None))
    return query.all()

@router.post("/departments", response_model=DepartmentResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "HR Manager"]))])
def create_department(payload: DepartmentCreate, db: Session = Depends(get_db)):
    dept = Department(
        company_id=payload.company_id,
        branch_id=payload.branch_id,
        name=payload.name,
        code=payload.code
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return dept
