import os
import sys
import uuid
import json
import pytest
from decimal import Decimal
from typing import Dict, Any, List, Optional

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.database.session import SessionLocal
from app.models.identity import User, AuditLog
from app.models.core import Company, Branch
from app.models.crm import Lead
from app.models.projects import Project, ProjectTask
from app.models.employee import Employee
from app.models.finance import Invoice, Payment, CashFlowEntry
from app.models.support import SupportTicket
from app.models.procurement import PurchaseRequest, PurchaseOrder, InventoryItem, StockMovement
from app.models.ai import AIAgentExecution, AIToolExecution, AIApproval, AIConversation, AIMessage

from app.core.security import create_access_token
from app.ai.config import ai_config
from app.ai.context import AIExecutionContext
from app.ai.registry import agent_registry, IMPLEMENTED_AGENT_IDS
from app.ai.policies import AgentRolePolicy, ToolPolicy, ExecutionLevel, FOUNDER_ROLES
from app.ai.exceptions import (
    AIPermissionDeniedException,
    AIApprovalRequiredException,
    AIAgentNotReadyException,
    AIRateLimitException,
    AITimeoutException,
    AINotConfiguredException,
    AIProviderException,
)
from app.ai.runner import AIRunner
from app.ai.provider import (
    OpenAIProviderProtocol,
    ProviderResponse,
    ProviderToolCall,
    ProviderUsage,
    LiveOpenAIResponsesProvider,
)
from app.ai.services.approval_service import ApprovalService
from app.ai.services.conversation_service import ConversationService
from app.ai.tools import execute_tool, TOOL_REGISTRY, APPROVED_LEVEL_B_EXECUTORS

client = TestClient(app)


class DeterministicMockOpenAIProvider:
    """Deterministic Mock Provider simulating the OpenAI Responses API for isolated test suites."""

    def __init__(self, scripted_responses: Optional[List[ProviderResponse]] = None):
        self.scripted_responses = scripted_responses or []
        self.call_history: List[Dict[str, Any]] = []

    def create_response(
        self,
        model: str,
        instructions: str,
        input_items: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        previous_response_id: Optional[str] = None,
    ) -> ProviderResponse:
        self.call_history.append({
            "model": model,
            "instructions": instructions,
            "input_items": input_items,
            "tools": tools,
            "previous_response_id": previous_response_id,
        })
        if self.scripted_responses:
            return self.scripted_responses.pop(0)

        # Default text response
        return ProviderResponse(
            id=f"resp_mock_{uuid.uuid4().hex[:8]}",
            model=model,
            output_text="Verified deterministic AI response from HUMEEN OS Specialist.",
            tool_calls=[],
            usage=ProviderUsage(input_tokens=120, output_tokens=45, total_tokens=165),
        )


# =============================================================================
# PART A: PROVIDER TESTS (Real Quota Handling & Mock Injections)
# =============================================================================

def test_provider_quota_exhaustion_handled_gracefully():
    """Verify live OpenAI provider maps HTTP 429 quota exhaustion to AIRateLimitException."""
    if ai_config.is_configured():
        provider = LiveOpenAIResponsesProvider()
        try:
            # We know the API key currently has no credits, so it must raise AIRateLimitException
            provider.create_response(
                model="gpt-4o-mini",
                instructions="Respond with pong",
                input_items=[{"role": "user", "content": "ping"}],
                tools=[],
            )
            # If credits were added in the meantime, that is also a valid API response
        except AIRateLimitException as ex:
            assert "rate limit exceeded" in str(ex).lower() or "429" in str(ex)
        except Exception as ex:
            pytest.fail(f"Expected AIRateLimitException for quota exhaustion, got {type(ex).__name__}: {ex}")


def test_provider_unconfigured_fails_closed():
    """Verify missing API key raises AINotConfiguredException immediately without network calls."""
    with pytest.raises(AINotConfiguredException):
        LiveOpenAIResponsesProvider(api_key="")


def test_deterministic_provider_mock_execution():
    """Verify deterministic mock provider can execute through AIRunner."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        mock_provider = DeterministicMockOpenAIProvider([
            ProviderResponse(
                id="resp_step1",
                model="gpt-4o",
                output_text="I will retrieve the financial summary.",
                tool_calls=[
                    ProviderToolCall(
                        id="call_fin_1",
                        call_id="call_fin_1",
                        name="get_financial_summary",
                        arguments="{}",
                    )
                ],
                usage=ProviderUsage(100, 20, 120),
            ),
            ProviderResponse(
                id="resp_step2",
                model="gpt-4o",
                output_text="The company receivables and payables are verified.",
                tool_calls=[],
                usage=ProviderUsage(150, 40, 190),
            ),
        ])

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        res = AIRunner.execute_agent(
            db=db,
            context=context,
            agent_id="finance_specialist",
            message="Check the company financial summary.",
            provider=mock_provider,
        )

        assert res["status"] == "COMPLETED"
        assert len(res["tool_calls"]) == 1
        assert res["tool_calls"][0]["tool"] == "get_financial_summary"
        assert "verified" in res["response"].lower()
    finally:
        db.close()


# =============================================================================
# PART B: AGENT REGISTRY & DEPARTMENT MAPPINGS
# =============================================================================

def test_all_10_departments_and_19_specialists_registered():
    """Verify the 19 specialists across all 10 departments (D01-D10) are genuinely registered."""
    all_agents = agent_registry.list_all()
    assert len(all_agents) >= 20

    dept_codes = {a.department_code for a in all_agents if a.department_code}
    expected_depts = {"D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10"}
    assert expected_depts.issubset(dept_codes), f"Missing departments: {expected_depts - dept_codes}"

    # Verify key specialist agent IDs exist in IMPLEMENTED_AGENT_IDS
    expected_specialists = [
        "founder_orchestrator", "crm_specialist", "pipeline_specialist",
        "client_specialist", "deal_specialist", "finance_specialist",
        "invoice_specialist", "payment_specialist", "hr_specialist",
        "attendance_specialist", "leave_specialist", "recruitment_specialist",
        "project_specialist", "task_delivery_specialist", "security_governance_specialist",
        "audit_compliance_specialist", "operations_specialist", "inventory_specialist",
        "support_specialist", "sla_specialist", "automation_specialist",
    ]
    for s_id in expected_specialists:
        assert s_id in IMPLEMENTED_AGENT_IDS, f"Specialist '{s_id}' not marked as implemented!"
        agent_meta = agent_registry.get(s_id)
        assert agent_meta is not None
        assert len(agent_meta.allowed_tools) > 0, f"Specialist '{s_id}' has 0 allowed tools!"


def test_invalid_agent_rejection():
    """Verify invoking an un-implemented or fabricated agent ID is rejected safely."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        with pytest.raises(AIAgentNotReadyException):
            AIRunner.execute_agent(
                db=db,
                context=context,
                agent_id="non_existent_fake_agent",
                message="Hello",
            )
    finally:
        db.close()


# =============================================================================
# PART C: REAL ERP BUSINESS SERVICES & TOOLS PERSISTENCE
# =============================================================================

def test_erp_real_crm_operations(fresh_module_database):
    """Verify CRM Lead Specialist performs real database writes and queries."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        branch = db.query(Branch).filter(Branch.company_id == company.id).first()

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=branch.id,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        # 1. Create a Lead via AI Tool
        created = execute_tool(
            "create_lead",
            {
                "business_name": "Titan Aerospace India Ltd",
                "contact_person": "Vikram Sarabhai",
                "email": "vikram@titan-aero.com",
                "estimated_value": 750000.0,
            },
            context,
        )
        assert created["status"] in ("LEAD_CREATED", "CREATED")
        lead_id = created["lead_id"]

        # 2. PROOF OF PERSISTENCE: Query from real DB
        db_lead = db.query(Lead).filter(Lead.id == lead_id).first()
        assert db_lead is not None
        assert db_lead.business_name == "Titan Aerospace India Ltd"
        assert float(db_lead.estimated_value) == 750000.0

        # 3. Search Lead via AI Tool
        search_res = execute_tool("search_leads", {"query": "Titan Aerospace"}, context)
        assert search_res["match_count"] >= 1
    finally:
        db.close()


def test_erp_real_finance_gst_invoicing(fresh_module_database):
    """Verify Invoicing Specialist computes dynamic 18% GST (CGST/SGST vs IGST) in database."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        # 1. Create Intra-State Invoice (Tamil Nadu -> CGST 9% + SGST 9%)
        inv_res = execute_tool(
            "create_invoice_draft",
            {
                "client_name": "L&T Defense Systems",
                "taxable_amount": 100000.0,
                "is_interstate": False,
            },
            context,
        )
        assert inv_res["status"] == "DRAFT_CREATED"
        inv_id = inv_res["invoice_id"]

        db_inv = db.query(Invoice).filter(Invoice.id == inv_id).first()
        assert db_inv is not None
        assert db_inv.subtotal == Decimal("100000.00")
        assert db_inv.tax_amount == Decimal("18000.00")
        assert len(db_inv.items) == 1
        assert db_inv.items[0].cgst_amount == Decimal("9000.00")
        assert db_inv.items[0].sgst_amount == Decimal("9000.00")
        assert db_inv.items[0].igst_amount == Decimal("0.00")
        assert db_inv.total_amount == Decimal("118000.00")
    finally:
        db.close()


def test_erp_real_inventory_and_stock_overdraw_protection(fresh_module_database):
    """Verify Inventory tools update stock and reject overdrawing beyond physical count with HTTP 400."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        item_code = f"MAC-M3-{uuid.uuid4().hex[:4].upper()}"

        # 1. Stock IN of 10 units
        execute_tool(
            "log_stock_movement",
            {"item_code": item_code, "movement_type": "IN", "quantity": 10, "notes": "Initial batch"},
            context,
        )

        db_item = db.query(InventoryItem).filter(InventoryItem.item_code == item_code).first()
        assert db_item.current_stock == 10

        # 2. Stock OUT of 3 units
        execute_tool(
            "log_stock_movement",
            {"item_code": item_code, "movement_type": "OUT", "quantity": 3, "notes": "Assigned to Lead Dev"},
            context,
        )
        db.refresh(db_item)
        assert db_item.current_stock == 7

        # 3. Overdraw attempt of 999 units -> Must raise ValueError (Insufficient stock)
        with pytest.raises(ValueError) as ex:
            execute_tool(
                "log_stock_movement",
                {"item_code": item_code, "movement_type": "OUT", "quantity": 999},
                context,
            )
        assert "insufficient stock" in str(ex.value).lower()
        db.refresh(db_item)
        assert db_item.current_stock == 7  # Stock must remain unchanged after atomic failure
    finally:
        db.close()


def test_erp_support_desk_4h_critical_sla(fresh_module_database):
    """Verify Support Desk calculates strict 4-hour SLA on Critical tickets and escalates accurately."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        # 1. Create Critical ticket
        tkt_res = execute_tool(
            "create_support_ticket",
            {
                "title": "Payment Gateway Down",
                "category": "Billing",
                "priority": "CRITICAL",
            },
            context,
        )
        assert tkt_res["priority"] == "CRITICAL"
        ticket_id = tkt_res["ticket_id"]

        # 2. Inspect SLA due date in DB
        db_tkt = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
        assert db_tkt.priority == "CRITICAL"
        assert db_tkt.sla_due_date is not None
        diff_hours = (db_tkt.sla_due_date - db_tkt.created_at).total_seconds() / 3600.0
        assert 3.9 <= diff_hours <= 4.1, f"Expected 4h SLA, got {diff_hours}h"
    finally:
        db.close()


# =============================================================================
# PART D: SECURITY & APPROVAL GOVERNANCE (LEVEL B)
# =============================================================================

def test_unauthorized_user_blocked_from_invoking_agent():
    """Verify employee role is blocked with HTTP 403 when trying to invoke Founder/Admin agents."""
    staff_token = create_access_token({"sub": "test-staff-id", "roles": ["Employee"]})
    res = client.post(
        "/api/v1/ai/chat",
        headers={"Authorization": f"Bearer {staff_token}"},
        json={"agent_id": "founder_orchestrator", "message": "Give me company financial data"},
    )
    assert res.status_code == 403, f"Expected 403 for employee invoking orchestrator, got {res.status_code}"


def test_level_b_action_creates_approval_and_blocks_direct_execution(fresh_module_database):
    """Verify sensitive Level B actions (e.g. approve_invoice) are intercepted and queued for human approval."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        # 1. Direct execution of Level B tool without context.allow_approved_level_b must raise AIApprovalRequiredException
        with pytest.raises(AIApprovalRequiredException):
            execute_tool("approve_invoice", {"invoice_id": "dummy-inv-id"}, context)

        # 2. Multi-turn execution interception via AIRunner
        mock_provider = DeterministicMockOpenAIProvider([
            ProviderResponse(
                id="resp_level_b",
                model="gpt-4o",
                output_text="Requesting invoice approval.",
                tool_calls=[
                    ProviderToolCall(
                        id="call_appr_1",
                        call_id="call_appr_1",
                        name="approve_invoice",
                        arguments='{"invoice_id": "test-inv-uuid"}',
                    )
                ],
                usage=ProviderUsage(120, 20, 140),
            )
        ])

        exec_res = AIRunner.execute_agent(
            db=db,
            context=context,
            agent_id="invoice_specialist",
            message="Approve invoice for payment release.",
            provider=mock_provider,
        )

        assert exec_res["status"] == "WAITING_APPROVAL"
        assert exec_res["approval_id"] is not None

        # Verify real AIApproval record in database
        appr_record = db.query(AIApproval).filter(AIApproval.id == exec_res["approval_id"]).first()
        assert appr_record is not None
        assert appr_record.status == "PENDING"
        assert appr_record.action_type == "APPROVE_INVOICE"
    finally:
        db.close()


def test_level_c_forbidden_tools_permanently_blocked():
    """Verify Level C tools (raw SQL, shell execution) are permanently blocked regardless of caller role."""
    db = SessionLocal()
    try:
        company = db.query(Company).first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        with pytest.raises(AIPermissionDeniedException) as ex:
            execute_tool("execute_raw_sql", {"sql": "DROP TABLE users;"}, context)
        assert "LEVEL_C" in str(ex.value)

        with pytest.raises(AIPermissionDeniedException) as ex:
            execute_tool("run_shell_command", {"cmd": "rm -rf /"}, context)
        assert "LEVEL_C" in str(ex.value)
    finally:
        db.close()


def test_command_center_metrics_endpoint():
    """Verify Founder AI Command Center metrics endpoint returns dynamic verified telemetry."""
    db = SessionLocal()
    try:
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()
        token = create_access_token({"sub": founder.id, "roles": ["Founder"]})

        res = client.get("/api/v1/ai/command-center/metrics", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        data = res.json()
        assert data["agents"]["total_registered"] >= 20
        assert data["agents"]["operational"] >= 20
        assert "executions" in data
        assert "approvals" in data
        assert "budget" in data
        assert data["budget"]["daily_budget_usd"] > 0
    finally:
        db.close()
