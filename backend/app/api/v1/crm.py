from fastapi import APIRouter, Body, Depends, HTTPException, Query, UploadFile, File, Form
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
    lead = crm_service.create_lead(db, company_id, current_user.id, branch_scope or current_user.default_branch_id, payload)
    if not getattr(lead, "lead_code", None):
        import uuid as _uuid
        lead.lead_code = f"LD-{_uuid.uuid4().hex[:8].upper()}"
        db.commit()
        db.refresh(lead)
    return lead


@router.patch("/leads/{lead_id}/profile", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"]))])
def update_lead_profile(
    lead_id: str,
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db),
):
    import json as _json
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)
    existing = _json.loads(lead.profile_details) if lead.profile_details else {}
    incoming = dict(payload or {})
    # Never overwrite original_lead_source once set
    if existing.get("original_lead_source"):
        incoming.pop("original_lead_source", None)
    elif getattr(lead, "original_source", None) and not incoming.get("original_lead_source"):
        incoming["original_lead_source"] = lead.original_source
    existing.update(incoming)
    lead.profile_details = _json.dumps(existing)
    db.commit()
    return {"id": lead.id, "lead_code": lead.lead_code, "profile_details": existing}


@router.get("/lead-sources/options")
def get_lead_source_options(current_user: User = Depends(get_current_user)):
    return {
        "options": [
            "Instagram Organic",
            "Instagram Advertisement",
            "Facebook Organic",
            "Facebook Advertisement",
            "Google Advertisement",
            "Google Organic Search",
            "Website Enquiry",
            "WhatsApp",
            "LinkedIn",
            "YouTube",
            "Referral",
            "Existing Customer Reference",
            "Cold Calling",
            "Direct Calling",
            "Walk-in",
            "Exhibition / Event",
            "Email Campaign",
            "Partner Agency",
            "Other",
        ]
    }


@router.post("/leads/{lead_id}/qualify")
def qualify_lead(
    lead_id: str,
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)

    weights = {
        "business_requirement": 20,
        "budget_availability": 20,
        "decision_maker": 15,
        "purchase_intention": 15,
        "communication_response": 10,
        "service_compatibility": 10,
        "clear_objective": 10,
    }
    score = 0
    provided_count = 0
    for k, max_pts in weights.items():
        if k in payload and payload[k] is not None:
            provided_count += 1
            if isinstance(payload[k], bool):
                score += max_pts if payload[k] else 0
            elif isinstance(payload[k], (int, float)):
                score += max(0, min(max_pts, int(payload[k])))

    temperature = "Hot" if score >= 80 else ("Warm" if score >= 50 else "Cold")
    manual_status = payload.get("manual_status")
    override_reason = (payload.get("override_reason") or "").strip()
    if manual_status:
        if manual_status not in {"Qualified", "Unqualified", "Pending Qualification"}:
            raise HTTPException(status_code=422, detail="Invalid qualification status")
        if not override_reason:
            raise HTTPException(status_code=422, detail="override_reason is required for manual qualification override")
        qual_status = manual_status
    else:
        qual_status = "Pending Qualification" if provided_count < len(weights) else ("Qualified" if score >= 50 else "Unqualified")

    if hasattr(lead, "score"):
        lead.score = score
    existing = _json.loads(lead.profile_details) if lead.profile_details else {}
    history = existing.get("qualification_history") or []
    history.append({
        "score": score,
        "temperature": temperature,
        "qualification_status": qual_status,
        "override_reason": override_reason or None,
        "actor": current_user.email,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    existing["qualification_score"] = score
    existing["lead_temperature"] = temperature
    existing["qualification_status"] = qual_status
    existing["qualification_history"] = history
    lead.profile_details = _json.dumps(existing)
    db.add(AuditLog(user_id=current_user.id, action="LEAD_QUALIFIED", entity_type="lead", entity_id=lead.id, details=_json.dumps(history[-1])))
    db.commit()
    return {"id": lead.id, "score": score, "temperature": temperature, "qualification_status": qual_status, "history": history}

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
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    industry: Optional[str] = None,
    lead_source: Optional[str] = None,
    status: Optional[str] = None,
    location: Optional[str] = None,
    assigned_to: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    from datetime import date, datetime
    from collections import defaultdict

    lead_q = db.query(Lead).filter(Lead.is_archived == False)
    deal_q = db.query(Deal)
    client_q = db.query(Client)
    if branch_scope:
        lead_q = lead_q.filter(Lead.branch_id == branch_scope)
        deal_q = deal_q.filter(Deal.branch_id == branch_scope)
        client_q = client_q.filter(Client.branch_id == branch_scope)

    if date_from:
        try:
            df = datetime.fromisoformat(date_from)
            lead_q = lead_q.filter(Lead.created_at >= df)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.fromisoformat(date_to)
            lead_q = lead_q.filter(Lead.created_at <= dt)
        except ValueError:
            pass
    if industry:
        lead_q = lead_q.filter(Lead.industry == industry)
    if lead_source:
        lead_q = lead_q.filter(Lead.original_source == lead_source)
    if status:
        lead_q = lead_q.filter(Lead.status == status)
    if location and hasattr(Lead, "location"):
        lead_q = lead_q.filter(Lead.location == location)
    if assigned_to:
        lead_q = lead_q.filter(Lead.assigned_to == assigned_to)

    leads = lead_q.all()
    today = date.today()
    total_leads = len(leads)
    new_leads_today = sum(1 for l in leads if l.created_at and l.created_at.date() == today)

    qualified_leads = sum(1 for l in leads if (getattr(l, "qualification_status", None) or "").lower() == "qualified" or (getattr(l, "score", None) or 0) >= 60)
    unqualified_leads = sum(1 for l in leads if (getattr(l, "qualification_status", None) or "").lower() == "unqualified")
    pending_qualification = max(0, total_leads - qualified_leads - unqualified_leads)

    hot_leads = sum(1 for l in leads if (getattr(l, "temperature", None) or "").lower() == "hot" or (getattr(l, "score", None) or 0) >= 75)
    warm_leads = sum(1 for l in leads if (getattr(l, "temperature", None) or "").lower() == "warm" or (40 <= (getattr(l, "score", None) or 0) < 75))
    cold_leads = sum(1 for l in leads if (getattr(l, "temperature", None) or "").lower() == "cold" or (getattr(l, "score", None) or 0) < 40)

    contacted_leads = sum(1 for l in leads if getattr(l, "last_contacted_at", None) is not None or (l.status or "").lower() not in {"new", "uncontacted"})
    uncontacted_leads = max(0, total_leads - contacted_leads)

    followups_due_today = sum(1 for l in leads if getattr(l, "next_followup_at", None) and l.next_followup_at.date() == today)
    overdue_followups = sum(1 for l in leads if getattr(l, "next_followup_at", None) and l.next_followup_at.date() < today and l.status not in {"Converted", "Lost"})

    try:
        meetings_q = db.query(LeadMeeting)
        meetings_scheduled = meetings_q.filter(LeadMeeting.status == "Scheduled").count()
        meetings_completed = meetings_q.filter(LeadMeeting.status == "Completed").count()
    except Exception:
        meetings_scheduled = 0
        meetings_completed = 0
    try:
        proposals_sent = db.query(Proposal).filter(Proposal.status.in_(["Sent", "Approved", "Accepted"])).count()
    except Exception:
        proposals_sent = 0
    leads_under_negotiation = sum(1 for l in leads if "negotiat" in ((getattr(l, "stage_name", None) or l.status or "").lower()))

    converted = sum(1 for l in leads if l.status == "Converted")
    lost = sum(1 for l in leads if l.status == "Lost")
    won_deals = deal_q.filter(Deal.status == "Won").all()
    total_revenue = sum((d.value or Decimal("0.00")) for d in won_deals)
    pipeline_value = sum((l.estimated_value or Decimal("0.00")) for l in leads if l.status == "Active")
    conversion_rate = round((converted / total_leads) * 100, 2) if total_leads > 0 else 0.0

    src_map = defaultdict(lambda: {"count": 0, "converted": 0})
    ind_map = defaultdict(int)
    srv_map = defaultdict(int)
    mon_map = defaultdict(int)
    for l in leads:
        src = l.original_source or "Direct"
        src_map[src]["count"] += 1
        if l.status == "Converted":
            src_map[src]["converted"] += 1
        ind_map[l.industry or "Unspecified"] += 1
        srv_map[getattr(l, "service_interest", None) or "General"] += 1
        if l.created_at:
            mon_map[l.created_at.strftime("%Y-%m")] += 1

    return {
        "total_leads": total_leads,
        "new_leads_today": new_leads_today,
        "qualified_leads": qualified_leads,
        "unqualified_leads": unqualified_leads,
        "pending_qualification": pending_qualification,
        "hot_leads": hot_leads,
        "warm_leads": warm_leads,
        "cold_leads": cold_leads,
        "contacted_leads": contacted_leads,
        "uncontacted_leads": uncontacted_leads,
        "followups_due_today": followups_due_today,
        "overdue_followups": overdue_followups,
        "meetings_scheduled": meetings_scheduled,
        "meetings_completed": meetings_completed,
        "proposals_sent": proposals_sent,
        "leads_under_negotiation": leads_under_negotiation,
        "converted_leads": converted,
        "lost_leads": lost,
        "total_clients": client_q.count(),
        "conversion_rate_pct": conversion_rate,
        "won_revenue": float(total_revenue),
        "active_pipeline_value": float(pipeline_value),
        "lead_source_performance": [{"source": k, **v} for k, v in src_map.items()],
        "monthly_lead_comparison": [{"month": k, "count": mon_map[k]} for k in sorted(mon_map.keys())],
        "industry_stats": [{"industry": k, "count": v} for k, v in ind_map.items()],
        "service_stats": [{"service": k, "count": v} for k, v in srv_map.items()],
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


@router.get("/leads/{lead_id}/meetings", summary="List meetings for a lead")
def list_lead_meetings(
    lead_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.crm import LeadMeeting
    rows = db.query(LeadMeeting).filter(LeadMeeting.lead_id == lead_id).order_by(LeadMeeting.meeting_date.desc()).all()
    return [
        {
            "id": m.id,
            "lead_id": m.lead_id,
            "title": m.title,
            "meeting_mode": m.meeting_mode,
            "meeting_date": m.meeting_date.isoformat() if m.meeting_date else None,
            "location": m.location,
            "online_link": m.online_link,
            "status": m.status,
            "outcome": m.outcome,
            "calendar_event_id": m.calendar_event_id,
        }
        for m in rows
    ]


@router.post("/leads/{lead_id}/meetings", summary="Schedule a lead meeting and sync to CalendarEvent")
def create_lead_meeting(
    lead_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"])),
):
    from datetime import datetime
    from app.models.crm import LeadMeeting
    from app.models.shared import CalendarEvent

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(status_code=422, detail="Meeting title is required")

    dt_str = payload.get("meeting_date")
    meeting_dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00")) if dt_str else datetime.utcnow()

    cal = CalendarEvent(
        company_id=lead.company_id,
        branch_id=lead.branch_id,
        user_id=current_user.id,
        title=f"CRM Meeting: {title}",
        event_type="CRM_MEETING",
        start_at=meeting_dt,
        visibility="INTERNAL",
        related_entity_type="LEAD",
        related_entity_id=lead_id,
    )
    db.add(cal)
    db.flush()

    meeting = LeadMeeting(
        lead_id=lead_id,
        title=title,
        meeting_mode=payload.get("meeting_mode", "Video"),
        meeting_date=meeting_dt,
        location=payload.get("location"),
        online_link=payload.get("online_link"),
        agenda=payload.get("agenda"),
        status="Scheduled",
        calendar_event_id=cal.id,
        created_by=current_user.id,
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return {"id": meeting.id, "lead_id": lead_id, "title": meeting.title, "status": meeting.status, "calendar_event_id": cal.id}


@router.post("/leads/{lead_id}/lost", summary="Mark a lead as Lost with mandatory reason and optional future targeting")
def mark_lead_lost(
    lead_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"])),
):
    from datetime import datetime
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    reason = (payload.get("lost_reason") or "").strip()
    if not reason:
        raise HTTPException(status_code=422, detail="lost_reason is required")

    lead.status = "Lost"
    lead.lost_reason = reason
    lead.lost_date = datetime.utcnow()
    lead.lost_competitor = payload.get("lost_competitor")
    lead.lost_deal_value = payload.get("lost_deal_value")
    lead.can_reapproach = bool(payload.get("can_reapproach", False))
    if payload.get("reapproach_date"):
        lead.reapproach_date = datetime.fromisoformat(payload["reapproach_date"].replace("Z", "+00:00"))
    lead.future_category = payload.get("future_category")
    lead.future_notes = payload.get("future_notes")
    db.commit()
    db.refresh(lead)
    return {"id": lead.id, "status": lead.status, "lost_reason": lead.lost_reason, "can_reapproach": lead.can_reapproach, "future_category": lead.future_category}


@router.get("/future-opportunities", summary="List leads eligible for future targeting")
def list_future_opportunities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.query(Lead).filter((Lead.can_reapproach == True) | (Lead.future_category != None)).all()  # noqa: E711, E712
    return [
        {
            "id": l.id,
            "business_name": l.business_name,
            "contact_person": l.contact_person,
            "lost_reason": l.lost_reason,
            "future_category": l.future_category,
            "reapproach_date": l.reapproach_date.isoformat() if l.reapproach_date else None,
        }
        for l in rows
    ]


@router.get("/proposals", summary="List CRM proposals")
def list_proposals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.crm import LeadProposal
    rows = db.query(LeadProposal).order_by(LeadProposal.created_at.desc()).all()
    return [
        {
            "id": p.id,
            "lead_id": p.lead_id,
            "client_id": p.client_id,
            "service_name": p.service_name,
            "package_name": p.package_name,
            "quotation_amount": float(p.quotation_amount),
            "discount": float(p.discount),
            "tax": float(p.tax),
            "final_amount": float(p.final_amount),
            "status": p.status,
            "approval_status": p.approval_status,
        }
        for p in rows
    ]


@router.post("/proposals", summary="Create CRM proposal with server-calculated final_amount")
def create_proposal(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"])),
):
    from decimal import Decimal
    from app.models.crm import LeadProposal

    lead_id = payload.get("lead_id")
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    q_amt = Decimal(str(payload.get("quotation_amount", 0)))
    disc = Decimal(str(payload.get("discount", 0)))
    tax = Decimal(str(payload.get("tax", 0)))
    if q_amt < 0 or disc < 0 or tax < 0 or disc > q_amt:
        raise HTTPException(status_code=422, detail="Invalid quotation, discount, or tax amount")
    final_amt = q_amt - disc + tax

    prop = LeadProposal(
        lead_id=lead_id,
        client_id=payload.get("client_id"),
        service_name=payload.get("service_name", "Digital Services"),
        package_name=payload.get("package_name"),
        quotation_amount=q_amt,
        discount=disc,
        tax=tax,
        final_amount=final_amt,
        status=payload.get("status", "Draft"),
        approval_status="Pending",
        created_by=current_user.id,
    )
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return {"id": prop.id, "lead_id": prop.lead_id, "final_amount": float(prop.final_amount), "status": prop.status}


@router.get("/proposals/{proposal_id}/pdf", summary="Download genuine Proposal PDF")
def download_proposal_pdf(
    proposal_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from fastapi import Response
    from app.models.crm import LeadProposal
    from app.models.core import Company
    from app.services.proposal_pdf import generate_proposal_pdf

    prop = db.query(LeadProposal).filter(LeadProposal.id == proposal_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Proposal not found")
    lead = db.query(Lead).filter(Lead.id == prop.lead_id).first()
    company = db.query(Company).first()

    pdf_bytes = generate_proposal_pdf(
        company_name=company.name if company else "Humeen Technologies Private Limited",
        proposal_id=prop.id,
        customer_name=lead.business_name if lead else "Client",
        service_name=prop.service_name,
        package_name=prop.package_name or "Standard",
        quotation_amount=prop.quotation_amount,
        discount=prop.discount,
        tax=prop.tax,
        final_amount=prop.final_amount,
        status=prop.status,
        valid_until=prop.valid_until.strftime("%d/%m/%Y") if prop.valid_until else "30 Days",
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="Proposal_{prop.id[:8]}.pdf"'},
    )


@router.get("/clients/{client_id}/360", summary="Customer 360° aggregated view")
def get_customer_360(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.crm import LeadMeeting, LeadProposal
    from app.models.projects import Project
    from app.models.finance import Invoice

    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    if "Client" in get_user_roles(current_user, db) and getattr(client, "email", None) != current_user.email:
        raise HTTPException(status_code=403, detail="Access denied: cannot view another client's 360 profile")

    projects = db.query(Project).filter(Project.client_id == client_id).all()
    invoices = db.query(Invoice).filter(Invoice.client_id == client_id).all()
    proposals = db.query(LeadProposal).filter(LeadProposal.client_id == client_id).all()

    return {
        "client": {"id": client.id, "business_name": getattr(client, "business_name", getattr(client, "company_name", "")), "status": getattr(client, "status", "Active"), "email": getattr(client, "email", None)},
        "projects": [{"id": p.id, "name": p.name, "status": p.status} for p in projects],
        "invoices": [{"id": i.id, "invoice_number": getattr(i, "invoice_number", i.id), "total_amount": float(getattr(i, "total_amount", getattr(i, "total", 0)) or 0), "status": i.status} for i in invoices],
        "proposals": [{"id": pr.id, "service_name": pr.service_name, "final_amount": float(pr.final_amount or 0), "status": pr.status} for pr in proposals],
    }


@router.get("/segments", summary="List CRM segments")
def list_segments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.crm import CrmSegment
    rows = db.query(CrmSegment).order_by(CrmSegment.created_at.desc()).all()
    return [{"id": s.id, "name": s.name, "description": s.description, "filters_json": s.filters_json} for s in rows]


@router.post("/segments", summary="Create a dynamic CRM segment")
def create_segment(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Branch Manager"])),
):
    import json as _json
    from app.models.crm import CrmSegment

    name = (payload.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=422, detail="Segment name is required")
    seg = CrmSegment(
        name=name,
        description=payload.get("description"),
        filters_json=_json.dumps(payload.get("filters") or {}),
        branch_id=payload.get("branch_id"),
        created_by=current_user.id,
    )
    db.add(seg)
    db.commit()
    db.refresh(seg)
    return {"id": seg.id, "name": seg.name, "filters_json": seg.filters_json}


@router.get("/segments/{segment_id}/evaluate", summary="Evaluate dynamic segment against MySQL Leads")
def evaluate_segment(
    segment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import json as _json
    from app.models.crm import CrmSegment

    seg = db.query(CrmSegment).filter(CrmSegment.id == segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Segment not found")
    filters = _json.loads(seg.filters_json or "{}")
    q = db.query(Lead)
    if filters.get("industry"):
        q = q.filter(Lead.industry == filters["industry"])
    if filters.get("status"):
        q = q.filter(Lead.status == filters["status"])
    if filters.get("original_source"):
        q = q.filter(Lead.original_source == filters["original_source"])
    rows = q.all()
    return {"segment_id": seg.id, "name": seg.name, "count": len(rows), "leads": [{"id": l.id, "business_name": l.business_name, "status": l.status} for l in rows]}


@router.get("/reports/all-13", summary="All 13 database-backed CRM reports from Reference A p.13")
def get_all_13_crm_reports(
    branch_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Branch Manager", "Finance Manager"])),
):
    from collections import Counter
    from app.models.crm import LeadMeeting, LeadFollowUp, LeadProposal

    lq = db.query(Lead)
    if branch_id:
        lq = lq.filter(Lead.branch_id == branch_id)
    leads = lq.all()
    clients = db.query(Client).all()
    meetings = db.query(LeadMeeting).all()
    followups = db.query(LeadFollowUp).all()
    proposals = db.query(LeadProposal).all()

    lost_leads = [l for l in leads if l.status == "Lost"]
    converted = [l for l in leads if l.status == "Converted"]

    return {
        "lead_source_report": dict(Counter((l.original_source or "Unknown") for l in leads)),
        "qualification_report": {
            "qualified": sum(1 for l in leads if (l.score or 0) >= 50),
            "unqualified_or_pending": sum(1 for l in leads if (l.score or 0) < 50),
        },
        "lead_conversion_report": {
            "total_leads": len(leads),
            "converted": len(converted),
            "conversion_rate_pct": round((len(converted) / len(leads) * 100), 2) if leads else 0.0,
        },
        "lost_lead_report": {"total_lost": len(lost_leads)},
        "lost_reason_analysis": dict(Counter((l.lost_reason or "Unspecified") for l in lost_leads)),
        "follow_up_report": {"total_followups": len(followups)},
        "meeting_report": {"total_meetings": len(meetings)},
        "sales_revenue_report": {"total_proposal_value": float(sum((p.final_amount or 0) for p in proposals))},
        "industry_wise_lead_report": dict(Counter((l.industry or "Unspecified") for l in leads)),
        "service_wise_lead_report": dict(Counter(p.service_name for p in proposals)),
        "customer_retention_report": {"active_clients": sum(1 for c in clients if getattr(c, "status", "Active") == "Active"), "total_clients": len(clients)},
        "future_targeting_report": {"eligible_leads": sum(1 for l in leads if l.can_reapproach)},
        "pipeline_performance_report": dict(Counter((l.status or "Active") for l in leads)),
    }


@router.get("/leads/{lead_id}/followups", summary="List follow-ups for a lead")
def list_lead_followups(
    lead_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = db.query(LeadFollowup).filter(LeadFollowup.lead_id == lead_id).order_by(LeadFollowup.scheduled_at.desc()).all()
    return [
        {
            "id": r.id,
            "lead_id": r.lead_id,
            "scheduled_at": r.scheduled_at.isoformat() if r.scheduled_at else None,
            "notes": r.notes,
            "status": r.status,
            "completed_at": r.completed_at.isoformat() if getattr(r, "completed_at", None) else None,
        }
        for r in rows
    ]


@router.patch("/followups/{followup_id}", summary="Update or reschedule a lead follow-up")
def update_lead_followup(
    followup_id: str,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"])),
):
    f = db.query(LeadFollowup).filter(LeadFollowup.id == followup_id).first()
    if not f:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    if "status" in payload:
        f.status = payload["status"]
    if "notes" in payload:
        f.notes = payload["notes"]
    if "scheduled_at" in payload and payload["scheduled_at"]:
        from datetime import datetime
        f.scheduled_at = datetime.fromisoformat(payload["scheduled_at"].replace("Z", "+00:00"))
    db.commit()
    db.refresh(f)
    return {"id": f.id, "status": f.status, "notes": f.notes, "scheduled_at": f.scheduled_at.isoformat() if f.scheduled_at else None}


@router.patch("/proposals/{proposal_id}/status", summary="Update proposal lifecycle status (Draft/Sent/Viewed/Accepted/Rejected/Expired)")
def update_proposal_status(
    proposal_id: str,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Sales Manager", "Branch Manager"])),
):
    p = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Proposal not found")
    allowed = {"Draft", "Sent", "Viewed", "Accepted", "Rejected", "Expired"}
    new_status = payload.get("status")
    if new_status not in allowed:
        raise HTTPException(status_code=422, detail=f"Invalid proposal status. Allowed: {sorted(allowed)}")
    p.status = new_status
    db.commit()
    db.refresh(p)
    return {"id": p.id, "status": p.status, "final_amount": float(p.final_amount or 0)}


@router.get("/clients/{client_id}/renewals", summary="List renewal records for a client")
def list_client_renewals(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    c = db.query(Client).filter(Client.id == client_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Client not found")
    props = db.query(Proposal).filter(Proposal.client_id == client_id).all()
    return {
        "client_id": c.id,
        "company_name": c.company_name,
        "status": getattr(c, "status", "Active"),
        "proposals": [{"id": p.id, "service_name": p.service_name, "status": p.status, "final_amount": float(p.final_amount or 0)} for p in props],
    }


@router.get("/leads/{lead_id}/documents", summary="List documents attached to a lead")
def list_lead_documents(
    lead_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.crm import LeadDocument
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    docs = db.query(LeadDocument).filter(LeadDocument.lead_id == lead_id).order_by(LeadDocument.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "lead_id": d.lead_id,
            "client_id": d.client_id,
            "title": d.title,
            "category": d.category,
            "file_name": d.file_name,
            "file_url": d.file_url,
            "file_size": d.file_size,
            "mime_type": d.mime_type,
            "notes": d.notes,
            "uploaded_by": d.uploaded_by,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in docs
    ]


@router.post("/leads/{lead_id}/documents", summary="Upload a binary document to a lead")
async def create_lead_document(
    lead_id: str,
    title: str = Form(...),
    category: str = Form("General"),
    notes: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import os, uuid
    from pathlib import Path
    from app.models.crm import LeadDocument, LeadActivity

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    orig_name = os.path.basename(file.filename or "document.pdf")
    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in {".pdf", ".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=400, detail=f"Invalid file type {ext}")
    content = await file.read()
    if len(content) == 0 or len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size must be between 1 byte and 5 MB")
    sig_ok = (
        (ext == ".pdf" and content.startswith(b"%PDF-"))
        or (ext == ".png" and content.startswith(b"\x89PNG\r\n\x1a\n"))
        or (ext in {".jpg", ".jpeg"} and content.startswith(b"\xff\xd8\xff"))
        or (ext == ".webp" and content[:4] == b"RIFF" and content[8:12] == b"WEBP")
    )
    if not sig_ok:
        raise HTTPException(status_code=400, detail="File content does not match declared file extension")

    base_upload = Path(os.getenv("RAILWAY_VOLUME_MOUNT_PATH") or os.getenv("UPLOAD_DIR") or "uploads")
    upload_dir = base_upload / "crm_documents" / lead_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_path = upload_dir / f"{uuid.uuid4().hex}_{orig_name}"
    stored_path.write_bytes(content)

    doc = LeadDocument(
        lead_id=lead_id,
        client_id=getattr(lead, "converted_client_id", None),
        title=title.strip(),
        category=category.strip(),
        file_name=orig_name,
        file_url=str(stored_path),
        file_size=len(content),
        mime_type=file.content_type,
        notes=notes,
        uploaded_by=current_user.id,
    )
    db.add(doc)
    db.add(LeadActivity(
        lead_id=lead_id,
        user_id=current_user.id,
        activity_type="Document",
        summary=f"Uploaded document: {title.strip()} ({orig_name})",
    ))
    db.commit()
    db.refresh(doc)
    return {
        "id": doc.id,
        "lead_id": doc.lead_id,
        "title": doc.title,
        "category": doc.category,
        "file_name": doc.file_name,
        "file_size": doc.file_size,
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
    }


@router.get("/leads/{lead_id}/documents/{doc_id}/download", summary="Authorized download of lead document")
def download_lead_document(
    lead_id: str,
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from pathlib import Path
    from fastapi.responses import FileResponse
    from app.models.crm import LeadDocument

    doc = db.query(LeadDocument).filter(LeadDocument.id == doc_id, LeadDocument.lead_id == lead_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    p = Path(doc.file_url)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Stored file not found")
    return FileResponse(path=str(p), filename=doc.file_name)


@router.delete("/leads/{lead_id}/documents/{doc_id}", summary="Delete a lead document")
def delete_lead_document(
    lead_id: str,
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models.crm import LeadDocument
    doc = db.query(LeadDocument).filter(LeadDocument.id == doc_id, LeadDocument.lead_id == lead_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    db.delete(doc)
    db.commit()
    return {"deleted": True, "id": doc_id}


@router.post("/clients", summary="Create a client and optional Client Portal login")
def create_client_with_portal(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import uuid
    from sqlalchemy import func
    from app.models.crm import Client
    from app.models.core import Company
    from app.models.identity import Role, UserRole
    from app.core.security import get_password_hash

    company_name = (payload.get("company_name") or payload.get("name") or "").strip()
    if not company_name:
        raise HTTPException(status_code=422, detail="company_name is required")
    email = (payload.get("email") or "").strip().lower() or None
    if email and db.query(Client).filter(func.lower(func.trim(Client.email)) == email).first():
        raise HTTPException(status_code=409, detail="Client with this email already exists")
    existing_user = db.query(User).filter(func.lower(func.trim(User.email)) == email).first() if email else None
    if existing_user:
        user_roles = {ur.role.name for ur in (getattr(existing_user, "roles", None) or []) if getattr(ur, "role", None)}
        if "Client" not in user_roles:
            raise HTTPException(status_code=409, detail="User with this email already exists with a non-Client role")
    comp_id = payload.get("company_id")
    if not comp_id:
        comp = db.query(Company).first()
        comp_id = comp.id if comp else None
    client = Client(
        id=str(uuid.uuid4()),
        company_id=comp_id,
        name=company_name,
        email=email,
        phone=(payload.get("phone") or "").strip() or None,
        status="Active",
    )
    db.add(client)

    portal_created = False
    portal_password = (payload.get("portal_password") or "").strip()
    if email and portal_password:
        existing_user = db.query(User).filter(User.email == email).first()
        if not existing_user:
            u = User(
                id=str(uuid.uuid4()),
                email=email,
                password_hash=get_password_hash(portal_password),
                is_active=True,
            )
            db.add(u)
            db.flush()
            role = db.query(Role).filter(Role.name == "Client").first()
            if not role:
                role = Role(id=str(uuid.uuid4()), name="Client")
                db.add(role)
                db.flush()
            db.add(UserRole(id=str(uuid.uuid4()), user_id=u.id, role_id=role.id))
            portal_created = True

    db.commit()
    db.refresh(client)
    return {
        "id": client.id,
        "company_name": client.name,
        "email": client.email,
        "portal_login_created": portal_created,
    }


# ---------------- 6. LEAD COMMUNICATION HISTORY ----------------
COMM_ACTIVITY_TYPES = [
    "First Call", "Follow-up Call", "Incoming Call", "Outgoing Call",
    "WhatsApp Message", "WhatsApp Voice Message", "Email Sent", "Email Received",
    "In-person Meeting", "Phone Meeting", "Online Meeting", "Video Conference",
    "Proposal Discussion", "Price Negotiation", "Payment Discussion", "Other",
]


@router.get("/leads/{lead_id}/communication-history")
def list_lead_communication_history(
    lead_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.action == "LEAD_COMM_HISTORY", AuditLog.entity_id == lead_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    return {
        "activity_types": COMM_ACTIVITY_TYPES,
        "items": [_json.loads(r.details) if isinstance(r.details, str) else (r.details or {}) for r in rows],
    }


@router.post("/leads/{lead_id}/communication-history", status_code=201)
def add_lead_communication_history(
    lead_id: str,
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)

    act_type = payload.get("activity_type") or "Other"
    if act_type not in COMM_ACTIVITY_TYPES:
        raise HTTPException(status_code=422, detail=f"Invalid activity_type. Must be one of: {', '.join(COMM_ACTIVITY_TYPES)}")

    now = datetime.now(timezone.utc)
    record = {
        "activity_id": f"ACT-{_uuid.uuid4().hex[:8].upper()}",
        "lead_id": lead_id,
        "activity_date": payload.get("activity_date") or now.date().isoformat(),
        "activity_time": payload.get("activity_time") or now.strftime("%H:%M"),
        "activity_type": act_type,
        "direction": payload.get("direction") or "Outgoing",
        "contact_person": payload.get("contact_person") or getattr(lead, "contact_person", None),
        "contact_number": payload.get("contact_number") or getattr(lead, "phone", None),
        "communication_summary": payload.get("communication_summary") or "",
        "customer_response": payload.get("customer_response") or "",
        "customer_interest_level": payload.get("customer_interest_level") or "",
        "customer_objections": payload.get("customer_objections") or "",
        "requirements_discussed": payload.get("requirements_discussed") or "",
        "customer_expectations": payload.get("customer_expectations") or "",
        "next_action": payload.get("next_action") or "",
        "next_followup_date": payload.get("next_followup_date"),
        "attachments": payload.get("attachments") or [],
        "recorded_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="LEAD_COMM_HISTORY", entity_type="lead", entity_id=lead_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 7. MEETING MANAGEMENT ----------------
MEETING_STATUSES = {"Scheduled", "Completed", "Cancelled", "Rescheduled", "No-show"}
MEETING_OUTCOMES = {
    "Interested", "Highly Interested", "Requested Proposal", "Requested More Information",
    "Budget Issue", "Management Approval Required", "Wants to Discuss Later",
    "Not Interested", "Rescheduled", "No Response", "Deal Confirmed",
}


@router.get("/leads/{lead_id}/meetings-v2")
def list_lead_meetings_v2(
    lead_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.action == "LEAD_MEETING_V2", AuditLog.entity_id == lead_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    return {
        "statuses": sorted(MEETING_STATUSES),
        "outcomes": sorted(MEETING_OUTCOMES),
        "items": [_json.loads(r.details) if isinstance(r.details, str) else (r.details or {}) for r in rows],
    }


@router.post("/leads/{lead_id}/meetings-v2", status_code=201)
def create_lead_meeting_v2(
    lead_id: str,
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)

    status_val = payload.get("meeting_status") or "Scheduled"
    if status_val not in MEETING_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid meeting_status")
    outcome_val = payload.get("meeting_outcome")
    if outcome_val and outcome_val not in MEETING_OUTCOMES:
        raise HTTPException(status_code=422, detail="Invalid meeting_outcome")
    if status_val == "Completed":
        if not (payload.get("discussion_notes") and outcome_val and payload.get("next_action")):
            raise HTTPException(status_code=422, detail="Completed meetings require discussion_notes, meeting_outcome, and next_action")

    record = {
        "meeting_id": f"MTG-{_uuid.uuid4().hex[:8].upper()}",
        "lead_id": lead_id,
        "meeting_title": payload.get("meeting_title") or "Lead Meeting",
        "meeting_type": payload.get("meeting_type") or "Discovery",
        "meeting_mode": payload.get("meeting_mode") or "Video",
        "meeting_date": payload.get("meeting_date"),
        "start_time": payload.get("start_time"),
        "end_time": payload.get("end_time"),
        "meeting_location": payload.get("meeting_location"),
        "full_meeting_address": payload.get("full_meeting_address"),
        "online_meeting_link": payload.get("online_meeting_link"),
        "customer_participants": payload.get("customer_participants") or [],
        "internal_participants": payload.get("internal_participants") or [current_user.email],
        "meeting_agenda": payload.get("meeting_agenda") or "",
        "customer_requirements": payload.get("customer_requirements") or "",
        "discussion_notes": payload.get("discussion_notes") or "",
        "customer_expectations": payload.get("customer_expectations") or "",
        "budget_discussed": payload.get("budget_discussed"),
        "customer_objections": payload.get("customer_objections") or "",
        "competitor_details": payload.get("competitor_details") or "",
        "meeting_outcome": outcome_val,
        "next_action": payload.get("next_action") or "",
        "next_followup_date": payload.get("next_followup_date"),
        "meeting_status": status_val,
        "attachments": payload.get("attachments") or [],
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="LEAD_MEETING_V2", entity_type="lead", entity_id=lead_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 8. FOLLOW-UP MANAGEMENT ----------------
FOLLOWUP_STATUSES = {"Pending", "Due Today", "Completed", "Overdue", "Rescheduled", "Cancelled"}


@router.get("/leads/{lead_id}/followups-v2")
def list_lead_followups_v2(
    lead_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import date
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.action == "LEAD_FOLLOWUP_V2", AuditLog.entity_id == lead_id)
        .order_by(AuditLog.created_at.desc())
        .all()
    )
    today_iso = date.today().isoformat()
    items = []
    for r in rows:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        fdate = d.get("followup_date")
        if d.get("followup_status") in {"Pending", "Rescheduled"} and fdate:
            if fdate < today_iso:
                d["followup_status"] = "Overdue"
            elif fdate == today_iso:
                d["followup_status"] = "Due Today"
        items.append(d)
    return {"statuses": sorted(FOLLOWUP_STATUSES), "items": items}


@router.post("/leads/{lead_id}/followups-v2", status_code=201)
def create_lead_followup_v2(
    lead_id: str,
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)

    status_val = payload.get("followup_status") or "Pending"
    if status_val not in FOLLOWUP_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid followup_status")

    record = {
        "followup_id": f"FUP-{_uuid.uuid4().hex[:8].upper()}",
        "lead_id": lead_id,
        "followup_date": payload.get("followup_date"),
        "followup_time": payload.get("followup_time"),
        "followup_type": payload.get("followup_type") or "Call",
        "followup_purpose": payload.get("followup_purpose") or "",
        "previous_discussion": payload.get("previous_discussion") or "",
        "expected_customer_response": payload.get("expected_customer_response") or "",
        "priority": payload.get("priority") or "Medium",
        "assigned_employee": payload.get("assigned_employee") or current_user.email,
        "followup_status": status_val,
        "completion_notes": payload.get("completion_notes") or "",
        "next_followup_date": payload.get("next_followup_date"),
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="LEAD_FOLLOWUP_V2", entity_type="lead", entity_id=lead_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 9. 15-STAGE PIPELINE TIMING ----------------
@router.post("/leads/{lead_id}/stage-transition")
def record_stage_transition(
    lead_id: str,
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)

    new_stage = (payload.get("new_stage") or "").strip()
    if not new_stage:
        raise HTTPException(status_code=422, detail="new_stage is required")

    now = datetime.now(timezone.utc)
    existing = _json.loads(lead.profile_details) if lead.profile_details else {}
    history = existing.get("stage_history") or []
    prev_stage = existing.get("current_stage_name") or "New Lead"
    seconds_spent = 0
    if history and history[-1].get("entry_date"):
        try:
            prev_dt = datetime.fromisoformat(history[-1]["entry_date"])
            seconds_spent = int((now - prev_dt).total_seconds())
            history[-1]["exit_date"] = now.isoformat()
            history[-1]["seconds_spent"] = seconds_spent
        except ValueError:
            pass
    entry = {
        "previous_stage": prev_stage,
        "stage": new_stage,
        "entry_date": now.isoformat(),
        "exit_date": None,
        "seconds_spent": 0,
        "actor": current_user.email,
    }
    history.append(entry)
    existing["current_stage_name"] = new_stage
    existing["stage_history"] = history
    lead.profile_details = _json.dumps(existing)
    db.add(AuditLog(user_id=current_user.id, action="LEAD_STAGE_TRANSITION", entity_type="lead", entity_id=lead_id, details=_json.dumps(entry)))
    db.commit()
    return {"lead_id": lead_id, "current_stage": new_stage, "history": history}


# ---------------- 10. LOST LEAD MANAGEMENT ----------------
LOST_REASONS = {
    "Budget Too High", "Competitor Selected", "Already Working with Another Agency",
    "No Current Requirement", "Not Interested", "No Response", "Unable to Contact",
    "Business Closed", "Project Cancelled", "Service Not Available",
    "Wrong Contact Details", "Delayed Decision", "Other",
}


@router.post("/leads/{lead_id}/lost-v2")
def mark_lead_lost_v2(
    lead_id: str,
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import date
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)

    reason = (payload.get("lost_reason") or "").strip()
    if reason not in LOST_REASONS:
        raise HTTPException(status_code=422, detail=f"Invalid lost_reason. Must be one of: {', '.join(sorted(LOST_REASONS))}")

    lead.status = "Lost"
    record = {
        "lead_id": lead_id,
        "lost_date": payload.get("lost_date") or date.today().isoformat(),
        "lost_reason": reason,
        "competitor_name": payload.get("competitor_name") or "",
        "final_discussion": payload.get("final_discussion") or "",
        "lost_deal_value": payload.get("lost_deal_value"),
        "can_be_approached_again": bool(payload.get("can_be_approached_again", True)),
        "expected_reapproach_date": payload.get("expected_reapproach_date"),
        "future_opportunity_notes": payload.get("future_opportunity_notes") or "",
        "recorded_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="LEAD_LOST_V2", entity_type="lead", entity_id=lead_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 11. FUTURE TARGETING & LEAD NURTURING ----------------
TARGETING_CATEGORIES = {
    "Interested but No Budget", "Existing Agency Contract", "Wants to Start Later",
    "No Response", "Proposal Pending", "Competitor Selected", "Budget Rejected",
    "Business Expansion", "Additional Service Opportunity", "Previous Customer",
    "Contract Renewal Opportunity",
}


@router.get("/future-opportunities-v2")
def list_future_opportunities_v2(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import date
    from app.models.identity import AuditLog

    today_iso = date.today().isoformat()
    rows = db.query(AuditLog).filter(AuditLog.action == "FUTURE_TARGETING_V2").order_by(AuditLog.created_at.desc()).all()
    items = []
    for r in rows:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        d["due_for_reminder"] = bool(d.get("next_targeting_date") and d["next_targeting_date"] <= today_iso and d.get("targeting_status") != "Completed")
        items.append(d)
    return {"categories": sorted(TARGETING_CATEGORIES), "items": items}


@router.post("/future-opportunities-v2", status_code=201)
def create_future_opportunity_v2(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    cat = (payload.get("targeting_category") or "").strip()
    if cat not in TARGETING_CATEGORIES:
        raise HTTPException(status_code=422, detail=f"Invalid targeting_category. Must be one of: {', '.join(sorted(TARGETING_CATEGORIES))}")

    record = {
        "targeting_id": f"FUT-{_uuid.uuid4().hex[:8].upper()}",
        "lead_id": payload.get("lead_id"),
        "customer_id": payload.get("customer_id"),
        "next_targeting_date": payload.get("next_targeting_date"),
        "targeting_category": cat,
        "reason": payload.get("reason") or "",
        "previous_requirements": payload.get("previous_requirements") or "",
        "potential_service": payload.get("potential_service") or "",
        "expected_budget": payload.get("expected_budget"),
        "last_contacted_date": payload.get("last_contacted_date"),
        "recommended_next_action": payload.get("recommended_next_action") or "",
        "targeting_status": payload.get("targeting_status") or "Scheduled",
        "future_campaign_notes": payload.get("future_campaign_notes") or "",
        "interval_days": int(payload.get("interval_days") or 30),
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="FUTURE_TARGETING_V2", entity_type="lead", entity_id=str(record["lead_id"] or record["customer_id"] or record["targeting_id"]), details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 12. PROPOSAL & QUOTATION MANAGEMENT ----------------
PROPOSAL_STATUSES = {"Draft", "Sent", "Viewed", "Under Discussion", "Accepted", "Rejected", "Expired"}


@router.get("/proposals-v2")
def list_proposals_v2(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    rows = db.query(AuditLog).filter(AuditLog.action == "PROPOSAL_V2").order_by(AuditLog.created_at.desc()).all()
    return {
        "statuses": sorted(PROPOSAL_STATUSES),
        "items": [_json.loads(r.details) if isinstance(r.details, str) else (r.details or {}) for r in rows],
    }


@router.post("/proposals-v2", status_code=201)
def create_proposal_v2(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import date
    from app.models.identity import AuditLog

    status_val = payload.get("proposal_status") or "Draft"
    if status_val not in PROPOSAL_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid proposal_status")

    q_amt = Decimal(str(payload.get("quotation_amount") or "0.00"))
    disc = Decimal(str(payload.get("discount") or "0.00"))
    tax = Decimal(str(payload.get("tax") or "0.00"))
    final_amt = max(Decimal("0.00"), q_amt - disc + tax)

    record = {
        "proposal_id": f"PRP-{_uuid.uuid4().hex[:8].upper()}",
        "lead_id": payload.get("lead_id"),
        "service_name": payload.get("service_name") or "",
        "package_name": payload.get("package_name") or "",
        "quotation_amount": str(q_amt),
        "discount": str(disc),
        "tax": str(tax),
        "final_amount": str(final_amt),
        "proposal_creation_date": payload.get("proposal_creation_date") or date.today().isoformat(),
        "proposal_sent_date": payload.get("proposal_sent_date"),
        "valid_until": payload.get("valid_until"),
        "proposal_status": status_val,
        "customer_feedback": payload.get("customer_feedback") or "",
        "negotiated_amount": str(payload["negotiated_amount"]) if payload.get("negotiated_amount") is not None else None,
        "proposal_pdf_url": payload.get("proposal_pdf_url"),
        "approval_status": payload.get("approval_status") or "Pending",
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="PROPOSAL_V2", entity_type="proposal", entity_id=record["proposal_id"], details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 13. CUSTOMER CONVERSION & MANAGEMENT ----------------
CUSTOMER_STATUSES = {
    "Active", "Onboarding", "Service in Progress", "On Hold",
    "Renewal Due", "Completed", "Inactive", "Churned",
}


@router.post("/leads/{lead_id}/convert-v2", status_code=201)
def convert_lead_to_customer_v2(
    lead_id: str,
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)

    cust_status = payload.get("customer_status") or "Onboarding"
    if cust_status not in CUSTOMER_STATUSES:
        raise HTTPException(status_code=422, detail="Invalid customer_status")

    # Prevent duplicate customer records by email or existing conversion
    existing_client = None
    if getattr(lead, "email", None):
        existing_client = db.query(Client).filter(Client.email == lead.email).first()
    if not existing_client:
        company_id = _get_default_company_id(db)
        existing_client = Client(
            company_id=company_id,
            branch_id=lead.branch_id,
            company_name=payload.get("company_name") or lead.business_name,
            contact_person=payload.get("customer_name") or lead.contact_person,
            email=lead.email,
            phone=lead.phone,
            industry=lead.industry,
            total_deal_value=Decimal(str(payload.get("total_deal_value") or lead.estimated_value or "0.00")),
            status=cust_status,
        )
        db.add(existing_client)
        db.flush()

    lead.status = "Converted"
    profile = {
        "customer_id": existing_client.id,
        "original_lead_id": lead.id,
        "customer_name": existing_client.contact_person,
        "company_name": existing_client.company_name,
        "contact_information": {"email": existing_client.email, "phone": existing_client.phone},
        "purchased_services": payload.get("purchased_services") or [],
        "package_details": payload.get("package_details") or "",
        "contract_start_date": payload.get("contract_start_date"),
        "contract_end_date": payload.get("contract_end_date"),
        "total_deal_value": str(existing_client.total_deal_value or "0.00"),
        "payment_status": payload.get("payment_status") or "Pending",
        "invoice_history": payload.get("invoice_history") or [],
        "assigned_account_manager": payload.get("assigned_account_manager") or current_user.email,
        "communication_history": payload.get("communication_history") or [],
        "customer_satisfaction": payload.get("customer_satisfaction"),
        "renewal_date": payload.get("renewal_date"),
        "additional_requirements": payload.get("additional_requirements") or "",
        "upselling_opportunities": payload.get("upselling_opportunities") or "",
        "customer_status": cust_status,
    }
    db.add(AuditLog(user_id=current_user.id, action="CUSTOMER_PROFILE_V2", entity_type="client", entity_id=existing_client.id, details=_json.dumps(profile)))
    db.commit()
    return profile


# ---------------- 14. CUSTOMER SEGMENTATION ----------------
@router.get("/segments/v2")
def list_saved_segments_v2(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    import json as _json
    from app.models.identity import AuditLog

    rows = db.query(AuditLog).filter(AuditLog.action == "CRM_SEGMENT_V2").order_by(AuditLog.created_at.desc()).all()
    return {"items": [_json.loads(r.details) if isinstance(r.details, str) else (r.details or {}) for r in rows]}


@router.post("/segments/filter-v2")
def filter_and_save_segment_v2(
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    q = db.query(Lead).filter(Lead.is_archived == False)
    if branch_scope:
        q = q.filter(Lead.branch_id == branch_scope)
    if payload.get("industry"):
        q = q.filter(Lead.industry == payload["industry"])
    if payload.get("location"):
        q = q.filter(Lead.location == payload["location"])
    if payload.get("source"):
        q = q.filter(Lead.original_source == payload["source"])
    if payload.get("min_budget") is not None:
        q = q.filter(Lead.estimated_value >= Decimal(str(payload["min_budget"])))

    leads = q.all()
    matched = []
    now = datetime.now(timezone.utc)
    for l in leads:
        prof = _json.loads(l.profile_details) if l.profile_details else {}
        if payload.get("has_website") is False and (prof.get("website_url") or prof.get("current_website")):
            continue
        if payload.get("temperature") and (prof.get("lead_temperature") or "").lower() != str(payload["temperature"]).lower():
            continue
        if payload.get("inactive_days") and l.updated_at:
            dt = l.updated_at.replace(tzinfo=timezone.utc) if l.updated_at.tzinfo is None else l.updated_at
            if (now - dt).days < int(payload["inactive_days"]):
                continue
        matched.append({"id": l.id, "lead_code": l.lead_code, "business_name": l.business_name, "email": l.email, "phone": l.phone})

    save_name = (payload.get("save_name") or "").strip()
    if save_name:
        seg = {"segment_id": f"SEG-{_uuid.uuid4().hex[:8].upper()}", "name": save_name, "filters": payload, "count": len(matched), "created_by": current_user.email}
        db.add(AuditLog(user_id=current_user.id, action="CRM_SEGMENT_V2", entity_type="segment", entity_id=seg["segment_id"], details=_json.dumps(seg)))
        db.commit()

    return {"count": len(matched), "items": matched, "saved_as": save_name or None}


# ---------------- 15. DOCUMENT & ATTACHMENT MANAGEMENT ----------------
LEAD_DOC_CATEGORIES = {
    "Visiting Cards", "Customer Requirement Documents", "Screenshots",
    "Proposal PDFs", "Quotations", "Contracts", "Meeting Notes",
    "Reference Images", "Audio Recordings", "Other Documents",
}


@router.get("/leads/{lead_id}/documents-v2")
def list_lead_documents_v2(
    lead_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)
    rows = db.query(AuditLog).filter(AuditLog.action == "LEAD_DOC_V2", AuditLog.entity_id == lead_id).order_by(AuditLog.created_at.desc()).all()
    return {"categories": sorted(LEAD_DOC_CATEGORIES), "items": [_json.loads(r.details) if isinstance(r.details, str) else (r.details or {}) for r in rows]}


@router.post("/leads/{lead_id}/documents-v2", status_code=201)
def add_lead_document_v2(
    lead_id: str,
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    _check_branch_access(lead.branch_id, branch_scope)

    cat = payload.get("category") or "Other Documents"
    if cat not in LEAD_DOC_CATEGORIES:
        raise HTTPException(status_code=422, detail="Invalid document category")

    doc = {
        "document_id": f"DOC-{_uuid.uuid4().hex[:8].upper()}",
        "lead_id": lead_id,
        "category": cat,
        "file_name": payload.get("file_name") or "attachment",
        "file_url": payload.get("file_url") or "",
        "linked_activity_id": payload.get("linked_activity_id"),
        "uploader": current_user.email,
        "upload_date": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="LEAD_DOC_V2", entity_type="lead", entity_id=lead_id, details=_json.dumps(doc)))
    db.commit()
    return doc


# ---------------- 16. AUTOMATIC NOTIFICATIONS / AUTOMATION RULES ----------------
@router.get("/automation/rules")
def list_crm_automation_rules(current_user: User = Depends(get_current_user)):
    return {
        "rules": [
            {"trigger": "New Lead Created", "action": "Generate Lead ID", "enabled": True},
            {"trigger": "Duplicate Phone / Email", "action": "Show Duplicate Warning", "enabled": True},
            {"trigger": "Lead Qualified", "action": "Move to Qualified Pipeline", "enabled": True},
            {"trigger": "Lead Unqualified", "action": "Move to Unqualified View", "enabled": True},
            {"trigger": "Insufficient Information", "action": "Pending Qualification", "enabled": True},
            {"trigger": "Follow-up Date Reached", "action": "Generate Reminder", "enabled": True},
            {"trigger": "Follow-up Overdue", "action": "Dashboard Notification", "enabled": True},
            {"trigger": "Meeting Scheduled", "action": "Calendar Reminder", "enabled": True},
            {"trigger": "Meeting Completed", "action": "Request Meeting Outcome", "enabled": True},
            {"trigger": "Proposal Sent", "action": "Create Follow-up Task", "enabled": True},
            {"trigger": "Lead Converted", "action": "Create / Link Customer Profile", "enabled": True},
            {"trigger": "Lead Lost", "action": "Request Loss Reason", "enabled": True},
            {"trigger": "Renewal Approaching", "action": "Generate Renewal Reminder", "enabled": True},
            {"trigger": "No Interaction", "action": "Flag Inactive Lead", "enabled": True},
            {"trigger": "Future Targeting Date Reached", "action": "Add to Targeting Queue", "enabled": True},
        ]
    }


# ---------------- 17. DUPLICATE LEAD DETECTION ----------------
@router.post("/leads/check-duplicate-v2")
def check_duplicate_lead_v2(
    payload: dict,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    phone = (payload.get("primary_phone") or payload.get("phone") or "").strip()
    whatsapp = (payload.get("whatsapp_number") or "").strip()
    email = (payload.get("email") or "").strip().lower()
    website = (payload.get("company_website") or "").strip().lower()
    company = (payload.get("company_name") or payload.get("business_name") or "").strip().lower()

    q = db.query(Lead).filter(Lead.is_archived == False)
    if branch_scope:
        q = q.filter(Lead.branch_id == branch_scope)

    matches = []
    for l in q.all():
        prof = _json.loads(l.profile_details) if l.profile_details else {}
        reasons = []
        if phone and l.phone and phone == l.phone.strip():
            reasons.append("primary_phone")
        if whatsapp and prof.get("whatsapp_number") and whatsapp == str(prof.get("whatsapp_number")).strip():
            reasons.append("whatsapp_number")
        if email and l.email and email == l.email.strip().lower():
            reasons.append("email")
        if website and prof.get("website_url") and website == str(prof.get("website_url")).strip().lower():
            reasons.append("company_website")
        if company and l.business_name and company == l.business_name.strip().lower():
            reasons.append("company_name")
        if reasons:
            matches.append({"id": l.id, "lead_code": l.lead_code, "business_name": l.business_name, "email": l.email, "phone": l.phone, "matched_on": reasons})

    return {"duplicate_found": len(matches) > 0, "matches": matches, "options": ["update_existing", "link_new_enquiry"]}


# ---------------- 18. 13 CRM REPORTS & ANALYTICS ----------------
@router.get("/reports/analytics-13")
def get_13_crm_reports(
    period: str = "monthly",
    export: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import csv, io, json as _json
    from collections import defaultdict
    from datetime import datetime, timedelta, timezone
    from fastapi.responses import StreamingResponse
    from app.models.identity import AuditLog

    days_map = {"weekly": 7, "monthly": 30, "quarterly": 90, "yearly": 365}
    days = days_map.get(period.lower(), 30)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    lead_q = db.query(Lead).filter(Lead.is_archived == False)
    if branch_scope:
        lead_q = lead_q.filter(Lead.branch_id == branch_scope)
    leads = [l for l in lead_q.all() if not l.created_at or (l.created_at.replace(tzinfo=timezone.utc) if l.created_at.tzinfo is None else l.created_at) >= cutoff]

    src_counts = defaultdict(int)
    ind_counts = defaultdict(int)
    srv_counts = defaultdict(int)
    qual_counts = {"Qualified": 0, "Unqualified": 0, "Pending Qualification": 0}
    lost_reasons = defaultdict(int)

    for l in leads:
        src_counts[l.original_source or "Direct"] += 1
        ind_counts[l.industry or "Unspecified"] += 1
        prof = _json.loads(l.profile_details) if l.profile_details else {}
        srv_counts[prof.get("potential_service") or "General"] += 1
        qs = prof.get("qualification_status") or "Pending Qualification"
        qual_counts[qs] = qual_counts.get(qs, 0) + 1

    lost_rows = db.query(AuditLog).filter(AuditLog.action == "LEAD_LOST_V2").all()
    for r in lost_rows:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        lost_reasons[d.get("lost_reason") or "Other"] += 1

    total = len(leads)
    converted = sum(1 for l in leads if l.status == "Converted")
    won_deals = db.query(Deal).filter(Deal.status == "Won").all()
    revenue = float(sum((d.value or Decimal("0.00")) for d in won_deals))

    report = {
        "period": period,
        "lead_source_report": dict(src_counts),
        "qualified_vs_unqualified_report": qual_counts,
        "lead_conversion_report": {"total": total, "converted": converted, "rate_pct": round((converted / total) * 100, 2) if total else 0.0},
        "lost_lead_report": {"total_lost": sum(1 for l in leads if l.status == "Lost")},
        "lost_reason_analysis": dict(lost_reasons),
        "followup_report": {"total_followups": db.query(AuditLog).filter(AuditLog.action == "LEAD_FOLLOWUP_V2").count()},
        "meeting_report": {"total_meetings": db.query(AuditLog).filter(AuditLog.action == "LEAD_MEETING_V2").count()},
        "sales_revenue_report": {"won_revenue": revenue},
        "industry_wise_lead_report": dict(ind_counts),
        "service_wise_lead_report": dict(srv_counts),
        "customer_retention_report": {"active_clients": db.query(Client).count()},
        "future_targeting_report": {"total_targeting": db.query(AuditLog).filter(AuditLog.action == "FUTURE_TARGETING_V2").count()},
        "pipeline_performance_report": {"stage_transitions": db.query(AuditLog).filter(AuditLog.action == "LEAD_STAGE_TRANSITION").count()},
    }

    if export and export.lower() == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Report", "Data"])
        for k, v in report.items():
            w.writerow([k, _json.dumps(v)])
        buf.seek(0)
        return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=crm_reports_{period}.csv"})

    return report


# ---------------- 22. CENTRALIZED CUSTOMER 360 PROFILE ----------------
@router.get("/clients/{client_id}/360")
def get_customer_360_profile(
    client_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Customer not found")
    _check_branch_access(client.branch_id, branch_scope)

    lead = db.query(Lead).filter(Lead.email == client.email).first() if getattr(client, "email", None) else None
    lead_id = lead.id if lead else None

    def _logs(action: str, entity_id: str):
        rows = db.query(AuditLog).filter(AuditLog.action == action, AuditLog.entity_id == entity_id).order_by(AuditLog.created_at.desc()).all()
        return [_json.loads(r.details) if isinstance(r.details, str) else (r.details or {}) for r in rows]

    return {
        "customer": {
            "id": client.id,
            "company_name": client.company_name,
            "contact_person": client.contact_person,
            "email": client.email,
            "phone": client.phone,
            "industry": client.industry,
            "status": client.status,
            "total_deal_value": float(client.total_deal_value or 0),
        },
        "customer_profile_v2": _logs("CUSTOMER_PROFILE_V2", client.id),
        "original_lead": {"id": lead.id, "lead_code": lead.lead_code, "status": lead.status} if lead else None,
        "communication_history": _logs("LEAD_COMM_HISTORY", lead_id) if lead_id else [],
        "meetings": _logs("LEAD_MEETING_V2", lead_id) if lead_id else [],
        "followups": _logs("LEAD_FOLLOWUP_V2", lead_id) if lead_id else [],
        "stage_history": _logs("LEAD_STAGE_TRANSITION", lead_id) if lead_id else [],
        "documents": _logs("LEAD_DOC_V2", lead_id) if lead_id else [],
        "lost_history": _logs("LEAD_LOST_V2", lead_id) if lead_id else [],
        "future_targeting": _logs("FUTURE_TARGETING_V2", lead_id) if lead_id else [],
    }
