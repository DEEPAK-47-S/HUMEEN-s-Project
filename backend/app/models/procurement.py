import uuid
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import Column, String, DateTime, Date, Boolean, ForeignKey, Text, Integer, Numeric
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now


class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(150), nullable=False)
    gstin = Column(String(50), nullable=True)
    contact_person = Column(String(100), nullable=True)
    email = Column(String(120), nullable=True)
    phone = Column(String(30), nullable=True)
    address = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)


class PurchaseRequest(Base):
    __tablename__ = "purchase_requests"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)

    pr_number = Column(String(50), nullable=False, unique=True, index=True)
    title = Column(String(255), nullable=False)
    requested_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    vendor_id = Column(String(36), ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True)
    vendor_name = Column(String(150), nullable=True)

    estimated_budget = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    status = Column(String(30), default="SUBMITTED", index=True)  # DRAFT, SUBMITTED, APPROVED, REJECTED, ORDERED
    justification = Column(Text, nullable=True)

    approved_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    items = relationship("PurchaseRequestItem", back_populates="purchase_request", cascade="all, delete-orphan")


class PurchaseRequestItem(Base):
    __tablename__ = "purchase_request_items"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    purchase_request_id = Column(String(36), ForeignKey("purchase_requests.id", ondelete="CASCADE"), nullable=False, index=True)

    description = Column(String(255), nullable=False)
    quantity = Column(Numeric(10, 2), default=Decimal("1.00"), nullable=False)
    estimated_unit_price = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    estimated_total = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)

    purchase_request = relationship("PurchaseRequest", back_populates="items")


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    pr_id = Column(String(36), ForeignKey("purchase_requests.id", ondelete="SET NULL"), nullable=True)
    vendor_id = Column(String(36), ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True)

    po_number = Column(String(50), nullable=False, unique=True, index=True)
    total_amount = Column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    status = Column(String(30), default="ISSUED", index=True)  # ISSUED, RECEIVED, CANCELLED

    issued_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    issued_at = Column(DateTime, default=utc_now)
    # Note: Alembic migration b2c3d4e5f6a7 defines issued_at as the primary timestamp.
    # created_at is omitted to match the migration schema exactly.


class InventoryItem(Base):
    __tablename__ = "inventory_items"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)

    item_code = Column(String(50), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    category = Column(String(50), default="IT Equipment", index=True)  # Laptops, Workstations, Monitors, Network, Furniture
    unit = Column(String(20), default="Unit")
    current_stock = Column(Integer, default=0)
    reorder_level = Column(Integer, default=5)
    unit_cost = Column(Numeric(14, 2), default=Decimal("0.00"))

    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    inventory_item_id = Column(String(36), ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True)

    movement_type = Column(String(15), nullable=False)  # IN, OUT, ADJUSTMENT
    quantity = Column(Integer, nullable=False)
    unit_cost = Column(Numeric(14, 2), default=Decimal("0.00"))
    reference_type = Column(String(30), nullable=True)  # PO, ASSIGNMENT, RETURN
    reference_id = Column(String(50), nullable=True)
    notes = Column(Text, nullable=True)

    recorded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)
