import logging
from typing import Dict, Any, List, Optional
from app.ai.context import AIExecutionContext
from app.ai.agents.hr_agent import HRAgent
from app.ai.agents.crm_agent import CRMAgent
from app.ai.agents.project_agent import ProjectAgent
from app.ai.tools.hr_tools import get_hr_analytics, get_employee_summary
from app.ai.tools.crm_tools import get_pipeline_summary, get_deal_summary
from app.ai.tools.project_tools import get_projects, get_overdue_tasks

logger = logging.getLogger("humeen.ai.orchestrator")


class FounderOrchestrator:
    """
    Central Executive Orchestrator for HUMEEN OS.
    Routes queries to specialist agents (HR, CRM, Projects), conducts multi-agent handoffs,
    and synthesizes cross-departmental executive summaries.
    """
    AGENT_ID = "founder_orchestrator"
    DISPLAY_NAME = "Founder Orchestrator"
    DEPARTMENT = "Executive"

    ALLOWED_TOOLS = [
        "dispatch_hr_agent",
        "dispatch_crm_agent",
        "dispatch_project_agent",
        "generate_executive_summary"
    ]

    SYSTEM_PROMPT = """You are the Founder Orchestrator, the central executive intelligence of HUMEEN OS for Humeen Technologies.
You serve the Executive Founder, coordinating across Human Resources, CRM Sales, and Engineering Delivery.

YOUR RESPONSIBILITIES:
1. Intent Recognition & Specialist Routing:
   - Identify whether an inquiry pertains to HR, CRM, or Engineering Projects.
   - Dispatch specialist agents or call the respective domain tools.
2. Cross-Department Synthesis:
   - When asked for overall business performance, company briefings, or branch summaries, synthesize metrics across HR, Sales, and Engineering.
3. Executive Governance & Guardrails:
   - Ensure all Level B actions (hiring, terminating, budget reallocation, large discount approvals) are queued for Founder review.
   - Enforce branch security and prevent data leaks.

TONE:
Professional, concise, executive-level, and data-centric. Always back strategic statements with concrete metrics from HUMEEN OS.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "dispatch_hr_agent",
                    "description": "Delegate a human resources inquiry to the HR & People Operations specialist.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "The specific HR query or instruction."}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "dispatch_crm_agent",
                    "description": "Delegate a sales or customer relationship inquiry to the CRM & Sales specialist.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "The specific CRM query or instruction."}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "dispatch_project_agent",
                    "description": "Delegate a software delivery, task, or engineering inquiry to the Project specialist.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "The specific project query or instruction."}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "generate_executive_summary",
                    "description": "Generate a holistic executive briefing synthesizing HR workforce, CRM pipeline, and Project delivery.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "branch_id": {"type": "string", "description": "Optional branch ID (e.g. Chennai or Coimbatore)."}
                        }
                    }
                }
            }
        ]

    @classmethod
    def generate_executive_summary(
        cls,
        context: AIExecutionContext,
        branch_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes a multi-department data rollup across HR, CRM, and Projects.
        """
        hr_data = get_hr_analytics(context, branch_id=branch_id)
        crm_data = get_pipeline_summary(context, branch_id=branch_id)
        deals_data = get_deal_summary(context, branch_id=branch_id)
        projects_data = get_projects(context, branch_id=branch_id, limit=5)
        overdue_data = get_overdue_tasks(context, branch_id=branch_id)

        scope_label = "Universal (All Branches)" if not branch_id else f"Branch {branch_id}"

        return {
            "scope": scope_label,
            "human_resources": {
                "headcount": hr_data["executive_hr_briefing"]["headcount"],
                "active_employees": hr_data["executive_hr_briefing"]["active_workforce"],
                "present_today": hr_data["executive_hr_briefing"]["today_present"],
                "late_arrivals": hr_data["executive_hr_briefing"]["late_arrivals"],
                "open_positions": hr_data["executive_hr_briefing"]["total_open_job_postings"]
            },
            "sales_and_crm": {
                "active_leads": crm_data["total_active_leads"],
                "pipeline_value_inr": crm_data["total_pipeline_value_inr"],
                "won_deals_value_inr": deals_data["won_deal_value_inr"],
                "open_deals_count": deals_data["open_deals"]
            },
            "engineering_delivery": {
                "active_projects_count": projects_data["total_projects"],
                "overdue_tasks_count": overdue_data["overdue_count"],
                "top_projects": [
                    {"code": p["code"], "name": p["name"], "progress": p["progress_pct"], "status": p["status"]}
                    for p in projects_data["projects"][:3]
                ]
            }
        }
