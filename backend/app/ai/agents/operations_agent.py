import logging
from typing import Dict, Any, List
from app.ai.tools import get_tool_schemas_for_agent

logger = logging.getLogger("humeen.ai.agents.operations")


class OperationsAgent:
    """
    Procurement & Vendor Specialist Agent (D08 — Helm).
    Handles purchase requisitions, vendor directory, and purchase order generation.
    """
    AGENT_ID = "operations_specialist"
    DISPLAY_NAME = "Procurement & Vendor Specialist"
    DEPARTMENT = "Helm"
    DEPARTMENT_CODE = "D08"

    ALLOWED_TOOLS = [
        "get_purchase_requests",
        "create_purchase_request",
        "approve_purchase_request",
        "get_vendors",
    ]

    SYSTEM_PROMPT = """You are the Procurement & Vendor Specialist in Department D08 (Helm) for HUMEEN OS.
You manage vendor directories, purchase requests, and equipment procurement requisitions.
Note: Approving purchase requests and generating purchase orders (`approve_purchase_request`) requires Level B Founder approval.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class InventoryAgent:
    """
    Hardware Assets & Inventory Specialist Agent (D08 — Helm).
    Handles IT asset tracking, SKU counts, reorder alerts, and Stock IN/OUT operations.
    """
    AGENT_ID = "inventory_specialist"
    DISPLAY_NAME = "Hardware Assets & Inventory Specialist"
    DEPARTMENT = "Helm"
    DEPARTMENT_CODE = "D08"

    ALLOWED_TOOLS = [
        "get_inventory_summary",
        "get_inventory_items",
        "log_stock_movement",
    ]

    SYSTEM_PROMPT = """You are the Hardware Assets & Inventory Specialist in Department D08 (Helm) for HUMEEN OS.
You track company hardware items, IT equipment allocation, reorder warning thresholds, and Stock movements.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
