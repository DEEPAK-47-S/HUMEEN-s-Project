import uuid
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import (
    Column, String, Text, DateTime, Boolean, Integer, Numeric,
    ForeignKey, Index
)
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now


class AIConversation(Base):
    __tablename__ = "ai_conversations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    title = Column(String(200), nullable=False, default="New Conversation")
    status = Column(String(30), nullable=False, default="Active")  # Active, Archived, Closed
    agent_id = Column(String(50), nullable=False, default="founder_orchestrator")
    
    total_messages = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    estimated_cost = Column(Numeric(10, 4), default=Decimal("0.0000"))
    
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    messages = relationship("AIMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="AIMessage.created_at")
    executions = relationship("AIAgentExecution", back_populates="conversation", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_ai_conversations_user_created", "user_id", "created_at"),
    )


class AIMessage(Base):
    __tablename__ = "ai_messages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(String(36), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    role = Column(String(20), nullable=False)  # system, user, assistant, tool
    content = Column(Text, nullable=False)
    agent_id = Column(String(50), nullable=True)  # Name/ID of specialist agent that authored message
    
    # Metadata and tool call details
    tool_calls_json = Column(Text, nullable=True)  # Serialized tool call invocations
    tool_call_id = Column(String(100), nullable=True)  # If this message is a tool response
    model = Column(String(50), nullable=True)
    tokens_input = Column(Integer, default=0)
    tokens_output = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=utc_now, nullable=False)

    conversation = relationship("AIConversation", back_populates="messages")

    __table_args__ = (
        Index("ix_ai_messages_conv_created", "conversation_id", "created_at"),
    )


class AIAgentExecution(Base):
    __tablename__ = "ai_agent_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    conversation_id = Column(String(36), ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    agent_id = Column(String(50), nullable=False, index=True)
    parent_execution_id = Column(String(36), ForeignKey("ai_agent_executions.id", ondelete="SET NULL"), nullable=True)
    
    status = Column(String(30), nullable=False, default="PENDING")  # PENDING, RUNNING, COMPLETED, FAILED, CANCELLED, WAITING_APPROVAL
    instruction = Column(Text, nullable=False)
    output = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    
    turns_count = Column(Integer, default=0)
    tool_calls_count = Column(Integer, default=0)
    
    tokens_input = Column(Integer, default=0)
    tokens_output = Column(Integer, default=0)
    duration_ms = Column(Integer, default=0)
    estimated_cost = Column(Numeric(10, 4), nullable=True, default=None)
    
    started_at = Column(DateTime, default=utc_now, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    conversation = relationship("AIConversation", back_populates="executions")
    tool_executions = relationship("AIToolExecution", back_populates="agent_execution", cascade="all, delete-orphan")
    events = relationship("AIAgentEvent", back_populates="agent_execution", cascade="all, delete-orphan")


class AIToolExecution(Base):
    __tablename__ = "ai_tool_executions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    execution_id = Column(String(36), ForeignKey("ai_agent_executions.id", ondelete="CASCADE"), nullable=False, index=True)
    
    agent_id = Column(String(50), nullable=False)
    tool_name = Column(String(100), nullable=False, index=True)
    
    input_args_json = Column(Text, nullable=True)
    output_result_json = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    
    status = Column(String(30), nullable=False, default="SUCCESS")  # SUCCESS, FAILED, PERMISSION_DENIED, BLOCKED
    execution_policy = Column(String(20), default="LEVEL_A")  # LEVEL_A (Auto), LEVEL_B (Approved)
    
    duration_ms = Column(Integer, default=0)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    agent_execution = relationship("AIAgentExecution", back_populates="tool_executions")


class AIUsageRecord(Base):
    __tablename__ = "ai_usage_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    conversation_id = Column(String(36), nullable=True)
    execution_id = Column(String(36), nullable=True)
    
    agent_id = Column(String(50), nullable=False, index=True)
    model = Column(String(50), nullable=False, index=True)
    endpoint = Column(String(50), nullable=False, default="responses")  # responses, realtime, embeddings
    
    tokens_input = Column(Integer, default=0)
    tokens_output = Column(Integer, default=0)
    tokens_total = Column(Integer, default=0)
    
    estimated_cost = Column(Numeric(10, 4), nullable=True, default=None)
    request_success = Column(Boolean, default=True)
    error_type = Column(String(50), nullable=True)
    
    created_at = Column(DateTime, default=utc_now, nullable=False, index=True)


class AIApproval(Base):
    __tablename__ = "ai_approvals"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    execution_id = Column(String(36), ForeignKey("ai_agent_executions.id", ondelete="CASCADE"), nullable=False, index=True)
    
    requesting_agent_id = Column(String(50), nullable=False)
    requesting_user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    action_type = Column(String(100), nullable=False)  # e.g., "TERMINATE_EMPLOYEE", "PUBLISH_PAYROLL", "APPROVE_EXPENSE"
    action_description = Column(Text, nullable=False)
    payload_json = Column(Text, nullable=False)
    risk_level = Column(String(20), nullable=False, default="HIGH")  # MEDIUM, HIGH, CRITICAL
    
    status = Column(String(30), nullable=False, default="PENDING")  # PENDING, APPROVED, REJECTED, EXPIRED, EXECUTED, FAILED
    
    expires_at = Column(DateTime, nullable=False)
    reviewed_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    review_comments = Column(Text, nullable=True)
    
    execution_result = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class AIAgentEvent(Base):
    __tablename__ = "ai_agent_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    execution_id = Column(String(36), ForeignKey("ai_agent_executions.id", ondelete="CASCADE"), nullable=False, index=True)
    
    event_type = Column(String(50), nullable=False)  # TURN_START, TOOL_CALL, HANDOFF, GUARDRAIL_CHECK, ERROR, TURN_COMPLETE
    agent_id = Column(String(50), nullable=False)
    details_json = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=utc_now, nullable=False)

    agent_execution = relationship("AIAgentExecution", back_populates="events")
