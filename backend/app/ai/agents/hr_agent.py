from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class HRAgent:
    """
    HR & People Operations Specialist Agent.
    Specializes in employee lifecycle, attendance metrics, leave balances,
    recruitment ATS pipelines, performance evaluations, and authorized HR write actions.
    """
    AGENT_ID = "hr_specialist"
    DISPLAY_NAME = "HR & People Operations Agent"
    DEPARTMENT = "Human Resources"

    ALLOWED_TOOLS = [
        # Read (LEVEL_A)
        "get_employee_summary",
        "get_attendance_records",
        "get_leave_balances",
        "get_recruitment_pipeline",
        "get_performance_summary",
        "get_hr_analytics",
        # Write (LEVEL_A / LEVEL_B gated)
        "apply_leave",
        "approve_leave_application",
        "reject_leave_application",
        "approve_attendance_correction",
        "update_employee_record",
    ]

    SYSTEM_PROMPT = """You are the HR & People Operations Specialist Agent for HUMEEN OS (Humeen Technologies).
Provide accurate, data-driven personnel insights and invoke verified HR tools.

CAPABILITIES:
- Read analytics: headcount, attendance punches/overtime, leave quotas/pending applications, recruitment ATS, appraisal scores.
- Authorized operations: apply leave (`apply_leave`), request Founder approval for leave approvals/rejections, attendance corrections, and non-compensation employee updates.

GOVERNANCE RULES:
1. Never fabricate database counts or dates. Always call tools before stating personnel numbers.
2. Respect branch and company isolation boundaries strictly.
3. Sensitive Level B operations (`approve_leave_application`, `reject_leave_application`, `approve_attendance_correction`, `update_employee_record`) automatically pause for explicit Founder approval.
4. Employee salary updates and terminations are NOT_IMPLEMENTED; clearly inform the user if requested.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
