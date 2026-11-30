import logging
from typing import Dict, Any, List
from app.ai.tools import get_tool_schemas_for_agent

logger = logging.getLogger("humeen.ai.agents.support")


class SupportAgent:
    """
    Customer Support & Service Desk Specialist Agent (D09 — Echo).
    Handles client tickets, customer communications, category triage, and status updates.
    """
    AGENT_ID = "support_specialist"
    DISPLAY_NAME = "Customer Support Specialist"
    DEPARTMENT = "Echo"
    DEPARTMENT_CODE = "D09"

    ALLOWED_TOOLS = [
        "get_support_tickets",
        "create_support_ticket",
        "update_ticket_status",
    ]

    SYSTEM_PROMPT = """You are the Customer Support Specialist in Department D09 (Echo) for HUMEEN OS.
You handle incoming client tickets, customer communications, issue triage, and status updates.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class SLAAgent:
    """
    SLA Escalation Specialist Agent (D09 — Echo).
    Monitors SLA timelines (Critical: 4h, High: 12h, Medium: 24h, Low: 48h) and triggers priority escalations.
    """
    AGENT_ID = "sla_specialist"
    DISPLAY_NAME = "SLA Escalation Specialist"
    DEPARTMENT = "Echo"
    DEPARTMENT_CODE = "D09"

    ALLOWED_TOOLS = [
        "get_sla_breach_report",
        "escalate_ticket",
    ]

    SYSTEM_PROMPT = """You are the SLA Escalation Specialist in Department D09 (Echo) for HUMEEN OS.
You track support ticket SLA obligations (Critical 4h, High 12h, Medium 24h, Low 48h).
You identify tickets at risk of breach and escalate priorities proactively.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
