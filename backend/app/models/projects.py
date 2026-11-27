from datetime import datetime, date
from sqlalchemy import Column, String, DateTime, Date, Boolean, ForeignKey, Text, Integer, Numeric
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now

class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)
    manager_id = Column(String(36), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)

    name = Column(String(150), nullable=False, index=True)
    code = Column(String(30), nullable=True)
    description = Column(Text, nullable=True)
    category = Column(String(50), default="Software")
    priority = Column(String(20), default="Medium")
    status = Column(String(30), default="Active")  # Planning, Active, On Hold, Completed, Cancelled
    start_date = Column(Date, nullable=True)
    deadline = Column(Date, nullable=True)
    budget = Column(Numeric(14, 2), default=0)
    progress = Column(Integer, default=0)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    members = relationship("ProjectMember", back_populates="project", cascade="all, delete-orphan")
    milestones = relationship("ProjectMilestone", back_populates="project", cascade="all, delete-orphan")
    tasks = relationship("ProjectTask", back_populates="project", cascade="all, delete-orphan")
    budget_info = relationship("ProjectBudget", back_populates="project", uselist=False, cascade="all, delete-orphan")

class ProjectMember(Base):
    __tablename__ = "project_members"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(50), default="Member")

    project = relationship("Project", back_populates="members")

class ProjectMilestone(Base):
    __tablename__ = "project_milestones"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    due_date = Column(Date, nullable=True)
    status = Column(String(30), default="Pending")  # Pending, Completed

    project = relationship("Project", back_populates="milestones")

class ProjectTask(Base):
    __tablename__ = "project_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    milestone_id = Column(String(36), ForeignKey("project_milestones.id", ondelete="SET NULL"), nullable=True)
    assigned_to = Column(String(36), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True, index=True)
    assigned_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    priority = Column(String(20), default="Medium")
    # Not Started, Assigned, In Progress, Under Review, Revision Required, Approved, Completed, On Hold, Cancelled
    status = Column(String(30), default="Not Started", index=True)
    kanban_order = Column(Integer, default=0)
    start_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    estimated_hours = Column(Numeric(6, 2), default=0)
    actual_hours = Column(Numeric(6, 2), default=0)
    completion_pct = Column(Integer, default=0)
    requires_approval = Column(Boolean, default=False)
    is_approved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    project = relationship("Project", back_populates="tasks")
    subtasks = relationship("ProjectSubtask", back_populates="task", cascade="all, delete-orphan")
    comments = relationship("TaskComment", back_populates="task", cascade="all, delete-orphan")
    time_entries = relationship("TaskTimeEntry", back_populates="task", cascade="all, delete-orphan")

class ProjectSubtask(Base):
    __tablename__ = "project_subtasks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    task_id = Column(String(36), ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    is_completed = Column(Boolean, default=False)
    assigned_to = Column(String(36), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)

    task = relationship("ProjectTask", back_populates="subtasks")

class TaskDependency(Base):
    __tablename__ = "task_dependencies"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    task_id = Column(String(36), ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=False)
    depends_on_task_id = Column(String(36), ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=False)
    dependency_type = Column(String(10), default="FS")  # Finish-to-Start

class TaskComment(Base):
    __tablename__ = "task_comments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    task_id = Column(String(36), ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now)

    task = relationship("ProjectTask", back_populates="comments")

class TaskAttachment(Base):
    __tablename__ = "task_attachments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    task_id = Column(String(36), ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    uploaded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)

class TaskTimeEntry(Base):
    __tablename__ = "task_time_entries"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    task_id = Column(String(36), ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=False)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False)
    hours = Column(Numeric(6, 2), nullable=False)
    work_date = Column(Date, default=date.today)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utc_now)

    task = relationship("ProjectTask", back_populates="time_entries")

class ProjectApproval(Base):
    __tablename__ = "project_approvals"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    task_id = Column(String(36), ForeignKey("project_tasks.id", ondelete="CASCADE"), nullable=True)
    requested_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(30), default="Pending")  # Pending, Approved, Revision Required
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

class DailyWorkReport(Base):
    __tablename__ = "daily_work_reports"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    employee_id = Column(String(36), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    report_date = Column(Date, default=date.today, index=True)
    completed_tasks = Column(Text, nullable=False)
    wip_tasks = Column(Text, nullable=True)
    blockers = Column(Text, nullable=True)
    hours_worked = Column(Numeric(5, 2), default=0)
    tomorrows_plan = Column(Text, nullable=True)
    manager_status = Column(String(30), default="Submitted")  # Submitted, Reviewed, Needs Update
    manager_comment = Column(Text, nullable=True)
    reviewed_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)

class ProjectBudget(Base):
    __tablename__ = "project_budgets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, unique=True)
    allocated_budget = Column(Numeric(14, 2), default=0)
    employee_cost = Column(Numeric(14, 2), default=0)
    direct_expenses = Column(Numeric(14, 2), default=0)
    revenue = Column(Numeric(14, 2), default=0)

    project = relationship("Project", back_populates="budget_info")
