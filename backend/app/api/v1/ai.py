from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, status, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, require_roles, get_user_roles
from app.models.identity import User
from app.models.core import Company
from app.ai.config import ai_config
from app.ai.registry import agent_registry
from app.ai.policies import FOUNDER_ROLES, AgentRolePolicy
from app.ai.exceptions import AIException
from app.ai.schemas.agent import AgentRegistryResponse
from app.ai.schemas.conversation import (
    ConversationCreate, ConversationResponse, MessageResponse
)
from app.ai.schemas.execution import ExecutionResponse
from app.ai.schemas.usage import BudgetStatusResponse
from app.ai.schemas.approval import ApprovalResponse, ApprovalAction
from app.ai.services.conversation_service import ConversationService
from app.ai.services.budget_service import BudgetService
from app.ai.services.execution_service import ExecutionService
from app.ai.services.approval_service import ApprovalService
from app.ai.runner import AIRunner
from app.ai.context import AIExecutionContext

router = APIRouter()
FOUNDER_ROLE_LIST = list(FOUNDER_ROLES)


class AIChatRequest(BaseModel):
    agent_id: str = Field(..., description="Target specialist or orchestrator ID")
    message: str = Field(..., min_length=1, max_length=2000, description="User instruction or prompt")
    conversation_id: Optional[str] = Field(None, description="Optional existing conversation ID")


class AIChatResponse(BaseModel):
    status: str
    conversation_id: str
    execution_id: Optional[str] = None
    approval_id: Optional[str] = None
    agent_id: str
    model: Optional[str] = None
    response: str
    tool_calls: List[Dict[str, Any]] = []
    tokens_input: int = 0
    tokens_output: int = 0
    duration_ms: Optional[int] = None


def _get_default_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id


# ---------------- HEALTH & CONFIGURATION ----------------
@router.get("/health", tags=["AI Foundation"])
def get_ai_health():
    """Returns server-side AI configuration readiness without exposing credentials."""
    return {
        "status": ai_config.get_health_status(),
        "is_enabled": ai_config.OPENAI_ENABLED,
        "is_configured": ai_config.is_configured(),
        "default_model": ai_config.OPENAI_DEFAULT_MODEL,
        "reasoning_model": ai_config.OPENAI_REASONING_MODEL,
        "realtime_voice_enabled": ai_config.OPENAI_REALTIME_ENABLED,
        "daily_budget_usd": float(ai_config.OPENAI_DAILY_BUDGET),
        "monthly_budget_usd": float(ai_config.OPENAI_MONTHLY_BUDGET),
    }


# ---------------- AGENT REGISTRY ----------------
@router.get("/agents", response_model=AgentRegistryResponse, tags=["AI Foundation"])
def list_registered_agents(
    current_user: User = Depends(require_roles(FOUNDER_ROLE_LIST)),
):
    all_agents = agent_registry.list_all()
    active_count = len(agent_registry.list_active())
    return AgentRegistryResponse(
        total_agents=len(all_agents),
        active_agents=active_count,
        agents=all_agents,
    )


# ---------------- USAGE & BUDGET ----------------
@router.get("/usage", response_model=BudgetStatusResponse, tags=["AI Foundation"])
def get_ai_usage_and_budget(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLE_LIST)),
):
    comp_id = _get_default_company_id(db)
    return BudgetService.get_budget_status(db, comp_id)


# ---------------- CONVERSATIONS ----------------
@router.get("/conversations", response_model=List[ConversationResponse], tags=["AI Foundation"])
def list_conversations(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLE_LIST)),
):
    comp_id = _get_default_company_id(db)
    return ConversationService.list_conversations(db, current_user.id, company_id=comp_id, limit=limit)


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED, tags=["AI Foundation"])
def create_conversation(
    payload: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLE_LIST)),
):
    comp_id = _get_default_company_id(db)
    return ConversationService.create_conversation(db, current_user, comp_id, payload)


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse, tags=["AI Foundation"])
def get_conversation_details(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLE_LIST)),
):
    comp_id = _get_default_company_id(db)
    return ConversationService.get_conversation(db, conversation_id, current_user.id, company_id=comp_id)


@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse], tags=["AI Foundation"])
def get_conversation_messages(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLE_LIST)),
):
    comp_id = _get_default_company_id(db)
    return ConversationService.get_messages(db, conversation_id, current_user.id, company_id=comp_id)


# ---------------- EXECUTIONS ----------------
@router.get("/executions", response_model=List[ExecutionResponse], tags=["AI Foundation"])
def list_executions(
    agent_id: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLE_LIST)),
):
    comp_id = _get_default_company_id(db)
    return ExecutionService.list_executions(db, comp_id, agent_id=agent_id, limit=limit)


# ---------------- APPROVALS ----------------
@router.get("/approvals", response_model=List[ApprovalResponse], tags=["AI Foundation"])
def list_pending_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLE_LIST)),
):
    comp_id = _get_default_company_id(db)
    return ApprovalService.list_pending_approvals(db, comp_id)


@router.post("/approvals/{approval_id}/action", response_model=ApprovalResponse, tags=["AI Foundation"])
def action_approval(
    approval_id: str,
    payload: ApprovalAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLE_LIST)),
):
    comp_id = _get_default_company_id(db)
    return ApprovalService.action_approval(db, approval_id, current_user.id, payload, company_id=comp_id)


# ---------------- MULTI-AGENT EXECUTION & CHAT ----------------
@router.post("/chat", response_model=AIChatResponse, tags=["AI Agents"])
def execute_agent_chat(
    payload: AIChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Authenticated multi-agent chat endpoint with strict server-side RBAC,
    company/branch isolation, OpenAI Responses execution, and Level B approval gating.
    """
    comp_id = _get_default_company_id(db)
    roles = get_user_roles(current_user, db)
    is_founder = bool(set(roles) & FOUNDER_ROLES)
    branch_scope = None if is_founder else current_user.default_branch_id

    if not AgentRolePolicy.is_role_authorized(payload.agent_id, roles):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access Denied: Your roles {roles} are not authorized to invoke agent '{payload.agent_id}'.",
        )

    context = AIExecutionContext(
        user=current_user,
        company_id=comp_id,
        branch_scope=branch_scope,
        is_founder=is_founder,
        user_roles=roles,
        conversation_id=payload.conversation_id,
        db=db,
    )

    try:
        result = AIRunner.execute_agent(
            db=db,
            context=context,
            agent_id=payload.agent_id,
            message=payload.message,
        )
        return AIChatResponse(**result)
    except AIException as ex:
        raise HTTPException(status_code=ex.status_code, detail=ex.message)
    except Exception as ex:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(ex))
