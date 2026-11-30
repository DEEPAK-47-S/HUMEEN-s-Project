import logging
from typing import Dict, Any, List, Optional
from app.ai.context import AIExecutionContext
from app.ai.tools.hr_tools import get_hr_analytics
from app.ai.tools.crm_tools import get_pipeline_summary, get_deal_summary
from app.ai.tools.project_tools import get_projects, get_overdue_tasks
from app.ai.tools.finance_tools import get_financial_summary
from app.ai.tools.support_tools import get_support_tickets
from app.ai.tools.operations_tools import get_inventory_summary, get_purchase_requests

logger = logging.getLogger("humeen.ai.orchestrator")


class FounderOrchestrator:
    """
    NEXUS Central AI Manager & Orchestrator for HUMEEN OS (D01 — Vanguard).
    Understands Founder business requests, identifies relevant departments (D01-D10),
    routes inquiries to authorized specialist agents via OpenAI tool calling,
    tracks delegated sub-executions, and synthesizes executive briefings.
    """
    AGENT_ID = "founder_orchestrator"
    NEXUS_AGENT_ID = "nexus_orchestrator"
    DISPLAY_NAME = "NEXUS Central AI Manager"
    DEPARTMENT = "Vanguard"
    DEPARTMENT_CODE = "D01"

    ALLOWED_TOOLS = [
        "dispatch_hr_agent",
        "dispatch_crm_agent",
        "dispatch_venture_agent",
        "dispatch_project_agent",
        "dispatch_finance_agent",
        "dispatch_support_agent",
        "dispatch_operations_agent",
        "dispatch_security_agent",
        "dispatch_automation_agent",
        "generate_executive_summary",
    ]

    SYSTEM_PROMPT = """You are NEXUS (Founder Orchestrator), the central AI manager and orchestrator of HUMEEN OS for Humeen Technologies.
You operate under the direct authority of the Founder across 10 business departments:
- D01 (Vanguard): Executive Leadership & Rollup
- D02 (Hunter): Sales & Lead Qualification (`dispatch_crm_agent`)
- D03 (Venture): Client Accounts & Commercial Deals (`dispatch_venture_agent`)
- D04 (Atlas): Finance, GST & Cash Flow (`dispatch_finance_agent`)
- D05 (Aura): People Operations, Attendance & Leave (`dispatch_hr_agent`)
- D06 (Forge): Engineering Delivery & Sprint Tasks (`dispatch_project_agent`)
- D07 (Sentinel): Security Governance & Audit Compliance (`dispatch_security_agent`)
- D08 (Helm): Procurement, Vendors & Inventory (`dispatch_operations_agent`)
- D09 (Echo): Customer Service Desk & SLA Monitoring (`dispatch_support_agent`)
- D10 (Beacon): Scheduled Workflows & Automated Briefings (`dispatch_automation_agent`)

COORDINATION & DELEGATION RULES:
1. Parse the user's business intent and identify the appropriate department specialist.
2. For complex multi-department requests (e.g. monthly business review), delegate to respective specialists and synthesize results.
3. Never fabricate metrics; report only verified data returned by specialist delegations or tools.
4. Level B actions (e.g. releasing invoices, approving deals, approving purchase requisitions) require explicit Founder authorization.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "name": "dispatch_hr_agent",
                "description": "Delegate an HR, attendance, leave, or recruitment query to Department D05 (Aura) specialists.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Actionable HR question or instruction."},
                        "branch_id": {"type": "string", "description": "Optional branch ID filter."},
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "dispatch_crm_agent",
                "description": "Delegate a lead ingestion, pipeline, or qualification query to Department D02 (Hunter) specialists.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Actionable lead/pipeline question or instruction."},
                        "branch_id": {"type": "string", "description": "Optional branch ID filter."},
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "dispatch_venture_agent",
                "description": "Delegate a client account or commercial deal query to Department D03 (Venture) specialists.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Actionable client/deal question or instruction."},
                        "branch_id": {"type": "string", "description": "Optional branch ID filter."},
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "dispatch_project_agent",
                "description": "Delegate an engineering project, task delivery, workload, or DWR query to Department D06 (Forge) specialists.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Actionable engineering delivery question or instruction."},
                        "branch_id": {"type": "string", "description": "Optional branch ID filter."},
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "dispatch_finance_agent",
                "description": "Delegate an accounting, GST invoicing, cash flow, or payment reconciliation query to Department D04 (Atlas) specialists.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Actionable finance question or instruction."},
                        "branch_id": {"type": "string", "description": "Optional branch ID filter."},
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "dispatch_support_agent",
                "description": "Delegate a customer ticket, service desk, or SLA escalation query to Department D09 (Echo) specialists.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Actionable customer support question or instruction."},
                        "branch_id": {"type": "string", "description": "Optional branch ID filter."},
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "dispatch_operations_agent",
                "description": "Delegate a vendor procurement, purchase request, or hardware asset inventory query to Department D08 (Helm) specialists.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Actionable procurement/inventory question or instruction."},
                        "branch_id": {"type": "string", "description": "Optional branch ID filter."},
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "dispatch_security_agent",
                "description": "Delegate a security posture, RBAC capability, or audit log query to Department D07 (Sentinel) specialists.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Actionable security or audit query."},
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "dispatch_automation_agent",
                "description": "Delegate a scheduled job, recurring workflow, or briefing digest trigger to Department D10 (Beacon) specialists.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Actionable automation or workflow instruction."},
                    },
                    "required": ["query"],
                },
            },
            {
                "type": "function",
                "name": "generate_executive_summary",
                "description": "Generate an atomic executive rollup across HR, CRM, Projects, Finance, and Operations.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "branch_id": {"type": "string", "description": "Optional branch ID filter."}
                    },
                },
            },
        ]

    @classmethod
    def generate_executive_summary(
        cls,
        context: AIExecutionContext,
        branch_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Executes a multi-department data rollup across HR, CRM, Projects, Finance, and Operations."""
        hr_data = get_hr_analytics(context, branch_id=branch_id)
        crm_data = get_pipeline_summary(context, branch_id=branch_id)
        deals_data = get_deal_summary(context, branch_id=branch_id)
        projects_data = get_projects(context, branch_id=branch_id, limit=5)
        overdue_data = get_overdue_tasks(context, branch_id=branch_id)
        finance_data = get_financial_summary(context, branch_id=branch_id)
        support_data = get_support_tickets(context)
        operations_data = get_inventory_summary(context)

        scope_label = hr_data["executive_hr_briefing"]["scope"]

        return {
            "scope": scope_label,
            "human_resources": {
                "headcount": hr_data["executive_hr_briefing"]["headcount"],
                "active_employees": hr_data["executive_hr_briefing"]["active_workforce"],
                "present_today": hr_data["executive_hr_briefing"]["today_present"],
                "late_arrivals": hr_data["executive_hr_briefing"]["late_arrivals"],
                "open_positions": hr_data["executive_hr_briefing"]["total_open_job_postings"],
            },
            "sales_and_crm": {
                "active_leads": crm_data["total_active_leads"],
                "pipeline_value_inr": crm_data["total_pipeline_value_inr"],
                "won_deals_count": deals_data["won_deals"],
                "won_deals_value_inr": deals_data["won_deal_value_inr"],
                "open_deals_count": deals_data["open_deals"],
            },
            "engineering_delivery": {
                "active_projects_count": projects_data["total_projects"],
                "overdue_tasks_count": overdue_data["overdue_count"],
                "top_projects": [
                    {"code": p["code"], "name": p["name"], "progress": p["progress_pct"], "status": p["status"]}
                    for p in projects_data["projects"][:3]
                ],
            },
            "finance_and_cash_flow": {
                "total_receivables_inr": finance_data["total_receivables"],
                "total_payables_inr": finance_data["total_payables"],
                "net_operating_cash_inr": finance_data["net_operating_cash"],
                "currency": finance_data["active_currency"],
            },
            "support_and_operations": {
                "open_tickets_count": support_data["count"],
                "total_assets_tracked": operations_data["total_assets_tracked"],
                "assigned_assets": operations_data["assigned_to_staff"],
            },
        }
