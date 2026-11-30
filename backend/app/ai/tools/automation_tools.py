import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from app.ai.context import AIExecutionContext
from app.models.workflow import WorkflowDefinition, WorkflowRun

logger = logging.getLogger("humeen.ai.tools.automation")


def get_scheduled_workflows(
    context: AIExecutionContext,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Lists automated workflow definitions and their scheduled triggers.
    Level A - Read tool.
    """
    db: Session = context.db
    if not db:
        return {"total_workflows": 0, "workflows": []}

    query = db.query(WorkflowDefinition).filter(WorkflowDefinition.company_id == context.company_id)
    if status:
        query = query.filter(WorkflowDefinition.status == status)

    workflows = query.all()
    return {
        "company_id": context.company_id,
        "total_workflows": len(workflows),
        "workflows": [
            {
                "id": w.id,
                "name": w.name,
                "status": w.status,
                "trigger_type": w.trigger_type,
                "total_runs": w.total_runs,
                "success_rate": float(w.success_rate or 0),
                "last_run_at": str(w.last_run_at) if w.last_run_at else None,
            }
            for w in workflows
        ],
    }


def trigger_automation_digest(
    context: AIExecutionContext,
    branch_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Triggers an automated operational rollup digest across active departments.
    Level A - Safe operational tool.
    """
    from app.ai.orchestrator import FounderOrchestrator
    summary = FounderOrchestrator.generate_executive_summary(context, branch_id=branch_id)
    return {
        "status": "DIGEST_GENERATED",
        "digest_title": "Automated HUMEEN OS Daily Executive Digest",
        "metrics": summary,
        "automation_channel": "EXECUTIVE_NOTIFICATION",
    }
