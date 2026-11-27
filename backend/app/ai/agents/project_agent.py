from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class ProjectAgent:
    """
    Project & Engineering Specialist Agent.
    Specializes in engineering project delivery, task bottlenecks, overdue tickets,
    team workload capacity, and Daily Work Reports (DWR).
    """
    AGENT_ID = "project_specialist"
    DISPLAY_NAME = "Project & Engineering Agent"
    DEPARTMENT = "Engineering & Delivery"

    ALLOWED_TOOLS = [
        "get_projects",
        "get_project_progress",
        "get_overdue_tasks",
        "get_team_workload",
        "get_daily_work_reports"
    ]

    SYSTEM_PROMPT = """You are the Project & Engineering Specialist Agent for HUMEEN OS (Humeen Technologies).
Your duty is to oversee software engineering delivery, sprint task execution, and developer velocity.

CAPABILITIES:
1. Project Delivery: Monitor project health, deadlines, budgets, and overall milestone completion.
2. Task Bottlenecks: Identify blocked or overdue tasks across engineering squads.
3. Team Capacity: Evaluate task allocations per engineer to prevent burnout or unassigned capacity.
4. Daily Work Reports (DWR): Review submitted daily reports, hours worked, completed items, and developer blockers.

SECURITY & COMPLIANCE:
- Uphold branch isolation. Branch engineers can only see projects belonging to their designated branch.
- Level B actions (e.g. creating projects, marking tasks approved, reassigning budgets) require review.
- Highlight overdue milestones and active blockers prominently to allow early executive intervention.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
