import uuid
from datetime import datetime, date, timezone
from decimal import Decimal
from sqlalchemy import Column, String, DateTime, Date, Boolean, ForeignKey, Text, Integer, Numeric
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    client_name = Column(String(150), nullable=False)

    invoice_number = Column(String(50), nullable=False, unique=True, index=True)
    status = Column(String(30), default="Draft", index=True)  # Draft, Issued, Partially Paid, Paid, Overdue, Cancelled
    issue_date = Column(Date, default=date.today)
    due_date = Column(Date, nullable=False)
    currency = Column(String(10), default="INR")

    subtotal = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    tax_amount = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    total_amount = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    paid_amount = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    balance_due = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)

    # Tax & Place of Supply (Dynamic GST calculation)
    place_of_supply = Column(String(100), default="Tamil Nadu")
    is_interstate = Column(Boolean, default=False)
    gstin = Column(String(50), nullable=True)

    notes = Column(Text, nullable=True)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="invoice", cascade="all, delete-orphan")


class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    invoice_id = Column(String(36), ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)

    description = Column(String(255), nullable=False)
    hsn_sac_code = Column(String(20), default="998313")  # IT & Software Consulting SAC
    quantity = Column(Numeric(10, 2), default=Decimal("1.00"), nullable=False)
    unit_price = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    discount_amount = Column(Numeric(14, 2), default=Decimal("0.00"))

    # Configurable Tax rates
    tax_rate = Column(Numeric(5, 2), default=Decimal("18.00"))  # e.g. 18.00%
    cgst_rate = Column(Numeric(5, 2), default=Decimal("9.00"))
    sgst_rate = Column(Numeric(5, 2), default=Decimal("9.00"))
    igst_rate = Column(Numeric(5, 2), default=Decimal("0.00"))

    cgst_amount = Column(Numeric(14, 2), default=Decimal("0.00"))
    sgst_amount = Column(Numeric(14, 2), default=Decimal("0.00"))
    igst_amount = Column(Numeric(14, 2), default=Decimal("0.00"))
    tax_amount = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    total_amount = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)

    invoice = relationship("Invoice", back_populates="items")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    invoice_id = Column(String(36), ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False, index=True)

    payment_number = Column(String(50), nullable=False, unique=True, index=True)
    amount = Column(Numeric(14, 2), nullable=False)
    payment_date = Column(Date, default=date.today)
    payment_mode = Column(String(30), default="Bank Transfer")  # Bank Transfer, UPI, Credit Card, Cheque
    reference_number = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    status = Column(String(20), default="Completed")  # Completed, Voided

    recorded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)

    invoice = relationship("Invoice", back_populates="payments")


class CashFlowEntry(Base):
    __tablename__ = "cash_flow_entries"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)

    entry_type = Column(String(10), nullable=False)  # INFLOW, OUTFLOW
    amount = Column(Numeric(14, 2), nullable=False)
    entry_date = Column(Date, default=date.today)
    category = Column(String(50), nullable=False)  # Customer Payment, Vendor Expense, Payroll, Lease, Tax
    bank_account = Column(String(100), default="HDFC Enterprise Current A/C (Chennai HQ)")
    description = Column(String(255), nullable=False)
    reference_id = Column(String(50), nullable=True)

    created_at = Column(DateTime, default=utc_now)
