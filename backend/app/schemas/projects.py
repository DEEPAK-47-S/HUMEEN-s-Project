from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal

class ProjectCreate(BaseModel):
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    client_id: Optional[str] = None
    manager_id: Optional[str] = None
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    category: str = "Software"
    priority: str = "Medium"
    status: str = "Active"
    start_date: Optional[date] = None
    deadline: Optional[date] = None
    budget: Decimal = Decimal("0.00")
    member_ids: List[str] = []

class ProjectResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    client_id: Optional[str] = None
    manager_id: Optional[str] = None
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    category: str
    priority: str
    status: str
    start_date: Optional[date] = None
    deadline: Optional[date] = None
    budget: Decimal
    progress: int
    created_at: datetime

    class Config:
        from_attributes = True

class MilestoneCreate(BaseModel):
    title: str
    description: Optional[str] = None
    due_date: Optional[date] = None

class MilestoneResponse(BaseModel):
    id: str
    project_id: str
    title: str
    description: Optional[str] = None
    due_date: Optional[date] = None
    status: str

    class Config:
        from_attributes = True

class TaskCreate(BaseModel):
    milestone_id: Optional[str] = None
    assigned_to: Optional[str] = None
    title: str
    description: Optional[str] = None
    priority: str = "Medium"
    status: str = "Not Started"
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    estimated_hours: Decimal = Decimal("0.00")
    requires_approval: bool = False

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    kanban_order: Optional[int] = None
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    estimated_hours: Optional[Decimal] = None
    completion_pct: Optional[int] = None

class SubtaskCreate(BaseModel):
    title: str
    assigned_to: Optional[str] = None

class SubtaskResponse(BaseModel):
    id: str
    task_id: str
    title: str
    is_completed: bool
    assigned_to: Optional[str] = None

    class Config:
        from_attributes = True

class TaskDependencyCreate(BaseModel):
    depends_on_task_id: str
    dependency_type: str = "FS"

class TaskTimeEntryCreate(BaseModel):
    hours: Decimal
    work_date: Optional[date] = None
    description: Optional[str] = None

class TaskCommentCreate(BaseModel):
    content: str

class TaskResponse(BaseModel):
    id: str
    project_id: str
    milestone_id: Optional[str] = None
    assigned_to: Optional[str] = None
    assigned_by: Optional[str] = None
    title: str
    description: Optional[str] = None
    priority: str
    status: str
    kanban_order: int
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    estimated_hours: Decimal
    actual_hours: Decimal
    completion_pct: int
    requires_approval: bool
    is_approved: bool
    is_overdue: bool = False
    created_at: datetime

    class Config:
        from_attributes = True

class DailyWorkReportCreate(BaseModel):
    report_date: Optional[date] = None
    completed_tasks: str
    wip_tasks: Optional[str] = None
    blockers: Optional[str] = None
    hours_worked: Decimal = Decimal("0.00")
    tomorrows_plan: Optional[str] = None

class DailyWorkReportReview(BaseModel):
    manager_status: str # Reviewed, Needs Update
    manager_comment: Optional[str] = None

class DailyWorkReportResponse(BaseModel):
    id: str
    employee_id: str
    branch_id: Optional[str] = None
    report_date: date
    completed_tasks: str
    wip_tasks: Optional[str] = None
    blockers: Optional[str] = None
    hours_worked: Decimal
    tomorrows_plan: Optional[str] = None
    manager_status: str
    manager_comment: Optional[str] = None
    reviewed_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
