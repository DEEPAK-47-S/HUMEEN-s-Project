from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone

from app.database.session import get_db
from app.models.core import Company
from app.models.identity import User
from app.models.support import SupportTicket, SupportCategory, TicketComment
from app.schemas.support import (
    SupportTicketCreate, SupportTicketUpdate, SupportTicketResponse,
    TicketCommentCreate, TicketCommentResponse, SupportSummaryResponse
)
from app.services.support_service import SupportService
from app.middleware.auth_middleware import (
    get_current_user, require_roles, get_branch_scope, get_user_roles
)

router = APIRouter()

SUPPORT_STAFF_ROLES = ["Founder", "Super Admin", "Branch Manager", "HR Manager", "Finance Manager"]
ALL_AUTHENTICATED_ROLES = ["Founder", "Super Admin", "Branch Manager", "HR Manager", "Finance Manager", "Sales Manager", "Project Manager", "Team Lead", "Employee"]


def _get_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id


# ---------------- DASHBOARD SUMMARY ----------------
@router.get("/summary", response_model=SupportSummaryResponse)
def get_support_summary(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(ALL_AUTHENTICATED_ROLES + ["Client"])),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(SupportTicket).filter(SupportTicket.company_id == comp_id)
    role_names = {ur.role.name for ur in (getattr(current_user, "roles", None) or []) if getattr(ur, "role", None)}
    if "Client" in role_names and not role_names.intersection(set(ALL_AUTHENTICATED_ROLES)):
        from app.models.crm import Client
        client_rec = db.query(Client).filter(Client.email == current_user.email).first()
        if not client_rec:
            return []
        query = query.filter(SupportTicket.client_id == client_rec.id)
    from app.middleware.auth_middleware import get_user_roles
    user_roles = set(get_user_roles(current_user, db))
    if ("Client" in user_roles or "Employee" in user_roles) and not (user_roles & {"Founder", "Super Admin", "System Admin", "Branch Manager", "Project Manager", "Sales Manager", "HR Manager", "Finance Manager", "Team Lead"}):
        query = query.filter(SupportTicket.created_by == current_user.id)
    if branch_scope:
        query = query.filter(SupportTicket.branch_id == branch_scope)

    total = query.count()
    open_count = query.filter(SupportTicket.status == "OPEN").count()
    in_prog = query.filter(SupportTicket.status == "IN_PROGRESS").count()
    resolved = query.filter(SupportTicket.status.in_(["RESOLVED", "CLOSED"])).count()

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    crit_sla = query.filter(
        SupportTicket.status.in_(["OPEN", "IN_PROGRESS"]),
        SupportTicket.sla_due_date < now
    ).count()

    return {
        "total_tickets": total,
        "open_tickets": open_count,
        "in_progress_tickets": in_prog,
        "resolved_tickets": resolved,
        "critical_sla_count": crit_sla,
    }


# ---------------- TICKETS ----------------
@router.get("/tickets")
def list_tickets(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(ALL_AUTHENTICATED_ROLES + ["Client"])),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(SupportTicket).filter(SupportTicket.company_id == comp_id)
    role_names = {ur.role.name for ur in (getattr(current_user, "roles", None) or []) if getattr(ur, "role", None)}
    if "Client" in role_names and not role_names.intersection(set(ALL_AUTHENTICATED_ROLES)):
        from app.models.crm import Client
        client_rec = db.query(Client).filter(Client.email == current_user.email).first()
        if not client_rec:
            return []
        query = query.filter(SupportTicket.client_id == client_rec.id)
    from app.middleware.auth_middleware import get_user_roles
    user_roles = set(get_user_roles(current_user, db))
    if ("Client" in user_roles or "Employee" in user_roles) and not (user_roles & {"Founder", "Super Admin", "System Admin", "Branch Manager", "Project Manager", "Sales Manager", "HR Manager", "Finance Manager", "Team Lead"}):
        query = query.filter(SupportTicket.created_by == current_user.id)

    if branch_scope:
        query = query.filter(SupportTicket.branch_id == branch_scope)
    if status:
        query = query.filter(func.lower(SupportTicket.status) == status.lower())
    if priority:
        query = query.filter(func.upper(SupportTicket.priority) == priority.upper())
    if category:
        query = query.filter(SupportTicket.category == category)
    if search:
        s = f"%{search}%"
        query = query.filter(
            (SupportTicket.ticket_number.ilike(s)) | (SupportTicket.title.ilike(s))
        )

    total = query.count()
    tickets = (
        query.order_by(SupportTicket.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "tickets": [SupportTicketResponse.from_orm(t) for t in tickets],
    }


@router.get("/tickets/{ticket_id}", response_model=SupportTicketResponse)
def get_ticket_detail(
    ticket_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(ALL_AUTHENTICATED_ROLES + ["Client"])),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(SupportTicket).filter(
        (SupportTicket.id == ticket_id) | (SupportTicket.ticket_number == ticket_id),
        SupportTicket.company_id == comp_id,
    )
    role_names = {ur.role.name for ur in (getattr(current_user, "roles", None) or []) if getattr(ur, "role", None)}
    if "Client" in role_names and not role_names.intersection(set(ALL_AUTHENTICATED_ROLES)):
        from app.models.crm import Client
        client_rec = db.query(Client).filter(Client.email == current_user.email).first()
        if not client_rec:
            raise HTTPException(status_code=403, detail="Access denied")
        query = query.filter(SupportTicket.client_id == client_rec.id)
    if branch_scope:
        query = query.filter(SupportTicket.branch_id == branch_scope)
    ticket = query.first()

    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found")
    return ticket


@router.post("/tickets", response_model=SupportTicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: SupportTicketCreate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(ALL_AUTHENTICATED_ROLES + ["Client"])),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    role_names = {ur.role.name for ur in (getattr(current_user, "roles", None) or []) if getattr(ur, "role", None)}
    if "Client" in role_names and not role_names.intersection(set(ALL_AUTHENTICATED_ROLES)):
        from app.models.crm import Client
        client_rec = db.query(Client).filter(Client.email == current_user.email).first()
        if not client_rec:
            raise HTTPException(status_code=403, detail="Access denied")
        payload.client_id = client_rec.id
    target_branch = branch_scope or payload.branch_id or current_user.default_branch_id

    try:
        tkt = SupportService.create_ticket(
            db=db,
            company_id=comp_id,
            title=payload.title,
            category=payload.category,
            priority=payload.priority,
            description=payload.description,
            contact_name=payload.contact_name or current_user.email,
            contact_email=payload.contact_email or current_user.email,
            branch_id=target_branch,
            client_id=payload.client_id,
            user_id=current_user.id,
        )
        return tkt
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/tickets/{ticket_id}", response_model=SupportTicketResponse)
def update_ticket(
    ticket_id: str,
    payload: SupportTicketUpdate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(SUPPORT_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(SupportTicket).filter(
        (SupportTicket.id == ticket_id) | (SupportTicket.ticket_number == ticket_id),
        SupportTicket.company_id == comp_id,
    )
    if branch_scope:
        query = query.filter(SupportTicket.branch_id == branch_scope)
    ticket = query.first()

    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found")

    if payload.status:
        try:
            SupportService.update_ticket_status(
                db=db,
                company_id=comp_id,
                ticket_id=ticket.id,
                new_status=payload.status,
                resolution_notes=payload.resolution_notes,
                user_id=current_user.id,
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    if payload.title:
        ticket.title = payload.title
    if payload.category:
        ticket.category = payload.category
    if payload.priority:
        ticket.priority = payload.priority
    if payload.assigned_to:
        ticket.assigned_to = payload.assigned_to

    db.commit()
    db.refresh(ticket)
    return ticket


# ---------------- COMMENTS ----------------
@router.post("/tickets/{ticket_id}/comments", response_model=TicketCommentResponse, status_code=status.HTTP_201_CREATED)
def add_ticket_comment(
    ticket_id: str,
    payload: TicketCommentCreate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(ALL_AUTHENTICATED_ROLES + ["Client"])),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    role_names = {ur.role.name for ur in (getattr(current_user, "roles", None) or []) if getattr(ur, "role", None)}
    client_rec = None
    if "Client" in role_names and not role_names.intersection(set(ALL_AUTHENTICATED_ROLES)):
        from app.models.crm import Client
        client_rec = db.query(Client).filter(Client.email == current_user.email).first()
        if not client_rec:
            raise HTTPException(status_code=403, detail="Access denied")
        payload.is_internal = False
    ticket_q = db.query(SupportTicket).filter(
        (SupportTicket.id == ticket_id) | (SupportTicket.ticket_number == ticket_id),
        SupportTicket.company_id == comp_id,
    )
    if client_rec is not None:
        ticket_q = ticket_q.filter(SupportTicket.client_id == client_rec.id)
    ticket = ticket_q.first()

    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found")

    comment = TicketComment(
        ticket_id=ticket.id,
        user_id=current_user.id,
        message=payload.message,
        is_internal=payload.is_internal,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment
