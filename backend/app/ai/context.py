from dataclasses import dataclass, field
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.identity import User


@dataclass
class AIExecutionContext:
    """
    Strongly-typed runtime context passed to agents and tool calls.
    Resolved strictly from verified backend authentication and RBAC.
    """
    user: User
    company_id: str
    branch_scope: Optional[str] = None  # None for Founder (universal), or assigned branch_id
    is_founder: bool = False
    user_roles: List[str] = field(default_factory=list)
    conversation_id: Optional[str] = None
    execution_id: Optional[str] = None
    parent_execution_id: Optional[str] = None
    db: Optional[Session] = None
    # Strictly internal flag toggled ONLY by ApprovalService during verified post-approval execution
    allow_approved_level_b: bool = False

    @property
    def user_id(self) -> str:
        return self.user.id if self.user else ""

    @property
    def branch_id(self) -> Optional[str]:
        return self.branch_scope
