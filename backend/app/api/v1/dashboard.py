from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any

from app.database.session import get_db
from app.models.core import Branch, Department
from app.models.employee import Employee
from app.middleware.auth_middleware import get_current_user, get_branch_scope, get_user_roles

router = APIRouter()

@router.get("/overview", summary="Real-time Executive Dashboard Overview")
def get_dashboard_overview(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    roles = get_user_roles(current_user, db)
    
    # Live counts from database
    emp_query = db.query(Employee)
    if branch_scope:
        emp_query = emp_query.filter(Employee.branch_id == branch_scope)
    
    total_employees = emp_query.count()
    active_employees = emp_query.filter(Employee.status == "Active").count()
    
    # Branch statistics
    branches = db.query(Branch).filter(Branch.is_active == True).all()
    branch_stats = []
    for b in branches:
        count = db.query(Employee).filter(Employee.branch_id == b.id).count()
        branch_stats.append({
            "branch_id": b.id,
            "branch_name": b.name,
            "branch_code": b.code,
            "headcount": count
        })

    # Department statistics
    departments = db.query(Department).all()
    dept_stats = []
    for d in departments:
        count = db.query(Employee).filter(Employee.department_id == d.id).count()
        dept_stats.append({
            "department_id": d.id,
            "department_name": d.name,
            "headcount": count
        })

    return {
        "user_email": current_user.email,
        "roles": roles,
        "branch_scope": branch_scope or "ALL_BRANCHES",
        "metrics": {
            "total_employees": total_employees,
            "active_employees": active_employees,
            "total_branches": len(branches),
            "total_departments": len(departments)
        },
        "branch_distribution": branch_stats,
        "department_distribution": dept_stats
    }
