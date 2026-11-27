import uuid
from typing import Optional, List
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.models.ai import AIAgentExecution, AIConversation
from app.ai.config import ai_config
from app.ai.registry import agent_registry
from app.ai.schemas.agent import AgentStatus
from app.ai.context import AIExecutionContext
from app.ai.guardrails import AIGuardrails
from app.ai.services.budget_service import BudgetService
from app.ai.exceptions import (
    AINotConfiguredException,
    AIDisabledException,
    AIAgentNotReadyException,
)


class ExecutionService:
    """
    Core agent execution service.
    Validates configuration, RBAC, budget limits, and agent readiness,
    and enforces tenant-scoped execution history queries.
    """

    @staticmethod
    def prepare_execution(
        db: Session,
        context: AIExecutionContext,
        agent_id: str,
        instruction: str,
        bypass_config_check: bool = False,
    ) -> AIAgentExecution:
        # 1. Check subsystem toggle
        if not ai_config.OPENAI_ENABLED and not bypass_config_check:
            raise AIDisabledException()

        # 2. Check API key configuration
        if not ai_config.is_configured() and not bypass_config_check:
            raise AINotConfiguredException()

        # 3. Role-based Agent Access Check
        AIGuardrails.validate_agent_access(context, agent_id)

        # 4. Check Budget Cap
        BudgetService.check_budget_or_raise(db, context.company_id)

        # 5. Check Agent Readiness in Registry
        agent_meta = agent_registry.get(agent_id)
        if not agent_meta:
            raise AIAgentNotReadyException(agent_id, f"Agent '{agent_id}' does not exist in registry.")

        if not bypass_config_check and agent_meta.agent_status != AgentStatus.ACTIVE:
            raise AIAgentNotReadyException(
                agent_id,
                f"Agent '{agent_meta.display_name}' has status '{agent_meta.agent_status.value}' and cannot execute."
            )

        # 6. Create Execution Record
        execution = AIAgentExecution(
            id=str(uuid.uuid4()),
            conversation_id=context.conversation_id,
            user_id=context.user.id,
            agent_id=agent_id,
            parent_execution_id=context.parent_execution_id,
            status="RUNNING",
            instruction=instruction,
            started_at=datetime.now(timezone.utc),
        )
        db.add(execution)
        db.commit()
        db.refresh(execution)
        return execution

    @staticmethod
    def list_executions(
        db: Session,
        company_id: str,
        agent_id: Optional[str] = None,
        user_id: Optional[str] = None,
        branch_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[AIAgentExecution]:
        """List AI executions strictly isolated by company (and user/branch when scoped)."""
        q = (
            db.query(AIAgentExecution)
            .join(AIConversation, AIAgentExecution.conversation_id == AIConversation.id)
            .filter(AIConversation.company_id == company_id)
            .order_by(AIAgentExecution.started_at.desc())
        )
        if branch_id:
            q = q.filter(AIConversation.branch_id == branch_id)
        if user_id:
            q = q.filter(AIAgentExecution.user_id == user_id)
        if agent_id:
            q = q.filter(AIAgentExecution.agent_id == agent_id)
        return q.limit(limit).all()
