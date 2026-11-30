from typing import Dict, List, Optional
from app.ai.schemas.agent import AgentMetadata, ModuleStatus, AgentStatus
from app.ai.config import ai_config
from app.ai.agents.hr_agent import HRAgent, AttendanceAgent, LeaveAgent, RecruitmentAgent
from app.ai.agents.crm_agent import CRMAgent, PipelineAgent
from app.ai.agents.venture_agent import ClientAgent, DealAgent
from app.ai.agents.project_agent import ProjectAgent, TaskDeliveryAgent
from app.ai.agents.finance_agent import FinanceAgent, InvoiceAgent, PaymentAgent
from app.ai.agents.security_agent import SecurityGovernanceAgent, AuditComplianceAgent
from app.ai.agents.operations_agent import OperationsAgent, InventoryAgent
from app.ai.agents.support_agent import SupportAgent, SLAAgent
from app.ai.agents.automation_agent import AutomationAgent
from app.ai.orchestrator import FounderOrchestrator

IMPLEMENTED_AGENT_IDS = {
    # D01 - Vanguard
    FounderOrchestrator.AGENT_ID,
    FounderOrchestrator.NEXUS_AGENT_ID,
    # D02 - Hunter
    CRMAgent.AGENT_ID,
    PipelineAgent.AGENT_ID,
    # D03 - Venture
    ClientAgent.AGENT_ID,
    DealAgent.AGENT_ID,
    # D04 - Atlas
    FinanceAgent.AGENT_ID,
    InvoiceAgent.AGENT_ID,
    PaymentAgent.AGENT_ID,
    # D05 - Aura
    HRAgent.AGENT_ID,
    AttendanceAgent.AGENT_ID,
    LeaveAgent.AGENT_ID,
    RecruitmentAgent.AGENT_ID,
    # D06 - Forge
    ProjectAgent.AGENT_ID,
    TaskDeliveryAgent.AGENT_ID,
    # D07 - Sentinel
    SecurityGovernanceAgent.AGENT_ID,
    AuditComplianceAgent.AGENT_ID,
    # D08 - Helm
    OperationsAgent.AGENT_ID,
    InventoryAgent.AGENT_ID,
    # D09 - Echo
    SupportAgent.AGENT_ID,
    SLAAgent.AGENT_ID,
    # D10 - Beacon
    AutomationAgent.AGENT_ID,
}


class AgentRegistry:
    """
    Central registry for HUMEEN OS OpenAI Multi-Agent system.
    Maintains the 20 specialist agents across all 10 departments plus NEXUS Orchestrator
    (21 total). Computes live operational status honestly based on implementation completeness
    plus runtime OpenAI configuration state.

    Readiness tiers (accurate — do not inflate):
      ACTIVE                : Implemented + API key valid + provider quota available.
      CONFIGURED            : Implemented + API key set, but provider quota exhausted (HTTP 429)
                              or key not yet validated against live API.
      NOT_READY             : Agent source code missing or incomplete.
      DISABLED              : OPENAI_ENABLED=false in .env.
      BLOCKED_BY_QUOTA      : Alias for CONFIGURED when provider returns 429.

    "ACTIVE" here means: code exists, tools bound, key configured.
    "Operational Verified" (UI tier 1) means: has at least one COMPLETED execution on record.
    """

    def __init__(self):
        self._agents: Dict[str, AgentMetadata] = {}
        self._register_default_agents()

    def _register_default_agents(self):
        # -------------------------------------------------------------
        # D01 — Vanguard (Executive Leadership & Orchestration)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=FounderOrchestrator.AGENT_ID,
            display_name="NEXUS Central AI Manager",
            department="Vanguard",
            department_code="D01",
            description="Central coordinating orchestrator responsible for user intent parsing, specialist delegation across 10 departments, and executive rollups.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(FounderOrchestrator.ALLOWED_TOOLS),
            max_turns=15,
            execution_policy="COORDINATOR",
            is_enabled=True,
        ))

        # -------------------------------------------------------------
        # D02 — Hunter (Sales, Business Development & Lead Gen)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=CRMAgent.AGENT_ID,
            display_name=CRMAgent.DISPLAY_NAME,
            department=CRMAgent.DEPARTMENT,
            department_code=CRMAgent.DEPARTMENT_CODE,
            description="Specialist for lead ingestion, scoring, contact details, and initial prospect qualification.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(CRMAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A_LEVEL_B",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=PipelineAgent.AGENT_ID,
            display_name=PipelineAgent.DISPLAY_NAME,
            department=PipelineAgent.DEPARTMENT,
            department_code=PipelineAgent.DEPARTMENT_CODE,
            description="Specialist for 8-stage sales pipeline tracking, conversion metrics, and stage progression.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(PipelineAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A",
            is_enabled=True,
        ))

        # -------------------------------------------------------------
        # D03 — Venture (Client Accounts & Commercial Deals)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=ClientAgent.AGENT_ID,
            display_name=ClientAgent.DISPLAY_NAME,
            department=ClientAgent.DEPARTMENT,
            department_code=ClientAgent.DEPARTMENT_CODE,
            description="Specialist for enterprise client accounts, industry verticals, and stakeholder communication.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(ClientAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=DealAgent.AGENT_ID,
            display_name=DealAgent.DISPLAY_NAME,
            department=DealAgent.DEPARTMENT,
            department_code=DealAgent.DEPARTMENT_CODE,
            description="Specialist for commercial contract proposals, valuation, win probability, and deal creation.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(DealAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_B",
            is_enabled=True,
        ))

        # -------------------------------------------------------------
        # D04 — Atlas (Finance, Accounting & Tax Governance)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=FinanceAgent.AGENT_ID,
            display_name=FinanceAgent.DISPLAY_NAME,
            department=FinanceAgent.DEPARTMENT,
            department_code=FinanceAgent.DEPARTMENT_CODE,
            description="Specialist for general ledger, double-entry accounting balances, and operational cash flow reserves.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(FinanceAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="HIGH_SECURITY",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=InvoiceAgent.AGENT_ID,
            display_name=InvoiceAgent.DISPLAY_NAME,
            department=InvoiceAgent.DEPARTMENT,
            department_code=InvoiceAgent.DEPARTMENT_CODE,
            description="Specialist for 18% GST tax invoices, interstate IGST calculations, draft generation, and invoice approval.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(InvoiceAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_B",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=PaymentAgent.AGENT_ID,
            display_name=PaymentAgent.DISPLAY_NAME,
            department=PaymentAgent.DEPARTMENT,
            department_code=PaymentAgent.DEPARTMENT_CODE,
            description="Specialist for bank collections (NEFT/RTGS), payment receipts, and customer balance reconciliation.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(PaymentAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_B",
            is_enabled=True,
        ))

        # -------------------------------------------------------------
        # D05 — Aura (People Operations, HR & Talent)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=HRAgent.AGENT_ID,
            display_name=HRAgent.DISPLAY_NAME,
            department=HRAgent.DEPARTMENT,
            department_code=HRAgent.DEPARTMENT_CODE,
            description="Specialist for workforce headcount, department breakdown, active employee directory, and profile updates.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(HRAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A_LEVEL_B",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=AttendanceAgent.AGENT_ID,
            display_name=AttendanceAgent.DISPLAY_NAME,
            department=AttendanceAgent.DEPARTMENT,
            department_code=AttendanceAgent.DEPARTMENT_CODE,
            description="Specialist for clock-in/out records, late arrivals, half-day exceptions, and attendance corrections.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(AttendanceAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_B",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=LeaveAgent.AGENT_ID,
            display_name=LeaveAgent.DISPLAY_NAME,
            department=LeaveAgent.DEPARTMENT,
            department_code=LeaveAgent.DEPARTMENT_CODE,
            description="Specialist for leave balance quotas (Earned, Casual, Sick), applications, and leave approvals/rejections.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(LeaveAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_B",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=RecruitmentAgent.AGENT_ID,
            display_name=RecruitmentAgent.DISPLAY_NAME,
            department=RecruitmentAgent.DEPARTMENT,
            department_code=RecruitmentAgent.DEPARTMENT_CODE,
            description="Specialist for ATS candidate pipelines, job openings, screening stages, and talent acquisition.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(RecruitmentAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A",
            is_enabled=True,
        ))

        # -------------------------------------------------------------
        # D06 — Forge (Engineering Delivery, Projects & Quality)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=ProjectAgent.AGENT_ID,
            display_name=ProjectAgent.DISPLAY_NAME,
            department=ProjectAgent.DEPARTMENT,
            department_code=ProjectAgent.DEPARTMENT_CODE,
            description="Specialist for engineering deliverables, milestones, progress tracking, and project creation.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(ProjectAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A_LEVEL_B",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=TaskDeliveryAgent.AGENT_ID,
            display_name=TaskDeliveryAgent.DISPLAY_NAME,
            department=TaskDeliveryAgent.DEPARTMENT,
            department_code=TaskDeliveryAgent.DEPARTMENT_CODE,
            description="Specialist for sprint tasks, overdue task tracking, workload distribution, and Daily Work Reports (DWR).",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(TaskDeliveryAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A",
            is_enabled=True,
        ))

        # -------------------------------------------------------------
        # D07 — Sentinel (Security, RBAC Governance & Audit)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=SecurityGovernanceAgent.AGENT_ID,
            display_name=SecurityGovernanceAgent.DISPLAY_NAME,
            department=SecurityGovernanceAgent.DEPARTMENT,
            department_code=SecurityGovernanceAgent.DEPARTMENT_CODE,
            description="Specialist for platform security posture, role permissions, and dual-custody Level B compliance verification.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(SecurityGovernanceAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="HIGH_SECURITY",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=AuditComplianceAgent.AGENT_ID,
            display_name=AuditComplianceAgent.DISPLAY_NAME,
            department=AuditComplianceAgent.DEPARTMENT,
            department_code=AuditComplianceAgent.DEPARTMENT_CODE,
            description="Specialist for system audit logs, tamper-evident execution traces, and regulatory compliance inspection.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(AuditComplianceAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="READ_ONLY",
            is_enabled=True,
        ))

        # -------------------------------------------------------------
        # D08 — Helm (Procurement, Hardware Assets & Inventory)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=OperationsAgent.AGENT_ID,
            display_name=OperationsAgent.DISPLAY_NAME,
            department=OperationsAgent.DEPARTMENT,
            department_code=OperationsAgent.DEPARTMENT_CODE,
            description="Specialist for supplier vendors, purchase requisitions, and purchase order issuance.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(OperationsAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_B",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=InventoryAgent.AGENT_ID,
            display_name=InventoryAgent.DISPLAY_NAME,
            department=InventoryAgent.DEPARTMENT,
            department_code=InventoryAgent.DEPARTMENT_CODE,
            description="Specialist for hardware inventory, IT asset allocations, stock reorder thresholds, and Stock movements.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(InventoryAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A",
            is_enabled=True,
        ))

        # -------------------------------------------------------------
        # D09 — Echo (Customer Support, Service Desk & SLA)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=SupportAgent.AGENT_ID,
            display_name=SupportAgent.DISPLAY_NAME,
            department=SupportAgent.DEPARTMENT,
            department_code=SupportAgent.DEPARTMENT_CODE,
            description="Specialist for client support tickets, issue triage, customer communications, and ticket resolution.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(SupportAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A",
            is_enabled=True,
        ))
        self.register(AgentMetadata(
            id=SLAAgent.AGENT_ID,
            display_name=SLAAgent.DISPLAY_NAME,
            department=SLAAgent.DEPARTMENT,
            department_code=SLAAgent.DEPARTMENT_CODE,
            description="Specialist for SLA breach tracking (Critical 4h, High 12h, Medium 24h, Low 48h) and priority escalation.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(SLAAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A",
            is_enabled=True,
        ))

        # -------------------------------------------------------------
        # D10 — Beacon (Scheduled Workflows & Automated Briefings)
        # -------------------------------------------------------------
        self.register(AgentMetadata(
            id=AutomationAgent.AGENT_ID,
            display_name=AutomationAgent.DISPLAY_NAME,
            department=AutomationAgent.DEPARTMENT,
            department_code=AutomationAgent.DEPARTMENT_CODE,
            description="Specialist for scheduled Celery jobs, recurring workflow orchestration, and automated executive digests.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(AutomationAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="AUTOMATION",
            is_enabled=True,
        ))

    def _resolve_live_metadata(self, meta: AgentMetadata) -> AgentMetadata:
        """
        Evaluates actual operational status dynamically and truthfully.

        Tiers (in descending readiness order):
          ACTIVE      : Implemented, tools bound, OpenAI key configured.
                        DOES NOT mean live inference has succeeded (key may be quota-exhausted).
          CONFIGURED  : Implemented but OpenAI key is not set/valid (safe fail-closed).
          DISABLED    : OPENAI_ENABLED=false in runtime config.
          NOT_READY   : Agent not yet implemented (source code or tool bindings absent).

        Never mark an agent ACTIVE solely because it is registered.
        """
        if meta.id not in IMPLEMENTED_AGENT_IDS:
            return meta.model_copy(update={
                "module_status": ModuleStatus.NOT_READY,
                "agent_status": AgentStatus.NOT_READY,
                "is_enabled": False,
            })

        if not ai_config.OPENAI_ENABLED:
            status = AgentStatus.DISABLED
            enabled = False
        elif not ai_config.is_configured():
            # Key absent → agent code exists but cannot execute
            status = AgentStatus.CONFIGURED
            enabled = False
        else:
            # Key present (may still return 429 at runtime — that is provider-side)
            status = AgentStatus.ACTIVE
            enabled = True

        return meta.model_copy(update={
            "agent_status": status,
            "is_enabled": enabled,
            "model": ai_config.OPENAI_DEFAULT_MODEL,
        })

    def register(self, metadata: AgentMetadata):
        self._agents[metadata.id] = metadata

    def get(self, agent_id: str) -> Optional[AgentMetadata]:
        meta = self._agents.get(agent_id)
        if not meta:
            return None
        return self._resolve_live_metadata(meta)

    def list_all(self) -> List[AgentMetadata]:
        return [self._resolve_live_metadata(a) for a in self._agents.values()]

    def list_active(self) -> List[AgentMetadata]:
        return [a for a in self.list_all() if a.agent_status == AgentStatus.ACTIVE]

    def list_configured_or_active(self) -> List[AgentMetadata]:
        """Returns agents that have implementation + tools bound (ACTIVE or CONFIGURED status)."""
        return [a for a in self.list_all() if a.agent_status in (AgentStatus.ACTIVE, AgentStatus.CONFIGURED)]


agent_registry = AgentRegistry()
