from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.orm import Session
from datetime import date

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, require_roles, get_user_roles
from app.models.identity import User
from app.models.core import Company
from app.models.employee import Employee
from app.models.performance import (
    PerformanceCycle, KPI, PerformanceGoal, EmployeeReview
)
from app.schemas.performance import (
    PerformanceCycleCreate, PerformanceCycleResponse,
    KPICreate, KPIResponse,
    PerformanceGoalCreate, PerformanceGoalResponse, PerformanceGoalUpdate,
    EmployeeReviewCreate, EmployeeReviewResponse, EmployeeReviewSubmit, ManagerReviewSubmit
)

router = APIRouter()
HR_ROLES = ["Founder", "Super Admin", "HR Manager", "Branch Manager"]

def _get_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id

# ---------------- CYCLES ----------------
@router.post("/cycles", response_model=PerformanceCycleResponse, status_code=status.HTTP_201_CREATED)
def create_cycle(
    payload: PerformanceCycleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    comp_id = _get_company_id(db)
    cycle = PerformanceCycle(
        company_id=comp_id,
        title=payload.title,
        cycle_type=payload.cycle_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        status="Active"
    )
    db.add(cycle)
    db.commit()
    db.refresh(cycle)
    return cycle

@router.get("/cycles", response_model=List[PerformanceCycleResponse])
def list_cycles(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(PerformanceCycle).order_by(PerformanceCycle.start_date.desc()).all()

# ---------------- KPIS ----------------
@router.post("/kpis", response_model=KPIResponse, status_code=status.HTTP_201_CREATED)
def create_kpi(
    payload: KPICreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    comp_id = _get_company_id(db)
    kpi = KPI(
        company_id=comp_id,
        department_id=payload.department_id,
        title=payload.title,
        description=payload.description,
        target_metric=payload.target_metric,
        weightage=payload.weightage
    )
    db.add(kpi)
    db.commit()
    db.refresh(kpi)
    return kpi

@router.get("/kpis", response_model=List[KPIResponse])
def list_kpis(
    department_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(KPI)
    if department_id:
        q = q.filter(KPI.department_id == department_id)
    return q.all()

# ---------------- GOALS ----------------
@router.post("/goals", response_model=PerformanceGoalResponse, status_code=status.HTTP_201_CREATED)
def create_goal(
    payload: PerformanceGoalCreate,
    cycle_id: Optional[str] = None,
    employee_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    curr_emp_id = current_user.employee.id if current_user.employee else None
    emp_id = employee_id or curr_emp_id
    if not emp_id:
        emp = db.query(Employee).first()
        emp_id = emp.id if emp else None

    target_cycle_id = cycle_id
    if not target_cycle_id:
        cycle = db.query(PerformanceCycle).first()
        target_cycle_id = cycle.id if cycle else None

    if not target_cycle_id:
        raise HTTPException(status_code=400, detail="No active performance cycle found")

    goal = PerformanceGoal(
        cycle_id=target_cycle_id,
        employee_id=emp_id,
        kpi_id=payload.kpi_id,
        title=payload.title,
        description=payload.description,
        target_value=payload.target_value,
        achieved_value="0",
        due_date=payload.due_date,
        status="In Progress"
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal

@router.patch("/goals/{goal_id}", response_model=PerformanceGoalResponse)
def update_goal(
    goal_id: str,
    payload: PerformanceGoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    goal = db.query(PerformanceGoal).filter(PerformanceGoal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    if payload.achieved_value is not None:
        goal.achieved_value = payload.achieved_value
    if payload.status is not None:
        goal.status = payload.status
    elif payload.achieved_value and goal.target_value and payload.achieved_value >= goal.target_value:
        goal.status = "Achieved"

    db.commit()
    db.refresh(goal)
    return goal

@router.get("/goals", response_model=List[PerformanceGoalResponse])
def get_goals(
    cycle_id: Optional[str] = None,
    employee_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(PerformanceGoal)
    if cycle_id:
        q = q.filter(PerformanceGoal.cycle_id == cycle_id)
    if employee_id:
        q = q.filter(PerformanceGoal.employee_id == employee_id)
    return q.all()

# ---------------- REVIEWS ----------------
@router.post("/reviews/initiate", response_model=EmployeeReviewResponse, status_code=status.HTTP_201_CREATED)
def initiate_review(
    payload: EmployeeReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(HR_ROLES))
):
    existing = db.query(EmployeeReview).filter(
        EmployeeReview.cycle_id == payload.cycle_id,
        EmployeeReview.employee_id == payload.employee_id
    ).first()
    if existing:
        return existing

    review = EmployeeReview(
        cycle_id=payload.cycle_id,
        employee_id=payload.employee_id,
        reviewer_id=payload.reviewer_id or current_user.id,
        review_type=payload.review_type,
        self_score=0.0,
        manager_score=0.0,
        final_rating="Pending",
        status="Draft"
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review

@router.post("/reviews/{review_id}/submit", response_model=EmployeeReviewResponse)
def submit_review(
    review_id: str,
    payload: ManagerReviewSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    review = db.query(EmployeeReview).filter(EmployeeReview.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    review.manager_score = payload.manager_score
    review.final_rating = payload.final_rating
    review.strengths = payload.strengths
    review.areas_for_improvement = payload.areas_for_improvement
    review.promotion_recommendation = payload.promotion_recommendation
    review.status = "Completed"

    db.commit()
    db.refresh(review)
    return review

@router.get("/reviews", response_model=List[EmployeeReviewResponse])
def list_reviews(
    employee_id: Optional[str] = None,
    cycle_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    q = db.query(EmployeeReview)
    if employee_id:
        q = q.filter(EmployeeReview.employee_id == employee_id)
    if cycle_id:
        q = q.filter(EmployeeReview.cycle_id == cycle_id)
    return q.all()
