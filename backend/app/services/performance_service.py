import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.performance import (
    PerformanceCycle,
    KPI,
    PerformanceGoal,
    EmployeeReview,
    ImprovementPlan,
    CycleStatus,
    GoalStatus,
    ReviewStatus
)
from app.models.employee import Employee
from app.schemas.performance import (
    PerformanceCycleCreate,
    KPICreate,
    PerformanceGoalCreate,
    PerformanceGoalUpdate,
    EmployeeReviewCreate,
    EmployeeReviewSubmit,
    ImprovementPlanCreate
)


class PerformanceService:
    @staticmethod
    def create_cycle(db: Session, data: PerformanceCycleCreate) -> PerformanceCycle:
        cycle = PerformanceCycle(
            id=str(uuid.uuid4()),
            name=data.name,
            cycle_type=data.cycle_type,
            start_date=data.start_date,
            end_date=data.end_date,
            self_review_deadline=data.self_review_deadline,
            manager_review_deadline=data.manager_review_deadline,
            status=CycleStatus.UPCOMING
        )
        db.add(cycle)
        db.commit()
        db.refresh(cycle)
        return cycle

    @staticmethod
    def list_cycles(db: Session) -> List[PerformanceCycle]:
        return db.query(PerformanceCycle).order_by(PerformanceCycle.start_date.desc()).all()

    @staticmethod
    def create_kpi(db: Session, data: KPICreate) -> KPI:
        kpi = KPI(
            id=str(uuid.uuid4()),
            name=data.name,
            description=data.description,
            department_id=data.department_id,
            target_value=data.target_value,
            unit=data.unit,
            weightage=data.weightage
        )
        db.add(kpi)
        db.commit()
        db.refresh(kpi)
        return kpi

    @staticmethod
    def list_kpis(db: Session, department_id: Optional[str] = None) -> List[KPI]:
        q = db.query(KPI).filter(KPI.is_active == True)
        if department_id:
            q = q.filter(KPI.department_id == department_id)
        return q.all()

    @staticmethod
    def create_goal(db: Session, data: PerformanceGoalCreate) -> PerformanceGoal:
        emp = db.query(Employee).filter(Employee.id == data.employee_id).first()
        if not emp:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")

        goal = PerformanceGoal(
            id=str(uuid.uuid4()),
            employee_id=data.employee_id,
            cycle_id=data.cycle_id,
            title=data.title,
            description=data.description,
            metric=data.metric,
            target_value=data.target_value,
            current_value=data.current_value,
            weightage=data.weightage,
            status=GoalStatus.IN_PROGRESS
        )
        db.add(goal)
        db.commit()
        db.refresh(goal)
        return goal

    @staticmethod
    def update_goal(db: Session, goal_id: str, data: PerformanceGoalUpdate) -> PerformanceGoal:
        goal = db.query(PerformanceGoal).filter(PerformanceGoal.id == goal_id).first()
        if not goal:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found")

        if data.current_value is not None:
            goal.current_value = data.current_value
            if goal.target_value and goal.target_value > 0:
                progress = min(100.0, float((goal.current_value / goal.target_value) * 100))
                goal.progress_percentage = Decimal(str(round(progress, 2)))
                if progress >= 100.0:
                    goal.status = GoalStatus.ACHIEVED
        if data.status is not None:
            goal.status = data.status

        db.commit()
        db.refresh(goal)
        return goal

    @staticmethod
    def get_employee_goals(db: Session, employee_id: str, cycle_id: Optional[str] = None) -> List[PerformanceGoal]:
        q = db.query(PerformanceGoal).filter(PerformanceGoal.employee_id == employee_id)
        if cycle_id:
            q = q.filter(PerformanceGoal.cycle_id == cycle_id)
        return q.all()

    @staticmethod
    def initiate_review(db: Session, data: EmployeeReviewCreate) -> EmployeeReview:
        existing = db.query(EmployeeReview).filter(
            EmployeeReview.employee_id == data.employee_id,
            EmployeeReview.cycle_id == data.cycle_id
        ).first()
        if existing:
            return existing

        review = EmployeeReview(
            id=str(uuid.uuid4()),
            cycle_id=data.cycle_id,
            employee_id=data.employee_id,
            reviewer_id=data.reviewer_id,
            status=ReviewStatus.DRAFT
        )
        db.add(review)
        db.commit()
        db.refresh(review)
        return review

    @staticmethod
    def submit_review(db: Session, review_id: str, data: EmployeeReviewSubmit) -> EmployeeReview:
        review = db.query(EmployeeReview).filter(EmployeeReview.id == review_id).first()
        if not review:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

        if data.self_score is not None:
            review.self_score = data.self_score
            review.self_comments = data.self_comments
            review.status = ReviewStatus.SELF_REVIEW_SUBMITTED

        if data.manager_score is not None:
            review.manager_score = data.manager_score
            review.manager_comments = data.manager_comments
            review.status = ReviewStatus.MANAGER_REVIEW_SUBMITTED

        if data.final_score is not None:
            review.final_score = data.final_score
            review.final_rating = data.final_rating
            review.status = ReviewStatus.COMPLETED

        db.commit()
        db.refresh(review)
        return review

    @staticmethod
    def list_reviews_for_employee(db: Session, employee_id: str) -> List[EmployeeReview]:
        return db.query(EmployeeReview).filter(EmployeeReview.employee_id == employee_id).all()

    @staticmethod
    def create_pip(db: Session, data: ImprovementPlanCreate) -> ImprovementPlan:
        pip = ImprovementPlan(
            id=str(uuid.uuid4()),
            employee_id=data.employee_id,
            review_id=data.review_id,
            objectives=data.objectives,
            start_date=data.start_date,
            end_date=data.end_date,
            support_plan=data.support_plan,
            status="active"
        )
        db.add(pip)
        db.commit()
        db.refresh(pip)
        return pip
