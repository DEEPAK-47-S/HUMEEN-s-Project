from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from decimal import Decimal

from app.database.session import get_db
from app.models.core import Company
from app.models.identity import User
from app.models.procurement import InventoryItem, StockMovement
from app.schemas.inventory import (
    InventoryItemCreate, InventoryItemResponse,
    StockMovementCreate, StockMovementResponse,
    InventorySummaryResponse
)
from app.services.procurement_service import ProcurementService
from app.middleware.auth_middleware import (
    get_current_user, require_roles, get_branch_scope, get_user_roles
)

router = APIRouter()

INVENTORY_ROLES = ["Founder", "Super Admin", "Branch Manager", "Finance Manager"]


def _get_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id


# ---------------- DASHBOARD SUMMARY ----------------
@router.get("/summary", response_model=InventorySummaryResponse)
def get_inventory_summary(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(INVENTORY_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(InventoryItem).filter(InventoryItem.company_id == comp_id)
    if branch_scope:
        query = query.filter(InventoryItem.branch_id == branch_scope)

    items = query.all()
    total_items = len(items)
    total_units = sum(i.current_stock for i in items)
    low_stock = sum(1 for i in items if i.current_stock <= i.reorder_level)
    valuation = sum(float(i.unit_cost) * i.current_stock for i in items)

    return {
        "total_items": total_items,
        "total_units_in_stock": total_units,
        "low_stock_items": low_stock,
        "inventory_valuation": round(valuation, 2),
    }


# ---------------- INVENTORY ITEMS ----------------
@router.get("/items")
def list_inventory_items(
    category: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(INVENTORY_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(InventoryItem).filter(InventoryItem.company_id == comp_id)

    if branch_scope:
        query = query.filter(InventoryItem.branch_id == branch_scope)
    if category:
        query = query.filter(InventoryItem.category == category)
    if search:
        s = f"%{search}%"
        query = query.filter(
            (InventoryItem.item_code.ilike(s)) | (InventoryItem.name.ilike(s))
        )

    total = query.count()
    items = (
        query.order_by(InventoryItem.name)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": [InventoryItemResponse.from_orm(item) for item in items],
    }


@router.get("/items/{item_id}", response_model=InventoryItemResponse)
def get_inventory_item_detail(
    item_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(INVENTORY_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(InventoryItem).filter(
        (InventoryItem.id == item_id) | (InventoryItem.item_code == item_id),
        InventoryItem.company_id == comp_id,
    )
    if branch_scope:
        query = query.filter(InventoryItem.branch_id == branch_scope)
    item = query.first()

    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found")
    return item


@router.post("/items", response_model=InventoryItemResponse, status_code=status.HTTP_201_CREATED)
def create_inventory_item(
    payload: InventoryItemCreate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(INVENTORY_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    target_branch = branch_scope or payload.branch_id or current_user.default_branch_id

    # Check for existing code
    existing = db.query(InventoryItem).filter(
        InventoryItem.item_code == payload.item_code,
        InventoryItem.company_id == comp_id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Item with code '{payload.item_code}' already exists")

    item = InventoryItem(
        company_id=comp_id,
        branch_id=target_branch,
        item_code=payload.item_code,
        name=payload.name,
        category=payload.category,
        unit=payload.unit,
        current_stock=payload.current_stock,
        reorder_level=payload.reorder_level,
        unit_cost=payload.unit_cost,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


# ---------------- STOCK MOVEMENTS ----------------
@router.post("/movement", response_model=StockMovementResponse, status_code=status.HTTP_201_CREATED)
def record_stock_movement(
    payload: StockMovementCreate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(INVENTORY_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    target_branch = branch_scope or payload.branch_id or current_user.default_branch_id

    try:
        mov = ProcurementService.record_stock_movement(
            db=db,
            company_id=comp_id,
            item_code=payload.item_code,
            movement_type=payload.movement_type,
            quantity=payload.quantity,
            branch_id=target_branch,
            notes=payload.notes,
            user_id=current_user.id,
        )
        return mov
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/movements", response_model=List[StockMovementResponse])
def list_stock_movements(
    limit: int = Query(50, ge=1, le=200),
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(INVENTORY_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(StockMovement).filter(StockMovement.company_id == comp_id)
    if branch_scope:
        query = query.filter(StockMovement.branch_id == branch_scope)

    movements = query.order_by(StockMovement.created_at.desc()).limit(limit).all()
    return movements
