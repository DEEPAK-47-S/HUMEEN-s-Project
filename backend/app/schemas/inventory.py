from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from decimal import Decimal


# ---------------- INVENTORY ITEMS ----------------
class InventoryItemCreate(BaseModel):
    item_code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=150)
    category: str = Field("IT Equipment", max_length=50)
    unit: str = Field("Unit", max_length=20)
    current_stock: int = Field(0, ge=0)
    reorder_level: int = Field(5, ge=0)
    unit_cost: Decimal = Field(Decimal("0.00"), ge=Decimal("0.00"))
    branch_id: Optional[str] = None


class InventoryItemResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    item_code: str
    name: str
    category: str
    unit: str
    current_stock: int
    reorder_level: int
    unit_cost: Decimal
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---------------- STOCK MOVEMENTS ----------------
class StockMovementCreate(BaseModel):
    item_code: str = Field(..., min_length=2, max_length=50)
    movement_type: str = Field(..., pattern="^(IN|OUT|ADJUSTMENT)$")
    quantity: int = Field(..., gt=0)
    branch_id: Optional[str] = None
    notes: Optional[str] = None


class StockMovementResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    inventory_item_id: str
    movement_type: str
    quantity: int
    unit_cost: Decimal
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    notes: Optional[str] = None
    recorded_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class InventorySummaryResponse(BaseModel):
    total_items: int
    total_units_in_stock: int
    low_stock_items: int
    inventory_valuation: float
