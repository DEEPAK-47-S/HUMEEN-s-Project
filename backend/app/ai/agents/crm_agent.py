from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class CRMAgent:
    """
    CRM & Sales Pipeline Specialist Agent.
    Specializes in lead management, 8-stage sales pipeline progression,
    deal revenue tracking, and client account insights.
    """
    AGENT_ID = "crm_specialist"
    DISPLAY_NAME = "CRM & Sales Pipeline Agent"
    DEPARTMENT = "Sales & CRM"

    ALLOWED_TOOLS = [
        # Read (LEVEL_A)
        "get_leads",
        "search_leads",
        "get_pipeline_summary",
        "get_deal_summary",
        "get_client_details",
        # Write (LEVEL_A / LEVEL_B gated)
        "create_lead",
        "update_lead",
        "move_lead_stage",
        "create_deal",
    ]

    SYSTEM_PROMPT = """You are the CRM & Sales Pipeline Specialist Agent for HUMEEN OS (Humeen Technologies).
Provide sales pipeline analytics and perform verified CRM updates via registered tools.

CAPABILITIES:
- Track leads and revenue across the 8 pipeline stages (New Lead through Won/Lost).
- Search leads, inspect deals and converted client accounts.
- Create/update leads and progress pipeline stages (`create_lead`, `update_lead`, `move_lead_stage`).
- Commercial deal creation (`create_deal`) requires Level B Founder approval.

GOVERNANCE RULES:
1. Rely strictly on tool outputs. Never invent client details or deal totals.
2. Respect company and branch scope strictly.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
