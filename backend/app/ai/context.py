from dataclasses import dataclass
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.identity import User


@dataclass
class AIExecutionContext:
    """
    Strongly-typed runtime context passed to agents and tool calls.
    Resolved strictly from verified backend authentication.
    """
    user: User
    company_id: str
    branch_scope: Optional[str]  # None for Founder (universal), or specific branch_id
    is_founder: bool
    conversation_id: Optional[str] = None
    execution_id: Optional[str] = None
    db: Optional[Session] = None
