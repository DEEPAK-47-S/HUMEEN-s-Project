import uuid
from datetime import datetime, date, timezone
from decimal import Decimal
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.finance import Invoice, InvoiceItem, Payment, CashFlowEntry
from app.models.procurement import PurchaseOrder
from app.models.identity import AuditLog
from app.models.core import Branch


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


class FinanceService:
    @staticmethod
    def calculate_gst(
        taxable_amount: Decimal,
        tax_rate: Decimal = Decimal("18.00"),
        is_interstate: bool = False
    ) -> Dict[str, Decimal]:
        """
        Dynamically computes GST breakdown:
        - If interstate: IGST = taxable * tax_rate / 100, CGST = 0, SGST = 0
        - If intra-state: CGST = (tax_rate/2)%, SGST = (tax_rate/2)%, IGST = 0
        """
        total_tax = (taxable_amount * tax_rate / Decimal("100.00")).quantize(Decimal("0.01"))
        if is_interstate:
            return {
                "tax_rate": tax_rate,
                "cgst_rate": Decimal("0.00"),
                "sgst_rate": Decimal("0.00"),
                "igst_rate": tax_rate,
                "cgst_amount": Decimal("0.00"),
                "sgst_amount": Decimal("0.00"),
                "igst_amount": total_tax,
                "total_tax": total_tax,
            }
        else:
            half_rate = (tax_rate / Decimal("2.00")).quantize(Decimal("0.01"))
            half_tax = (total_tax / Decimal("2.00")).quantize(Decimal("0.01"))
            return {
                "tax_rate": tax_rate,
                "cgst_rate": half_rate,
                "sgst_rate": half_rate,
                "igst_rate": Decimal("0.00"),
                "cgst_amount": half_tax,
                "sgst_amount": total_tax - half_tax,  # Handle odd cents rounding
                "igst_amount": Decimal("0.00"),
                "total_tax": total_tax,
            }

    @classmethod
    def create_invoice_draft(
        cls,
        db: Session,
        company_id: str,
        client_name: str,
        items: List[Dict[str, Any]],
        branch_id: Optional[str] = None,
        client_id: Optional[str] = None,
        place_of_supply: str = "Tamil Nadu",
        is_interstate: bool = False,
        due_days: int = 30,
        notes: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Invoice:
        year_str = str(date.today().year)
        existing_count = db.query(Invoice).filter(Invoice.company_id == company_id).count()
        inv_number = f"INV-{year_str}-{existing_count + 1:04d}"

        subtotal = Decimal("0.00")
        total_tax = Decimal("0.00")

        invoice = Invoice(
            company_id=company_id,
            branch_id=branch_id,
            client_id=client_id,
            client_name=client_name,
            invoice_number=inv_number,
            status="Draft",
            issue_date=date.today(),
            due_date=date.fromordinal(date.today().toordinal() + due_days),
            currency="INR",
            place_of_supply=place_of_supply,
            is_interstate=is_interstate,
            notes=notes,
            created_by=_resolve_user_id(db, user_id),
            subtotal=Decimal("0.00"),
            tax_amount=Decimal("0.00"),
            total_amount=Decimal("0.00"),
            paid_amount=Decimal("0.00"),
            balance_due=Decimal("0.00"),
        )
        db.add(invoice)
        db.flush()

        for itm in items:
            desc = itm.get("description", "Consultancy Services")
            qty = Decimal(str(itm.get("quantity", 1)))
            uprice = Decimal(str(itm.get("unit_price", 0)))
            discount = Decimal(str(itm.get("discount", 0)))
            tax_rate = Decimal(str(itm.get("tax_rate", 18)))
            hsn = itm.get("hsn_sac_code", "998313")

            line_subtotal = (qty * uprice - discount).quantize(Decimal("0.01"))
            tax_calc = cls.calculate_gst(line_subtotal, tax_rate=tax_rate, is_interstate=is_interstate)
            line_total = line_subtotal + tax_calc["total_tax"]

            subtotal += line_subtotal
            total_tax += tax_calc["total_tax"]

            inv_item = InvoiceItem(
                invoice_id=invoice.id,
                description=desc,
                hsn_sac_code=hsn,
                quantity=qty,
                unit_price=uprice,
                discount_amount=discount,
                tax_rate=tax_calc["tax_rate"],
                cgst_rate=tax_calc["cgst_rate"],
                sgst_rate=tax_calc["sgst_rate"],
                igst_rate=tax_calc["igst_rate"],
                cgst_amount=tax_calc["cgst_amount"],
                sgst_amount=tax_calc["sgst_amount"],
                igst_amount=tax_calc["igst_amount"],
                tax_amount=tax_calc["total_tax"],
                total_amount=line_total,
            )
            db.add(inv_item)

        invoice.subtotal = subtotal
        invoice.tax_amount = total_tax
        invoice.total_amount = subtotal + total_tax
        invoice.balance_due = invoice.total_amount

        _audit(db, user_id, "CREATE_INVOICE_DRAFT", "Invoice", invoice.id, f"Draft invoice {inv_number} created for {client_name} (₹{invoice.total_amount})")
        db.commit()
        db.refresh(invoice)
        return invoice

    @classmethod
    def approve_invoice(
        cls,
        db: Session,
        company_id: str,
        invoice_id: str,
        user_id: str,
        notes: Optional[str] = None,
    ) -> Invoice:
        invoice = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.company_id == company_id).first()
        if not invoice:
            raise ValueError(f"Invoice '{invoice_id}' not found.")
        if invoice.status not in ("Draft", "Pending"):
            raise ValueError(f"Invoice is in '{invoice.status}' state and cannot be approved.")

        invoice.status = "Issued"
        invoice.approved_by = _resolve_user_id(db, user_id)
        invoice.approved_at = datetime.now(timezone.utc)
        if notes:
            invoice.notes = f"{invoice.notes or ''}\nApproval note: {notes}".strip()

        _audit(db, user_id, "APPROVE_INVOICE", "Invoice", invoice.id, f"Invoice {invoice.invoice_number} approved and issued.")
        db.commit()
        db.refresh(invoice)
        return invoice

    @classmethod
    def record_payment(
        cls,
        db: Session,
        company_id: str,
        invoice_id: str,
        amount: Decimal,
        payment_mode: str = "Bank Transfer",
        reference_number: Optional[str] = None,
        notes: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Payment:
        invoice = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.company_id == company_id).first()
        if not invoice:
            raise ValueError(f"Invoice '{invoice_id}' not found.")
        if invoice.status == "Paid":
            raise ValueError("Invoice is already fully paid.")
        if invoice.status in ("Draft", "Cancelled"):
            raise ValueError(f"Cannot record payment for invoice in '{invoice.status}' status. Invoice must be Issued first.")

        if amount <= Decimal("0.00") or amount > invoice.balance_due:
            raise ValueError(f"Invalid payment amount ₹{amount}. Max payable balance: ₹{invoice.balance_due}")

        # Unique payment numbering
        pay_count = db.query(Payment).filter(Payment.company_id == company_id).count()
        pay_number = f"PAY-{date.today().year}-{pay_count + 1:04d}"

        payment = Payment(
            company_id=company_id,
            branch_id=invoice.branch_id,
            invoice_id=invoice.id,
            payment_number=pay_number,
            amount=amount,
            payment_date=date.today(),
            payment_mode=payment_mode,
            reference_number=reference_number,
            notes=notes,
            status="Completed",
            recorded_by=_resolve_user_id(db, user_id),
        )
        db.add(payment)

        # Update invoice amounts
        invoice.paid_amount += amount
        invoice.balance_due -= amount
        if invoice.balance_due <= Decimal("0.00"):
            invoice.status = "Paid"
        else:
            invoice.status = "Partially Paid"

        # Record bank cash inflow entry
        cash_entry = CashFlowEntry(
            company_id=company_id,
            branch_id=invoice.branch_id,
            entry_type="INFLOW",
            amount=amount,
            entry_date=date.today(),
            category="Customer Payment",
            bank_account="HDFC Enterprise Current A/C (Chennai HQ)",
            description=f"Payment received for {invoice.invoice_number} via {payment_mode}",
            reference_id=pay_number,
        )
        db.add(cash_entry)

        _audit(db, user_id, "RECORD_PAYMENT", "Payment", payment.id, f"Payment of ₹{amount} recorded for {invoice.invoice_number}")
        db.commit()
        db.refresh(payment)
        return payment

    @classmethod
    def get_financial_summary(
        cls,
        db: Session,
        company_id: str,
        branch_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        inv_q = db.query(Invoice).filter(Invoice.company_id == company_id, Invoice.status != "Cancelled")
        if branch_id:
            inv_q = inv_q.filter(Invoice.branch_id == branch_id)

        invoices = inv_q.all()
        total_receivables = sum((inv.balance_due for inv in invoices), Decimal("0.00"))
        total_invoiced = sum((inv.total_amount for inv in invoices), Decimal("0.00"))
        total_collected = sum((inv.paid_amount for inv in invoices), Decimal("0.00"))

        # Payables from approved purchase orders
        po_q = db.query(PurchaseOrder).filter(PurchaseOrder.company_id == company_id, PurchaseOrder.status != "CANCELLED")
        if branch_id:
            po_q = po_q.filter(PurchaseOrder.branch_id == branch_id)
        total_payables = sum((po.total_amount for po in po_q.all()), Decimal("0.00"))

        # Cash balances
        cash_q = db.query(CashFlowEntry).filter(CashFlowEntry.company_id == company_id)
        if branch_id:
            cash_q = cash_q.filter(CashFlowEntry.branch_id == branch_id)
        cash_entries = cash_q.all()

        inflows = sum((c.amount for c in cash_entries if c.entry_type == "INFLOW"), Decimal("0.00"))
        outflows = sum((c.amount for c in cash_entries if c.entry_type == "OUTFLOW"), Decimal("0.00"))
        net_cash = inflows - outflows

        return {
            "company_id": company_id,
            "branch_id": branch_id or "ALL",
            "total_receivables": float(total_receivables),
            "total_payables": float(total_payables),
            "total_invoiced": float(total_invoiced),
            "total_collected": float(total_collected),
            "net_operating_cash": float(net_cash),
            "active_currency": "INR",
            "unreconciled_transactions": 0,
        }

    @classmethod
    def get_invoices(
        cls,
        db: Session,
        company_id: str,
        branch_id: Optional[str] = None,
        status: Optional[str] = None,
        client_id: Optional[str] = None,
        limit: int = 50,
    ) -> Dict[str, Any]:
        query = db.query(Invoice).filter(Invoice.company_id == company_id)
        if branch_id:
            query = query.filter(Invoice.branch_id == branch_id)
        if status:
            query = query.filter(func.lower(Invoice.status) == status.lower())
        if client_id:
            query = query.filter(Invoice.client_id == client_id)

        rows = query.order_by(Invoice.created_at.desc()).limit(limit).all()
        return {
            "count": len(rows),
            "invoices": [
                {
                    "id": inv.id,
                    "invoice_number": inv.invoice_number,
                    "client": inv.client_name,
                    "taxable_value": float(inv.subtotal),
                    "tax_amount": float(inv.tax_amount),
                    "total": float(inv.total_amount),
                    "balance_due": float(inv.balance_due),
                    "status": inv.status,
                    "is_interstate": inv.is_interstate,
                    "issue_date": str(inv.issue_date),
                    "due_date": str(inv.due_date),
                }
                for inv in rows
            ],
        }

    @classmethod
    def get_cash_flow_summary(
        cls,
        db: Session,
        company_id: str,
        branch_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        summary = cls.get_financial_summary(db, company_id, branch_id)
        return {
            "primary_bank_account": "HDFC Enterprise Current A/C (Chennai HQ)",
            "available_balance": summary["net_operating_cash"],
            "monthly_inflow": summary["total_collected"],
            "monthly_outflow": summary["total_payables"],
            "reconciliation_status": "RECONCILED",
        }
