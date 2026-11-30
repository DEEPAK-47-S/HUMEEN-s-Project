import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.support import SupportTicket, SupportCategory, TicketComment
from app.models.identity import AuditLog


def _resolve_user_id(db: Session, user_id: Optional[str]) -> Optional[str]:
    if not user_id:
        return None
    from app.models.identity import User
    exists = db.query(User.id).filter(User.id == user_id).first()
    return user_id if exists else None


def _audit(db: Session, user_id: Optional[str], action: str, entity_type: str, entity_id: str, details: str):
    valid_uid = _resolve_user_id(db, user_id)
    db.add(AuditLog(
        user_id=valid_uid,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
    ))


class SupportService:
    @classmethod
    def create_ticket(
        cls,
        db: Session,
        company_id: str,
        title: str,
        category: str = "General",
        priority: str = "MEDIUM",
        description: Optional[str] = None,
        contact_name: Optional[str] = None,
        contact_email: Optional[str] = None,
        branch_id: Optional[str] = None,
        client_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> SupportTicket:
        priority_norm = priority.upper()
        if priority_norm not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
            priority_norm = "MEDIUM"

        # SLA calculation
        sla_hours = 24
        if priority_norm == "CRITICAL":
            sla_hours = 4
        elif priority_norm == "HIGH":
            sla_hours = 12
        elif priority_norm == "LOW":
            sla_hours = 48

        sla_due = datetime.now(timezone.utc) + timedelta(hours=sla_hours)

        ticket_count = db.query(SupportTicket).filter(SupportTicket.company_id == company_id).count()
        tkt_number = f"SUP-{datetime.now(timezone.utc).year}-{ticket_count + 1:04d}"

        ticket = SupportTicket(
            company_id=company_id,
            branch_id=branch_id,
            client_id=client_id,
            ticket_number=tkt_number,
            title=title,
            description=description,
            category=category,
            priority=priority_norm,
            status="OPEN",
            contact_name=contact_name,
            contact_email=contact_email,
            sla_due_date=sla_due,
            created_by=_resolve_user_id(db, user_id),
        )
        db.add(ticket)
        db.flush()

        _audit(db, user_id, "CREATE_SUPPORT_TICKET", "SupportTicket", ticket.id, f"Ticket {tkt_number} created: '{title}' [{priority_norm}]")
        db.commit()
        db.refresh(ticket)
        return ticket

    @classmethod
    def update_ticket_status(
        cls,
        db: Session,
        company_id: str,
        ticket_id: str,
        new_status: str,
        resolution_notes: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> SupportTicket:
        status_norm = new_status.upper()
        ticket = db.query(SupportTicket).filter(
            (SupportTicket.id == ticket_id) | (SupportTicket.ticket_number == ticket_id),
            SupportTicket.company_id == company_id,
        ).first()

        if not ticket:
            raise ValueError(f"Support ticket '{ticket_id}' not found.")

        old_status = ticket.status
        ticket.status = status_norm
        if status_norm in ("RESOLVED", "CLOSED"):
            ticket.resolved_at = datetime.now(timezone.utc)
            if resolution_notes:
                ticket.resolution_notes = resolution_notes

        _audit(db, user_id, "UPDATE_TICKET_STATUS", "SupportTicket", ticket.id, f"Ticket {ticket.ticket_number} status updated from {old_status} to {status_norm}")
        db.commit()
        db.refresh(ticket)
        return ticket

    @classmethod
    def list_tickets(
        cls,
        db: Session,
        company_id: str,
        branch_id: Optional[str] = None,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 50,
    ) -> Dict[str, Any]:
        query = db.query(SupportTicket).filter(SupportTicket.company_id == company_id)
        if branch_id:
            query = query.filter(SupportTicket.branch_id == branch_id)
        if status:
            query = query.filter(func.upper(SupportTicket.status) == status.upper())
        if priority:
            query = query.filter(func.upper(SupportTicket.priority) == priority.upper())
        if category:
            query = query.filter(func.lower(SupportTicket.category) == category.lower())

        rows = query.order_by(SupportTicket.created_at.desc()).limit(limit).all()
        return {
            "count": len(rows),
            "tickets": [
                {
                    "id": t.id,
                    "ticket_number": t.ticket_number,
                    "title": t.title,
                    "category": t.category,
                    "priority": t.priority,
                    "status": t.status,
                    "sla_due_date": str(t.sla_due_date) if t.sla_due_date else None,
                    "resolved_at": str(t.resolved_at) if t.resolved_at else None,
                    "created_at": str(t.created_at),
                }
                for t in rows
            ],
        }
