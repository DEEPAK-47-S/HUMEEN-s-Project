from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime


class ApprovalCreate(BaseModel):
    execution_id: str
    requesting_agent_id: str
    action_type: str
    action_description: str
    payload_json: str
    risk_level: str = "HIGH"
    expires_in_hours: int = 24


class ApprovalAction(BaseModel):
    status: str  # APPROVED, REJECTED
    review_comments: Optional[str] = None


class ApprovalResponse(BaseModel):
    id: str
    company_id: str
    execution_id: str
    requesting_agent_id: str
    requesting_user_id: str
    action_type: str
    action_description: str
    payload_json: str
    risk_level: str
    status: str
    expires_at: datetime
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_comments: Optional[str] = None
    execution_result: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
