import logging
from decimal import Decimal
from typing import Dict, Any, Optional
from app.ai.context import AIExecutionContext
from app.services.finance_service import FinanceService

logger = logging.getLogger("humeen.ai.tools.finance")


def get_financial_summary(
    context: AIExecutionContext,
    branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves high-level accounting metrics from real database ledger:
    Total receivables, payables, and period cash balance.
    Level A - Read tool.
    """
    if context.db:
        return FinanceService.get_financial_summary(
            db=context.db,
            company_id=context.company_id,
            branch_id=branch_id or context.branch_scope,
        )
    return {
        "company_id": context.company_id,
        "branch_id": branch_id or context.branch_scope or "ALL",
        "total_receivables": 0.0,
        "total_payables": 0.0,
        "net_operating_cash": 0.0,
        "active_currency": "INR",
        "unreconciled_transactions": 0,
    }


def get_invoices(
    context: AIExecutionContext,
    status: Optional[str] = None,
    client_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Lists real database tax invoices with dynamic GST breakdown.
    Level A - Read tool.
    """
    if context.db:
        return FinanceService.get_invoices(
            db=context.db,
            company_id=context.company_id,
            branch_id=context.branch_scope,
            status=status,
            client_id=client_id,
        )
    return {"count": 0, "invoices": []}


def get_cash_flow_summary(
    context: AIExecutionContext
) -> Dict[str, Any]:
    """
    Retrieves active bank balances and monthly operational cash flow from database.
    Level A - Read tool.
    """
    if context.db:
        return FinanceService.get_cash_flow_summary(
            db=context.db,
            company_id=context.company_id,
            branch_id=context.branch_scope,
        )
    return {
        "primary_bank_account": "HDFC Enterprise Current A/C (Chennai HQ)",
        "available_balance": 0.0,
        "monthly_inflow": 0.0,
        "monthly_outflow": 0.0,
        "reconciliation_status": "RECONCILED",
    }


def create_invoice_draft(
    context: AIExecutionContext,
    client_name: str,
    taxable_amount: float,
    description: str = "Enterprise IT Consultancy & Development Services",
    tax_rate: float = 18.0,
    is_interstate: bool = False,
    client_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Prepares and persists a new compliant GST tax invoice draft into the database.
    Level A - Safe write tool.
    """
    dec_amount = Decimal(str(taxable_amount))
    dec_rate = Decimal(str(tax_rate))

    if context.db:
        inv = FinanceService.create_invoice_draft(
            db=context.db,
            company_id=context.company_id,
            client_name=client_name,
            items=[{
                "description": description,
                "quantity": 1,
                "unit_price": dec_amount,
                "tax_rate": dec_rate,
            }],
            branch_id=context.branch_scope,
            client_id=client_id,
            is_interstate=is_interstate,
            user_id=context.user_id,
        )
        return {
            "status": "DRAFT_CREATED",
            "invoice_id": inv.id,
            "invoice_number": inv.invoice_number,
            "client_name": inv.client_name,
            "taxable_amount": float(inv.subtotal),
            "gst_rate": float(dec_rate),
            "is_interstate": inv.is_interstate,
            "gst_tax_amount": float(inv.tax_amount),
            "gst_18_percent": float(inv.tax_amount),
            "total_amount": float(inv.total_amount),
            "description": description,
            "message": f"Tax invoice draft {inv.invoice_number} created for {client_name} with ₹{float(inv.tax_amount):,.2f} tax applied.",
        }

    gst = round(taxable_amount * (tax_rate / 100.0), 2)
    return {
        "status": "DRAFT_CREATED",
        "invoice_number": f"INV-{context.company_id[:4].upper()}-0001",
        "client_name": client_name,
        "taxable_amount": taxable_amount,
        "gst_18_percent": gst,
        "total_amount": taxable_amount + gst,
        "description": description,
        "message": f"Tax invoice draft created for {client_name}.",
    }


def approve_invoice(
    context: AIExecutionContext,
    invoice_id: str,
    notes: Optional[str] = None
) -> Dict[str, Any]:
    """
    Approves invoice issuance and releases it for payment in the database.
    Level B - Sensitive tool requiring Human Approval.
    """
    if context.db:
        inv = FinanceService.approve_invoice(
            db=context.db,
            company_id=context.company_id,
            invoice_id=invoice_id,
            user_id=context.user_id,
            notes=notes,
        )
        return {
            "invoice_id": inv.id,
            "invoice_number": inv.invoice_number,
            "action": "PAYMENT_RELEASE_APPROVED",
            "approved_by": context.user_id,
            "status": inv.status,
            "notes": notes or "Approved in accordance with company financial disbursement policy.",
        }

    return {
        "invoice_id": invoice_id,
        "action": "PAYMENT_RELEASE_APPROVED",
        "approved_by": context.user_id,
        "notes": notes or "Approved in accordance with company financial disbursement policy.",
    }


def get_invoice_payments(
    context: AIExecutionContext,
    invoice_id: str,
) -> Dict[str, Any]:
    """
    Retrieves all payment receipts recorded against an invoice.
    Level A - Read tool.
    """
    if context.db:
        from app.models.finance import Payment
        payments = (
            context.db.query(Payment)
            .filter(Payment.invoice_id == invoice_id, Payment.company_id == context.company_id)
            .all()
        )
        return {
            "invoice_id": invoice_id,
            "payment_count": len(payments),
            "payments": [
                {
                    "payment_number": p.payment_number,
                    "amount": float(p.amount),
                    "payment_mode": p.payment_mode,
                    "payment_date": str(p.payment_date),
                    "reference_number": p.reference_number,
                }
                for p in payments
            ],
        }
    return {"invoice_id": invoice_id, "payment_count": 0, "payments": []}


def record_payment_receipt(
    context: AIExecutionContext,
    invoice_id: str,
    amount: float,
    payment_mode: str = "NEFT / RTGS",
    reference_number: Optional[str] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Records an incoming payment receipt against an invoice.
    Level B - Sensitive tool requiring Founder Approval.
    """
    if context.db:
        pay = FinanceService.record_payment(
            db=context.db,
            company_id=context.company_id,
            invoice_id=invoice_id,
            amount=Decimal(str(amount)),
            payment_mode=payment_mode,
            reference_number=reference_number,
            notes=notes,
            user_id=context.user.id if context.user else None,
        )
        return {
            "status": "PAYMENT_RECORDED",
            "payment_number": pay.payment_number,
            "invoice_id": pay.invoice_id,
            "amount": float(pay.amount),
            "payment_mode": pay.payment_mode,
        }
    return {
        "status": "MOCK_PAYMENT_RECORDED",
        "invoice_id": invoice_id,
        "amount": amount,
    }
