from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, require_roles, get_user_roles
from app.models.identity import User
from app.models.core import Company
from app.ai.config import ai_config
from app.ai.registry import agent_registry
from app.ai.schemas.agent import AgentRegistryResponse, AgentMetadata
from app.ai.schemas.conversation import (
    ConversationCreate, ConversationResponse, MessageCreate, MessageResponse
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
from pydantic import BaseModel, Field

router = APIRouter()
FOUNDER_ROLES = ["Founder", "Super Admin"]


class AIChatRequest(BaseModel):
    agent_id: str = Field(..., description="Target specialist or orchestrator ID")
    message: str = Field(..., min_length=1, max_length=2000, description="User instruction or prompt")
    conversation_id: Optional[str] = Field(None, description="Optional existing conversation ID")


class AIChatResponse(BaseModel):
    status: str
    conversation_id: str
    execution_id: Optional[str] = None
    agent_id: str
    response: str
    tool_calls: List[Dict[str, Any]] = []
    duration_ms: Optional[int] = None


def _get_default_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id


# ---------------- HEALTH & CONFIGURATION ----------------
@router.get("/health", tags=["AI Foundation"])
def get_ai_health():
    """
    Returns AI subsystem status:
    - AI_DISABLED: If OPENAI_ENABLED is false
    - AI_NOT_CONFIGURED: If OPENAI_API_KEY is missing/empty
    - AI_CONFIGURED_PENDING_ACTIVATION: Configured but awaiting specialist deployment (Stage B)
    - AI_READY: Fully active in production
    """
    status_str = ai_config.get_health_status()
    return {
        "status": status_str,
        "is_enabled": ai_config.OPENAI_ENABLED,
        "is_configured": ai_config.is_configured(),
        "default_model": ai_config.OPENAI_DEFAULT_MODEL,
        "reasoning_model": ai_config.OPENAI_REASONING_MODEL,
        "realtime_voice_enabled": ai_config.OPENAI_REALTIME_ENABLED,
        "daily_budget_usd": float(ai_config.OPENAI_DAILY_BUDGET),
        "monthly_budget_usd": float(ai_config.OPENAI_MONTHLY_BUDGET)
    }


# ---------------- AGENT REGISTRY ----------------
@router.get("/agents", response_model=AgentRegistryResponse, tags=["AI Foundation"])
def list_registered_agents(
    current_user: User = Depends(require_roles(FOUNDER_ROLES))
):
    all_agents = agent_registry.list_all()
    active_count = len(agent_registry.list_active())
    return AgentRegistryResponse(
        total_agents=len(all_agents),
        active_agents=active_count,
        agents=all_agents
    )


# ---------------- USAGE & BUDGET ----------------
@router.get("/usage", response_model=BudgetStatusResponse, tags=["AI Foundation"])
def get_ai_usage_and_budget(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLES))
):
    comp_id = _get_default_company_id(db)
    return BudgetService.get_budget_status(db, comp_id)


# ---------------- CONVERSATIONS ----------------
@router.get("/conversations", response_model=List[ConversationResponse], tags=["AI Foundation"])
def list_conversations(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLES))
):
    return ConversationService.list_conversations(db, current_user.id, limit=limit)


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED, tags=["AI Foundation"])
def create_conversation(
    payload: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLES))
):
    comp_id = _get_default_company_id(db)
    return ConversationService.create_conversation(db, current_user, comp_id, payload)


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse, tags=["AI Foundation"])
def get_conversation_details(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLES))
):
    return ConversationService.get_conversation(db, conversation_id, current_user.id)


@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse], tags=["AI Foundation"])
def get_conversation_messages(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLES))
):
    return ConversationService.get_messages(db, conversation_id, current_user.id)


# ---------------- EXECUTIONS ----------------
@router.get("/executions", response_model=List[ExecutionResponse], tags=["AI Foundation"])
def list_executions(
    agent_id: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLES))
):
    comp_id = _get_default_company_id(db)
    return ExecutionService.list_executions(db, comp_id, agent_id=agent_id, limit=limit)


# ---------------- APPROVALS ----------------
@router.get("/approvals", response_model=List[ApprovalResponse], tags=["AI Foundation"])
def list_pending_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLES))
):
    comp_id = _get_default_company_id(db)
    return ApprovalService.list_pending_approvals(db, comp_id)


@router.post("/approvals/{approval_id}/action", response_model=ApprovalResponse, tags=["AI Foundation"])
def action_approval(
    approval_id: str,
    payload: ApprovalAction,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(FOUNDER_ROLES))
):
    return ApprovalService.action_approval(db, approval_id, current_user.id, payload)


# ---------------- MULTI-AGENT EXECUTION & CHAT ----------------
@router.post("/chat", response_model=AIChatResponse, tags=["AI Agents"])
def execute_agent_chat(
    payload: AIChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Primary endpoint for conversing with Humeen OS AI agents:
    - Founder Orchestrator (Executive only)
    - HR Specialist Agent (Workforce, attendance, leaves, recruitment, appraisals)
    - CRM Specialist Agent (Leads, deals, 8-stage pipeline, clients)
    - Project Specialist Agent (Projects, tasks, overdue tickets, team workload, DWR)
    """
    comp_id = _get_default_company_id(db)
    roles = get_user_roles(current_user, db)
    is_founder = any(r in FOUNDER_ROLES for r in roles)
    branch_scope = None if is_founder else current_user.default_branch_id

    # If user is not founder, ensure they don't request Founder Orchestrator
    if payload.agent_id == "founder_orchestrator" and not is_founder:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: Only Executive Founders can invoke the Founder Orchestrator."
        )

    context = AIExecutionContext(
        user=current_user,
        company_id=comp_id,
        branch_scope=branch_scope,
        is_founder=is_founder,
        conversation_id=payload.conversation_id,
        db=db
    )

    try:
        result = AIRunner.execute_agent(
            db=db,
            context=context,
            agent_id=payload.agent_id,
            message=payload.message
        )
        return AIChatResponse(**result)
    except Exception as ex:
        logger_msg = str(ex)
        if "403" in logger_msg or "PermissionDenied" in type(ex).__name__:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=logger_msg)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=logger_msg)

