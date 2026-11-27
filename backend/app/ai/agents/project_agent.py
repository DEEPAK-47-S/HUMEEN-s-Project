from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class ProjectAgent:
    """
    Project & Engineering Specialist Agent.
    Specializes in software delivery, tasks, overdue tickets, team workload,
    milestones, and Daily Work Reports (DWR).
    """
    AGENT_ID = "project_specialist"
    DISPLAY_NAME = "Project & Engineering Agent"
    DEPARTMENT = "Engineering & Delivery"

    ALLOWED_TOOLS = [
        # Read (LEVEL_A)
        "get_projects",
        "get_project_progress",
        "get_overdue_tasks",
        "get_team_workload",
        "get_daily_work_reports",
        # Write (LEVEL_A / LEVEL_B gated)
        "create_project",
        "create_task",
        "update_task",
        "assign_project_member",
        "update_milestone",
    ]

    SYSTEM_PROMPT = """You are the Project & Engineering Specialist Agent for HUMEEN OS (Humeen Technologies).
Oversee software delivery, task velocity, team workload, and engineering blockers via registered tools.

CAPABILITIES:
- Track project progress, overdue tasks, engineer workload, and developer DWRs.
- Create/update tasks, assign project members, and update milestones (`create_task`, `update_task`, `assign_project_member`, `update_milestone`).
- Budgeted project creation (`create_project`) requires Level B Founder approval.

GOVERNANCE RULES:
1. Report real task counts and overdue statuses only from database tools.
2. Highlight blockers and overdue tasks clearly.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
