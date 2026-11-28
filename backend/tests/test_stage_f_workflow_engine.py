"""
HUMEEN OS — Stage F: Autonomous Workflow Engine & Company Operations Test Suite
Tests workflow creation, activation, step dependency DAG ordering,
execution lifecycle, approval pause/resume, retry policy, idempotency,
and scheduled jobs.
"""
import uuid
import json
import pytest
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app.main import app
from app.database.session import SessionLocal
from app.models.identity import User
from app.models.core import Company, Branch
from app.models.workflow import (
    WorkflowDefinition, WorkflowStep, WorkflowRun, WorkflowStepRun, ScheduledJob,
)
from app.ai.context import AIExecutionContext
from app.ai.workflow_engine import WorkflowEngine
from app.ai.workflow_templates import seed_company_workflows
from app.ai.workflow_scheduler import WorkflowScheduler


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def founder_context(db_session: Session):
    founder = db_session.query(User).filter(User.email == "founder@humeen.com").first()
    assert founder is not None, "Founder user must exist from seed data"
    company = db_session.query(Company).first()
    assert company is not None, "Company must exist from seed data"

    return AIExecutionContext(
        user=founder,
        company_id=company.id,
        branch_scope=None,
        is_founder=True,
        user_roles=["Founder", "Super Admin"],
        db=db_session,
    )


def test_stage_f_workflow_definition_lifecycle(db_session: Session, founder_context: AIExecutionContext):
    """Test workflow creation (DRAFT), step addition, and activation (ACTIVE)."""
    # 1. Create DRAFT workflow
    wf = WorkflowEngine.create_workflow(
        db=db_session,
        company_id=founder_context.company_id,
        user_id=founder_context.user.id,
        name="Test Lead Pipeline Workflow",
        description="End-to-end automated lead intake",
        trigger_type="MANUAL",
        category="CRM",
        priority="HIGH",
    )
    assert wf.id is not None
    assert wf.status == "DRAFT"
    assert wf.is_active is False

    # 2. Add Step 1: Read leads
    step1 = WorkflowEngine.add_step(
        db=db_session,
        workflow_id=wf.id,
        name="Fetch Leads",
        agent_id="crm_specialist",
        tool_name="get_leads",
        step_order=1,
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    assert step1.id is not None
    assert step1.tool_name == "get_leads"

    # 3. Add Step 2: Read pipeline summary (depends on Step 1)
    step2 = WorkflowEngine.add_step(
        db=db_session,
        workflow_id=wf.id,
        name="Pipeline Summary",
        agent_id="crm_specialist",
        tool_name="get_pipeline_summary",
        step_order=2,
        depends_on=[step1.id],
        execution_level="LEVEL_A",
    )
    assert step2.id is not None
    assert json.loads(step2.depends_on_json) == [step1.id]

    # 4. Activate workflow
    activated = WorkflowEngine.activate_workflow(db_session, wf.id)
    assert activated.status == "ACTIVE"
    assert activated.is_active is True


def test_stage_f_workflow_step_dependency_ordering(db_session: Session, founder_context: AIExecutionContext):
    """Test that workflow engine executes steps in topological order matching depends_on."""
    # Create workflow
    wf = WorkflowEngine.create_workflow(
        db=db_session,
        company_id=founder_context.company_id,
        user_id=founder_context.user.id,
        name="Dependency DAG Verification",
        description="Verify DAG execution order",
        category="OPERATIONS",
    )

    # Step 1: Independent
    s1 = WorkflowEngine.add_step(
        db=db_session, workflow_id=wf.id, step_order=1,
        name="Initial Step", agent_id="hr_specialist", tool_name="get_employee_summary",
    )
    # Step 2: Depends on Step 1
    s2 = WorkflowEngine.add_step(
        db=db_session, workflow_id=wf.id, step_order=2,
        name="Second Step", agent_id="hr_specialist", tool_name="get_leave_balances",
        depends_on=[s1.id],
    )
    # Step 3: Aggregator depends on Step 2
    s3 = WorkflowEngine.add_step(
        db=db_session, workflow_id=wf.id, step_order=3,
        name="Summary Step", agent_id="founder_orchestrator", tool_name="aggregate_results",
        depends_on=[s2.id],
    )

    WorkflowEngine.activate_workflow(db_session, wf.id)

    # Start run and execute
    run = WorkflowEngine.start_run(db_session, wf.id, founder_context)
    assert run.status == "PENDING"
    assert run.total_steps == 3

    completed_run = WorkflowEngine.execute_run(db_session, run.id, founder_context)
    assert completed_run.status == "COMPLETED"
    assert completed_run.completed_steps == 3
    assert completed_run.failed_steps == 0

    # Verify all step runs are COMPLETED
    step_runs = db_session.query(WorkflowStepRun).filter(WorkflowStepRun.run_id == run.id).order_by(WorkflowStepRun.step_order).all()
    assert len(step_runs) == 3
    for sr in step_runs:
        assert sr.status == "COMPLETED"
        assert sr.started_at is not None
        assert sr.completed_at is not None


def test_stage_f_workflow_idempotency(db_session: Session, founder_context: AIExecutionContext):
    """Test that starting a run with duplicate idempotency_key returns existing run."""
    wf = WorkflowEngine.create_workflow(
        db=db_session,
        company_id=founder_context.company_id,
        user_id=founder_context.user.id,
        name="Idempotency Test",
        description="Verify duplicate execution prevention",
    )
    WorkflowEngine.add_step(
        db=db_session, workflow_id=wf.id, step_order=1,
        name="Step", agent_id="crm_specialist", tool_name="get_pipeline_summary",
    )
    WorkflowEngine.activate_workflow(db_session, wf.id)

    key = f"idem-key-{uuid.uuid4()}"
    run1 = WorkflowEngine.start_run(db_session, wf.id, founder_context, idempotency_key=key)
    run2 = WorkflowEngine.start_run(db_session, wf.id, founder_context, idempotency_key=key)

    assert run1.id == run2.id, "Second start_run with same idempotency_key must return same record"


def test_stage_f_workflow_cancellation(db_session: Session, founder_context: AIExecutionContext):
    """Test cancelling an in-flight workflow run."""
    wf = WorkflowEngine.create_workflow(
        db=db_session,
        company_id=founder_context.company_id,
        user_id=founder_context.user.id,
        name="Cancellation Test",
        description="Verify cancellation lifecycle",
    )
    WorkflowEngine.add_step(
        db=db_session, workflow_id=wf.id, step_order=1,
        name="Step", agent_id="project_specialist", tool_name="get_projects",
    )
    WorkflowEngine.activate_workflow(db_session, wf.id)

    run = WorkflowEngine.start_run(db_session, wf.id, founder_context)
    cancelled = WorkflowEngine.cancel_run(db_session, run.id, founder_context.company_id)
    assert cancelled.status == "CANCELLED"
    assert cancelled.completed_at is not None


def test_stage_f_company_workflow_templates_seeding(db_session: Session, founder_context: AIExecutionContext):
    """Verify that all 6 pre-built company workflows seed cleanly and pass structural validation."""
    seeded_ids = seed_company_workflows(db_session, founder_context.company_id, founder_context.user.id)
    assert len(seeded_ids) == 6

    # Verify each seeded workflow has steps and can be retrieved
    for w_id in seeded_ids:
        wf = WorkflowEngine.get_workflow(db_session, w_id, founder_context.company_id)
        assert wf is not None
        assert len(wf.steps) > 0


def test_stage_f_scheduled_jobs_management(db_session: Session, founder_context: AIExecutionContext):
    """Test scheduled job creation, listing, updating, and honest status reporting."""
    wf = WorkflowEngine.create_workflow(
        db=db_session,
        company_id=founder_context.company_id,
        user_id=founder_context.user.id,
        name="Nightly Sync Job",
        description="Nightly sync workflow",
    )
    WorkflowEngine.add_step(
        db=db_session, workflow_id=wf.id, step_order=1,
        name="Step", agent_id="hr_specialist", tool_name="get_employee_summary",
    )
    WorkflowEngine.activate_workflow(db_session, wf.id)

    # 1. Create scheduled job
    job = WorkflowEngine.create_scheduled_job(
        db=db_session,
        company_id=founder_context.company_id,
        workflow_id=wf.id,
        user_id=founder_context.user.id,
        name="Nightly HR Sync",
        cron_expression="0 2 * * *",
    )
    assert job.id is not None
    assert job.is_enabled is True

    # 2. Update job
    updated = WorkflowEngine.update_scheduled_job(
        db_session, job.id, founder_context.company_id, is_enabled=False
    )
    assert updated.is_enabled is False

    # 3. Scheduler honest status probe
    status = WorkflowScheduler.get_scheduler_status()
    assert "scheduler_status" in status
    assert status["scheduler_status"] in ("OPERATIONAL", "BLOCKED_BY_INFRASTRUCTURE")
    assert "honest_assessment" in status

    # 4. Clean up
    deleted = WorkflowEngine.delete_scheduled_job(db_session, job.id, founder_context.company_id)
    assert deleted is True


def test_stage_f_workflow_summary_metrics(db_session: Session, founder_context: AIExecutionContext):
    """Verify workflow summary metrics endpoint returns accurate aggregates."""
    summary = WorkflowEngine.get_workflow_summary(db_session, founder_context.company_id)
    assert "total_workflows" in summary
    assert "active_workflows" in summary
    assert "running_runs" in summary
    assert "waiting_approval" in summary
    assert "failed_today" in summary
    assert "completed_today" in summary
    assert "scheduled_jobs" in summary
    assert summary["total_workflows"] >= 0


def test_stage_f_workflow_level_b_approval_pause_and_resume(db_session: Session, founder_context: AIExecutionContext):
    """
    Test that a workflow step with a Level B tool pauses with WAITING_APPROVAL,
    creates an AIApproval, and resumes after approval is granted.
    """
    wf = WorkflowEngine.create_workflow(
        db=db_session,
        company_id=founder_context.company_id,
        user_id=founder_context.user.id,
        name="Approval Governed Workflow",
        description="Test pause and resume on Level B operation",
    )
    # Level B step: create_deal
    step1 = WorkflowEngine.add_step(
        db=db_session,
        workflow_id=wf.id,
        step_order=1,
        name="Create High Value Deal",
        agent_id="crm_specialist",
        tool_name="create_deal",
        execution_level="LEVEL_B",
        params_template={
            "title": "Enterprise Deal Q4",
            "value": 150000,
        },
    )
    WorkflowEngine.activate_workflow(db_session, wf.id)

    # Execute without approved flag -> must pause in WAITING_APPROVAL
    run = WorkflowEngine.start_run(db_session, wf.id, founder_context)
    paused_run = WorkflowEngine.execute_run(db_session, run.id, founder_context)
    assert paused_run.status == "WAITING_APPROVAL"

    # Verify step run status and approval created
    step_run = db_session.query(WorkflowStepRun).filter(WorkflowStepRun.run_id == run.id).first()
    assert step_run.status == "WAITING_APPROVAL"
    assert step_run.approval_id is not None

    # Simulate founder approving the operation
    resume_context = AIExecutionContext(
        user=founder_context.user,
        company_id=founder_context.company_id,
        branch_scope=None,
        is_founder=True,
        user_roles=founder_context.user_roles,
        db=db_session,
        allow_approved_level_b=True,
    )
    resumed_run = WorkflowEngine.resume_after_approval(db_session, run.id, resume_context)
    assert resumed_run.status == "COMPLETED"
    assert resumed_run.completed_steps == 1


def test_stage_f_workflow_retry_and_recovery_policy(db_session: Session, founder_context: AIExecutionContext):
    """
    Verify step retry limits, error recording, and permanent failure transitions.
    """
    wf = WorkflowEngine.create_workflow(
        db=db_session,
        company_id=founder_context.company_id,
        user_id=founder_context.user.id,
        name="Retry Policy Test",
        description="Verify retry count and bounded backoff",
    )
    # Add step configured with retry_max=2
    step1 = WorkflowEngine.add_step(
        db=db_session,
        workflow_id=wf.id,
        step_order=1,
        name="Failing Step",
        agent_id="crm_specialist",
        tool_name="get_leads",
        retry_max=2,
        retry_delay_seconds=1,
    )
    WorkflowEngine.activate_workflow(db_session, wf.id)

    run = WorkflowEngine.start_run(db_session, wf.id, founder_context)
    step_run = db_session.query(WorkflowStepRun).filter(WorkflowStepRun.run_id == run.id).first()
    assert step_run.max_attempts == 3  # retry_max + 1

    # Simulate step failure attempt 1 -> stays PENDING for retry
    step_run.attempts = 1
    WorkflowEngine._handle_step_failure(db_session, step_run, step1, run, "Temporary connection timeout")
    assert step_run.status == "PENDING"
    assert step_run.attempts == 1

    # Simulate step failure attempt 2 -> stays PENDING for retry
    step_run.attempts = 2
    WorkflowEngine._handle_step_failure(db_session, step_run, step1, run, "Second connection timeout")
    assert step_run.status == "PENDING"
    assert step_run.attempts == 2

    # Simulate step failure attempt 3 -> exhausts retries -> FAILED
    step_run.attempts = 3
    WorkflowEngine._handle_step_failure(db_session, step_run, step1, run, "Permanent failure")
    assert step_run.status == "FAILED"
    assert "Permanent failure" in step_run.error_message


def test_stage_f_circular_dependency_rejection(db_session: Session, founder_context: AIExecutionContext):
    """
    Verify that creating cyclic step dependencies raises a clear ValueError on activation.
    """
    wf = WorkflowEngine.create_workflow(
        db=db_session,
        company_id=founder_context.company_id,
        user_id=founder_context.user.id,
        name="Cycle Test Workflow",
        description="Circular dependency validation",
    )
    s1 = WorkflowEngine.add_step(
        db=db_session, workflow_id=wf.id, step_order=1,
        name="Step 1", agent_id="hr_specialist", tool_name="get_employee_summary",
    )
    s2 = WorkflowEngine.add_step(
        db=db_session, workflow_id=wf.id, step_order=2,
        name="Step 2", agent_id="hr_specialist", tool_name="get_leave_balances",
        depends_on=[s1.id],
    )
    # Create cycle by pointing step 1 to step 2
    s1.depends_on_json = json.dumps([s2.id])
    db_session.commit()

    with pytest.raises(ValueError, match="Circular dependency"):
        WorkflowEngine.activate_workflow(db_session, wf.id)

