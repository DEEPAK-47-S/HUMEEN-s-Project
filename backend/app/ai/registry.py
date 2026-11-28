from typing import Dict, List, Optional
from app.ai.schemas.agent import AgentMetadata, ModuleStatus, AgentStatus
from app.ai.config import ai_config
from app.ai.agents.hr_agent import HRAgent
from app.ai.agents.crm_agent import CRMAgent
from app.ai.agents.project_agent import ProjectAgent
from app.ai.orchestrator import FounderOrchestrator

IMPLEMENTED_AGENT_IDS = {
    FounderOrchestrator.AGENT_ID,
    HRAgent.AGENT_ID,
    CRMAgent.AGENT_ID,
    ProjectAgent.AGENT_ID,
}


class AgentRegistry:
    """
    Central registry for HUMEEN OS OpenAI Multi-Agent system.
    Computes live operational status honestly based on implementation completeness
    plus runtime OpenAI configuration state.
    """

    def __init__(self):
        self._agents: Dict[str, AgentMetadata] = {}
        self._register_default_agents()

    def _register_default_agents(self):
        # 1. Founder Orchestrator
        self.register(AgentMetadata(
            id=FounderOrchestrator.AGENT_ID,
            display_name=FounderOrchestrator.DISPLAY_NAME,
            department=FounderOrchestrator.DEPARTMENT,
            description="Central coordinating agent responsible for multi-agent delegation and executive reporting.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(FounderOrchestrator.ALLOWED_TOOLS),
            max_turns=15,
            execution_policy="COORDINATOR",
            is_enabled=False,
        ))

        # 2. HR Specialist Agent
        self.register(AgentMetadata(
            id=HRAgent.AGENT_ID,
            display_name=HRAgent.DISPLAY_NAME,
            department=HRAgent.DEPARTMENT,
            description="Handles employee lifecycle analytics, attendance, leave requests/approvals, ATS, and appraisals.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(HRAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A_LEVEL_B",
            is_enabled=False,
        ))

        # 3. CRM Specialist Agent
        self.register(AgentMetadata(
            id=CRMAgent.AGENT_ID,
            display_name=CRMAgent.DISPLAY_NAME,
            department=CRMAgent.DEPARTMENT,
            description="Specialist for leads, 8-stage pipeline management, commercial deals, and client accounts.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(CRMAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A_LEVEL_B",
            is_enabled=False,
        ))

        # 4. Project Specialist Agent
        self.register(AgentMetadata(
            id=ProjectAgent.AGENT_ID,
            display_name=ProjectAgent.DISPLAY_NAME,
            department=ProjectAgent.DEPARTMENT,
            description="Specialist for projects, tasks, milestones, team workload, and Daily Work Reports (DWR).",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=list(ProjectAgent.ALLOWED_TOOLS),
            max_turns=10,
            execution_policy="LEVEL_A_LEVEL_B",
            is_enabled=False,
        ))

        # 5-9. Unimplemented domain agents (Phase 4-6 backend dependencies)
        self.register(AgentMetadata(
            id="finance_specialist",
            display_name="Finance & Accounting Agent",
            department="Finance",
            description="Manages double-entry ledger, GST invoicing, cash flow, and financial statements.",
            module_status=ModuleStatus.NOT_READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[],
            max_turns=10,
            execution_policy="HIGH_SECURITY",
            is_enabled=False,
        ))

        self.register(AgentMetadata(
            id="sales_specialist",
            display_name="Outreach & Quotation Agent",
            department="Sales",
            description="Manages quotation generation, pricing models, and contract preparation.",
            module_status=ModuleStatus.NOT_READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[],
            max_turns=10,
            execution_policy="LEVEL_B",
            is_enabled=False,
        ))

        self.register(AgentMetadata(
            id="support_specialist",
            display_name="Customer Support & Tickets Agent",
            department="Support",
            description="Handles client tickets, SLA escalation, and issue resolution.",
            module_status=ModuleStatus.NOT_READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[],
            max_turns=10,
            execution_policy="LEVEL_A",
            is_enabled=False,
        ))

        self.register(AgentMetadata(
            id="document_specialist",
            display_name="Enterprise Document Agent",
            department="Operations",
            description="Indexes legal agreements, policies, and company documentation.",
            module_status=ModuleStatus.NOT_READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[],
            max_turns=10,
            execution_policy="READ_ONLY",
            is_enabled=False,
        ))

        self.register(AgentMetadata(
            id="automation_specialist",
            display_name="Scheduled Automation Agent",
            department="Operations",
            description="Coordinates Celery recurring jobs, exception alarms, and autonomous digests.",
            module_status=ModuleStatus.NOT_READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[],
            max_turns=10,
            execution_policy="AUTOMATION",
            is_enabled=False,
        ))

    def _resolve_live_metadata(self, meta: AgentMetadata) -> AgentMetadata:
        """
        Evaluates actual operational status dynamically:
        - AVAILABLE: Agent definition registered in system
        - NOT_READY: Not implemented (lacks specialist code/backend dependencies)
        - DISABLED: Explicitly toggled off in settings
        - CONFIGURED: Implemented & tool policies bound, but OpenAI key missing
        - EXECUTABLE / ACTIVE: Fully ready for execution with valid key or test provider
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
            status = AgentStatus.NOT_READY
            enabled = False
        else:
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


agent_registry = AgentRegistry()
