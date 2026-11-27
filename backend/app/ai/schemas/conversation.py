from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal


class ConversationCreate(BaseModel):
    title: Optional[str] = "New Founder Session"
    agent_id: Optional[str] = "founder_orchestrator"
    branch_id: Optional[str] = None


class MessageCreate(BaseModel):
    role: str = "user"
    content: str
    agent_id: Optional[str] = None


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    agent_id: Optional[str] = None
    model: Optional[str] = None
    tokens_input: int = 0
    tokens_output: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    user_id: str
    title: str
    status: str
    agent_id: str
    total_messages: int = 0
    total_tokens: int = 0
    estimated_cost: Decimal = Decimal("0.0000")
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
