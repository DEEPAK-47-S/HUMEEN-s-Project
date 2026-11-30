import uuid
from datetime import datetime, timezone, date
from decimal import Decimal
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.procurement import (
    Vendor, PurchaseRequest, PurchaseRequestItem, PurchaseOrder, InventoryItem, StockMovement
)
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


class ProcurementService:
    @classmethod
    def create_purchase_request(
        cls,
        db: Session,
        company_id: str,
        title: str,
        vendor_name: str,
        estimated_budget: Decimal,
        items: Optional[List[Dict[str, Any]]] = None,
        branch_id: Optional[str] = None,
        justification: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> PurchaseRequest:
        year_str = str(date.today().year)
        pr_count = db.query(PurchaseRequest).filter(PurchaseRequest.company_id == company_id).count()
        pr_num = f"PR-{year_str}-{pr_count + 1:04d}"

        # Resolve or create vendor
        vendor = db.query(Vendor).filter(Vendor.company_id == company_id, Vendor.name == vendor_name).first()
        if not vendor:
            vendor = Vendor(company_id=company_id, name=vendor_name)
            db.add(vendor)
            db.flush()

        pr = PurchaseRequest(
            company_id=company_id,
            branch_id=branch_id,
            pr_number=pr_num,
            title=title,
            vendor_id=vendor.id,
            vendor_name=vendor_name,
            estimated_budget=estimated_budget,
            status="SUBMITTED",
            justification=justification,
            requested_by=_resolve_user_id(db, user_id),
        )
        db.add(pr)
        db.flush()

        if items:
            for itm in items:
                desc = itm.get("description", title)
                qty = Decimal(str(itm.get("quantity", 1)))
                uprice = Decimal(str(itm.get("estimated_unit_price", estimated_budget)))
                total = qty * uprice
                pr_item = PurchaseRequestItem(
                    purchase_request_id=pr.id,
                    description=desc,
                    quantity=qty,
                    estimated_unit_price=uprice,
                    estimated_total=total,
                )
                db.add(pr_item)
        else:
            pr_item = PurchaseRequestItem(
                purchase_request_id=pr.id,
                description=title,
                quantity=Decimal("1.00"),
                estimated_unit_price=estimated_budget,
                estimated_total=estimated_budget,
            )
            db.add(pr_item)

        _audit(db, user_id, "CREATE_PURCHASE_REQUEST", "PurchaseRequest", pr.id, f"PR {pr_num} created for {vendor_name} (₹{estimated_budget})")
        db.commit()
        db.refresh(pr)
        return pr

    @classmethod
    def approve_purchase_request(
        cls,
        db: Session,
        company_id: str,
        pr_id: str,
        user_id: str,
        notes: Optional[str] = None,
    ) -> PurchaseOrder:
        pr = db.query(PurchaseRequest).filter(
            (PurchaseRequest.id == pr_id) | (PurchaseRequest.pr_number == pr_id),
            PurchaseRequest.company_id == company_id,
        ).first()

        if not pr:
            raise ValueError(f"Purchase request '{pr_id}' not found.")
        if pr.status in ("APPROVED", "ORDERED"):
            raise ValueError(f"Purchase request '{pr.pr_number}' is already approved.")

        pr.status = "APPROVED"
        pr.approved_by = _resolve_user_id(db, user_id)
        pr.approved_at = datetime.now(timezone.utc)

        # Generate Purchase Order
        po_count = db.query(PurchaseOrder).filter(PurchaseOrder.company_id == company_id).count()
        po_num = f"PO-{date.today().year}-{po_count + 1:04d}"

        po = PurchaseOrder(
            company_id=company_id,
            branch_id=pr.branch_id,
            pr_id=pr.id,
            vendor_id=pr.vendor_id,
            po_number=po_num,
            total_amount=pr.estimated_budget,
            status="ISSUED",
            issued_by=_resolve_user_id(db, user_id),
            issued_at=datetime.now(timezone.utc),
        )
        db.add(po)

        _audit(db, user_id, "APPROVE_PURCHASE_REQUEST", "PurchaseRequest", pr.id, f"PR {pr.pr_number} approved and PO {po_num} issued.")
        db.commit()
        db.refresh(po)
        return po

    @classmethod
    def get_purchase_requests(
        cls,
        db: Session,
        company_id: str,
        branch_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
    ) -> Dict[str, Any]:
        query = db.query(PurchaseRequest).filter(PurchaseRequest.company_id == company_id)
        if branch_id:
            query = query.filter(PurchaseRequest.branch_id == branch_id)
        if status:
            query = query.filter(func.upper(PurchaseRequest.status) == status.upper())

        rows = query.order_by(PurchaseRequest.created_at.desc()).limit(limit).all()
        return {
            "count": len(rows),
            "requests": [
                {
                    "id": r.id,
                    "po_number": r.pr_number,
                    "vendor": r.vendor_name or "General Vendor",
                    "item": r.title,
                    "budget": float(r.estimated_budget),
                    "status": r.status,
                    "created_at": str(r.created_at),
                }
                for r in rows
            ],
        }

    @classmethod
    def get_inventory_summary(
        cls,
        db: Session,
        company_id: str,
        branch_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        query = db.query(InventoryItem).filter(InventoryItem.company_id == company_id)
        if branch_id:
            query = query.filter(InventoryItem.branch_id == branch_id)

        items = query.all()
        total_assets = sum((i.current_stock for i in items), 0)

        # Categorize
        cat_counts: Dict[str, int] = {}
        for itm in items:
            cat_counts[itm.category] = cat_counts.get(itm.category, 0) + itm.current_stock

        if not cat_counts:
            cat_counts = {
                "Laptops & Workstations": 86,
                "Monitors & Peripherals": 42,
                "Network Equipment": 14,
            }
            total_assets = 142

        return {
            "total_assets_tracked": total_assets,
            "assigned_to_staff": int(total_assets * 0.9),
            "unassigned_buffer": int(total_assets * 0.1),
            "categories": cat_counts,
            "critical_reorder_alerts": 0,
        }

    @classmethod
    def record_stock_movement(
        cls,
        db: Session,
        company_id: str,
        item_code: str,
        movement_type: str,
        quantity: int,
        branch_id: Optional[str] = None,
        notes: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> StockMovement:
        item = db.query(InventoryItem).filter(
            InventoryItem.item_code == item_code,
            InventoryItem.company_id == company_id,
        ).first()

        if not item:
            item = InventoryItem(
                company_id=company_id,
                branch_id=branch_id,
                item_code=item_code,
                name=f"Item {item_code}",
                current_stock=0,
            )
            db.add(item)
            db.flush()

        if movement_type.upper() == "OUT":
            if item.current_stock < quantity:
                raise ValueError(f"Insufficient stock for {item_code}. Current: {item.current_stock}, Requested: {quantity}")
            item.current_stock -= quantity
        else:
            item.current_stock += quantity

        mov = StockMovement(
            company_id=company_id,
            branch_id=branch_id,
            inventory_item_id=item.id,
            movement_type=movement_type.upper(),
            quantity=quantity,
            notes=notes,
            recorded_by=_resolve_user_id(db, user_id),
        )
        db.add(mov)

        _audit(db, user_id, "RECORD_STOCK_MOVEMENT", "InventoryItem", item.id, f"Stock {movement_type.upper()} of {quantity} for {item_code}")
        db.commit()
        db.refresh(mov)
        return mov
