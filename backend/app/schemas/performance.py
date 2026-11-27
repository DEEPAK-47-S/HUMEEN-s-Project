from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal

class PerformanceCycleCreate(BaseModel):
    title: str
    cycle_type: str = "Quarterly"
    start_date: date
    end_date: date

class PerformanceCycleResponse(BaseModel):
    id: str
    company_id: str
    title: str
    cycle_type: str
    start_date: date
    end_date: date
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class KPICreate(BaseModel):
    department_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    target_metric: Optional[str] = None
    weightage: int = 20

class KPIResponse(BaseModel):
    id: str
    company_id: str
    department_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    target_metric: Optional[str] = None
    weightage: int

    class Config:
        from_attributes = True

class PerformanceGoalCreate(BaseModel):
    kpi_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    target_value: Optional[str] = None
    due_date: Optional[date] = None

class PerformanceGoalResponse(BaseModel):
    id: str
    cycle_id: str
    employee_id: str
    kpi_id: Optional[str] = None
    title: str
    description: Optional[str] = None
    target_value: Optional[str] = None
    achieved_value: Optional[str] = None
    status: str
    due_date: Optional[date] = None

    class Config:
        from_attributes = True

class EmployeeReviewSubmit(BaseModel):
    self_score: Decimal = Decimal("0.0")
    strengths: Optional[str] = None
    areas_for_improvement: Optional[str] = None

class ManagerReviewSubmit(BaseModel):
    manager_score: Decimal = Decimal("0.0")
    final_rating: str = "Meets Expectations"
    strengths: Optional[str] = None
    areas_for_improvement: Optional[str] = None
    promotion_recommendation: bool = False

class EmployeeReviewResponse(BaseModel):
    id: str
    cycle_id: str
    employee_id: str
    reviewer_id: Optional[str] = None
    review_type: str
    self_score: Decimal
    manager_score: Decimal
    final_rating: str
    strengths: Optional[str] = None
    areas_for_improvement: Optional[str] = None
    status: str
    promotion_recommendation: bool
    created_at: datetime

    class Config:
        from_attributes = True


class PerformanceGoalUpdate(BaseModel):
    achieved_value: Optional[str] = None
    status: Optional[str] = None

class EmployeeReviewCreate(BaseModel):
    cycle_id: str
    employee_id: str
    reviewer_id: Optional[str] = None
    review_type: str = "Quarterly"
