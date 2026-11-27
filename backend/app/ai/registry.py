from typing import Dict, List, Optional
from app.ai.schemas.agent import AgentMetadata, ModuleStatus, AgentStatus
from app.ai.config import ai_config


class AgentRegistry:
    """
    Central registry for HUMEEN OS OpenAI Multi-Agent system.
    Maintains metadata, department ownership, tool allowlists, and honest readiness states.
    """
    def __init__(self):
        self._agents: Dict[str, AgentMetadata] = {}
        self._register_default_agents()

    def _register_default_agents(self):
        # 1. Founder Orchestrator (Active in Stage C)
        self.register(AgentMetadata(
            id="founder_orchestrator",
            display_name="Founder Orchestrator",
            department="Executive",
            description="Central coordinating agent responsible for intent routing, specialist dispatching, and executive reporting.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[
                "dispatch_hr_agent", "dispatch_crm_agent", "dispatch_project_agent",
                "request_executive_approval", "generate_executive_summary"
            ],
            max_turns=15,
            execution_policy="COORDINATOR",
            is_enabled=True
        ))

        # 2. HR Specialist Agent (Active in Stage C)
        self.register(AgentMetadata(
            id="hr_specialist",
            display_name="HR & People Operations Agent",
            department="Human Resources",
            description="Handles employee lifecycle, attendance, shifts, leave balances, recruitment ATS, and appraisal metrics.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[
                "get_employee_summary", "get_attendance_records", "get_leave_balances",
                "get_recruitment_pipeline", "get_performance_summary", "get_hr_analytics"
            ],
            max_turns=10,
            execution_policy="LEVEL_A_LEVEL_B",
            is_enabled=True
        ))

        # 3. CRM Specialist Agent (Active in Stage C)
        self.register(AgentMetadata(
            id="crm_specialist",
            display_name="CRM & Sales Pipeline Agent",
            department="Sales & CRM",
            description="Specialist for leads, deals, 8-stage pipeline progression, client conversion, and sales forecasting.",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[
                "get_leads", "search_leads", "get_pipeline_summary",
                "get_deal_summary", "get_client_details"
            ],
            max_turns=10,
            execution_policy="LEVEL_A_LEVEL_B",
            is_enabled=True
        ))

        # 4. Project Specialist Agent (Active in Stage C)
        self.register(AgentMetadata(
            id="project_specialist",
            display_name="Project & Engineering Agent",
            department="Engineering & Delivery",
            description="Specialist for projects, tasks, dependency tracking, milestones, and Daily Work Reports (DWR).",
            module_status=ModuleStatus.READY,
            agent_status=AgentStatus.ACTIVE,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[
                "get_projects", "get_project_progress", "get_overdue_tasks",
                "get_team_workload", "get_daily_work_reports"
            ],
            max_turns=10,
            execution_policy="LEVEL_A_LEVEL_B",
            is_enabled=True
        ))

        # 5. Finance Agent (Phase 4 Backend Dependency)
        self.register(AgentMetadata(
            id="finance_specialist",
            display_name="Finance & Accounting Agent",
            department="Finance",
            description="Manages double-entry ledger, GST invoicing, cash flow, and financial statements (P&L, Balance Sheet).",
            module_status=ModuleStatus.NOT_READY,
            agent_status=AgentStatus.NOT_READY,
            model=ai_config.OPENAI_DEFAULT_MODEL,
            allowed_tools=[],
            max_turns=10,
            execution_policy="HIGH_SECURITY",
            is_enabled=False
        ))

        # 6. Sales Agent (Phase 4 Backend Dependency)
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
            is_enabled=False
        ))

        # 7. Customer Support Agent (Phase 5 Backend Dependency)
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
            is_enabled=False
        ))

        # 8. Document & Knowledge Agent (Phase 5 Backend Dependency)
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
            is_enabled=False
        ))

        # 9. Automation & Workflow Agent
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
            is_enabled=False
        ))

    def register(self, metadata: AgentMetadata):
        self._agents[metadata.id] = metadata

    def get(self, agent_id: str) -> Optional[AgentMetadata]:
        return self._agents.get(agent_id)

    def list_all(self) -> List[AgentMetadata]:
        return list(self._agents.values())

    def list_active(self) -> List[AgentMetadata]:
        return [a for a in self._agents.values() if a.agent_status == AgentStatus.ACTIVE]


agent_registry = AgentRegistry()
