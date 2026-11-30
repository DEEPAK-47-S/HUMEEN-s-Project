import pytest
from decimal import Decimal
from datetime import datetime, timezone, timedelta
from app.ai.context import AIExecutionContext
from app.ai.policies import ToolPolicy, ExecutionLevel
from app.ai.exceptions import AIApprovalRequiredException, AIPermissionDeniedException
from app.ai.tools import execute_tool, TOOL_REGISTRY, APPROVED_LEVEL_B_EXECUTORS
from app.database.session import SessionLocal

from app.models.core import Company, Branch
from app.models.identity import User, AuditLog
from app.models.finance import Invoice, InvoiceItem, Payment, CashFlowEntry
from app.models.support import SupportTicket, TicketComment
from app.models.procurement import Vendor, PurchaseRequest, PurchaseOrder, InventoryItem, StockMovement
from app.services.finance_service import FinanceService
from app.services.support_service import SupportService
from app.services.procurement_service import ProcurementService


# =============================================================================
# 1. FINANCE COMPLETE END-TO-END WORKFLOW AUDIT
# =============================================================================

def test_finance_complete_lifecycle_and_accounting_integrity():
    """
    Workflow:
    1. Create Draft Invoice (Intra-state, 9%+9% GST).
    2. Attempt payment on Draft -> MUST FAIL (Invoices must be Issued before taking payment).
    3. Level B Approval -> Transitions status to 'Issued'.
    4. Duplicate approval attempt -> MUST FAIL (Cannot approve already Issued invoice).
    5. Attempt Overpayment -> MUST FAIL and rollback without modifying balance.
    6. Partial Payment -> Updates paid_amount, balance_due, status='Partially Paid', generates INFLOW CashFlowEntry.
    7. Final Payment -> Updates balance_due to 0.00, status='Paid', generates second INFLOW CashFlowEntry.
    8. Attempt Payment on Paid invoice -> MUST FAIL.
    """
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

        # Step 1: Create Draft Invoice
        draft = execute_tool(
            "create_invoice_draft",
            {
                "client_name": "Titan Industries Ltd",
                "taxable_amount": 300000.0,
                "description": "Enterprise AI Copilot Setup",
                "is_interstate": False,
            },
            context,
        )
        inv_id = draft["invoice_id"]
        inv = db.query(Invoice).filter(Invoice.id == inv_id).first()
        assert inv is not None
        assert inv.status == "Draft"
        assert inv.subtotal == Decimal("300000.00")
        assert inv.tax_amount == Decimal("54000.00")  # 18% of 300,000 = 54,000
        assert inv.total_amount == Decimal("354000.00")
        assert inv.balance_due == Decimal("354000.00")

        # Step 2: Payment on Draft invoice MUST be rejected
        with pytest.raises(ValueError, match="Draft"):
            FinanceService.record_payment(
                db=db,
                company_id=company.id,
                invoice_id=inv_id,
                amount=Decimal("100000.00"),
                user_id=founder.id,
            )

        # Step 3: Level B Approval Gate
        # Without approval permission -> MUST FAIL
        with pytest.raises(AIApprovalRequiredException):
            execute_tool("approve_invoice", {"invoice_id": inv_id}, context)

        # With approval permission -> SUCCEEDS
        approved_context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=branch.id,
            is_founder=True,
            user_roles=["Founder"],
            allow_approved_level_b=True,
            db=db,
        )
        app_res = execute_tool("approve_invoice", {"invoice_id": inv_id}, approved_context)
        assert app_res["action"] == "PAYMENT_RELEASE_APPROVED"

        db.refresh(inv)
        assert inv.status == "Issued"
        assert inv.approved_by == founder.id

        # Step 4: Duplicate approval on Issued invoice MUST FAIL
        with pytest.raises(ValueError, match="cannot be approved"):
            FinanceService.approve_invoice(
                db=db,
                company_id=company.id,
                invoice_id=inv_id,
                user_id=founder.id,
            )

        # Step 5: Overpayment (paying 400,000 when balance is 354,000) MUST FAIL and rollback
        with pytest.raises(ValueError, match="Invalid payment amount"):
            FinanceService.record_payment(
                db=db,
                company_id=company.id,
                invoice_id=inv_id,
                amount=Decimal("400000.00"),
                user_id=founder.id,
            )
        db.refresh(inv)
        assert inv.balance_due == Decimal("354000.00")  # Balance unchanged

        # Step 6: Partial Payment of 200,000
        pay1 = FinanceService.record_payment(
            db=db,
            company_id=company.id,
            invoice_id=inv_id,
            amount=Decimal("200000.00"),
            payment_mode="NEFT / RTGS",
            reference_number="NEFT-TITAN-001",
            user_id=founder.id,
        )
        db.refresh(inv)
        assert inv.paid_amount == Decimal("200000.00")
        assert inv.balance_due == Decimal("154000.00")
        assert inv.status == "Partially Paid"

        cf1 = db.query(CashFlowEntry).filter(CashFlowEntry.reference_id == pay1.payment_number).first()
        assert cf1 is not None
        assert cf1.entry_type == "INFLOW"
        assert cf1.amount == Decimal("200000.00")

        # Step 7: Final Payment of Remaining Balance (154,000)
        pay2 = FinanceService.record_payment(
            db=db,
            company_id=company.id,
            invoice_id=inv_id,
            amount=Decimal("154000.00"),
            payment_mode="NEFT / RTGS",
            reference_number="NEFT-TITAN-002",
            user_id=founder.id,
        )
        db.refresh(inv)
        assert inv.paid_amount == Decimal("354000.00")
        assert inv.balance_due == Decimal("0.00")
        assert inv.status == "Paid"

        cf2 = db.query(CashFlowEntry).filter(CashFlowEntry.reference_id == pay2.payment_number).first()
        assert cf2 is not None
        assert cf2.amount == Decimal("154000.00")

        # Step 8: Payment on fully Paid invoice MUST FAIL
        with pytest.raises(ValueError, match="already fully paid"):
            FinanceService.record_payment(
                db=db,
                company_id=company.id,
                invoice_id=inv_id,
                amount=Decimal("1000.00"),
                user_id=founder.id,
            )
    finally:
        db.close()


# =============================================================================
# 2. SUPPORT COMPLETE END-TO-END WORKFLOW AUDIT
# =============================================================================

def test_support_complete_lifecycle_and_sla():
    """
    Workflow:
    1. Create CRITICAL priority ticket -> SLA must be 4 hours.
    2. Add comments (client & staff).
    3. Update status to IN_PROGRESS.
    4. Resolve ticket with notes -> resolved_at set.
    5. Verify full audit trail and ticket retrieval.
    """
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

        # Step 1: Create CRITICAL Ticket
        now_before = datetime.now(timezone.utc)
        res = execute_tool(
            "create_support_ticket",
            {
                "title": "Production Kubernetes Ingress SSL Certificate Expired",
                "category": "Infrastructure",
                "priority": "CRITICAL",
                "description": "Clients receiving NET::ERR_CERT_DATE_INVALID on login portal.",
            },
            context,
        )
        tkt_id = res["ticket_id"]
        tkt = db.query(SupportTicket).filter(SupportTicket.id == tkt_id).first()
        assert tkt is not None
        assert tkt.priority == "CRITICAL"
        assert tkt.status == "OPEN"

        # Verify 4-hour SLA
        sla_hours = (tkt.sla_due_date.replace(tzinfo=timezone.utc) - now_before).total_seconds() / 3600.0
        assert 3.8 <= sla_hours <= 4.2

        # Step 2: Add Comment
        db.add(TicketComment(
            ticket_id=tkt.id,
            user_id=user.id,
            message="Certbot renewal script triggered manually via bastion host.",
            is_internal=True,
        ))
        db.commit()

        comments = db.query(TicketComment).filter(TicketComment.ticket_id == tkt.id).all()
        assert len(comments) == 1
        assert comments[0].message == "Certbot renewal script triggered manually via bastion host."

        # Step 3: Status transition to IN_PROGRESS
        res_progress = execute_tool(
            "update_ticket_status",
            {"ticket_id": tkt.id, "new_status": "IN_PROGRESS"},
            context,
        )
        assert res_progress["status"] == "IN_PROGRESS"
        db.refresh(tkt)
        assert tkt.status == "IN_PROGRESS"

        # Step 4: Resolve Ticket
        res_resolve = execute_tool(
            "update_ticket_status",
            {
                "ticket_id": tkt.id,
                "new_status": "RESOLVED",
            },
            context,
        )
        assert res_resolve["status"] == "RESOLVED"
        db.refresh(tkt)
        assert tkt.status == "RESOLVED"
        assert tkt.resolved_at is not None

        # Step 5: Verify Audit trail
        logs = db.query(AuditLog).filter(AuditLog.entity_id == tkt.id).all()
        assert len(logs) >= 2
    finally:
        db.close()


# =============================================================================
# 3. PROCUREMENT & INVENTORY COMPLETE WORKFLOW AUDIT
# =============================================================================

def test_procurement_and_inventory_stock_lifecycle():
    """
    Workflow:
    1. Create Purchase Request (PR) for Hardware.
    2. Level B Approval -> Generates Purchase Order (PO).
    3. Duplicate approval attempt -> MUST FAIL.
    4. Record Stock Inflow (+15 units) -> current_stock increases.
    5. Record Stock Outflow (-5 units) -> current_stock decreases.
    6. Attempt Over-dispatch (OUT > current_stock) -> MUST FAIL with Insufficient stock error.
    7. Verify Inventory balance and valuation.
    """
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

        # Step 1: Create PR
        pr_res = execute_tool(
            "create_purchase_request",
            {
                "vendor_name": "Cisco Systems India",
                "item_description": "Catalyst 9300 48-Port PoE+ Switch",
                "estimated_budget": 350000.0,
            },
            context,
        )
        pr_id = pr_res["request_id"]
        pr = db.query(PurchaseRequest).filter(PurchaseRequest.id == pr_id).first()
        assert pr is not None
        assert pr.status == "SUBMITTED"

        # Step 2: Level B PR Approval Gate
        with pytest.raises(AIApprovalRequiredException):
            execute_tool("approve_purchase_request", {"pr_id": pr_id}, context)

        approved_context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=branch.id,
            is_founder=True,
            user_roles=["Founder"],
            allow_approved_level_b=True,
            db=db,
        )
        app_po = execute_tool("approve_purchase_request", {"pr_id": pr_id}, approved_context)
        assert app_po["action"] == "PURCHASE_ORDER_ISSUED"
        po_id = app_po["po_id"]

        po = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id).first()
        assert po is not None
        assert po.status == "ISSUED"
        assert po.total_amount == Decimal("350000.00")

        # Step 3: Duplicate PR approval MUST FAIL
        with pytest.raises(ValueError, match="already approved"):
            ProcurementService.approve_purchase_request(
                db=db,
                company_id=company.id,
                pr_id=pr_id,
                user_id=founder.id,
            )

        # Step 4: Record Stock IN (+15 units)
        item_code = "NET-SW-48P"
        mov_in = ProcurementService.record_stock_movement(
            db=db,
            company_id=company.id,
            item_code=item_code,
            movement_type="IN",
            quantity=15,
            branch_id=branch.id,
            notes="Received from Cisco PO",
            user_id=founder.id,
        )
        assert mov_in.quantity == 15

        inv_item = db.query(InventoryItem).filter(InventoryItem.item_code == item_code).first()
        assert inv_item is not None
        assert inv_item.current_stock == 15

        # Step 5: Record Stock OUT (-5 units)
        mov_out = ProcurementService.record_stock_movement(
            db=db,
            company_id=company.id,
            item_code=item_code,
            movement_type="OUT",
            quantity=5,
            branch_id=branch.id,
            notes="Deployed to Chennai Server Rack 3",
            user_id=founder.id,
        )
        assert mov_out.quantity == 5
        db.refresh(inv_item)
        assert inv_item.current_stock == 10

        # Step 6: Over-dispatch (Dispatching 20 units when only 10 exist) MUST FAIL
        with pytest.raises(ValueError, match="Insufficient stock"):
            ProcurementService.record_stock_movement(
                db=db,
                company_id=company.id,
                item_code=item_code,
                movement_type="OUT",
                quantity=20,
                branch_id=branch.id,
                user_id=founder.id,
            )
        db.refresh(inv_item)
        assert inv_item.current_stock == 10  # Stock unaffected after failed transaction
    finally:
        db.close()
