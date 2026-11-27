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


class AgentRolePolicy:
    """Server-side RBAC mapping controlling which roles can invoke each AI agent."""
    AGENT_ALLOWED_ROLES: Dict[str, FrozenSet[str]] = {
        "founder_orchestrator": FOUNDER_ROLES,
        "hr_specialist": HR_AGENT_ROLES,
        "crm_specialist": CRM_AGENT_ROLES,
        "project_specialist": PROJECT_AGENT_ROLES,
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
        "get_client_details", "get_projects", "get_project_progress",
        "get_overdue_tasks", "get_team_workload", "get_daily_work_reports",
        # Orchestrator delegation & synthesis
        "dispatch_hr_agent", "dispatch_crm_agent", "dispatch_project_agent",
        "generate_executive_summary",
        # Low-risk operational write tools
        "apply_leave", "create_lead", "update_lead", "move_lead_stage",
        "create_task", "update_task", "assign_project_member", "update_milestone",
    }

    LEVEL_B_TOOLS: Set[str] = {
        # Implemented Level B write tools (require explicit Founder approval)
        "approve_leave_application",
        "reject_leave_application",
        "approve_attendance_correction",
        "update_employee_record",
        "create_deal",
        "create_project",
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
        # Orchestrator tools
        "dispatch_hr_agent": FOUNDER_ROLES,
        "dispatch_crm_agent": FOUNDER_ROLES,
        "dispatch_project_agent": FOUNDER_ROLES,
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
