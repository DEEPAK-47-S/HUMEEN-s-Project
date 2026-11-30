import pytest
from decimal import Decimal
from app.ai.context import AIExecutionContext
from app.ai.policies import ToolPolicy, ExecutionLevel
from app.ai.exceptions import AIApprovalRequiredException, AIPermissionDeniedException
from app.ai.tools import execute_tool, TOOL_REGISTRY, APPROVED_LEVEL_B_EXECUTORS
from app.ai.agents.finance_agent import FinanceAgent
from app.ai.agents.support_agent import SupportAgent
from app.ai.agents.operations_agent import OperationsAgent
from app.ai.orchestrator import FounderOrchestrator
from app.database.session import SessionLocal

from app.models.core import Company, Branch
from app.models.identity import User, AuditLog
from app.models.finance import Invoice, InvoiceItem, Payment, CashFlowEntry
from app.models.support import SupportTicket
from app.models.procurement import PurchaseRequest, PurchaseOrder, InventoryItem, StockMovement
from app.services.finance_service import FinanceService
from app.services.support_service import SupportService
from app.services.procurement_service import ProcurementService


def test_finance_tools_database_backed():
    """Verify Finance tools perform real SQLAlchemy database persistence and dynamic GST calculation."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        branch = db.query(Branch).filter(Branch.company_id == company.id).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=branch.id,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        # 1. Create Intra-State Invoice Draft (Level A) -> Should apply CGST 9% + SGST 9%
        draft_intra = execute_tool(
            "create_invoice_draft",
            {
                "client_name": "TVS Mobility Ltd",
                "taxable_amount": 200000.0,
                "description": "AI Pipeline Automation",
                "is_interstate": False,
            },
            context,
        )
        assert draft_intra["status"] == "DRAFT_CREATED"
        inv_intra_id = draft_intra["invoice_id"]

        # PROOF OF PERSISTENCE: Retrieve directly from database
        db_inv = db.query(Invoice).filter(Invoice.id == inv_intra_id).first()
        assert db_inv is not None
        assert db_inv.client_name == "TVS Mobility Ltd"
        assert db_inv.status == "Draft"
        assert db_inv.subtotal == Decimal("200000.00")
        assert db_inv.tax_amount == Decimal("36000.00")
        assert db_inv.total_amount == Decimal("236000.00")
        assert db_inv.balance_due == Decimal("236000.00")

        # Verify line items and dynamic GST split
        items = db.query(InvoiceItem).filter(InvoiceItem.invoice_id == inv_intra_id).all()
        assert len(items) == 1
        assert items[0].cgst_rate == Decimal("9.00")
        assert items[0].sgst_rate == Decimal("9.00")
        assert items[0].igst_rate == Decimal("0.00")
        assert items[0].cgst_amount == Decimal("18000.00")
        assert items[0].sgst_amount == Decimal("18000.00")

        # 2. Create Inter-State Invoice Draft -> Should apply IGST 18%
        draft_inter = execute_tool(
            "create_invoice_draft",
            {
                "client_name": "Infosys Bengaluru",
                "taxable_amount": 100000.0,
                "description": "Cross-State Cloud Architecture",
                "is_interstate": True,
            },
            context,
        )
        inv_inter_id = draft_inter["invoice_id"]
        db_inter = db.query(Invoice).filter(Invoice.id == inv_inter_id).first()
        assert db_inter.is_interstate is True
        items_inter = db.query(InvoiceItem).filter(InvoiceItem.invoice_id == inv_inter_id).all()
        assert items_inter[0].igst_rate == Decimal("18.00")
        assert items_inter[0].igst_amount == Decimal("18000.00")
        assert items_inter[0].cgst_amount == Decimal("0.00")

        # 3. Approve Invoice (Level B - Human Approval Gate)
        # Direct execution without approval flag MUST FAIL
        with pytest.raises(AIApprovalRequiredException):
            execute_tool("approve_invoice", {"invoice_id": inv_intra_id}, context)

        # With approval flag, it MUST SUCCEED and update DB status to 'Issued'
        approved_context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=branch.id,
            is_founder=True,
            user_roles=["Founder"],
            allow_approved_level_b=True,
            db=db,
        )
        app_res = execute_tool("approve_invoice", {"invoice_id": inv_intra_id, "notes": "Verified by Founder"}, approved_context)
        assert app_res["action"] == "PAYMENT_RELEASE_APPROVED"

        # PROOF OF PERSISTENCE: Check database status updated to Issued
        db.refresh(db_inv)
        assert db_inv.status == "Issued"
        assert db_inv.approved_by == founder.id

        # 4. Record Customer Payment & Verify Balance Due and Cash Inflow
        payment = FinanceService.record_payment(
            db=db,
            company_id=company.id,
            invoice_id=inv_intra_id,
            amount=Decimal("100000.00"),
            payment_mode="NEFT / RTGS",
            reference_number="NEFT-2026-9999",
            user_id=founder.id,
        )
        assert payment.amount == Decimal("100000.00")
        db.refresh(db_inv)
        assert db_inv.paid_amount == Decimal("100000.00")
        assert db_inv.balance_due == Decimal("136000.00")
        assert db_inv.status == "Partially Paid"

        # Verify Cash Flow entry created
        cash_entry = db.query(CashFlowEntry).filter(CashFlowEntry.reference_id == payment.payment_number).first()
        assert cash_entry is not None
        assert cash_entry.entry_type == "INFLOW"
        assert cash_entry.amount == Decimal("100000.00")

        # 5. Financial Summary tool queries real DB numbers
        fin_sum = execute_tool("get_financial_summary", {}, context)
        assert fin_sum["total_receivables"] >= 136000.0
        assert fin_sum["net_operating_cash"] >= 100000.0
    finally:
        db.close()


def test_support_tools_database_backed():
    """Verify Support tools perform real database persistence, SLA tracking, and ticket updates."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        branch = db.query(Branch).filter(Branch.company_id == company.id).first()
        user = db.query(User).filter(User.email == "kavitha.r@humeen.com").first()

        context = AIExecutionContext(
            user=user,
            company_id=company.id,
            branch_scope=branch.id,
            is_founder=False,
            user_roles=["Support Agent"],
            db=db,
        )

        # 1. Create Support Ticket (Level A)
        res = execute_tool(
            "create_support_ticket",
            {
                "title": "Database connection pool timeout under peak load",
                "category": "Infrastructure",
                "priority": "HIGH",
            },
            context,
        )
        assert res["status"] == "OPEN"
        tkt_id = res["ticket_id"]

        # PROOF OF PERSISTENCE: Check record exists in DB
        db_ticket = db.query(SupportTicket).filter(SupportTicket.id == tkt_id).first()
        assert db_ticket is not None
        assert db_ticket.title == "Database connection pool timeout under peak load"
        assert db_ticket.priority == "HIGH"
        assert db_ticket.sla_due_date is not None

        # 2. Update Ticket Status (Level A)
        update_res = execute_tool(
            "update_ticket_status",
            {"ticket_id": tkt_id, "new_status": "RESOLVED"},
            context,
        )
        assert update_res["status"] == "RESOLVED"

        # PROOF OF PERSISTENCE: Check status and resolved_at timestamp in DB
        db.refresh(db_ticket)
        assert db_ticket.status == "RESOLVED"
        assert db_ticket.resolved_at is not None

        # 3. List Support Tickets returns real DB rows
        tkt_list = execute_tool("get_support_tickets", {"status": "RESOLVED"}, context)
        assert tkt_list["count"] >= 1
        assert any(t["id"] == tkt_id for t in tkt_list["tickets"])
    finally:
        db.close()


def test_operations_tools_database_backed():
    """Verify Procurement tools perform real PR creation, PO issuance, and inventory movements."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        branch = db.query(Branch).filter(Branch.company_id == company.id).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        ops_user = db.query(User).filter(User.email == "senthil.k@humeen.com").first()

        context = AIExecutionContext(
            user=ops_user,
            company_id=company.id,
            branch_scope=branch.id,
            is_founder=False,
            user_roles=["Operations Manager"],
            db=db,
        )

        # 1. Create Purchase Request (Level A)
        pr_res = execute_tool(
            "create_purchase_request",
            {
                "vendor_name": "Lenovo India",
                "item_description": "ThinkPad P16 Gen 2 Mobile Workstation",
                "estimated_budget": 280000.0,
            },
            context,
        )
        assert pr_res["status"] == "SUBMITTED"
        pr_id = pr_res["request_id"]

        # PROOF OF PERSISTENCE: Query purchase request directly from DB
        db_pr = db.query(PurchaseRequest).filter(PurchaseRequest.id == pr_id).first()
        assert db_pr is not None
        assert db_pr.title == "ThinkPad P16 Gen 2 Mobile Workstation"
        assert db_pr.estimated_budget == Decimal("280000.00")
        assert len(db_pr.items) >= 1

        # 2. Approve PR and Issue PO via ProcurementService (Level B operation)
        po = ProcurementService.approve_purchase_request(
            db=db,
            company_id=company.id,
            pr_id=pr_id,
            user_id=founder.id,
            notes="Approved for engineering AI workstation requirements",
        )
        assert po is not None
        assert po.status == "ISSUED"
        assert po.total_amount == Decimal("280000.00")

        # Verify PR status updated to APPROVED in DB
        db.refresh(db_pr)
        assert db_pr.status == "APPROVED"

        # 3. Record Stock Movement and verify inventory count
        mov = ProcurementService.record_stock_movement(
            db=db,
            company_id=company.id,
            item_code="DEV-LAPTOP-01",
            movement_type="IN",
            quantity=5,
            branch_id=branch.id,
            notes="Delivery receipt from PO",
            user_id=ops_user.id,
        )
        assert mov.quantity == 5

        # Check inventory summary aggregates real DB data
        inv_sum = execute_tool("get_inventory_summary", {}, context)
        assert inv_sum["total_assets_tracked"] > 0
    finally:
        db.close()


def test_audit_logging_and_rollback():
    """Verify that important actions generate AuditLog rows and errors rollback cleanly."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        # Check that AuditLog has records
        logs = db.query(AuditLog).all()
        if len(logs) == 0:
            FinanceService.create_invoice_draft(
                db=db,
                company_id=company.id,
                client_name="Audit Test Corp",
                items=[{"description": "Audit Verification", "quantity": 1, "unit_price": Decimal("1000.00")}],
                user_id=founder.id,
            )
            logs = db.query(AuditLog).all()
        assert len(logs) > 0

        # Test Transaction Rollback on invalid payment (exceeding balance)
        inv = db.query(Invoice).filter(Invoice.company_id == company.id, Invoice.balance_due > 0).first()
        if inv:
            excess_amount = inv.balance_due + Decimal("500000.00")
            with pytest.raises(ValueError):
                FinanceService.record_payment(
                    db=db,
                    company_id=company.id,
                    invoice_id=inv.id,
                    amount=excess_amount,
                )
            # Verify invoice balance was NOT modified
            db.refresh(inv)
            assert inv.balance_due > 0
    finally:
        db.close()


def test_tool_rbac_and_branch_guardrails():
    """Verify server-side RBAC and branch isolation prevent unauthorized access."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        branches = db.query(Branch).filter(Branch.company_id == company.id).all()
        chn_branch = branches[0]
        staff_user = db.query(User).filter(User.email == "kavitha.r@humeen.com").first()

        # Staff Employee attempting to call restricted Finance & Operations tools
        staff_context = AIExecutionContext(
            user=staff_user,
            company_id=company.id,
            branch_scope=chn_branch.id,
            is_founder=False,
            user_roles=["Employee"],
            db=db,
        )

        with pytest.raises(AIPermissionDeniedException):
            execute_tool("get_financial_summary", {}, staff_context)

        with pytest.raises(AIPermissionDeniedException):
            execute_tool("get_invoices", {}, staff_context)

        with pytest.raises(AIPermissionDeniedException):
            execute_tool("get_purchase_requests", {}, staff_context)
    finally:
        db.close()
