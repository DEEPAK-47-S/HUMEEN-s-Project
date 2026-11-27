from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database.session import get_db
from app.models.employee import Employee, EmployeeProfile
from app.schemas.employee import EmployeeCreate, EmployeeResponse
from app.middleware.auth_middleware import get_current_user, require_roles, get_branch_scope

router = APIRouter()

@router.get("/employees", response_model=List[EmployeeResponse], dependencies=[Depends(get_current_user)])
def list_employees(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db)
):
    query = db.query(Employee)
    if branch_scope:
        query = query.filter(Employee.branch_id == branch_scope)
    return query.all()

@router.post("/employees", response_model=EmployeeResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "HR Manager"]))])
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):
    existing = db.query(Employee).filter(
        (Employee.employee_code == payload.employee_code) | (Employee.email == payload.email)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Employee code or email already exists")

    employee = Employee(
        user_id=payload.user_id,
        branch_id=payload.branch_id,
        department_id=payload.department_id,
        designation_id=payload.designation_id,
        employee_code=payload.employee_code,
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        phone=payload.phone,
        date_of_joining=payload.date_of_joining,
        status=payload.status
    )
    db.add(employee)
    db.flush()

    # Create associated profile
    profile = EmployeeProfile(employee_id=employee.id)
    db.add(profile)
    db.commit()
    db.refresh(employee)
    return employee

@router.get("/employees/{employee_id}", response_model=EmployeeResponse, dependencies=[Depends(get_current_user)])
def get_employee(employee_id: str, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return emp
