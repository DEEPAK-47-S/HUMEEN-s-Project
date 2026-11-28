"""
HUMEEN OS — Stage F: Autonomous Workflow Models
Persistent workflow definitions, steps, runs, step runs, and scheduled jobs.
"""
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import (
    Column, String, Text, DateTime, Boolean, Integer, Numeric,
    ForeignKey, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now


# ---------------------------------------------------------------------------
# Workflow Definition — reusable template
# ---------------------------------------------------------------------------
class WorkflowDefinition(Base):
    __tablename__ = "workflow_definitions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)

    # Trigger type: MANUAL | SCHEDULED | EVENT
    trigger_type = Column(String(30), nullable=False, default="MANUAL")
    # JSON config for trigger (cron expression, event name, etc.)
    trigger_config_json = Column(Text, nullable=True)

    # Lifecycle: DRAFT | ACTIVE | ARCHIVED
    status = Column(String(30), nullable=False, default="DRAFT")
    is_active = Column(Boolean, default=False)

    # Category for grouping: HR | CRM | PROJECTS | OPERATIONS | FINANCE | SUPPORT | CUSTOM
    category = Column(String(50), nullable=False, default="CUSTOM")
    # Priority for scheduling: LOW | MEDIUM | HIGH | CRITICAL
    priority = Column(String(20), nullable=False, default="MEDIUM")

    # Execution constraints
    max_run_duration_seconds = Column(Integer, default=1800)  # 30 minutes default
    max_concurrent_runs = Column(Integer, default=1)

    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    steps = relationship("WorkflowStep", back_populates="workflow", cascade="all, delete-orphan",
                         order_by="WorkflowStep.step_order")
    runs = relationship("WorkflowRun", back_populates="workflow", cascade="all, delete-orphan")
    scheduled_jobs = relationship("ScheduledJob", back_populates="workflow", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_wf_def_company_status", "company_id", "status"),
        Index("ix_wf_def_company_category", "company_id", "category"),
    )


# ---------------------------------------------------------------------------
# Workflow Step — individual step within a workflow definition
# ---------------------------------------------------------------------------
class WorkflowStep(Base):
    __tablename__ = "workflow_steps"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    workflow_id = Column(String(36), ForeignKey("workflow_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    step_order = Column(Integer, nullable=False, default=0)

    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)

    # Which agent executes this step
    agent_id = Column(String(50), nullable=False)
    # Which tool to call (must exist in TOOL_REGISTRY)
    tool_name = Column(String(100), nullable=False)
    # JSON template for tool parameters (may contain {{variable}} placeholders)
    params_template_json = Column(Text, nullable=True)

    # Dependency: JSON array of step IDs this step depends on
    depends_on_json = Column(Text, nullable=True)  # e.g. '["step-uuid-1", "step-uuid-2"]'

    # Execution classification
    execution_level = Column(String(20), nullable=False, default="LEVEL_A")  # LEVEL_A | LEVEL_B

    # Retry policy
    retry_max = Column(Integer, default=0)  # 0 = no retry
    retry_delay_seconds = Column(Integer, default=5)  # Base delay for exponential backoff
    timeout_seconds = Column(Integer, default=300)  # 5 minutes per step default

    # Whether this step can safely run in parallel with sibling independent steps
    is_parallel_safe = Column(Boolean, default=False)

    # Whether this step requires AI (OpenAI) to process
    requires_ai = Column(Boolean, default=False)

    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    workflow = relationship("WorkflowDefinition", back_populates="steps")
    step_runs = relationship("WorkflowStepRun", back_populates="step", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_wf_step_workflow_order", "workflow_id", "step_order"),
    )


# ---------------------------------------------------------------------------
# Workflow Run — actual execution instance
# ---------------------------------------------------------------------------
class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    workflow_id = Column(String(36), ForeignKey("workflow_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True)

    # Who/what triggered this run
    triggered_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    trigger_type = Column(String(30), nullable=False, default="MANUAL")  # MANUAL | SCHEDULED | EVENT | RETRY

    # Lifecycle: PENDING | RUNNING | COMPLETED | FAILED | CANCELLED | PAUSED | WAITING_APPROVAL
    status = Column(String(30), nullable=False, default="PENDING")

    # Execution metadata
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)

    # Idempotency and hierarchy
    idempotency_key = Column(String(100), nullable=True, index=True)
    parent_run_id = Column(String(36), ForeignKey("workflow_runs.id", ondelete="SET NULL"), nullable=True)

    # Serialized execution context (company, branch, user snapshot)
    execution_context_json = Column(Text, nullable=True)

    # Metrics
    total_steps = Column(Integer, default=0)
    completed_steps = Column(Integer, default=0)
    failed_steps = Column(Integer, default=0)

    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    workflow = relationship("WorkflowDefinition", back_populates="runs")
    step_runs = relationship("WorkflowStepRun", back_populates="run", cascade="all, delete-orphan",
                             order_by="WorkflowStepRun.step_order")

    __table_args__ = (
        Index("ix_wf_run_company_status", "company_id", "status"),
        Index("ix_wf_run_workflow_status", "workflow_id", "status"),
        Index("ix_wf_run_created", "company_id", "created_at"),
    )


# ---------------------------------------------------------------------------
# Workflow Step Run — individual step execution within a run
# ---------------------------------------------------------------------------
class WorkflowStepRun(Base):
    __tablename__ = "workflow_step_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    run_id = Column(String(36), ForeignKey("workflow_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    step_id = Column(String(36), ForeignKey("workflow_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    step_order = Column(Integer, nullable=False, default=0)

    # Lifecycle: PENDING | RUNNING | COMPLETED | FAILED | CANCELLED | SKIPPED | WAITING_APPROVAL
    status = Column(String(30), nullable=False, default="PENDING")

    # Input/output data (JSON)
    input_json = Column(Text, nullable=True)
    output_json = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)

    # Retry tracking
    attempts = Column(Integer, default=0)
    max_attempts = Column(Integer, default=1)

    # Timing
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Links to existing AI infrastructure
    agent_execution_id = Column(String(36), ForeignKey("ai_agent_executions.id", ondelete="SET NULL"), nullable=True)
    approval_id = Column(String(36), ForeignKey("ai_approvals.id", ondelete="SET NULL"), nullable=True)

    # Idempotency
    idempotency_key = Column(String(100), nullable=True)

    created_at = Column(DateTime, default=utc_now, nullable=False)

    # Relationships
    run = relationship("WorkflowRun", back_populates="step_runs")
    step = relationship("WorkflowStep", back_populates="step_runs")

    __table_args__ = (
        Index("ix_wf_step_run_run_order", "run_id", "step_order"),
        Index("ix_wf_step_run_status", "run_id", "status"),
    )


# ---------------------------------------------------------------------------
# Scheduled Job — persistent scheduler configuration
# ---------------------------------------------------------------------------
class ScheduledJob(Base):
    __tablename__ = "scheduled_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    workflow_id = Column(String(36), ForeignKey("workflow_definitions.id", ondelete="CASCADE"), nullable=False, index=True)

    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)

    # Cron expression (5-field standard)
    cron_expression = Column(String(100), nullable=False)

    # Scheduling state
    next_run_at = Column(DateTime, nullable=True)
    last_run_at = Column(DateTime, nullable=True)
    last_run_status = Column(String(30), nullable=True)  # COMPLETED | FAILED | RUNNING
    last_run_id = Column(String(36), nullable=True)

    is_enabled = Column(Boolean, default=True)

    # Execution constraints
    max_retries = Column(Integer, default=1)
    timeout_seconds = Column(Integer, default=1800)

    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    workflow = relationship("WorkflowDefinition", back_populates="scheduled_jobs")

    __table_args__ = (
        Index("ix_sched_job_company_enabled", "company_id", "is_enabled"),
        Index("ix_sched_job_next_run", "next_run_at", "is_enabled"),
    )
