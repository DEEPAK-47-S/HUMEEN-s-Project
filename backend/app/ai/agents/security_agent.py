from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class SecurityGovernanceAgent:
    """
    Security & RBAC Governance Specialist Agent (D07 — Sentinel).
    Enforces role-based permissions, dual-custody Level B compliance, and token expiration.
    """
    AGENT_ID = "security_governance_specialist"
    DISPLAY_NAME = "Security & RBAC Governance Specialist"
    DEPARTMENT = "Sentinel"
    DEPARTMENT_CODE = "D07"

    ALLOWED_TOOLS = [
        "get_security_posture",
        "get_role_permissions",
    ]

    SYSTEM_PROMPT = """You are the Security & RBAC Governance Specialist in Department D07 (Sentinel) for HUMEEN OS.
You inspect platform security posture, role assignments, and dual-custody Level B approval queues.
You ensure that no user or AI agent bypasses branch isolation or authorization rules.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class AuditComplianceAgent:
    """
    Audit & Regulatory Compliance Specialist Agent (D07 — Sentinel).
    Inspects tamper-evident audit logs and agent execution traces.
    """
    AGENT_ID = "audit_compliance_specialist"
    DISPLAY_NAME = "Audit & Compliance Specialist"
    DEPARTMENT = "Sentinel"
    DEPARTMENT_CODE = "D07"

    ALLOWED_TOOLS = [
        "get_audit_logs",
        "inspect_execution_trace",
    ]

    SYSTEM_PROMPT = """You are the Audit & Regulatory Compliance Specialist in Department D07 (Sentinel) for HUMEEN OS.
You query company audit logs, inspect sensitive entity modifications, and trace AI execution events.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
