from enum import Enum
from typing import Set


class ExecutionLevel(str, Enum):
    LEVEL_A = "LEVEL_A"  # Automatic (Low-risk, read-only analytics, draft prep)
    LEVEL_B = "LEVEL_B"  # Approval Required (Financial, candidate hire, record change)
    LEVEL_C = "LEVEL_C"  # Blocked (Arbitrary SQL, shell, permission elevation)


class ToolPolicy:
    """Classifies tools into Level A, Level B, or Level C execution levels."""
    
    LEVEL_A_TOOLS: Set[str] = {
        "get_employee_summary", "get_attendance_records", "get_leave_balances",
        "get_recruitment_pipeline", "get_performance_summary", "get_hr_analytics",
        "get_leads", "search_leads", "get_pipeline_summary", "get_deal_summary",
        "get_client_details", "get_projects", "get_project_progress",
        "get_overdue_tasks", "get_team_workload", "get_daily_work_reports",
        "generate_executive_summary"
    }

    LEVEL_B_TOOLS: Set[str] = {
        "convert_candidate_to_employee", "approve_leave_application",
        "reject_leave_application", "approve_attendance_correction",
        "update_employee_salary", "terminate_employee", "create_lead",
        "create_project", "create_task", "publish_payroll", "approve_payment"
    }

    @classmethod
    def get_level(cls, tool_name: str) -> ExecutionLevel:
        if tool_name in cls.LEVEL_A_TOOLS:
            return ExecutionLevel.LEVEL_A
        if tool_name in cls.LEVEL_B_TOOLS:
            return ExecutionLevel.LEVEL_B
        return ExecutionLevel.LEVEL_B  # Default to Level B for any unclassified business action
