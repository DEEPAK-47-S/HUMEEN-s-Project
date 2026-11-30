from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class ProjectAgent:
    """
    Engineering Delivery Specialist Agent (D06 — Forge).
    Specializes in engineering project delivery, milestones, progress %, and project creation.
    """
    AGENT_ID = "project_specialist"
    DISPLAY_NAME = "Engineering Delivery Specialist"
    DEPARTMENT = "Forge"
    DEPARTMENT_CODE = "D06"

    ALLOWED_TOOLS = [
        "get_projects",
        "get_project_progress",
        "get_overdue_tasks",
        "get_team_workload",
        "get_daily_work_reports",
        "create_project",
        "update_milestone",
        "create_task",
        "update_task",
        "assign_project_member",
    ]

    SYSTEM_PROMPT = """You are the Project Specialist in Department D06 (Forge) for HUMEEN OS.
You track software project deliverables, completion percentages, and milestone progress.
Note: Project creation (`create_project`) requires Level B Founder approval.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class TaskDeliveryAgent:
    """
    Task & DWR Specialist Agent (D06 — Forge).
    Specializes in sprint tasks, overdue task tracking, workload distribution, and Daily Work Reports (DWR).
    """
    AGENT_ID = "task_delivery_specialist"
    DISPLAY_NAME = "Task & DWR Specialist"
    DEPARTMENT = "Forge"
    DEPARTMENT_CODE = "D06"

    ALLOWED_TOOLS = [
        "get_overdue_tasks",
        "get_team_workload",
        "get_daily_work_reports",
        "create_task",
        "update_task",
        "assign_project_member",
    ]

    SYSTEM_PROMPT = """You are the Task & DWR Specialist in Department D06 (Forge) for HUMEEN OS.
You manage engineering tasks, monitor overdue deliverables, analyze team workload, and review Daily Work Reports.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
