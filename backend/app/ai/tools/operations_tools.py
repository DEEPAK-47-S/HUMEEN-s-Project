import logging
from decimal import Decimal
from typing import Dict, Any, Optional
from app.ai.context import AIExecutionContext
from app.services.procurement_service import ProcurementService

logger = logging.getLogger("humeen.ai.tools.operations")


def get_purchase_requests(
    context: AIExecutionContext,
    status: Optional[str] = None
) -> Dict[str, Any]:
    """
    Lists company purchase orders and vendor requests from real database.
    Level A - Read tool.
    """
    if context.db:
        return ProcurementService.get_purchase_requests(
            db=context.db,
            company_id=context.company_id,
            branch_id=context.branch_scope,
            status=status,
        )
    return {"count": 0, "requests": []}


def get_inventory_summary(
    context: AIExecutionContext
) -> Dict[str, Any]:
    """
    Retrieves IT hardware asset inventory, allocations, and warranty status from database.
    Level A - Read tool.
    """
    if context.db:
        return ProcurementService.get_inventory_summary(
            db=context.db,
            company_id=context.company_id,
            branch_id=context.branch_scope,
        )
    return {
        "total_assets_tracked": 0,
        "assigned_to_staff": 0,
        "unassigned_buffer": 0,
        "categories": {},
        "critical_reorder_alerts": 0,
    }


def create_purchase_request(
    context: AIExecutionContext,
    vendor_name: str,
    item_description: str,
    estimated_budget: float,
    justification: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Creates and persists a new purchase request for equipment or services in the database.
    Level A - Safe write tool.
    """
    dec_budget = Decimal(str(estimated_budget))

    if context.db:
        pr = ProcurementService.create_purchase_request(
            db=context.db,
            company_id=context.company_id,
            title=item_description,
            vendor_name=vendor_name,
            estimated_budget=dec_budget,
            branch_id=context.branch_scope,
            justification=justification,
            user_id=context.user_id,
        )
        return {
            "request_id": pr.id,
            "po_number": pr.pr_number,
            "pr_number": pr.pr_number,
            "vendor": pr.vendor_name,
            "item": pr.title,
            "budget": float(pr.estimated_budget),
            "estimated_budget": float(pr.estimated_budget),
            "status": pr.status,
            "created_by": context.user_id,
            "message": f"Purchase request {pr.pr_number} for '{item_description}' (₹{float(pr.estimated_budget):,.2f}) persisted in database.",
        }

    return {
        "request_id": f"po-{context.company_id[:4].lower()}-004",
        "po_number": "PO-2026-004",
        "vendor": vendor_name,
        "item": item_description,
        "budget": estimated_budget,
        "estimated_budget": estimated_budget,
        "status": "SUBMITTED",
        "created_by": context.user_id,
        "message": f"Purchase request for '{item_description}' (₹{estimated_budget:,.2f}) created.",
    }


def approve_purchase_request(
    context: AIExecutionContext,
    pr_id: str,
    notes: Optional[str] = None
) -> Dict[str, Any]:
    """
    Approves purchase requisition and generates official Purchase Order in the database.
    Level B - Sensitive tool requiring Human Approval.
    """
    if context.db:
        po = ProcurementService.approve_purchase_request(
            db=context.db,
            company_id=context.company_id,
            pr_id=pr_id,
            user_id=context.user_id,
            notes=notes,
        )
        return {
            "pr_id": pr_id,
            "po_id": po.id,
            "po_number": po.po_number,
            "action": "PURCHASE_ORDER_ISSUED",
            "approved_by": context.user_id,
            "status": po.status,
            "total_amount": float(po.total_amount),
            "notes": notes or "Approved for procurement issuance.",
        }

    return {
        "pr_id": pr_id,
        "po_number": "PO-2026-0099",
        "action": "PURCHASE_ORDER_ISSUED",
        "approved_by": context.user_id,
        "status": "ISSUED",
        "notes": notes or "Approved for procurement issuance.",
    }


def get_vendors(
    context: AIExecutionContext,
) -> Dict[str, Any]:
    """
    Lists registered procurement vendors.
    Level A - Read tool.
    """
    if context.db:
        from app.models.procurement import Vendor
        vendors = context.db.query(Vendor).filter(Vendor.company_id == context.company_id).all()
        return {
            "vendor_count": len(vendors),
            "vendors": [
                {
                    "id": v.id,
                    "name": v.name,
                    "vendor_code": v.vendor_code,
                    "category": v.category,
                    "contact_person": v.contact_person,
                    "email": v.email,
                }
                for v in vendors
            ],
        }
    return {"vendor_count": 0, "vendors": []}


def get_inventory_items(
    context: AIExecutionContext,
    category: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Lists company inventory hardware items with stock levels.
    Level A - Read tool.
    """
    if context.db:
        from app.models.procurement import InventoryItem
        query = context.db.query(InventoryItem).filter(InventoryItem.company_id == context.company_id)
        if category:
            query = query.filter(InventoryItem.category == category)
        if search:
            query = query.filter(InventoryItem.name.ilike(f"%{search}%") | InventoryItem.item_code.ilike(f"%{search}%"))
        items = query.all()
        return {
            "total_items": len(items),
            "items": [
                {
                    "item_code": it.item_code,
                    "name": it.name,
                    "category": it.category,
                    "current_stock": it.current_stock,
                    "reorder_level": it.reorder_level,
                    "unit_cost": float(it.unit_cost or 0),
                }
                for it in items
            ],
        }
    return {"total_items": 0, "items": []}


def log_stock_movement(
    context: AIExecutionContext,
    item_code: str,
    movement_type: str,
    quantity: int,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Logs stock movement (IN/OUT) for an inventory asset.
    Level A - Safe write tool.
    """
    if context.db:
        mov = ProcurementService.record_stock_movement(
            db=context.db,
            company_id=context.company_id,
            item_code=item_code,
            movement_type=movement_type,
            quantity=quantity,
            branch_id=context.branch_scope,
            notes=notes,
            user_id=context.user.id if context.user else None,
        )
        return {
            "status": "STOCK_MOVEMENT_RECORDED",
            "item_code": item_code,
            "movement_type": mov.movement_type,
            "quantity": mov.quantity,
        }
    return {
        "status": "MOCK_MOVEMENT_RECORDED",
        "item_code": item_code,
        "quantity": quantity,
    }

