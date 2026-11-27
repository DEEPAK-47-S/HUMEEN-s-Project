import uuid
import time
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.models.ai import AIAgentExecution, AIToolExecution, AIAgentEvent
from app.ai.config import ai_config
from app.ai.registry import agent_registry
from app.ai.schemas.agent import AgentStatus
from app.ai.context import AIExecutionContext
from app.ai.services.budget_service import BudgetService
from app.ai.services.usage_service import UsageService
from app.ai.exceptions import (
    AINotConfiguredException,
    AIDisabledException,
    AIAgentNotReadyException,
    AIPermissionDeniedException
)


class ExecutionService:
    """
    Core agent execution service.
    Validates configuration, checks budget limits, checks agent readiness,
    and manages execution records and tracing.
    """
    @staticmethod
    def prepare_execution(
        db: Session,
        context: AIExecutionContext,
        agent_id: str,
        instruction: str
    ) -> AIAgentExecution:
        # 1. Check subsystem toggle
        if not ai_config.OPENAI_ENABLED:
            raise AIDisabledException()

        # 2. Check API key configuration
        if not ai_config.is_configured():
            raise AINotConfiguredException()

        # 3. Check Budget Cap
        BudgetService.check_budget_or_raise(db, context.company_id)

        # 4. Check Agent Readiness in Registry
        agent_meta = agent_registry.get(agent_id)
        if not agent_meta:
            raise AIAgentNotReadyException(agent_id, f"Agent '{agent_id}' does not exist in registry")

        if agent_meta.agent_status != AgentStatus.ACTIVE:
            raise AIAgentNotReadyException(
                agent_id,
                f"Agent '{agent_meta.display_name}' has status '{agent_meta.agent_status.value}' and cannot execute operations in Stage B."
            )

        # 5. Create Execution Record
        execution = AIAgentExecution(
            id=str(uuid.uuid4()),
            conversation_id=context.conversation_id,
            user_id=context.user.id,
            agent_id=agent_id,
            status="RUNNING",
            instruction=instruction,
            started_at=datetime.now(timezone.utc)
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
        limit: int = 50
    ) -> List[AIAgentExecution]:
        q = db.query(AIAgentExecution).order_by(AIAgentExecution.started_at.desc())
        if agent_id:
            q = q.filter(AIAgentExecution.agent_id == agent_id)
        return q.limit(limit).all()
