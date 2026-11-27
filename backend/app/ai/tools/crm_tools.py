import logging
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from app.ai.context import AIExecutionContext
from app.ai.tools.common import (
    resolve_branch_filter,
    in_ci,
    DEAL_OPEN_STATUSES,
    DEAL_WON_STATUSES,
    DEAL_LOST_STATUSES,
)
from app.models.crm import Lead, Deal, Client, PipelineStage, SalesPipeline

logger = logging.getLogger("humeen.ai.tools.crm")


def get_leads(
    context: AIExecutionContext,
    stage_id: Optional[str] = None,
    status: Optional[str] = None,
    branch_id: Optional[str] = None,
    limit: int = 20
) -> Dict[str, Any]:
    """
    Retrieves company- and branch-scoped non-archived leads with contact info, value, and stage.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    query = db.query(Lead).filter(
        Lead.company_id == context.company_id,
        Lead.is_archived == False,
    )
    if effective_branch:
        query = query.filter(Lead.branch_id == effective_branch)
    if stage_id:
        query = query.filter(Lead.stage_id == stage_id)
    if status:
        query = query.filter(func.lower(Lead.status) == status.lower())

    total_matching = query.count()
    leads = query.order_by(Lead.created_at.desc()).limit(limit).all()

    leads_data = []
    for l in leads:
        leads_data.append({
            "id": l.id,
            "business_name": l.business_name,
            "contact_person": l.contact_person,
            "email": l.email,
            "phone": l.phone,
            "estimated_value": float(l.estimated_value or 0),
            "priority": l.priority,
            "score": l.score,
            "status": l.status,
            "stage_id": l.stage_id,
            "branch_id": l.branch_id,
        })

    return {
        "scope": effective_branch or "Universal",
        "total_count": total_matching,
        "returned_count": len(leads_data),
        "leads": leads_data,
    }


def search_leads(
    context: AIExecutionContext,
    query: str,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Fuzzy search for leads across business name, contact person, email, or phone.
    Enforces company and branch boundaries.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    q_filter = f"%{query}%"
    lead_q = db.query(Lead).filter(
        Lead.company_id == context.company_id,
        Lead.is_archived == False,
        or_(
            Lead.business_name.ilike(q_filter),
            Lead.contact_person.ilike(q_filter),
            Lead.email.ilike(q_filter),
            Lead.phone.ilike(q_filter),
        ),
    )
    if effective_branch:
        lead_q = lead_q.filter(Lead.branch_id == effective_branch)

    matches = lead_q.limit(10).all()
    results = []
    for l in matches:
        results.append({
            "id": l.id,
            "business_name": l.business_name,
            "contact_person": l.contact_person,
            "email": l.email,
            "estimated_value": float(l.estimated_value or 0),
            "status": l.status,
            "branch_id": l.branch_id,
        })

    return {
        "scope": effective_branch or "Universal",
        "search_term": query,
        "match_count": len(results),
        "matches": results,
    }


def get_pipeline_summary(
    context: AIExecutionContext,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Aggregates CRM pipeline health across the company's 8 stages with counts and INR values.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    stages = (
        db.query(PipelineStage)
        .join(SalesPipeline, PipelineStage.pipeline_id == SalesPipeline.id)
        .filter(SalesPipeline.company_id == context.company_id)
        .order_by(PipelineStage.order_index)
        .all()
    )
    summary_by_stage = []
    total_pipeline_val = 0.0
    total_leads_count = 0

    for stage in stages:
        q = db.query(
            func.count(Lead.id),
            func.coalesce(func.sum(Lead.estimated_value), 0.0),
        ).filter(
            Lead.company_id == context.company_id,
            Lead.is_archived == False,
            Lead.stage_id == stage.id,
        )

        if effective_branch:
            q = q.filter(Lead.branch_id == effective_branch)

        cnt, val = q.first() or (0, 0.0)
        val = float(val or 0.0)
        total_pipeline_val += val
        total_leads_count += cnt

        summary_by_stage.append({
            "stage_id": stage.id,
            "stage_name": stage.name,
            "order": stage.order_index,
            "is_won": stage.is_won,
            "is_lost": stage.is_lost,
            "lead_count": cnt,
            "total_value": val,
        })

    return {
        "scope": effective_branch or "Universal",
        "total_active_leads": total_leads_count,
        "total_pipeline_value_inr": total_pipeline_val,
        "stages": summary_by_stage,
    }


def get_deal_summary(
    context: AIExecutionContext,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves high-level summary of open, won, and lost deals with canonical status matching.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    deal_q = db.query(Deal).filter(Deal.company_id == context.company_id)
    if effective_branch:
        deal_q = deal_q.filter(Deal.branch_id == effective_branch)

    total_deals = deal_q.count()
    won_deals = deal_q.filter(in_ci(Deal.status, DEAL_WON_STATUSES)).count()
    lost_deals = deal_q.filter(in_ci(Deal.status, DEAL_LOST_STATUSES)).count()
    open_deals = deal_q.filter(in_ci(Deal.status, DEAL_OPEN_STATUSES)).count()

    total_val_q = db.query(func.coalesce(func.sum(Deal.value), 0.0)).filter(Deal.company_id == context.company_id)
    if effective_branch:
        total_val_q = total_val_q.filter(Deal.branch_id == effective_branch)
    total_value = float(total_val_q.scalar() or 0.0)

    won_val_q = db.query(func.coalesce(func.sum(Deal.value), 0.0)).filter(
        Deal.company_id == context.company_id,
        in_ci(Deal.status, DEAL_WON_STATUSES),
    )
    if effective_branch:
        won_val_q = won_val_q.filter(Deal.branch_id == effective_branch)
    won_value = float(won_val_q.scalar() or 0.0)

    return {
        "scope": effective_branch or "Universal",
        "total_deals": total_deals,
        "open_deals": open_deals,
        "won_deals": won_deals,
        "lost_deals": lost_deals,
        "total_deal_value_inr": total_value,
        "won_deal_value_inr": won_value,
    }


def get_client_details(
    context: AIExecutionContext,
    client_id: Optional[str] = None,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves company- and branch-scoped client accounts, industry, and deal values.
    Level A - Read-Only tool.
    """
    db: Session = context.db
    effective_branch = resolve_branch_filter(context, branch_id)

    client_q = db.query(Client).filter(Client.company_id == context.company_id)
    if effective_branch:
        client_q = client_q.filter(Client.branch_id == effective_branch)
    if client_id:
        client_q = client_q.filter(Client.id == client_id)

    clients = client_q.limit(20).all()
    results = []
    for c in clients:
        results.append({
            "id": c.id,
            "name": c.name,
            "industry": c.industry,
            "email": c.email,
            "phone": c.phone,
            "status": c.status,
            "total_deal_value": float(c.total_deal_value or 0),
            "branch_id": c.branch_id,
        })

    return {
        "scope": effective_branch or "Universal",
        "client_count": len(results),
        "clients": results,
    }
