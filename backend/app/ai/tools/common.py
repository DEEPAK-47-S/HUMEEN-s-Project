from typing import Optional, Iterable
from sqlalchemy import func
from app.ai.context import AIExecutionContext
from app.ai.guardrails import AIGuardrails


# Canonical ERP status definitions (matching SQLAlchemy models and service layers)
EMPLOYEE_ACTIVE_STATUSES = ("Active",)
EMPLOYEE_ON_LEAVE_STATUSES = ("On-Leave", "On Leave")
EMPLOYEE_TERMINATED_STATUSES = ("Terminated", "Resigned")

ATTENDANCE_PRESENT_STATUSES = ("Present",)
ATTENDANCE_HALF_DAY_STATUSES = ("Half-Day",)
ATTENDANCE_ABSENT_STATUSES = ("Absent",)
ATTENDANCE_LATE_STATUSES = ("Late",)
ATTENDANCE_LEAVE_STATUSES = ("On-Leave",)

LEAVE_PENDING_STATUSES = ("Pending",)

CANDIDATE_HIRED_STATUSES = ("Hired",)
CANDIDATE_SCREENING_STATUSES = ("Screening",)

REVIEW_COMPLETED_STATUSES = ("Completed", "Finalized")

DEAL_OPEN_STATUSES = ("Open",)
DEAL_WON_STATUSES = ("Won",)
DEAL_LOST_STATUSES = ("Lost",)

TASK_COMPLETED_STATUSES = ("Completed", "Approved")
TASK_IN_PROGRESS_STATUSES = ("In Progress", "Under Review", "Revision Required")
TASK_TODO_STATUSES = ("Not Started", "Assigned")
TASK_TERMINAL_STATUSES = ("Completed", "Approved", "Cancelled")


def eq_ci(column, value: str):
    """Case-insensitive SQL equality check for canonical statuses."""
    return func.lower(column) == value.lower()


def in_ci(column, values: Iterable[str]):
    """Case-insensitive SQL IN check against canonical status sets."""
    return func.lower(column).in_([v.lower() for v in values])


def not_in_ci(column, values: Iterable[str]):
    """Case-insensitive SQL NOT IN check against canonical status sets."""
    return ~func.lower(column).in_([v.lower() for v in values])


def resolve_branch_filter(context: AIExecutionContext, branch_id: Optional[str]) -> Optional[str]:
    """
    Enforce branch isolation rules consistently across all AI tools.
    - Non-founder users cannot access branches other than context.branch_scope.
    - Founders can query all branches (None) or filter to a requested branch_id.
    """
    if branch_id:
        AIGuardrails.validate_branch_access(context, branch_id)
        return branch_id
    if not context.is_founder:
        return context.branch_scope
    return None
