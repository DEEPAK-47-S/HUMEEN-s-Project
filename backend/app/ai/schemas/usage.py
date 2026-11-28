from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal


class UsageRecordResponse(BaseModel):
    id: str
    agent_id: str
    model: str
    endpoint: str
    tokens_input: int
    tokens_output: int
    tokens_total: int
    estimated_cost: Optional[Decimal] = None
    request_success: bool
    created_at: datetime

    class Config:
        from_attributes = True


class BudgetStatusResponse(BaseModel):
    daily_budget_usd: float
    daily_spent_usd: float
    daily_remaining_usd: float
    monthly_budget_usd: float
    monthly_spent_usd: float
    monthly_remaining_usd: float
    budget_limit_exceeded: bool
    total_requests_today: int
    total_tokens_today: int
