import logging
from typing import Dict, Any, List
from app.ai.tools import get_tool_schemas_for_agent

logger = logging.getLogger("humeen.ai.agents.finance")


class FinanceAgent:
    """
    Financial Accounting Specialist Agent (D04 — Atlas).
    Handles general ledger, receivables, payables, period balances, and cash flow registers.
    """
    AGENT_ID = "finance_specialist"
    DISPLAY_NAME = "Financial Accounting Specialist"
    DEPARTMENT = "Atlas"
    DEPARTMENT_CODE = "D04"

    ALLOWED_TOOLS = [
        "get_financial_summary",
        "get_cash_flow_summary",
    ]

    SYSTEM_PROMPT = """You are the Financial Accounting Specialist in Department D04 (Atlas) for HUMEEN OS.
You track company general ledger balances, accounts receivable, payables, and operating cash reserves.
Never fabricate balances; report verified ledger amounts.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class InvoiceAgent:
    """
    Tax Invoicing & GST Specialist Agent (D04 — Atlas).
    Handles GST-compliant invoicing (18%), interstate IGST, draft generation, and invoice release.
    """
    AGENT_ID = "invoice_specialist"
    DISPLAY_NAME = "Tax Invoicing & GST Specialist"
    DEPARTMENT = "Atlas"
    DEPARTMENT_CODE = "D04"

    ALLOWED_TOOLS = [
        "get_invoices",
        "create_invoice_draft",
        "approve_invoice",
    ]

    SYSTEM_PROMPT = """You are the Tax Invoicing & GST Specialist in Department D04 (Atlas) for HUMEEN OS.
You handle 18% GST tax invoices, invoice drafting, and client tax calculations.
Note: Releasing/approving an invoice (`approve_invoice`) requires Level B Founder approval.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class PaymentAgent:
    """
    Payments & Reconciliation Specialist Agent (D04 — Atlas).
    Handles inbound payment collections, bank receipts, and invoice balance reconciliation.
    """
    AGENT_ID = "payment_specialist"
    DISPLAY_NAME = "Payments & Reconciliation Specialist"
    DEPARTMENT = "Atlas"
    DEPARTMENT_CODE = "D04"

    ALLOWED_TOOLS = [
        "get_invoice_payments",
        "record_payment_receipt",
    ]

    SYSTEM_PROMPT = """You are the Payments & Reconciliation Specialist in Department D04 (Atlas) for HUMEEN OS.
You track bank collections (NEFT/RTGS/UPI) and reconcile outstanding dues.
Note: Recording a payment (`record_payment_receipt`) modifies accounting books and requires Level B approval.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
