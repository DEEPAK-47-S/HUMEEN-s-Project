from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from decimal import Decimal

from app.database.session import get_db
from app.models.core import Company
from app.models.identity import User
from app.models.procurement import (
    Vendor, PurchaseRequest, PurchaseRequestItem, PurchaseOrder
)
from app.schemas.procurement import (
    VendorCreate, VendorResponse,
    PurchaseRequestCreate, PurchaseRequestResponse,
    PurchaseOrderResponse, ProcurementSummaryResponse
)
from app.services.procurement_service import ProcurementService
from app.middleware.auth_middleware import (
    get_current_user, require_roles, get_branch_scope, get_user_roles
)

router = APIRouter()

PROCUREMENT_ROLES = ["Founder", "Super Admin", "Branch Manager", "Finance Manager"]
FOUNDER_ROLES = ["Founder", "Super Admin"]


def _get_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id


# ---------------- DASHBOARD SUMMARY ----------------
@router.get("/summary", response_model=ProcurementSummaryResponse)
def get_procurement_summary(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(PROCUREMENT_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    vendors_count = db.query(Vendor).filter(Vendor.company_id == comp_id, Vendor.is_active == True).count()

    pr_query = db.query(PurchaseRequest).filter(PurchaseRequest.company_id == comp_id)
    if branch_scope:
        pr_query = pr_query.filter(PurchaseRequest.branch_id == branch_scope)
    pending_pr = pr_query.filter(PurchaseRequest.status == "SUBMITTED").count()

    po_query = db.query(PurchaseOrder).filter(PurchaseOrder.company_id == comp_id)
    if branch_scope:
        po_query = po_query.filter(PurchaseOrder.branch_id == branch_scope)
    approved_po = po_query.count()

    po_sum = po_query.with_entities(func.sum(PurchaseOrder.total_amount)).scalar() or Decimal("0.00")

    return {
        "total_vendors": vendors_count,
        "pending_requests": pending_pr,
        "approved_orders": approved_po,
        "total_po_value": float(po_sum),
    }


# ---------------- VENDORS ----------------
@router.get("/vendors", response_model=List[VendorResponse])
def list_vendors(
    current_user: User = Depends(require_roles(PROCUREMENT_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    vendors = db.query(Vendor).filter(Vendor.company_id == comp_id).order_by(Vendor.name).all()
    return vendors


@router.post("/vendors", response_model=VendorResponse, status_code=status.HTTP_201_CREATED)
def create_vendor(
    payload: VendorCreate,
    current_user: User = Depends(require_roles(PROCUREMENT_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    vendor = Vendor(
        company_id=comp_id,
        name=payload.name,
        gstin=payload.gstin,
        contact_person=payload.contact_person,
        email=payload.email,
        phone=payload.phone,
        address=payload.address,
        is_active=True,
    )
    db.add(vendor)
    db.commit()
    db.refresh(vendor)
    return vendor


# ---------------- PURCHASE REQUESTS ----------------
@router.get("/purchase-requests")
def list_purchase_requests(
    status: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(PROCUREMENT_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(PurchaseRequest).filter(PurchaseRequest.company_id == comp_id)

    if branch_scope:
        query = query.filter(PurchaseRequest.branch_id == branch_scope)
    if status:
        query = query.filter(func.upper(PurchaseRequest.status) == status.upper())
    if search:
        s = f"%{search}%"
        query = query.filter(
            (PurchaseRequest.pr_number.ilike(s)) | (PurchaseRequest.title.ilike(s)) | (PurchaseRequest.vendor_name.ilike(s))
        )

    total = query.count()
    prs = (
        query.order_by(PurchaseRequest.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "requests": [PurchaseRequestResponse.from_orm(pr) for pr in prs],
    }


@router.get("/purchase-requests/{pr_id}", response_model=PurchaseRequestResponse)
def get_purchase_request_detail(
    pr_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(PROCUREMENT_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(PurchaseRequest).filter(
        (PurchaseRequest.id == pr_id) | (PurchaseRequest.pr_number == pr_id),
        PurchaseRequest.company_id == comp_id,
    )
    if branch_scope:
        query = query.filter(PurchaseRequest.branch_id == branch_scope)
    pr = query.first()

    if not pr:
        raise HTTPException(status_code=404, detail="Purchase request not found")
    return pr


@router.post("/purchase-requests", response_model=PurchaseRequestResponse, status_code=status.HTTP_201_CREATED)
def create_purchase_request(
    payload: PurchaseRequestCreate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(PROCUREMENT_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    target_branch = branch_scope or payload.branch_id or current_user.default_branch_id
    items_data = [item.dict() for item in payload.items] if payload.items else None

    try:
        pr = ProcurementService.create_purchase_request(
            db=db,
            company_id=comp_id,
            title=payload.title,
            vendor_name=payload.vendor_name,
            estimated_budget=payload.estimated_budget,
            items=items_data,
            branch_id=target_branch,
            justification=payload.justification,
            user_id=current_user.id,
        )
        return pr
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/purchase-requests/{pr_id}/approve", response_model=PurchaseOrderResponse)
def approve_purchase_request(
    pr_id: str,
    notes: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FOUNDER_ROLES)),  # Enforce Level B Founder approval
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    try:
        po = ProcurementService.approve_purchase_request(
            db=db,
            company_id=comp_id,
            pr_id=pr_id,
            user_id=current_user.id,
            notes=notes,
        )
        return po
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ---------------- PURCHASE ORDERS ----------------
@router.get("/purchase-orders", response_model=List[PurchaseOrderResponse])
def list_purchase_orders(
    status: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(PROCUREMENT_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(PurchaseOrder).filter(PurchaseOrder.company_id == comp_id)
    if branch_scope:
        query = query.filter(PurchaseOrder.branch_id == branch_scope)
    if status:
        query = query.filter(func.upper(PurchaseOrder.status) == status.upper())

    pos = query.order_by(PurchaseOrder.issued_at.desc()).all()
    return pos


@router.get("/purchase-orders/{po_id}", response_model=PurchaseOrderResponse)
def get_purchase_order_detail(
    po_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(PROCUREMENT_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(PurchaseOrder).filter(
        (PurchaseOrder.id == po_id) | (PurchaseOrder.po_number == po_id),
        PurchaseOrder.company_id == comp_id,
    )
    if branch_scope:
        query = query.filter(PurchaseOrder.branch_id == branch_scope)
    po = query.first()

    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    return po
