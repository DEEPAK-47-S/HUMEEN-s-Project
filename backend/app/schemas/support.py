from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


# ---------------- TICKET COMMENTS ----------------
class TicketCommentCreate(BaseModel):
    message: str = Field(..., min_length=1)
    is_internal: bool = False


class TicketCommentResponse(BaseModel):
    id: str
    ticket_id: str
    user_id: Optional[str] = None
    is_internal: bool
    message: str
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------- SUPPORT TICKETS ----------------
class SupportTicketCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    category: str = Field("General", max_length=50)
    priority: str = Field("MEDIUM", pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    branch_id: Optional[str] = None
    client_id: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None


class SupportTicketUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    category: Optional[str] = None
    priority: Optional[str] = Field(None, pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    status: Optional[str] = Field(None, pattern="^(OPEN|IN_PROGRESS|WAITING_CLIENT|RESOLVED|CLOSED)$")
    assigned_to: Optional[str] = None
    resolution_notes: Optional[str] = None


class SupportTicketResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    client_id: Optional[str] = None
    ticket_number: str
    title: str
    description: Optional[str] = None
    category: str
    priority: str
    status: str
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    assigned_to: Optional[str] = None
    sla_due_date: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    comments: List[TicketCommentResponse] = []

    class Config:
        from_attributes = True


class SupportSummaryResponse(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    critical_sla_count: int
