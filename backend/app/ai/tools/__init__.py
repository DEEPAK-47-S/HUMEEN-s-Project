from typing import Dict, Any, Callable, List, Optional
from app.ai.context import AIExecutionContext
from app.ai.policies import ToolPolicy, ExecutionLevel
from app.ai.guardrails import AIGuardrails
from app.ai.exceptions import AIPermissionDeniedException, AIApprovalRequiredException

# Read Tools
from app.ai.tools.hr_tools import (
    get_employee_summary,
    get_attendance_records,
    get_leave_balances,
    get_recruitment_pipeline,
    get_performance_summary,
    get_hr_analytics,
)
from app.ai.tools.crm_tools import (
    get_leads,
    search_leads,
    get_pipeline_summary,
    get_deal_summary,
    get_client_details,
)
from app.ai.tools.project_tools import (
    get_projects,
    get_project_progress,
    get_overdue_tasks,
    get_team_workload,
    get_daily_work_reports,
)

# Write Tools (Phase 5)
from app.ai.tools.write_tools import (
    apply_leave,
    approve_leave_application,
    reject_leave_application,
    approve_attendance_correction,
    update_employee_record,
    create_lead,
    update_lead,
    move_lead_stage,
    create_deal,
    create_project,
    create_task,
    update_task,
    assign_project_member,
    update_milestone,
)

# Registry of executable backend tool functions (Read + Implemented Write)
TOOL_REGISTRY: Dict[str, Callable] = {
    # HR Read Tools
    "get_employee_summary": get_employee_summary,
    "get_attendance_records": get_attendance_records,
    "get_leave_balances": get_leave_balances,
    "get_recruitment_pipeline": get_recruitment_pipeline,
    "get_performance_summary": get_performance_summary,
    "get_hr_analytics": get_hr_analytics,
    # HR Write Tools
    "apply_leave": apply_leave,
    "approve_leave_application": approve_leave_application,
    "reject_leave_application": reject_leave_application,
    "approve_attendance_correction": approve_attendance_correction,
    "update_employee_record": update_employee_record,

    # CRM Read Tools
    "get_leads": get_leads,
    "search_leads": search_leads,
    "get_pipeline_summary": get_pipeline_summary,
    "get_deal_summary": get_deal_summary,
    "get_client_details": get_client_details,
    # CRM Write Tools
    "create_lead": create_lead,
    "update_lead": update_lead,
    "move_lead_stage": move_lead_stage,
    "create_deal": create_deal,

    # Project Read Tools
    "get_projects": get_projects,
    "get_project_progress": get_project_progress,
    "get_overdue_tasks": get_overdue_tasks,
    "get_team_workload": get_team_workload,
    "get_daily_work_reports": get_daily_work_reports,
    # Project Write Tools
    "create_project": create_project,
    "create_task": create_task,
    "update_task": update_task,
    "assign_project_member": assign_project_member,
    "update_milestone": update_milestone,
}

# Explicit allowlist of Level B write tools permitted after human approval
APPROVED_LEVEL_B_EXECUTORS: Dict[str, Callable] = {
    "approve_leave_application": approve_leave_application,
    "reject_leave_application": reject_leave_application,
    "approve_attendance_correction": approve_attendance_correction,
    "update_employee_record": update_employee_record,
    "create_deal": create_deal,
    "create_project": create_project,
}

# OpenAI Responses API Function Schemas (flat format: {"type": "function", "name": ..., "description": ..., "parameters": ...})
RESPONSES_TOOL_SCHEMAS: Dict[str, Dict[str, Any]] = {
    # ---------------- HR READ ----------------
    "get_employee_summary": {
        "type": "function",
        "name": "get_employee_summary",
        "description": "Get company- and branch-scoped employee headcount, status breakdown, and department counts.",
        "parameters": {
            "type": "object",
            "properties": {
                "branch_id": {"type": "string", "description": "Optional branch ID filter."}
            },
        },
    },
    "get_attendance_records": {
        "type": "function",
        "name": "get_attendance_records",
        "description": "Get attendance counts (present, late, half-day, absent) and overtime hours within optional date bounds.",
        "parameters": {
            "type": "object",
            "properties": {
                "date_from": {"type": "string", "description": "Start date YYYY-MM-DD."},
                "date_to": {"type": "string", "description": "End date YYYY-MM-DD."},
                "branch_id": {"type": "string", "description": "Optional branch ID filter."},
            },
        },
    },
    "get_leave_balances": {
        "type": "function",
        "name": "get_leave_balances",
        "description": "Get leave allocations, remaining balances, and pending leave application counts.",
        "parameters": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string", "description": "Optional employee ID."},
                "branch_id": {"type": "string", "description": "Optional branch ID."},
            },
        },
    },
    "get_recruitment_pipeline": {
        "type": "function",
        "name": "get_recruitment_pipeline",
        "description": "Get active job openings, applicant counts, and candidate counts scoped by company and branch.",
        "parameters": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "description": "Optional job status (Open, Closed, On Hold)."},
                "branch_id": {"type": "string", "description": "Optional branch ID."},
            },
        },
    },
    "get_performance_summary": {
        "type": "function",
        "name": "get_performance_summary",
        "description": "Get performance appraisal cycle progress, review completion counts, and average manager ratings.",
        "parameters": {
            "type": "object",
            "properties": {
                "cycle_id": {"type": "string", "description": "Optional performance cycle ID."},
                "branch_id": {"type": "string", "description": "Optional branch ID."},
            },
        },
    },
    "get_hr_analytics": {
        "type": "function",
        "name": "get_hr_analytics",
        "description": "Get executive HR briefing combining headcount, attendance, and recruitment vacancies.",
        "parameters": {
            "type": "object",
            "properties": {
                "branch_id": {"type": "string", "description": "Optional branch ID."}
            },
        },
    },

    # ---------------- HR WRITE ----------------
    "apply_leave": {
        "type": "function",
        "name": "apply_leave",
        "description": "Apply for employee leave via transactional leave service (CL, SL, EL, WFH, PERM, LOP).",
        "parameters": {
            "type": "object",
            "properties": {
                "leave_type_code": {"type": "string", "description": "Leave code e.g. CL, SL, EL, WFH."},
                "start_date": {"type": "string", "description": "Start date YYYY-MM-DD."},
                "end_date": {"type": "string", "description": "End date YYYY-MM-DD."},
                "reason": {"type": "string", "description": "Reason for leave."},
                "is_half_day": {"type": "boolean", "description": "Whether half-day leave."},
                "employee_id": {"type": "string", "description": "Optional target employee ID."},
            },
            "required": ["leave_type_code", "start_date", "end_date", "reason"],
        },
    },
    "approve_leave_application": {
        "type": "function",
        "name": "approve_leave_application",
        "description": "[LEVEL B - Requires Founder Approval] Approve a pending leave application ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "application_id": {"type": "string", "description": "LeaveApplication UUID."},
                "comments": {"type": "string", "description": "Approval comments."},
            },
            "required": ["application_id"],
        },
    },
    "reject_leave_application": {
        "type": "function",
        "name": "reject_leave_application",
        "description": "[LEVEL B - Requires Founder Approval] Reject a pending leave application ID.",
        "parameters": {
            "type": "object",
            "properties": {
                "application_id": {"type": "string", "description": "LeaveApplication UUID."},
                "reason": {"type": "string", "description": "Rejection reason."},
            },
            "required": ["application_id", "reason"],
        },
    },
    "approve_attendance_correction": {
        "type": "function",
        "name": "approve_attendance_correction",
        "description": "[LEVEL B - Requires Founder Approval] Approve or reject a pending attendance correction request.",
        "parameters": {
            "type": "object",
            "properties": {
                "correction_id": {"type": "string", "description": "AttendanceCorrection UUID."},
                "action": {"type": "string", "enum": ["Approved", "Rejected"]},
                "manager_comment": {"type": "string"},
            },
            "required": ["correction_id"],
        },
    },
    "update_employee_record": {
        "type": "function",
        "name": "update_employee_record",
        "description": "[LEVEL B - Requires Founder Approval] Update employee phone, department, designation, or non-termination status.",
        "parameters": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string"},
                "phone": {"type": "string"},
                "department_id": {"type": "string"},
                "designation_id": {"type": "string"},
                "status": {"type": "string", "enum": ["Active", "Probation", "On-Leave"]},
            },
            "required": ["employee_id"],
        },
    },

    # ---------------- CRM READ ----------------
    "get_leads": {
        "type": "function",
        "name": "get_leads",
        "description": "List active CRM leads with business name, contact info, estimated value, and priority.",
        "parameters": {
            "type": "object",
            "properties": {
                "stage_id": {"type": "string"},
                "status": {"type": "string"},
                "branch_id": {"type": "string"},
                "limit": {"type": "integer"},
            },
        },
    },
    "search_leads": {
        "type": "function",
        "name": "search_leads",
        "description": "Search CRM leads by business name, contact person, email, or phone.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "branch_id": {"type": "string"},
            },
            "required": ["query"],
        },
    },
    "get_pipeline_summary": {
        "type": "function",
        "name": "get_pipeline_summary",
        "description": "Get CRM 8-stage sales pipeline summary with lead counts and total INR value.",
        "parameters": {
            "type": "object",
            "properties": {
                "branch_id": {"type": "string"}
            },
        },
    },
    "get_deal_summary": {
        "type": "function",
        "name": "get_deal_summary",
        "description": "Get open, won, and lost deal counts and INR revenue values.",
        "parameters": {
            "type": "object",
            "properties": {
                "branch_id": {"type": "string"}
            },
        },
    },
    "get_client_details": {
        "type": "function",
        "name": "get_client_details",
        "description": "Get converted client details and lifetime deal values.",
        "parameters": {
            "type": "object",
            "properties": {
                "client_id": {"type": "string"},
                "branch_id": {"type": "string"},
            },
        },
    },

    # ---------------- CRM WRITE ----------------
    "create_lead": {
        "type": "function",
        "name": "create_lead",
        "description": "Create a new CRM lead in the company pipeline.",
        "parameters": {
            "type": "object",
            "properties": {
                "business_name": {"type": "string"},
                "contact_person": {"type": "string"},
                "email": {"type": "string"},
                "phone": {"type": "string"},
                "estimated_value": {"type": "number"},
                "priority": {"type": "string", "enum": ["Low", "Medium", "High", "Urgent"]},
                "industry": {"type": "string"},
                "branch_id": {"type": "string"},
            },
            "required": ["business_name", "contact_person"],
        },
    },
    "update_lead": {
        "type": "function",
        "name": "update_lead",
        "description": "Update contact details, estimated value, or priority of an existing lead.",
        "parameters": {
            "type": "object",
            "properties": {
                "lead_id": {"type": "string"},
                "contact_person": {"type": "string"},
                "email": {"type": "string"},
                "phone": {"type": "string"},
                "estimated_value": {"type": "number"},
                "priority": {"type": "string"},
                "requirements": {"type": "string"},
            },
            "required": ["lead_id"],
        },
    },
    "move_lead_stage": {
        "type": "function",
        "name": "move_lead_stage",
        "description": "Move a lead to another pipeline stage (e.g. Qualified, Proposal Sent, Negotiation).",
        "parameters": {
            "type": "object",
            "properties": {
                "lead_id": {"type": "string"},
                "stage_name_or_id": {"type": "string"},
                "notes": {"type": "string"},
            },
            "required": ["lead_id", "stage_name_or_id"],
        },
    },
    "create_deal": {
        "type": "function",
        "name": "create_deal",
        "description": "[LEVEL B - Requires Founder Approval] Create a commercial CRM deal.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "value": {"type": "number"},
                "branch_id": {"type": "string"},
                "lead_id": {"type": "string"},
                "client_id": {"type": "string"},
                "expected_close_date": {"type": "string", "description": "YYYY-MM-DD"},
            },
            "required": ["title", "value"],
        },
    },

    # ---------------- PROJECTS READ ----------------
    "get_projects": {
        "type": "function",
        "name": "get_projects",
        "description": "List engineering projects with status, progress, deadline, and budget.",
        "parameters": {
            "type": "object",
            "properties": {
                "status": {"type": "string"},
                "priority": {"type": "string"},
                "branch_id": {"type": "string"},
                "limit": {"type": "integer"},
            },
        },
    },
    "get_project_progress": {
        "type": "function",
        "name": "get_project_progress",
        "description": "Get detailed task completion counts and milestones for a project.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"}
            },
            "required": ["project_id"],
        },
    },
    "get_overdue_tasks": {
        "type": "function",
        "name": "get_overdue_tasks",
        "description": "List non-completed tasks past their due date.",
        "parameters": {
            "type": "object",
            "properties": {
                "branch_id": {"type": "string"}
            },
        },
    },
    "get_team_workload": {
        "type": "function",
        "name": "get_team_workload",
        "description": "Count active open tasks per engineer.",
        "parameters": {
            "type": "object",
            "properties": {
                "branch_id": {"type": "string"}
            },
        },
    },
    "get_daily_work_reports": {
        "type": "function",
        "name": "get_daily_work_reports",
        "description": "Get developer Daily Work Reports (DWR) including blockers and work hours.",
        "parameters": {
            "type": "object",
            "properties": {
                "report_date": {"type": "string", "description": "YYYY-MM-DD"},
                "branch_id": {"type": "string"},
            },
        },
    },

    # ---------------- PROJECTS WRITE ----------------
    "create_project": {
        "type": "function",
        "name": "create_project",
        "description": "[LEVEL B - Requires Founder Approval] Create a new engineering project with allocated budget.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "code": {"type": "string"},
                "description": {"type": "string"},
                "priority": {"type": "string"},
                "budget": {"type": "number"},
                "branch_id": {"type": "string"},
                "start_date": {"type": "string"},
                "deadline": {"type": "string"},
            },
            "required": ["name"],
        },
    },
    "create_task": {
        "type": "function",
        "name": "create_task",
        "description": "Create a task under an existing project.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "title": {"type": "string"},
                "description": {"type": "string"},
                "priority": {"type": "string"},
                "assigned_to_employee_id": {"type": "string"},
                "due_date": {"type": "string"},
                "estimated_hours": {"type": "number"},
            },
            "required": ["project_id", "title"],
        },
    },
    "update_task": {
        "type": "function",
        "name": "update_task",
        "description": "Update task status, priority, assignee, or completion percentage.",
        "parameters": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "status": {"type": "string"},
                "priority": {"type": "string"},
                "assigned_to_employee_id": {"type": "string"},
                "completion_pct": {"type": "integer"},
            },
            "required": ["task_id"],
        },
    },
    "assign_project_member": {
        "type": "function",
        "name": "assign_project_member",
        "description": "Assign an employee to a project with a role.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "employee_id": {"type": "string"},
                "role": {"type": "string"},
            },
            "required": ["project_id", "employee_id"],
        },
    },
    "update_milestone": {
        "type": "function",
        "name": "update_milestone",
        "description": "Update a project milestone status, title, or due date.",
        "parameters": {
            "type": "object",
            "properties": {
                "milestone_id": {"type": "string"},
                "status": {"type": "string", "enum": ["Pending", "Completed"]},
                "due_date": {"type": "string"},
                "title": {"type": "string"},
            },
            "required": ["milestone_id"],
        },
    },
}


def get_tool_schemas_for_agent(allowed_tools: List[str]) -> List[Dict[str, Any]]:
    """Returns OpenAI Responses API tool schemas for an agent's allowed tool list."""
    schemas = []
    for tool_name in allowed_tools:
        if tool_name in RESPONSES_TOOL_SCHEMAS:
            schemas.append(RESPONSES_TOOL_SCHEMAS[tool_name])
    return schemas


def execute_tool(
    tool_name: str,
    args: Dict[str, Any],
    context: AIExecutionContext,
    allowed_tools: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Executes a registered tool securely within the verified AIExecutionContext.
    Enforces:
    1. Registry allowlist check
    2. Agent tool allowlist + caller RBAC validation
    3. Level C absolute block
    4. Level B block unless context.allow_approved_level_b is explicitly True (set only by ApprovalService)
    """
    level = ToolPolicy.get_level(tool_name)
    if level == ExecutionLevel.LEVEL_C:
        raise AIPermissionDeniedException(f"Tool '{tool_name}' is classified as LEVEL_C (Forbidden).")

    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"Tool '{tool_name}' is NOT_IMPLEMENTED in TOOL_REGISTRY.")

    if allowed_tools is not None:
        AIGuardrails.validate_tool_access(context, tool_name, allowed_tools)
    elif not context.is_founder and not context.allow_approved_level_b and not ToolPolicy.is_user_authorized_for_tool(tool_name, context.user_roles):
        raise AIPermissionDeniedException(f"Caller is not authorized for tool '{tool_name}'.")

    if level == ExecutionLevel.LEVEL_B and not context.allow_approved_level_b:
        raise AIApprovalRequiredException(
            tool_name=tool_name,
            approval_id="PENDING_CREATION",
            message=f"Tool '{tool_name}' is LEVEL_B and requires explicit Founder approval prior to execution.",
        )

    tool_func = TOOL_REGISTRY[tool_name]
    return tool_func(context=context, **(args or {}))
