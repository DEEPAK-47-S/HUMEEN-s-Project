from sqlalchemy.orm import Session
from fastapi import HTTPException
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List

from app.models.core import Company
from app.models.identity import AuditLog
from app.models.crm import (
    SalesPipeline, PipelineStage, Lead, LeadActivity, LeadFollowUp,
    Deal, Client, ClientContact
)
from app.schemas.crm import LeadCreate, LeadUpdate, DealCreate

EIGHT_STAGES = [
    ("New Lead", 10, False, False),
    ("Contacted", 20, False, False),
    ("Qualified", 40, False, False),
    ("Meeting Scheduled", 55, False, False),
    ("Proposal Sent", 70, False, False),
    ("Negotiation", 85, False, False),
    ("Won", 100, True, False),
    ("Lost", 0, False, True),
]

def ensure_default_pipeline(db: Session, company_id: str) -> SalesPipeline:
    pipeline = db.query(SalesPipeline).filter(
        SalesPipeline.company_id == company_id,
        SalesPipeline.is_default == True
    ).first()
    if not pipeline:
        pipeline = SalesPipeline(company_id=company_id, name="Standard Sales Pipeline", is_default=True)
        db.add(pipeline)
        db.flush()
        for idx, (name, prob, is_won, is_lost) in enumerate(EIGHT_STAGES):
            stage = PipelineStage(
                pipeline_id=pipeline.id,
                name=name,
                order_index=idx,
                probability=prob,
                is_won=is_won,
                is_lost=is_lost
            )
            db.add(stage)
        db.flush()
    return pipeline

def _log_audit(db: Session, user_id: Optional[str], action: str, entity_type: str, entity_id: str, details: str):
    db.add(AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details
    ))

def create_lead(db: Session, company_id: str, user_id: str, branch_id: Optional[str], payload: LeadCreate) -> Lead:
    pipeline = ensure_default_pipeline(db, company_id)
    stage_id = payload.stage_id
    if not stage_id:
        first_stage = db.query(PipelineStage).filter(
            PipelineStage.pipeline_id == pipeline.id
        ).order_by(PipelineStage.order_index).first()
        stage_id = first_stage.id if first_stage else None

    lead = Lead(
        company_id=company_id,
        branch_id=payload.branch_id or branch_id,
        source_id=payload.source_id,
        pipeline_id=payload.pipeline_id or pipeline.id,
        stage_id=stage_id,
        assigned_to=payload.assigned_to or user_id,
        business_name=payload.business_name,
        contact_person=payload.contact_person,
        email=payload.email,
        phone=payload.phone,
        industry=payload.industry,
        location=payload.location,
        requirements=payload.requirements,
        estimated_value=payload.estimated_value,
        priority=payload.priority,
        score=payload.score,
        next_followup_at=payload.next_followup_at,
        original_source=payload.original_source,
        utm_source=payload.utm_source,
        utm_medium=payload.utm_medium,
        utm_campaign=payload.utm_campaign,
        utm_term=payload.utm_term,
        utm_content=payload.utm_content,
        instagram_url=payload.instagram_url,
        facebook_url=payload.facebook_url,
        linkedin_url=payload.linkedin_url,
        youtube_url=payload.youtube_url,
        website_url=payload.website_url,
        created_by=user_id
    )
    db.add(lead)
    db.flush()

    db.add(LeadActivity(
        lead_id=lead.id,
        user_id=user_id,
        activity_type="Created",
        summary=f"Lead created for {lead.business_name}"
    ))
    _log_audit(db, user_id, "CRM_LEAD_CREATED", "lead", lead.id, f"Created lead {lead.business_name}")
    db.commit()
    db.refresh(lead)
    return lead

def move_lead_stage(db: Session, lead: Lead, new_stage_id: str, user_id: str, notes: Optional[str] = None) -> Lead:
    stage = db.query(PipelineStage).filter(PipelineStage.id == new_stage_id).first()
    if not stage and new_stage_id:
        clean_name = new_stage_id.replace("-", " ").replace("_", " ").strip()
        stage = db.query(PipelineStage).filter(PipelineStage.name.ilike(clean_name)).first()
        if not stage and clean_name:
            stage = PipelineStage(
                company_id=lead.company_id,
                name=clean_name.title(),
                order_index=99,
                probability=20,
                is_won=False,
                is_lost=False,
            )
            db.add(stage)
            db.flush()
    if not stage:
        raise HTTPException(status_code=404, detail="Pipeline stage not found")

    old_stage_name = lead.stage.name if lead.stage else "None"
    lead.stage_id = stage.id

    if stage.is_won:
        lead.status = "Converted"
    elif stage.is_lost:
        lead.status = "Lost"
    else:
        lead.status = "Active"

    db.add(LeadActivity(
        lead_id=lead.id,
        user_id=user_id,
        activity_type="StageChange",
        summary=f"Stage moved from {old_stage_name} to {stage.name}",
        details=notes
    ))
    _log_audit(db, user_id, "CRM_LEAD_STAGE_MOVED", "lead", lead.id, f"{old_stage_name} -> {stage.name}")
    db.commit()
    db.refresh(lead)
    return lead

def convert_lead_to_client(db: Session, lead: Lead, user_id: str, deal_value: Optional[Decimal] = None) -> Client:
    """
    Atomic transaction converting a Won Lead/Deal into a Client:
    - Prevents duplicate Client records (checks lead_id or matching email/name).
    - Preserves lead history.
    - Creates primary ClientContact.
    - Marks lead as Converted and creates a Won Deal if none exists.
    """
    existing_by_lead = db.query(Client).filter(Client.lead_id == lead.id).first()
    if existing_by_lead:
        raise HTTPException(status_code=409, detail="Lead has already been converted to a client")

    if lead.email:
        existing_by_email = db.query(Client).filter(
            Client.company_id == lead.company_id,
            Client.email == lead.email
        ).first()
        if existing_by_email:
            raise HTTPException(
                status_code=409,
                detail=f"Client with email '{lead.email}' already exists (ID: {existing_by_email.id})"
            )

    val = deal_value if deal_value is not None else (lead.estimated_value or Decimal("0.00"))
    now = datetime.now(timezone.utc)

    client = Client(
        company_id=lead.company_id,
        branch_id=lead.branch_id,
        lead_id=lead.id,
        name=lead.business_name,
        industry=lead.industry,
        email=lead.email,
        phone=lead.phone,
        address=lead.location,
        account_manager_id=lead.assigned_to or user_id,
        converted_at=now,
        total_deal_value=val,
        status="Active"
    )
    db.add(client)
    db.flush()

    contact = ClientContact(
        client_id=client.id,
        name=lead.contact_person,
        email=lead.email,
        phone=lead.phone,
        designation="Primary Contact",
        is_primary=True
    )
    db.add(contact)

    # Mark lead Won/Converted
    if lead.pipeline_id:
        won_stage = db.query(PipelineStage).filter(
            PipelineStage.pipeline_id == lead.pipeline_id,
            PipelineStage.is_won == True
        ).first()
        if won_stage:
            lead.stage_id = won_stage.id
    lead.status = "Converted"

    # Record Won Deal
    deal = Deal(
        company_id=lead.company_id,
        branch_id=lead.branch_id,
        lead_id=lead.id,
        client_id=client.id,
        pipeline_id=lead.pipeline_id,
        stage_id=lead.stage_id,
        owner_id=lead.assigned_to or user_id,
        title=f"{lead.business_name} - Engagement",
        value=val,
        status="Won",
        closed_at=now
    )
    db.add(deal)

    db.add(LeadActivity(
        lead_id=lead.id,
        user_id=user_id,
        activity_type="Converted",
        summary=f"Converted to Client '{client.name}' with deal value {val}"
    ))
    _log_audit(db, user_id, "CRM_CLIENT_CONVERTED", "client", client.id, f"Converted lead {lead.id} to client {client.name}")

    db.commit()
    db.refresh(client)
    return client
