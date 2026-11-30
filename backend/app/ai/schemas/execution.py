from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal


class ToolExecutionResponse(BaseModel):
    id: str
    execution_id: str
    agent_id: str
    tool_name: str
    input_args_json: Optional[str] = None
    output_result_json: Optional[str] = None
    error: Optional[str] = None
    status: str
    execution_policy: str
    duration_ms: int
    created_at: datetime

    class Config:
        from_attributes = True


class ExecutionResponse(BaseModel):
    id: str
    conversation_id: Optional[str] = None
    user_id: Optional[str] = None
    agent_id: str
    parent_execution_id: Optional[str] = None  # Set when this is a child (delegated) execution
    status: str
    instruction: str
    output: Optional[str] = None
    error_message: Optional[str] = None
    turns_count: int = 0
    tool_calls_count: int = 0
    tokens_input: int = 0
    tokens_output: int = 0
    duration_ms: int = 0
    estimated_cost: Optional[Decimal] = None
    started_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
