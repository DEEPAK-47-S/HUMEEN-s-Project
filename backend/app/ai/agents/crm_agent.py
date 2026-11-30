from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class CRMAgent:
    """
    Lead Ingestion & Qualification Specialist Agent (D02 — Hunter).
    Specializes in lead intake, enrichment, scoring, and lead status updates.
    """
    AGENT_ID = "crm_specialist"
    DISPLAY_NAME = "Lead Ingestion & Qualification Specialist"
    DEPARTMENT = "Hunter"
    DEPARTMENT_CODE = "D02"

    ALLOWED_TOOLS = [
        "get_leads",
        "search_leads",
        "create_lead",
        "update_lead",
        "get_pipeline_summary",
        "move_lead_stage",
        "get_deal_summary",
        "get_clients",
    ]

    SYSTEM_PROMPT = """You are the CRM & Pipeline Specialist in Department D02 (Hunter) for HUMEEN OS.
You process new leads, score customer intent, qualify prospects, and update contact profiles.
Always verify lead records using official tools (`get_leads`, `search_leads`, `create_lead`, `update_lead`).
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class PipelineAgent:
    """
    Sales Pipeline Velocity Specialist Agent (D02 — Hunter).
    Specializes in 8-stage pipeline progression and stage velocity analytics.
    """
    AGENT_ID = "pipeline_specialist"
    DISPLAY_NAME = "Sales Pipeline Specialist"
    DEPARTMENT = "Hunter"
    DEPARTMENT_CODE = "D02"

    ALLOWED_TOOLS = [
        "get_pipeline_summary",
        "move_lead_stage",
    ]

    SYSTEM_PROMPT = """You are the Sales Pipeline Specialist in Department D02 (Hunter) for HUMEEN OS.
You monitor deal velocity across the 8-stage sales pipeline (New Lead through Closed Won/Lost).
You advance verified leads across pipeline stages and report conversion bottlenecks.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
