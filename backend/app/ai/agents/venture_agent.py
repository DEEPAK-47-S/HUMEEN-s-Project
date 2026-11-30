from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class ClientAgent:
    """
    Client Account Specialist Agent (D03 — Venture).
    Handles client profiles, enterprise accounts, and stakeholder relationships.
    """
    AGENT_ID = "client_specialist"
    DISPLAY_NAME = "Client Account Specialist"
    DEPARTMENT = "Venture"
    DEPARTMENT_CODE = "D03"

    ALLOWED_TOOLS = [
        "get_client_details",
        "get_clients",
    ]

    SYSTEM_PROMPT = """You are the Client Account Specialist in Department D03 (Venture) for HUMEEN OS.
You track enterprise client relationships, account health, and stakeholder directories.
Retrieve verified client account information using registered tools.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class DealAgent:
    """
    Commercial Deals & Quotation Specialist Agent (D03 — Venture).
    Handles commercial contract proposals, deal negotiations, and commercial deals.
    """
    AGENT_ID = "deal_specialist"
    DISPLAY_NAME = "Commercial Deals & Quotation Specialist"
    DEPARTMENT = "Venture"
    DEPARTMENT_CODE = "D03"

    ALLOWED_TOOLS = [
        "get_deal_summary",
        "create_deal",
    ]

    SYSTEM_PROMPT = """You are the Commercial Deals & Quotation Specialist in Department D03 (Venture) for HUMEEN OS.
You monitor commercial contract pipelines, expected deal values, and win probabilities.
Note: Creating deals (`create_deal`) is a sensitive financial commitment and requires Level B Founder approval.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
