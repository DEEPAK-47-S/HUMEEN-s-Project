from enum import Enum
from typing import Set, Dict, FrozenSet, Iterable


class ExecutionLevel(str, Enum):
    LEVEL_A = "LEVEL_A"  # Automatic (Low-risk read analytics & permitted operational actions)
    LEVEL_B = "LEVEL_B"  # Approval Required (High-impact business state modifications)
    LEVEL_C = "LEVEL_C"  # Blocked (Arbitrary SQL, shell, permission elevation)


FOUNDER_ROLES: FrozenSet[str] = frozenset({"Founder", "Super Admin"})
HR_AGENT_ROLES: FrozenSet[str] = frozenset({"Founder", "Super Admin", "HR Manager", "Branch Manager"})
CRM_AGENT_ROLES: FrozenSet[str] = frozenset({"Founder", "Super Admin", "Sales Manager", "Sales Executive", "Branch Manager"})
PROJECT_AGENT_ROLES: FrozenSet[str] = frozenset({"Founder", "Super Admin", "Project Manager", "Team Lead", "Branch Manager"})
FINANCE_AGENT_ROLES: FrozenSet[str] = frozenset({"Founder", "Super Admin", "Finance Manager", "Accountant"})
SUPPORT_AGENT_ROLES: FrozenSet[str] = frozenset({"Founder", "Super Admin", "Support Agent", "Customer Support Lead", "Project Manager"})
OPERATIONS_AGENT_ROLES: FrozenSet[str] = frozenset({"Founder", "Super Admin", "Operations Manager", "Branch Manager", "Procurement Officer"})
SECURITY_AGENT_ROLES: FrozenSet[str] = frozenset({"Founder", "Super Admin", "Security Lead"})
AUTOMATION_AGENT_ROLES: FrozenSet[str] = frozenset({"Founder", "Super Admin", "Operations Manager"})


class AgentRolePolicy:
    """Server-side RBAC mapping controlling which roles can invoke each AI agent across all 10 departments."""
    AGENT_ALLOWED_ROLES: Dict[str, FrozenSet[str]] = {
        # D01 - Vanguard
        "founder_orchestrator": FOUNDER_ROLES,
        "nexus_orchestrator": FOUNDER_ROLES,
        # D02 - Hunter
        "crm_specialist": CRM_AGENT_ROLES,
        "pipeline_specialist": CRM_AGENT_ROLES,
        # D03 - Venture
        "client_specialist": CRM_AGENT_ROLES,
        "deal_specialist": CRM_AGENT_ROLES,
        # D04 - Atlas
        "finance_specialist": FINANCE_AGENT_ROLES,
        "invoice_specialist": FINANCE_AGENT_ROLES,
        "payment_specialist": FINANCE_AGENT_ROLES,
        # D05 - Aura
        "hr_specialist": HR_AGENT_ROLES,
        "attendance_specialist": HR_AGENT_ROLES,
        "leave_specialist": HR_AGENT_ROLES,
        "recruitment_specialist": HR_AGENT_ROLES,
        # D06 - Forge
        "project_specialist": PROJECT_AGENT_ROLES,
        "task_delivery_specialist": PROJECT_AGENT_ROLES,
        # D07 - Sentinel
        "security_governance_specialist": SECURITY_AGENT_ROLES,
        "audit_compliance_specialist": SECURITY_AGENT_ROLES,
        # D08 - Helm
        "operations_specialist": OPERATIONS_AGENT_ROLES,
        "inventory_specialist": OPERATIONS_AGENT_ROLES,
        # D09 - Echo
        "support_specialist": SUPPORT_AGENT_ROLES,
        "sla_specialist": SUPPORT_AGENT_ROLES,
        # D10 - Beacon
        "automation_specialist": AUTOMATION_AGENT_ROLES,
    }

    @classmethod
    def is_role_authorized(cls, agent_id: str, user_roles: Iterable[str]) -> bool:
        role_set = set(user_roles)
        if role_set & FOUNDER_ROLES:
            return True
        allowed = cls.AGENT_ALLOWED_ROLES.get(agent_id)
        if not allowed:
            return False
        return bool(role_set & allowed)


class ToolPolicy:
    """
    Classifies backend tools into Level A, Level B, or Level C execution policies
    and binds required authorization roles to each tool.
    Models cannot override these policies.
    """

    LEVEL_A_TOOLS: Set[str] = {
        # Read tools
        "get_employee_summary", "get_attendance_records", "get_leave_balances",
        "get_recruitment_pipeline", "get_performance_summary", "get_hr_analytics",
        "get_leads", "search_leads", "get_pipeline_summary", "get_deal_summary",
        "get_client_details", "get_clients", "get_projects", "get_project_progress",
        "get_overdue_tasks", "get_team_workload", "get_daily_work_reports",
        # Finance Read tools
        "get_financial_summary", "get_invoices", "get_cash_flow_summary", "get_invoice_payments",
        # Support Read tools
        "get_support_tickets", "get_sla_breach_report",
        # Operations & Inventory Read tools
        "get_purchase_requests", "get_inventory_summary", "get_vendors", "get_inventory_items",
        # Security & Audit Read tools
        "get_security_posture", "get_role_permissions", "get_audit_logs", "inspect_execution_trace",
        # Automation Read tools
        "get_scheduled_workflows", "trigger_automation_digest",
        # Orchestrator delegation & synthesis
        "dispatch_hr_agent", "dispatch_crm_agent", "dispatch_project_agent",
        "dispatch_finance_agent", "dispatch_support_agent", "dispatch_operations_agent",
        "dispatch_security_agent", "dispatch_automation_agent", "dispatch_venture_agent",
        "generate_executive_summary",
        # Low-risk operational write tools
        "apply_leave", "create_lead", "update_lead", "move_lead_stage",
        "create_task", "update_task", "assign_project_member", "update_milestone",
        "create_invoice_draft", "create_support_ticket", "update_ticket_status", "escalate_ticket",
        "create_purchase_request", "log_stock_movement",
    }

    LEVEL_B_TOOLS: Set[str] = {
        # Implemented Level B write tools (require explicit Founder approval)
        "approve_leave_application",
        "reject_leave_application",
        "approve_attendance_correction",
        "update_employee_record",
        "create_deal",
        "create_project",
        "approve_invoice",
        "record_payment_receipt",
        "approve_purchase_request",
        # Declared but currently NOT_IMPLEMENTED pending Finance/Payroll/Termination policies
        "convert_candidate_to_employee",
        "update_employee_salary",
        "terminate_employee",
        "publish_payroll",
        "approve_payment",
    }

    LEVEL_C_TOOLS: Set[str] = {
        "execute_raw_sql",
        "run_shell_command",
        "exec_python",
    }

    TOOL_REQUIRED_ROLES: Dict[str, FrozenSet[str]] = {
        # HR tools
        "get_employee_summary": HR_AGENT_ROLES,
        "get_attendance_records": HR_AGENT_ROLES,
        "get_leave_balances": HR_AGENT_ROLES,
        "get_recruitment_pipeline": HR_AGENT_ROLES,
        "get_performance_summary": HR_AGENT_ROLES,
        "get_hr_analytics": HR_AGENT_ROLES,
        "apply_leave": HR_AGENT_ROLES,
        "approve_leave_application": HR_AGENT_ROLES,
        "reject_leave_application": HR_AGENT_ROLES,
        "approve_attendance_correction": HR_AGENT_ROLES,
        "update_employee_record": HR_AGENT_ROLES,
        # CRM tools
        "get_leads": CRM_AGENT_ROLES,
        "search_leads": CRM_AGENT_ROLES,
        "get_pipeline_summary": CRM_AGENT_ROLES,
        "get_deal_summary": CRM_AGENT_ROLES,
        "get_client_details": CRM_AGENT_ROLES,
        "get_clients": CRM_AGENT_ROLES,
        "create_lead": CRM_AGENT_ROLES,
        "update_lead": CRM_AGENT_ROLES,
        "move_lead_stage": CRM_AGENT_ROLES,
        "create_deal": CRM_AGENT_ROLES,
        # Project tools
        "get_projects": PROJECT_AGENT_ROLES,
        "get_project_progress": PROJECT_AGENT_ROLES,
        "get_overdue_tasks": PROJECT_AGENT_ROLES,
        "get_team_workload": PROJECT_AGENT_ROLES,
        "get_daily_work_reports": PROJECT_AGENT_ROLES,
        "create_project": PROJECT_AGENT_ROLES,
        "create_task": PROJECT_AGENT_ROLES,
        "update_task": PROJECT_AGENT_ROLES,
        "assign_project_member": PROJECT_AGENT_ROLES,
        "update_milestone": PROJECT_AGENT_ROLES,
        # Finance tools
        "get_financial_summary": FINANCE_AGENT_ROLES,
        "get_invoices": FINANCE_AGENT_ROLES,
        "get_cash_flow_summary": FINANCE_AGENT_ROLES,
        "get_invoice_payments": FINANCE_AGENT_ROLES,
        "create_invoice_draft": FINANCE_AGENT_ROLES,
        "approve_invoice": FINANCE_AGENT_ROLES,
        "record_payment_receipt": FINANCE_AGENT_ROLES,
        # Support tools
        "get_support_tickets": SUPPORT_AGENT_ROLES,
        "create_support_ticket": SUPPORT_AGENT_ROLES,
        "update_ticket_status": SUPPORT_AGENT_ROLES,
        "get_sla_breach_report": SUPPORT_AGENT_ROLES,
        "escalate_ticket": SUPPORT_AGENT_ROLES,
        # Operations tools
        "get_purchase_requests": OPERATIONS_AGENT_ROLES,
        "get_inventory_summary": OPERATIONS_AGENT_ROLES,
        "get_vendors": OPERATIONS_AGENT_ROLES,
        "get_inventory_items": OPERATIONS_AGENT_ROLES,
        "create_purchase_request": OPERATIONS_AGENT_ROLES,
        "approve_purchase_request": OPERATIONS_AGENT_ROLES,
        "log_stock_movement": OPERATIONS_AGENT_ROLES,
        # Security tools
        "get_security_posture": SECURITY_AGENT_ROLES,
        "get_role_permissions": SECURITY_AGENT_ROLES,
        "get_audit_logs": SECURITY_AGENT_ROLES,
        "inspect_execution_trace": SECURITY_AGENT_ROLES,
        # Automation tools
        "get_scheduled_workflows": AUTOMATION_AGENT_ROLES,
        "trigger_automation_digest": AUTOMATION_AGENT_ROLES,
        # Orchestrator tools
        "dispatch_hr_agent": FOUNDER_ROLES,
        "dispatch_crm_agent": FOUNDER_ROLES,
        "dispatch_project_agent": FOUNDER_ROLES,
        "dispatch_finance_agent": FOUNDER_ROLES,
        "dispatch_support_agent": FOUNDER_ROLES,
        "dispatch_operations_agent": FOUNDER_ROLES,
        "dispatch_security_agent": FOUNDER_ROLES,
        "dispatch_automation_agent": FOUNDER_ROLES,
        "dispatch_venture_agent": FOUNDER_ROLES,
        "generate_executive_summary": FOUNDER_ROLES,
    }

    @classmethod
    def get_level(cls, tool_name: str) -> ExecutionLevel:
        if tool_name in cls.LEVEL_C_TOOLS:
            return ExecutionLevel.LEVEL_C
        if tool_name in cls.LEVEL_A_TOOLS:
            return ExecutionLevel.LEVEL_A
        if tool_name in cls.LEVEL_B_TOOLS:
            return ExecutionLevel.LEVEL_B
        return ExecutionLevel.LEVEL_B  # Fail-closed default for unclassified tools

    @classmethod
    def is_user_authorized_for_tool(cls, tool_name: str, user_roles: Iterable[str]) -> bool:
        role_set = set(user_roles)
        if role_set & FOUNDER_ROLES:
            return True
        required = cls.TOOL_REQUIRED_ROLES.get(tool_name)
        if not required:
            return False
        return bool(role_set & required)
