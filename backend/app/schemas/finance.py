from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import date, datetime
from decimal import Decimal


# ---------------- INVOICE ITEMS ----------------
class InvoiceItemBase(BaseModel):
    description: str = Field(..., min_length=2, max_length=255)
    hsn_sac_code: str = Field("998313", max_length=20)
    quantity: Decimal = Field(Decimal("1.00"), ge=Decimal("0.01"))
    unit_price: Decimal = Field(..., ge=Decimal("0.00"))
    discount_amount: Decimal = Field(Decimal("0.00"), ge=Decimal("0.00"))
    tax_rate: Decimal = Field(Decimal("18.00"), ge=Decimal("0.00"), le=Decimal("100.00"))


class InvoiceItemCreate(InvoiceItemBase):
    pass


class InvoiceItemResponse(InvoiceItemBase):
    id: str
    invoice_id: str
    cgst_rate: Decimal
    sgst_rate: Decimal
    igst_rate: Decimal
    cgst_amount: Decimal
    sgst_amount: Decimal
    igst_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal

    class Config:
        from_attributes = True


# ---------------- INVOICES ----------------
class InvoiceCreate(BaseModel):
    client_name: str = Field(..., min_length=2, max_length=150)
    client_id: Optional[str] = None
    branch_id: Optional[str] = None
    issue_date: Optional[date] = None
    due_days: int = Field(30, ge=1, le=365)
    place_of_supply: str = Field("Tamil Nadu", max_length=100)
    is_interstate: bool = False
    gstin: Optional[str] = None
    notes: Optional[str] = None
    items: List[InvoiceItemCreate] = Field(..., min_items=1)


class InvoiceUpdate(BaseModel):
    client_name: Optional[str] = Field(None, min_length=2, max_length=150)
    place_of_supply: Optional[str] = None
    is_interstate: Optional[bool] = None
    gstin: Optional[str] = None
    notes: Optional[str] = None


class InvoiceResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    client_id: Optional[str] = None
    client_name: str
    invoice_number: str
    status: str
    issue_date: date
    due_date: date
    currency: str
    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    paid_amount: Decimal
    balance_due: Decimal
    place_of_supply: Optional[str] = None
    is_interstate: bool
    gstin: Optional[str] = None
    notes: Optional[str] = None
    created_by: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime
    items: List[InvoiceItemResponse] = []

    class Config:
        from_attributes = True


# ---------------- PAYMENTS ----------------
class PaymentCreate(BaseModel):
    amount: Decimal = Field(..., gt=Decimal("0.00"))
    payment_mode: str = Field("Bank Transfer", max_length=30)
    reference_number: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None


class PaymentResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    invoice_id: str
    payment_number: str
    amount: Decimal
    payment_date: date
    payment_mode: str
    reference_number: Optional[str] = None
    notes: Optional[str] = None
    status: str
    recorded_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------- CASH FLOW & SUMMARY ----------------
class CashFlowResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    entry_type: str
    amount: Decimal
    entry_date: date
    category: str
    bank_account: str
    description: str
    reference_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class FinanceSummaryResponse(BaseModel):
    company_id: str
    branch_id: Optional[str] = "ALL"
    total_receivables: float
    total_payables: float
    net_operating_cash: float
    active_currency: str = "INR"
    unreconciled_transactions: int = 0
