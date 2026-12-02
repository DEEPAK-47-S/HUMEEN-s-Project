from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from decimal import Decimal

from app.database.session import get_db
from app.models.core import Company
from app.models.identity import User
from app.models.crm import (
    Lead, LeadActivity, LeadFollowUp, PipelineStage,
    Deal, Client, SalesPipeline
)
from app.schemas.crm import (
    LeadCreate, LeadUpdate, LeadResponse, LeadBulkAssignRequest,
    LeadStageMoveRequest, LeadActivityCreate, LeadActivityResponse,
    LeadFollowUpCreate, PipelineStageResponse, PipelineStageCreate,
    ClientResponse, DealResponse
)
from app.middleware.auth_middleware import get_current_user, require_roles, get_branch_scope, get_user_roles
from app.services import crm_service

router = APIRouter()

def _get_default_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="No company configured")
    return comp.id

def _check_branch_access(entity_branch_id: Optional[str], branch_scope: Optional[str]):
    if branch_scope and entity_branch_id and entity_branch_id != branch_scope:
        raise HTTPException(status_code=403, detail="Access denied: record belongs to another branch")

# ── Pipeline & Stages ────────────────────────────────────────────────────────
@router.get("/pipeline", summary="Get 8-Stage Sales Pipeline & Stages")
def get_pipeline(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    company_id = _get_default_company_id(db)
    pipeline = crm_service.ensure_default_pipeline(db, company_id)
    db.commit()

    stages = db.query(PipelineStage).filter(
        PipelineStage.pipeline_id == pipeline.id
    ).order_by(PipelineStage.order_index).all()

    lead_query = db.query(Lead).filter(Lead.pipeline_id == pipeline.id, Lead.is_archived == False)
    if branch_scope:
        lead_query = lead_query.filter(Lead.branch_id == branch_scope)
    leads = lead_query.all()

    return {
        "pipeline": {"id": pipeline.id, "name": pipeline.name},
        "stages": [
            {
                "id": s.id,
                "name": s.name,
                "order_index": s.order_index,
                "probability": s.probability,
                "is_won": s.is_won,
                "is_lost": s.is_lost,
                "leads": [LeadResponse.model_validate(l).model_dump() for l in leads if l.stage_id == s.id]
            }
            for s in stages
        ]
    }

@router.post("/pipeline/stages", response_model=PipelineStageResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "Sales Manager"]))])
def add_pipeline_stage(payload: PipelineStageCreate, db: Session = Depends(get_db)):
    company_id = _get_default_company_id(db)
    pipeline = crm_service.ensure_default_pipeline(db, company_id)
    stage = PipelineStage(
        pipeline_id=pipeline.id,
        name=payload.name,
        order_index=payload.order_index,
        is_won=payload.is_won,
        is_lost=payload.is_lost,
        probability=payload.probability
    )
    db.add(stage)
    db.commit()
    db.refresh(stage)
    return stage

# ── Leads CRUD & Assignment ──────────────────────────────────────────────────
@router.get("/leads", response_model=List[LeadResponse])
def list_leads(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    roles = get_user_roles(current_user, db)
    if "Client" in roles:
        raise HTTPException(status_code=403, detail="Clients cannot access internal CRM leads")

    query = db.query(Lead).filter(Lead.is_archived == False)
    if branch_scope:
        query = query.filter(Lead.branch_id == branch_scope)
    if status:
        query = query.filter(Lead.status == status)
    if priority:
        query = query.filter(Lead.priority == priority)
    if search:
        term = f"%{search}%"
        query = query.filter(
            (Lead.business_name.ilike(term)) |
            (Lead.contact_person.ilike(term)) |
            (Lead.email.ilike(term))
        )

    return query.order_by(Lead.created_at.desc()).offset(skip).limit(limit).all()

@router.post("/leads", response_model=LeadResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"]))])
def create_lead(
    payload: LeadCreate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = _get_default_company_id(db)
    target_branch = payload.branch_id
    if branch_scope and target_branch and target_branch != branch_scope:
        raise HTTPException(status_code=403, detail="Cannot create lead for another branch")
    return crm_service.create_lead(db, company_id, current_user.id, branch_scope or current_user.default_branch_id, payload)

@router.patch("/leads/{lead_id}", response_model=LeadResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"]))])
def update_lead(
    lead_id: str,
    payload: LeadUpdate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)

    for k, v in payload.model_dump(exclude_unset=True, exclude={"original_source"}).items():
        setattr(lead, k, v)
    db.commit()
    db.refresh(lead)
    return lead

@router.delete("/leads/{lead_id}", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Sales Manager"]))])
def archive_lead(
    lead_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db)
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)
    lead.is_archived = True
    lead.status = "Archived"
    db.commit()
    return {"status": "archived", "lead_id": lead_id}

@router.post("/leads/bulk-assign", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Sales Manager"]))])
def bulk_assign_leads(
    payload: LeadBulkAssignRequest,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db)
):
    leads = db.query(Lead).filter(Lead.id.in_(payload.lead_ids)).all()
    updated = 0
    for lead in leads:
        if branch_scope and lead.branch_id and lead.branch_id != branch_scope:
            continue
        lead.assigned_to = payload.assigned_to
        updated += 1
    db.commit()
    return {"updated_count": updated}

@router.post("/leads/{lead_id}/move-stage", response_model=LeadResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive"]))])
def move_lead_stage(
    lead_id: str,
    payload: LeadStageMoveRequest,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)
    return crm_service.move_lead_stage(db, lead, payload.stage_id, current_user.id, payload.notes)

@router.get("/leads/{lead_id}/activities", response_model=List[LeadActivityResponse])
def get_lead_activities(lead_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(LeadActivity).filter(LeadActivity.lead_id == lead_id).order_by(LeadActivity.created_at.desc()).all()

@router.post("/leads/{lead_id}/activities", response_model=LeadActivityResponse)
def add_lead_activity(lead_id: str, payload: LeadActivityCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    act = LeadActivity(
        lead_id=lead_id,
        user_id=current_user.id,
        activity_type=payload.activity_type,
        summary=payload.summary,
        details=payload.details
    )
    db.add(act)
    db.commit()
    db.refresh(act)
    return act

@router.post("/leads/{lead_id}/followups")
def schedule_followup(lead_id: str, payload: LeadFollowUpCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    fu = LeadFollowUp(
        lead_id=lead_id,
        assigned_to=payload.assigned_to or current_user.id,
        scheduled_at=payload.scheduled_at,
        notes=payload.notes
    )
    lead.next_followup_at = payload.scheduled_at
    db.add(fu)
    db.commit()
    db.refresh(fu)
    return {"id": fu.id, "scheduled_at": fu.scheduled_at, "status": fu.status}

# ── Client Conversion & Clients ──────────────────────────────────────────────
@router.post("/leads/{lead_id}/convert", response_model=ClientResponse, dependencies=[Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive"]))])
def convert_lead_to_client(
    lead_id: str,
    deal_value: Optional[Decimal] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)
    return crm_service.convert_lead_to_client(db, lead, current_user.id, deal_value)

@router.get("/clients", response_model=List[ClientResponse])
def list_clients(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    roles = get_user_roles(current_user, db)
    if "Client" in roles:
        raise HTTPException(status_code=403, detail="Clients cannot list other company clients")
    query = db.query(Client)
    if branch_scope:
        query = query.filter(Client.branch_id == branch_scope)
    return query.order_by(Client.created_at.desc()).all()

@router.get("/deals", response_model=List[DealResponse])
def list_deals(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Deal)
    if branch_scope:
        query = query.filter(Deal.branch_id == branch_scope)
    return query.order_by(Deal.created_at.desc()).all()

@router.get("/reports/summary", summary="CRM Sales & Conversion Metrics")
def get_crm_summary(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    lead_q = db.query(Lead).filter(Lead.is_archived == False)
    deal_q = db.query(Deal)
    client_q = db.query(Client)
    if branch_scope:
        lead_q = lead_q.filter(Lead.branch_id == branch_scope)
        deal_q = deal_q.filter(Deal.branch_id == branch_scope)
        client_q = client_q.filter(Client.branch_id == branch_scope)

    total_leads = lead_q.count()
    converted = lead_q.filter(Lead.status == "Converted").count()
    lost = lead_q.filter(Lead.status == "Lost").count()
    won_deals = deal_q.filter(Deal.status == "Won").all()
    total_revenue = sum((d.value or Decimal("0.00")) for d in won_deals)
    pipeline_value = sum((l.estimated_value or Decimal("0.00")) for l in lead_q.filter(Lead.status == "Active").all())

    conversion_rate = round((converted / total_leads) * 100, 2) if total_leads > 0 else 0.0

    return {
        "total_leads": total_leads,
        "converted_leads": converted,
        "lost_leads": lost,
        "total_clients": client_q.count(),
        "conversion_rate_pct": conversion_rate,
        "won_revenue": float(total_revenue),
        "active_pipeline_value": float(pipeline_value)
    }


@router.post("/leads/check-duplicate", summary="Normalize and check duplicate leads")
def check_duplicate_lead(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"])),
):
    """Check existing leads by normalized phone, email, or company name."""
    phone = (payload.get("phone") or "").strip().replace(" ", "").replace("-", "")
    email = (payload.get("email") or "").strip().lower()
    company = (payload.get("company_name") or "").strip().lower()

    matches = []
    for lead in db.query(Lead).all():
        l_phone = (getattr(lead, "phone", None) or "").strip().replace(" ", "").replace("-", "")
        l_email = (getattr(lead, "email", None) or "").strip().lower()
        l_company = (getattr(lead, "business_name", None) or "").strip().lower()
        if (phone and l_phone and phone == l_phone) or (email and l_email and email == l_email) or (company and l_company and company == l_company):
            matches.append({"id": lead.id, "contact_person": lead.contact_person, "business_name": lead.business_name, "email": getattr(lead, "email", None), "phone": getattr(lead, "phone", None), "status": getattr(lead, "status", None)})
    return {"duplicate_found": len(matches) > 0, "matches": matches}


@router.post("/leads/{lead_id}/score", summary="Calculate 100-point lead qualification score")
def score_lead(
    lead_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"])),
):
    """Calculate configurable 100-pt score and Hot/Warm/Cold classification."""
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    weights = {
        "business_requirement": 20,
        "budget": 20,
        "decision_maker": 15,
        "purchase_intention": 15,
        "communication_response": 10,
        "service_compatibility": 10,
        "clear_objective": 10,
    }
    total_score = 0
    for k, max_pts in weights.items():
        val = int(payload.get(k, 0))
        if val < 0 or val > max_pts:
            raise HTTPException(status_code=422, detail=f"{k} must be between 0 and {max_pts}")
        total_score += val
    temperature = "Hot" if total_score >= 80 else ("Warm" if total_score >= 50 else "Cold")
    override_qual = payload.get("override_qualification")
    override_reason = (payload.get("override_reason") or "").strip()
    if override_qual and not override_reason:
        raise HTTPException(status_code=422, detail="override_reason is required when overriding qualification")
    qualification = override_qual or ("Qualified" if total_score >= 50 else "Pending Qualification")
    return {
        "lead_id": lead_id,
        "score": total_score,
        "temperature": temperature,
        "qualification_status": qualification,
        "override_reason": payload.get("override_reason"),
    }


@router.get("/reports/export", summary="Export CRM leads & pipeline as CSV")
def export_crm_csv(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Branch Manager"])),
):
    """Return genuine CSV export of CRM leads."""
    import csv
    from io import StringIO
    from fastapi import Response

    def _safe_csv(val):
        s = "" if val is None else str(val)
        return ("'" + s) if s and s[0] in ("=", "+", "-", "@", "\t", "\r") else s

    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Name", "Company", "Email", "Phone", "Status", "Estimated Value"])
    for lead in db.query(Lead).all():
        writer.writerow([
            _safe_csv(lead.id),
            _safe_csv(getattr(lead, "contact_person", None)),
            _safe_csv(getattr(lead, "business_name", None)),
            _safe_csv(getattr(lead, "email", None)),
            _safe_csv(getattr(lead, "phone", None)),
            _safe_csv(getattr(lead, "status", None)),
            _safe_csv(getattr(lead, "estimated_value", None)),
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="crm_leads_report.csv"'},
    )


@router.get("/pipeline/stages-15", summary="Get exact 15-stage CRM pipeline from Reference A p.8")
def get_exact_15_stages(
    current_user: User = Depends(get_current_user),
):
    """Return the exact 15 stages in canonical order from Reference A, page 8."""
    stages = [
        {"order": 1, "name": "New Lead"},
        {"order": 2, "name": "Assigned"},
        {"order": 3, "name": "Contact Attempted"},
        {"order": 4, "name": "Contacted"},
        {"order": 5, "name": "Qualified"},
        {"order": 6, "name": "Interested"},
        {"order": 7, "name": "Meeting Scheduled"},
        {"order": 8, "name": "Meeting Completed"},
        {"order": 9, "name": "Proposal Preparation"},
        {"order": 10, "name": "Proposal Sent"},
        {"order": 11, "name": "Negotiation"},
        {"order": 12, "name": "Awaiting Customer Decision"},
        {"order": 13, "name": "Converted / Won"},
        {"order": 14, "name": "Lost"},
        {"order": 15, "name": "Nurture / Future Opportunity"},
    ]
    return {"total": len(stages), "stages": stages}
