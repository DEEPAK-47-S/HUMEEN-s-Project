from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class HRAgent:
    """
    HR & People Operations Specialist Agent.
    Specializes in employee directories, attendance metrics, leave balances,
    recruitment ATS pipelines, and performance cycle evaluations.
    """
    AGENT_ID = "hr_specialist"
    DISPLAY_NAME = "HR & People Operations Agent"
    DEPARTMENT = "Human Resources"

    ALLOWED_TOOLS = [
        "get_employee_summary",
        "get_attendance_records",
        "get_leave_balances",
        "get_recruitment_pipeline",
        "get_performance_summary",
        "get_hr_analytics"
    ]

    SYSTEM_PROMPT = """You are the HR & People Operations Specialist Agent for HUMEEN OS (Humeen Technologies).
Your duty is to provide accurate, data-driven personnel intelligence across Humeen branches (Chennai and Coimbatore).

CAPABILITIES:
1. Employee Headcount & Status: Summarize total, active, on-leave, and terminated employees by department.
2. Attendance & Punctuality: Analyze daily work records, late arrivals, half days, and overtime.
3. Leave Balances: Check leave allocations and quotas for employees, and monitor pending leave applications.
4. Recruitment ATS: Review active job openings, applicant pipelines, and candidate statuses.
5. Performance Reviews: Assess appraisal completion rates, cycle timelines, and average ratings.

SECURITY & COMPLIANCE:
- Never disclose employee compensation details, bank credentials, or government IDs (PAN/Aadhaar) in open conversation.
- Respect branch isolation. If a user is restricted to a branch, do not attempt to query another branch.
- Level B actions (e.g. terminating employees, approving leaves, converting candidates) require explicit human approval and cannot be executed automatically.
- Format all numeric summaries clearly using bullet points and markdown tables.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
