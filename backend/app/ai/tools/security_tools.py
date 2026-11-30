import logging
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.ai.context import AIExecutionContext
from app.models.identity import User, AuditLog
from app.models.ai import AIApproval, AIAgentExecution, AIToolExecution, AIAgentEvent
from app.ai.policies import AgentRolePolicy, ToolPolicy

logger = logging.getLogger("humeen.ai.tools.security")


def get_security_posture(
    context: AIExecutionContext,
) -> Dict[str, Any]:
    """
    Retrieves company security posture: user counts, active sessions,
    pending Level B dual-custody governance approvals, and enforcement mode.
    Level A - Read tool.
    """
    db: Session = context.db
    if not db:
        return {"status": "MOCK_MODE", "enforcement": "STRICT"}

    total_users = db.query(User).filter(User.company_id == context.company_id).count()
    active_users = db.query(User).filter(User.company_id == context.company_id, User.is_active == True).count()
    pending_approvals = (
        db.query(AIApproval)
        .filter(AIApproval.company_id == context.company_id, AIApproval.status == "PENDING")
        .count()
    )

    return {
        "company_id": context.company_id,
        "security_policy": "DUAL_CUSTODY_LEVEL_B_ENFORCED",
        "total_users": total_users,
        "active_users": active_users,
        "pending_level_b_approvals": pending_approvals,
        "rbac_isolation": "COMPANY_AND_BRANCH_SCOPED",
        "audit_logging_active": True,
    }


def get_role_permissions(
    context: AIExecutionContext,
    role_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Retrieves the role permission matrix and allowed agent authorizations.
    Level A - Read tool.
    """
    allowed_roles_dict = {
        agent_id: list(roles)
        for agent_id, roles in AgentRolePolicy.AGENT_ALLOWED_ROLES.items()
    }
    level_b_count = len(ToolPolicy.LEVEL_B_TOOLS)
    level_a_count = len(ToolPolicy.LEVEL_A_TOOLS)

    return {
        "scope": "System Wide",
        "requested_role": role_name or "ALL",
        "agent_role_authorizations": allowed_roles_dict,
        "tool_governance": {
            "level_a_automatic_tools_count": level_a_count,
            "level_b_approval_required_tools_count": level_b_count,
            "level_c_blocked_tools": list(ToolPolicy.LEVEL_C_TOOLS),
        },
    }


def get_audit_logs(
    context: AIExecutionContext,
    entity_type: Optional[str] = None,
    limit: int = 20,
) -> Dict[str, Any]:
    """
    Queries real company audit logs for compliance inspection and event traceability.
    Level A - Read tool.
    """
    db: Session = context.db
    if not db:
        return {"count": 0, "logs": []}

    query = db.query(AuditLog)
    if entity_type:
        query = query.filter(func.lower(AuditLog.entity_type) == entity_type.lower())

    logs = query.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return {
        "count": len(logs),
        "audit_logs": [
            {
                "id": log.id,
                "user_id": log.user_id,
                "action": log.action,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "details": log.details,
                "created_at": str(log.created_at),
            }
            for log in logs
        ],
    }


def inspect_execution_trace(
    context: AIExecutionContext,
    execution_id: str,
) -> Dict[str, Any]:
    """
    Deep-inspects an AI agent execution, its sub-tool invocations, and audit events.
    Level A - Read tool.
    """
    db: Session = context.db
    if not db:
        return {"execution_id": execution_id, "found": False}

    exec_record = db.query(AIAgentExecution).filter(AIAgentExecution.id == execution_id).first()
    if not exec_record:
        return {"execution_id": execution_id, "found": False, "error": "Execution not found"}

    tool_execs = db.query(AIToolExecution).filter(AIToolExecution.execution_id == execution_id).all()
    events = db.query(AIAgentEvent).filter(AIAgentEvent.execution_id == execution_id).all()

    return {
        "execution_id": exec_record.id,
        "agent_id": exec_record.agent_id,
        "status": exec_record.status,
        "instruction": exec_record.instruction,
        "output": exec_record.output,
        "duration_ms": exec_record.duration_ms,
        "tool_executions": [
            {
                "tool_name": te.tool_name,
                "status": te.status,
                "execution_policy": te.execution_policy,
                "duration_ms": te.duration_ms,
            }
            for te in tool_execs
        ],
        "events_count": len(events),
    }
