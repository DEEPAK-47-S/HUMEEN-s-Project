from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from decimal import Decimal


# ---------------- VENDORS ----------------
class VendorCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    gstin: Optional[str] = Field(None, max_length=50)
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class VendorResponse(BaseModel):
    id: str
    company_id: str
    name: str
    gstin: Optional[str] = None
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------- PURCHASE REQUESTS ----------------
class PurchaseRequestItemCreate(BaseModel):
    description: str = Field(..., min_length=2, max_length=255)
    quantity: Decimal = Field(Decimal("1.00"), ge=Decimal("0.01"))
    estimated_unit_price: Decimal = Field(..., ge=Decimal("0.00"))


class PurchaseRequestItemResponse(BaseModel):
    id: str
    purchase_request_id: str
    description: str
    quantity: Decimal
    estimated_unit_price: Decimal
    estimated_total: Decimal

    class Config:
        from_attributes = True


class PurchaseRequestCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    vendor_name: str = Field(..., min_length=2, max_length=150)
    estimated_budget: Decimal = Field(..., ge=Decimal("0.00"))
    branch_id: Optional[str] = None
    justification: Optional[str] = None
    items: Optional[List[PurchaseRequestItemCreate]] = None


class PurchaseRequestResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    pr_number: str
    title: str
    requested_by: Optional[str] = None
    vendor_id: Optional[str] = None
    vendor_name: Optional[str] = None
    estimated_budget: Decimal
    status: str
    justification: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime
    items: List[PurchaseRequestItemResponse] = []

    class Config:
        from_attributes = True


# ---------------- PURCHASE ORDERS ----------------
class PurchaseOrderResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    pr_id: Optional[str] = None
    vendor_id: Optional[str] = None
    po_number: str
    total_amount: Decimal
    status: str
    issued_by: Optional[str] = None
    issued_at: datetime

    class Config:
        from_attributes = True


class ProcurementSummaryResponse(BaseModel):
    total_vendors: int
    pending_requests: int
    approved_orders: int
    total_po_value: float
