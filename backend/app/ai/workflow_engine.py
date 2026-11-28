"""
HUMEEN OS — Stage F: Autonomous Workflow Engine
Core execution engine for durable, multi-step, approval-governed company workflows.
"""
import uuid
import json
import time
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.workflow import (
    WorkflowDefinition, WorkflowStep, WorkflowRun, WorkflowStepRun, ScheduledJob,
)
from app.models.ai import AIAgentExecution, AIAgentEvent
from app.ai.context import AIExecutionContext
from app.ai.tools import TOOL_REGISTRY, execute_tool
from app.ai.policies import ToolPolicy, ExecutionLevel
from app.ai.guardrails import AIGuardrails
from app.ai.services.approval_service import ApprovalService
from app.ai.services.execution_service import ExecutionService
from app.ai.exceptions import (
    AIApprovalRequiredException,
    AIPermissionDeniedException,
)

logger = logging.getLogger("humeen.workflow_engine")

# Valid status transitions
VALID_WORKFLOW_STATUSES = {"DRAFT", "ACTIVE", "ARCHIVED"}
VALID_RUN_STATUSES = {"PENDING", "RUNNING", "COMPLETED", "FAILED", "CANCELLED", "PAUSED", "WAITING_APPROVAL"}
VALID_STEP_RUN_STATUSES = {"PENDING", "RUNNING", "COMPLETED", "FAILED", "CANCELLED", "SKIPPED", "WAITING_APPROVAL"}
TERMINAL_STATUSES = {"COMPLETED", "FAILED", "CANCELLED"}
VALID_TRIGGER_TYPES = {"MANUAL", "SCHEDULED", "EVENT", "RETRY"}
VALID_CATEGORIES = {"HR", "CRM", "PROJECTS", "OPERATIONS", "FINANCE", "SUPPORT", "CUSTOM"}
VALID_PRIORITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}


class WorkflowEngine:
    """
    Durable workflow execution engine for HUMEEN OS autonomous company operations.

    Responsibilities:
    - Workflow definition CRUD with validation
    - Step dependency resolution (topological sort)
    - Step-by-step execution through validated tool layer
    - Approval governance for Level B operations
    - Retry with bounded exponential backoff
    - Idempotent step execution
    - Run lifecycle management
    """

    # -----------------------------------------------------------------------
    # Workflow Definition Management
    # -----------------------------------------------------------------------

    @staticmethod
    def create_workflow(
        db: Session,
        company_id: str,
        user_id: str,
        name: str,
        description: str,
        trigger_type: str = "MANUAL",
        trigger_config: Optional[Dict] = None,
        category: str = "CUSTOM",
        priority: str = "MEDIUM",
        max_run_duration_seconds: int = 1800,
        max_concurrent_runs: int = 1,
    ) -> WorkflowDefinition:
        """Create a new workflow definition in DRAFT status."""
        if trigger_type not in VALID_TRIGGER_TYPES and trigger_type != "MANUAL":
            raise ValueError(f"Invalid trigger_type '{trigger_type}'. Must be one of: MANUAL, SCHEDULED, EVENT")
        if category not in VALID_CATEGORIES:
            raise ValueError(f"Invalid category '{category}'.")
        if priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority '{priority}'.")

        workflow = WorkflowDefinition(
            id=str(uuid.uuid4()),
            company_id=company_id,
            name=name,
            description=description,
            trigger_type=trigger_type,
            trigger_config_json=json.dumps(trigger_config) if trigger_config else None,
            status="DRAFT",
            is_active=False,
            category=category,
            priority=priority,
            max_run_duration_seconds=max_run_duration_seconds,
            max_concurrent_runs=max_concurrent_runs,
            created_by=user_id,
        )
        db.add(workflow)
        db.commit()
        db.refresh(workflow)
        logger.info(f"Created workflow definition '{name}' (id={workflow.id}) for company {company_id}")
        return workflow

    @staticmethod
    def add_step(
        db: Session,
        workflow_id: str,
        name: str,
        agent_id: str,
        tool_name: str,
        step_order: int,
        description: str = "",
        params_template: Optional[Dict] = None,
        depends_on: Optional[List[str]] = None,
        execution_level: str = "LEVEL_A",
        retry_max: int = 0,
        retry_delay_seconds: int = 5,
        timeout_seconds: int = 300,
        is_parallel_safe: bool = False,
        requires_ai: bool = False,
    ) -> WorkflowStep:
        """Add a step to a workflow definition. Workflow must be in DRAFT status."""
        workflow = db.query(WorkflowDefinition).filter(WorkflowDefinition.id == workflow_id).first()
        if not workflow:
            raise ValueError(f"Workflow '{workflow_id}' not found.")
        if workflow.status != "DRAFT":
            raise ValueError(f"Cannot add steps to workflow in '{workflow.status}' status. Must be DRAFT.")

        # Validate tool exists in registry (unless it's a special aggregation step)
        if tool_name not in TOOL_REGISTRY and tool_name not in ("aggregate_results", "compile_report"):
            raise ValueError(f"Tool '{tool_name}' is not registered in TOOL_REGISTRY.")

        if execution_level not in ("LEVEL_A", "LEVEL_B"):
            raise ValueError(f"Invalid execution_level '{execution_level}'.")

        step = WorkflowStep(
            id=str(uuid.uuid4()),
            workflow_id=workflow_id,
            step_order=step_order,
            name=name,
            description=description,
            agent_id=agent_id,
            tool_name=tool_name,
            params_template_json=json.dumps(params_template) if params_template else None,
            depends_on_json=json.dumps(depends_on) if depends_on else None,
            execution_level=execution_level,
            retry_max=retry_max,
            retry_delay_seconds=retry_delay_seconds,
            timeout_seconds=timeout_seconds,
            is_parallel_safe=is_parallel_safe,
            requires_ai=requires_ai,
        )
        db.add(step)
        db.commit()
        db.refresh(step)
        return step

    @staticmethod
    def activate_workflow(db: Session, workflow_id: str) -> WorkflowDefinition:
        """Transition workflow from DRAFT → ACTIVE after validation."""
        workflow = db.query(WorkflowDefinition).filter(WorkflowDefinition.id == workflow_id).first()
        if not workflow:
            raise ValueError(f"Workflow '{workflow_id}' not found.")
        if workflow.status != "DRAFT":
            raise ValueError(f"Cannot activate workflow in '{workflow.status}' status. Must be DRAFT.")

        # Validate has at least one step
        steps = db.query(WorkflowStep).filter(WorkflowStep.workflow_id == workflow_id).all()
        if not steps:
            raise ValueError("Cannot activate workflow with zero steps.")

        # Validate all step dependencies reference valid step IDs within this workflow
        step_ids = {s.id for s in steps}
        for step in steps:
            if step.depends_on_json:
                deps = json.loads(step.depends_on_json)
                for dep_id in deps:
                    if dep_id not in step_ids:
                        raise ValueError(
                            f"Step '{step.name}' depends on '{dep_id}' which is not a valid step in this workflow."
                        )

        # Validate no circular dependencies
        WorkflowEngine._validate_no_cycles(steps)

        workflow.status = "ACTIVE"
        workflow.is_active = True
        db.commit()
        db.refresh(workflow)
        logger.info(f"Activated workflow '{workflow.name}' (id={workflow.id})")
        return workflow

    @staticmethod
    def deactivate_workflow(db: Session, workflow_id: str) -> WorkflowDefinition:
        """Transition workflow from ACTIVE → ARCHIVED."""
        workflow = db.query(WorkflowDefinition).filter(WorkflowDefinition.id == workflow_id).first()
        if not workflow:
            raise ValueError(f"Workflow '{workflow_id}' not found.")
        if workflow.status != "ACTIVE":
            raise ValueError(f"Cannot deactivate workflow in '{workflow.status}' status.")

        workflow.status = "ARCHIVED"
        workflow.is_active = False
        db.commit()
        db.refresh(workflow)
        return workflow

    @staticmethod
    def get_workflow(db: Session, workflow_id: str, company_id: str) -> Optional[WorkflowDefinition]:
        """Get workflow with company isolation."""
        return (
            db.query(WorkflowDefinition)
            .filter(WorkflowDefinition.id == workflow_id, WorkflowDefinition.company_id == company_id)
            .first()
        )

    @staticmethod
    def list_workflows(
        db: Session, company_id: str, status: Optional[str] = None, category: Optional[str] = None, limit: int = 50
    ) -> List[WorkflowDefinition]:
        """List workflows for a company with optional filters."""
        q = db.query(WorkflowDefinition).filter(WorkflowDefinition.company_id == company_id)
        if status:
            q = q.filter(WorkflowDefinition.status == status)
        if category:
            q = q.filter(WorkflowDefinition.category == category)
        return q.order_by(WorkflowDefinition.created_at.desc()).limit(limit).all()

    # -----------------------------------------------------------------------
    # Workflow Run Lifecycle
    # -----------------------------------------------------------------------

    @staticmethod
    def start_run(
        db: Session,
        workflow_id: str,
        context: AIExecutionContext,
        trigger_type: str = "MANUAL",
        idempotency_key: Optional[str] = None,
        parent_run_id: Optional[str] = None,
    ) -> WorkflowRun:
        """Start a new workflow run. Creates step run records for each step."""
        workflow = (
            db.query(WorkflowDefinition)
            .filter(
                WorkflowDefinition.id == workflow_id,
                WorkflowDefinition.company_id == context.company_id,
                WorkflowDefinition.is_active == True,
            )
            .first()
        )
        if not workflow:
            raise ValueError(f"Active workflow '{workflow_id}' not found in company.")

        # Idempotency check
        if idempotency_key:
            existing = (
                db.query(WorkflowRun)
                .filter(
                    WorkflowRun.workflow_id == workflow_id,
                    WorkflowRun.idempotency_key == idempotency_key,
                )
                .first()
            )
            if existing:
                logger.info(f"Idempotent skip: run already exists for key '{idempotency_key}'")
                return existing

        # Check concurrent run limit
        active_runs = (
            db.query(func.count(WorkflowRun.id))
            .filter(
                WorkflowRun.workflow_id == workflow_id,
                WorkflowRun.status.in_(["PENDING", "RUNNING", "PAUSED", "WAITING_APPROVAL"]),
            )
            .scalar()
        )
        if active_runs >= workflow.max_concurrent_runs:
            raise ValueError(
                f"Workflow '{workflow.name}' has {active_runs} active run(s). "
                f"Max concurrent runs: {workflow.max_concurrent_runs}."
            )

        steps = (
            db.query(WorkflowStep)
            .filter(WorkflowStep.workflow_id == workflow_id)
            .order_by(WorkflowStep.step_order)
            .all()
        )

        # Create the run
        run = WorkflowRun(
            id=str(uuid.uuid4()),
            workflow_id=workflow_id,
            company_id=context.company_id,
            branch_id=context.branch_scope,
            triggered_by=context.user.id,
            trigger_type=trigger_type,
            status="PENDING",
            idempotency_key=idempotency_key,
            parent_run_id=parent_run_id,
            execution_context_json=json.dumps({
                "user_id": context.user.id,
                "company_id": context.company_id,
                "branch_scope": context.branch_scope,
                "is_founder": context.is_founder,
            }),
            total_steps=len(steps),
            completed_steps=0,
            failed_steps=0,
        )
        db.add(run)
        db.flush()

        # Create step run records
        for step in steps:
            step_run = WorkflowStepRun(
                id=str(uuid.uuid4()),
                run_id=run.id,
                step_id=step.id,
                step_order=step.step_order,
                status="PENDING",
                max_attempts=max(1, step.retry_max + 1),
                idempotency_key=f"{run.id}:{step.id}" if idempotency_key else None,
            )
            db.add(step_run)

        db.commit()
        db.refresh(run)
        logger.info(f"Created workflow run '{run.id}' for workflow '{workflow.name}' with {len(steps)} steps")
        return run

    @staticmethod
    def execute_run(db: Session, run_id: str, context: AIExecutionContext) -> WorkflowRun:
        """
        Execute a workflow run step-by-step, respecting dependencies.
        This is the main synchronous execution entry point.
        For background execution, use the Celery task wrapper.
        """
        run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
        if not run:
            raise ValueError(f"Workflow run '{run_id}' not found.")
        if run.status in TERMINAL_STATUSES:
            logger.info(f"Run {run_id} already in terminal status {run.status}")
            return run
        if run.company_id != context.company_id:
            raise AIPermissionDeniedException("Cross-company workflow execution blocked.")

        # Mark as running
        run.status = "RUNNING"
        run.started_at = datetime.now(timezone.utc)
        db.commit()

        step_runs = (
            db.query(WorkflowStepRun)
            .filter(WorkflowStepRun.run_id == run_id)
            .order_by(WorkflowStepRun.step_order)
            .all()
        )

        # Build step lookup
        step_run_by_step_id: Dict[str, WorkflowStepRun] = {}
        for sr in step_runs:
            step_run_by_step_id[sr.step_id] = sr

        # Load step definitions for dependency resolution
        step_defs: Dict[str, WorkflowStep] = {}
        for sr in step_runs:
            step = db.query(WorkflowStep).filter(WorkflowStep.id == sr.step_id).first()
            if step:
                step_defs[step.id] = step

        # Execute in dependency order
        max_iterations = len(step_runs) * 3  # Safety bound against infinite loops
        iteration = 0
        while iteration < max_iterations:
            iteration += 1

            # Find next ready steps (all dependencies completed)
            ready_steps = WorkflowEngine._find_ready_steps(step_runs, step_defs, step_run_by_step_id)
            if not ready_steps:
                break  # No more steps to execute

            for sr in ready_steps:
                step_def = step_defs.get(sr.step_id)
                if not step_def:
                    sr.status = "FAILED"
                    sr.error_message = "Step definition not found."
                    db.commit()
                    continue

                try:
                    WorkflowEngine._execute_step(db, sr, step_def, context, run)
                except AIApprovalRequiredException as e:
                    sr.status = "WAITING_APPROVAL"
                    sr.approval_id = e.approval_id
                    run.status = "WAITING_APPROVAL"
                    db.commit()
                    logger.info(f"Run {run_id} paused for approval at step '{step_def.name}'")
                    return run
                except Exception as e:
                    WorkflowEngine._handle_step_failure(db, sr, step_def, run, str(e))
                    if sr.status == "FAILED" and sr.attempts >= sr.max_attempts:
                        # Step permanently failed — fail the run
                        run.status = "FAILED"
                        run.error_message = f"Step '{step_def.name}' failed after {sr.attempts} attempts: {str(e)}"
                        run.completed_at = datetime.now(timezone.utc)
                        run.failed_steps = (run.failed_steps or 0) + 1
                        db.commit()
                        return run

            # Refresh step runs for next iteration
            db.expire_all()
            step_runs = (
                db.query(WorkflowStepRun)
                .filter(WorkflowStepRun.run_id == run_id)
                .order_by(WorkflowStepRun.step_order)
                .all()
            )
            step_run_by_step_id = {sr.step_id: sr for sr in step_runs}

        # Check if all steps completed
        all_completed = all(sr.status in ("COMPLETED", "SKIPPED") for sr in step_runs)
        any_failed = any(sr.status == "FAILED" for sr in step_runs)

        if all_completed:
            run.status = "COMPLETED"
            run.completed_at = datetime.now(timezone.utc)
            run.completed_steps = sum(1 for sr in step_runs if sr.status == "COMPLETED")
        elif any_failed:
            run.status = "FAILED"
            run.completed_at = datetime.now(timezone.utc)
            run.failed_steps = sum(1 for sr in step_runs if sr.status == "FAILED")
            run.completed_steps = sum(1 for sr in step_runs if sr.status == "COMPLETED")
        else:
            # Still waiting (approval or other)
            pass

        db.commit()
        db.refresh(run)
        logger.info(f"Workflow run '{run_id}' finished with status: {run.status}")
        return run

    @staticmethod
    def cancel_run(db: Session, run_id: str, company_id: str) -> WorkflowRun:
        """Cancel a running workflow and mark incomplete steps as CANCELLED."""
        run = db.query(WorkflowRun).filter(
            WorkflowRun.id == run_id, WorkflowRun.company_id == company_id
        ).first()
        if not run:
            raise ValueError(f"Workflow run '{run_id}' not found.")
        if run.status in TERMINAL_STATUSES:
            raise ValueError(f"Cannot cancel run in terminal status '{run.status}'.")

        # Cancel all non-terminal steps
        pending_steps = (
            db.query(WorkflowStepRun)
            .filter(
                WorkflowStepRun.run_id == run_id,
                WorkflowStepRun.status.notin_(["COMPLETED", "FAILED"]),
            )
            .all()
        )
        for sr in pending_steps:
            sr.status = "CANCELLED"
            sr.completed_at = datetime.now(timezone.utc)

        run.status = "CANCELLED"
        run.completed_at = datetime.now(timezone.utc)
        run.completed_steps = (
            db.query(func.count(WorkflowStepRun.id))
            .filter(WorkflowStepRun.run_id == run_id, WorkflowStepRun.status == "COMPLETED")
            .scalar()
        )
        db.commit()
        db.refresh(run)
        return run

    @staticmethod
    def resume_after_approval(db: Session, run_id: str, context: AIExecutionContext) -> WorkflowRun:
        """Resume a paused workflow run after approval has been granted."""
        run = db.query(WorkflowRun).filter(
            WorkflowRun.id == run_id, WorkflowRun.company_id == context.company_id
        ).first()
        if not run:
            raise ValueError(f"Workflow run '{run_id}' not found.")
        if run.status != "WAITING_APPROVAL":
            raise ValueError(f"Run is not waiting for approval (status: {run.status}).")

        # Find the step that was waiting and mark it as pending for re-execution
        waiting_steps = (
            db.query(WorkflowStepRun)
            .filter(WorkflowStepRun.run_id == run_id, WorkflowStepRun.status == "WAITING_APPROVAL")
            .all()
        )
        for sr in waiting_steps:
            sr.status = "PENDING"

        run.status = "RUNNING"
        db.commit()

        # Re-execute the run
        return WorkflowEngine.execute_run(db, run_id, context)

    @staticmethod
    def get_run_status(db: Session, run_id: str, company_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed run status with all step statuses."""
        run = db.query(WorkflowRun).filter(
            WorkflowRun.id == run_id, WorkflowRun.company_id == company_id
        ).first()
        if not run:
            return None

        step_runs = (
            db.query(WorkflowStepRun)
            .filter(WorkflowStepRun.run_id == run_id)
            .order_by(WorkflowStepRun.step_order)
            .all()
        )

        return {
            "run_id": run.id,
            "workflow_id": run.workflow_id,
            "status": run.status,
            "trigger_type": run.trigger_type,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            "total_steps": run.total_steps,
            "completed_steps": run.completed_steps,
            "failed_steps": run.failed_steps,
            "error_message": run.error_message,
            "steps": [
                {
                    "step_id": sr.step_id,
                    "step_order": sr.step_order,
                    "status": sr.status,
                    "attempts": sr.attempts,
                    "started_at": sr.started_at.isoformat() if sr.started_at else None,
                    "completed_at": sr.completed_at.isoformat() if sr.completed_at else None,
                    "output_summary": (sr.output_json[:200] + "...") if sr.output_json and len(sr.output_json) > 200 else sr.output_json,
                    "error_message": sr.error_message,
                }
                for sr in step_runs
            ],
        }

    @staticmethod
    def list_runs(
        db: Session,
        company_id: str,
        workflow_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
    ) -> List[WorkflowRun]:
        """List workflow runs for a company."""
        q = db.query(WorkflowRun).filter(WorkflowRun.company_id == company_id)
        if workflow_id:
            q = q.filter(WorkflowRun.workflow_id == workflow_id)
        if status:
            q = q.filter(WorkflowRun.status == status)
        return q.order_by(WorkflowRun.created_at.desc()).limit(limit).all()

    @staticmethod
    def get_workflow_summary(db: Session, company_id: str) -> Dict[str, Any]:
        """Dashboard summary of workflow metrics."""
        total_workflows = (
            db.query(func.count(WorkflowDefinition.id))
            .filter(WorkflowDefinition.company_id == company_id)
            .scalar() or 0
        )
        active_workflows = (
            db.query(func.count(WorkflowDefinition.id))
            .filter(WorkflowDefinition.company_id == company_id, WorkflowDefinition.is_active == True)
            .scalar() or 0
        )
        running_runs = (
            db.query(func.count(WorkflowRun.id))
            .filter(WorkflowRun.company_id == company_id, WorkflowRun.status.in_(["RUNNING", "PENDING"]))
            .scalar() or 0
        )
        waiting_approval = (
            db.query(func.count(WorkflowRun.id))
            .filter(WorkflowRun.company_id == company_id, WorkflowRun.status == "WAITING_APPROVAL")
            .scalar() or 0
        )
        failed_runs_today = (
            db.query(func.count(WorkflowRun.id))
            .filter(
                WorkflowRun.company_id == company_id,
                WorkflowRun.status == "FAILED",
                WorkflowRun.created_at >= datetime.now(timezone.utc).replace(
                    hour=0, minute=0, second=0, microsecond=0
                ).replace(tzinfo=None),
            )
            .scalar() or 0
        )
        completed_today = (
            db.query(func.count(WorkflowRun.id))
            .filter(
                WorkflowRun.company_id == company_id,
                WorkflowRun.status == "COMPLETED",
                WorkflowRun.created_at >= datetime.now(timezone.utc).replace(
                    hour=0, minute=0, second=0, microsecond=0
                ).replace(tzinfo=None),
            )
            .scalar() or 0
        )
        scheduled_jobs = (
            db.query(func.count(ScheduledJob.id))
            .filter(ScheduledJob.company_id == company_id, ScheduledJob.is_enabled == True)
            .scalar() or 0
        )

        return {
            "total_workflows": total_workflows,
            "active_workflows": active_workflows,
            "running_runs": running_runs,
            "waiting_approval": waiting_approval,
            "failed_today": failed_runs_today,
            "completed_today": completed_today,
            "scheduled_jobs": scheduled_jobs,
        }

    # -----------------------------------------------------------------------
    # Scheduled Jobs
    # -----------------------------------------------------------------------

    @staticmethod
    def create_scheduled_job(
        db: Session,
        company_id: str,
        workflow_id: str,
        user_id: str,
        name: str,
        cron_expression: str,
        description: str = "",
        max_retries: int = 1,
        timeout_seconds: int = 1800,
    ) -> ScheduledJob:
        """Create a scheduled job for a workflow."""
        workflow = db.query(WorkflowDefinition).filter(
            WorkflowDefinition.id == workflow_id,
            WorkflowDefinition.company_id == company_id,
            WorkflowDefinition.is_active == True,
        ).first()
        if not workflow:
            raise ValueError(f"Active workflow '{workflow_id}' not found.")

        # Basic cron validation (5 fields)
        parts = cron_expression.strip().split()
        if len(parts) != 5:
            raise ValueError(f"Invalid cron expression: must have 5 fields, got {len(parts)}")

        job = ScheduledJob(
            id=str(uuid.uuid4()),
            company_id=company_id,
            workflow_id=workflow_id,
            name=name,
            description=description,
            cron_expression=cron_expression,
            is_enabled=True,
            max_retries=max_retries,
            timeout_seconds=timeout_seconds,
            created_by=user_id,
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def list_scheduled_jobs(db: Session, company_id: str) -> List[ScheduledJob]:
        """List all scheduled jobs for a company."""
        return (
            db.query(ScheduledJob)
            .filter(ScheduledJob.company_id == company_id)
            .order_by(ScheduledJob.created_at.desc())
            .all()
        )

    @staticmethod
    def update_scheduled_job(
        db: Session, job_id: str, company_id: str, is_enabled: Optional[bool] = None, cron_expression: Optional[str] = None
    ) -> ScheduledJob:
        """Update a scheduled job."""
        job = db.query(ScheduledJob).filter(ScheduledJob.id == job_id, ScheduledJob.company_id == company_id).first()
        if not job:
            raise ValueError(f"Scheduled job '{job_id}' not found.")
        if is_enabled is not None:
            job.is_enabled = is_enabled
        if cron_expression is not None:
            parts = cron_expression.strip().split()
            if len(parts) != 5:
                raise ValueError(f"Invalid cron expression: must have 5 fields")
            job.cron_expression = cron_expression
        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def delete_scheduled_job(db: Session, job_id: str, company_id: str) -> bool:
        """Delete a scheduled job."""
        job = db.query(ScheduledJob).filter(ScheduledJob.id == job_id, ScheduledJob.company_id == company_id).first()
        if not job:
            raise ValueError(f"Scheduled job '{job_id}' not found.")
        db.delete(job)
        db.commit()
        return True

    # -----------------------------------------------------------------------
    # Internal Helpers
    # -----------------------------------------------------------------------

    @staticmethod
    def _execute_step(
        db: Session,
        step_run: WorkflowStepRun,
        step_def: WorkflowStep,
        context: AIExecutionContext,
        run: WorkflowRun,
    ) -> None:
        """Execute a single workflow step through the validated tool layer."""
        # Idempotency: skip if already completed
        if step_run.status == "COMPLETED":
            return

        step_run.status = "RUNNING"
        step_run.started_at = datetime.now(timezone.utc)
        step_run.attempts = (step_run.attempts or 0) + 1
        db.commit()

        # Resolve parameters
        params = {}
        if step_def.params_template_json:
            params = json.loads(step_def.params_template_json)

        # For aggregate/report steps, collect previous step outputs
        if step_def.tool_name in ("aggregate_results", "compile_report"):
            previous_outputs = {}
            deps = json.loads(step_def.depends_on_json) if step_def.depends_on_json else []
            for dep_id in deps:
                dep_sr = db.query(WorkflowStepRun).filter(
                    WorkflowStepRun.run_id == run.id,
                    WorkflowStepRun.step_id == dep_id,
                ).first()
                if dep_sr and dep_sr.output_json:
                    previous_outputs[dep_id] = json.loads(dep_sr.output_json)

            step_run.input_json = json.dumps({"aggregated_inputs": previous_outputs})
            step_run.output_json = json.dumps({
                "status": "AGGREGATED",
                "source_steps": len(previous_outputs),
                "summary": f"Aggregated results from {len(previous_outputs)} steps",
                "data": previous_outputs,
            })
            step_run.status = "COMPLETED"
            step_run.completed_at = datetime.now(timezone.utc)
            run.completed_steps = (run.completed_steps or 0) + 1
            db.commit()
            return

        # Check tool level for approval requirement
        tool_level = ToolPolicy.get_level(step_def.tool_name)
        if tool_level == ExecutionLevel.LEVEL_B and not context.allow_approved_level_b:
            # Create approval request and raise
            execution = ExecutionService.prepare_execution(
                db=db,
                context=context,
                agent_id=step_def.agent_id,
                instruction=f"Workflow step: {step_def.name} (tool: {step_def.tool_name})",
                bypass_config_check=True,
            )
            step_run.agent_execution_id = execution.id
            approval = ApprovalService.create_approval_request(
                db=db,
                company_id=context.company_id,
                execution_id=execution.id,
                requesting_agent_id=step_def.agent_id,
                requesting_user_id=context.user.id,
                action_type=step_def.tool_name,
                action_description=f"Workflow automated step: {step_def.name}",
                payload=params,
                risk_level="HIGH",
            )
            step_run.approval_id = approval.id
            db.commit()
            raise AIApprovalRequiredException(step_def.tool_name, approval.id)

        # Execute tool through the validated registry
        step_run.input_json = json.dumps(params)
        tool_fn = TOOL_REGISTRY.get(step_def.tool_name)
        if not tool_fn:
            raise ValueError(f"Tool '{step_def.tool_name}' not found in registry.")

        result = execute_tool(tool_name=step_def.tool_name, args=params, context=context)

        step_run.output_json = json.dumps(result) if isinstance(result, dict) else json.dumps({"result": str(result)})
        step_run.status = "COMPLETED"
        step_run.completed_at = datetime.now(timezone.utc)
        run.completed_steps = (run.completed_steps or 0) + 1
        db.commit()

    @staticmethod
    def _handle_step_failure(
        db: Session,
        step_run: WorkflowStepRun,
        step_def: WorkflowStep,
        run: WorkflowRun,
        error_msg: str,
    ) -> None:
        """Handle step failure with bounded exponential backoff retry."""
        step_run.error_message = error_msg[:1000]  # Truncate long errors

        if step_run.attempts < step_run.max_attempts:
            # Schedule retry with exponential backoff
            delay = step_def.retry_delay_seconds * (2 ** (step_run.attempts - 1))
            delay = min(delay, 300)  # Cap at 5 minutes
            step_run.status = "PENDING"  # Will be re-picked in next iteration
            logger.warning(
                f"Step '{step_def.name}' failed (attempt {step_run.attempts}/{step_run.max_attempts}). "
                f"Retrying after {delay}s. Error: {error_msg[:200]}"
            )
        else:
            step_run.status = "FAILED"
            step_run.completed_at = datetime.now(timezone.utc)
            logger.error(
                f"Step '{step_def.name}' permanently failed after {step_run.attempts} attempts: {error_msg[:200]}"
            )

        db.commit()

    @staticmethod
    def _find_ready_steps(
        step_runs: List[WorkflowStepRun],
        step_defs: Dict[str, WorkflowStep],
        step_run_by_step_id: Dict[str, WorkflowStepRun],
    ) -> List[WorkflowStepRun]:
        """Find steps whose dependencies are all completed and that are still pending."""
        ready = []
        for sr in step_runs:
            if sr.status != "PENDING":
                continue

            step_def = step_defs.get(sr.step_id)
            if not step_def:
                continue

            # Check dependencies
            deps_met = True
            if step_def.depends_on_json:
                deps = json.loads(step_def.depends_on_json)
                for dep_id in deps:
                    dep_sr = step_run_by_step_id.get(dep_id)
                    if not dep_sr or dep_sr.status != "COMPLETED":
                        deps_met = False
                        break

            if deps_met:
                ready.append(sr)

        return ready

    @staticmethod
    def _validate_no_cycles(steps: List[WorkflowStep]) -> None:
        """Validate no circular dependencies exist in the step graph."""
        # Build adjacency list
        graph: Dict[str, List[str]] = {s.id: [] for s in steps}
        for step in steps:
            if step.depends_on_json:
                deps = json.loads(step.depends_on_json)
                for dep_id in deps:
                    if dep_id in graph:
                        graph[dep_id].append(step.id)

        # Topological sort via DFS
        visited: Dict[str, int] = {}  # 0=unvisited, 1=in-progress, 2=done
        for s_id in graph:
            visited[s_id] = 0

        def dfs(node: str) -> bool:
            if visited[node] == 1:
                return True  # Cycle detected
            if visited[node] == 2:
                return False
            visited[node] = 1
            for neighbor in graph.get(node, []):
                if dfs(neighbor):
                    return True
            visited[node] = 2
            return False

        for s_id in graph:
            if dfs(s_id):
                raise ValueError(
                    f"Circular dependency detected in workflow steps. "
                    f"Check depends_on relationships."
                )
