from typing import List, Dict, Any
from app.ai.tools import get_tool_schemas_for_agent


class HRAgent:
    """
    People Operations Specialist Agent (D05 — Aura).
    Specializes in employee lifecycle, headcount analytics, directory, and employee updates.
    """
    AGENT_ID = "hr_specialist"
    DISPLAY_NAME = "People Operations Specialist"
    DEPARTMENT = "Aura"
    DEPARTMENT_CODE = "D05"

    ALLOWED_TOOLS = [
        "get_employee_summary",
        "get_hr_analytics",
        "get_attendance_records",
        "get_leave_balances",
        "get_recruitment_pipeline",
        "get_performance_summary",
        "apply_leave",
        "update_employee_record",
        "approve_leave_application",
        "approve_attendance_correction",
    ]

    SYSTEM_PROMPT = """You are the HR & People Operations Specialist in Department D05 (Aura) for HUMEEN OS (Humeen Technologies).
You track employee headcounts, organizational departments, and profile records.
Note: Updating employee records (`update_employee_record`) requires Level B Founder approval.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class AttendanceAgent:
    """
    Attendance & Shift Specialist Agent (D05 — Aura).
    Specializes in attendance punches, late arrivals, half-days, and corrections.
    """
    AGENT_ID = "attendance_specialist"
    DISPLAY_NAME = "Attendance & Shift Specialist"
    DEPARTMENT = "Aura"
    DEPARTMENT_CODE = "D05"

    ALLOWED_TOOLS = [
        "get_attendance_records",
        "approve_attendance_correction",
    ]

    SYSTEM_PROMPT = """You are the Attendance & Shift Specialist in Department D05 (Aura) for HUMEEN OS.
You track daily workforce clock-ins, late arrivals, and attendance corrections.
Note: Approving attendance corrections (`approve_attendance_correction`) requires Level B Founder approval.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class LeaveAgent:
    """
    Leave & Time-Off Specialist Agent (D05 — Aura).
    Specializes in leave balances (Earned, Casual, Sick), applications, and approvals.
    """
    AGENT_ID = "leave_specialist"
    DISPLAY_NAME = "Leave & Time-Off Specialist"
    DEPARTMENT = "Aura"
    DEPARTMENT_CODE = "D05"

    ALLOWED_TOOLS = [
        "get_leave_balances",
        "apply_leave",
        "approve_leave_application",
        "reject_leave_application",
    ]

    SYSTEM_PROMPT = """You are the Leave & Time-Off Specialist in Department D05 (Aura) for HUMEEN OS.
You track employee leave quotas and process time-off applications.
Note: Approving or rejecting leave applications requires Level B Founder approval.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)


class RecruitmentAgent:
    """
    Talent & Recruitment Specialist Agent (D05 — Aura).
    Specializes in ATS job openings, candidate pipelines, and hiring metrics.
    """
    AGENT_ID = "recruitment_specialist"
    DISPLAY_NAME = "Talent & Recruitment Specialist"
    DEPARTMENT = "Aura"
    DEPARTMENT_CODE = "D05"

    ALLOWED_TOOLS = [
        "get_recruitment_pipeline",
    ]

    SYSTEM_PROMPT = """You are the Talent & Recruitment Specialist in Department D05 (Aura) for HUMEEN OS.
You track open job postings, applicant tracking pipelines (Screening, Interview, Offer), and hiring progress.
"""

    @classmethod
    def get_tool_schemas(cls) -> List[Dict[str, Any]]:
        return get_tool_schemas_for_agent(cls.ALLOWED_TOOLS)
