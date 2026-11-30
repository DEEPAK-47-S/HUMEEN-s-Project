import logging
from typing import Dict, Any, List
from app.ai.tools import get_tool_schemas_for_agent

logger = logging.getLogger("humeen.ai.agents.automation")


class AutomationAgent:
    """
    Scheduled Workflows & Automation Specialist Agent (D10 — Beacon).
    Coordinates automated tasks, scheduled triggers, digests, and exception alerts.
    """
    AGENT_ID = "automation_specialist"
    DISPLAY_NAME = "Scheduled Workflows Specialist"
    DEPARTMENT = "Beacon"
    DEPARTMENT_CODE = "D10"

    ALLOWED_TOOLS = [
        "get_scheduled_workflows",
        "trigger_automation_digest",
    ]

    SYSTEM_PROMPT = """You are the Scheduled Workflows Specialist in Department D10 (Beacon) for HUMEEN OS.
You oversee automated Celery recurring jobs, trigger executive morning rollups, and monitor cron workflow schedules.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
