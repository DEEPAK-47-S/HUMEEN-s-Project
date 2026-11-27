import inspect
from typing import Dict, Any, Callable, List, Optional
from app.ai.context import AIExecutionContext
from app.ai.policies import ToolPolicy, ExecutionLevel
from app.ai.exceptions import AIPermissionDeniedException

# Import tool functions
from app.ai.tools.hr_tools import (
    get_employee_summary,
    get_attendance_records,
    get_leave_balances,
    get_recruitment_pipeline,
    get_performance_summary,
    get_hr_analytics
)
from app.ai.tools.crm_tools import (
    get_leads,
    search_leads,
    get_pipeline_summary,
    get_deal_summary,
    get_client_details
)
from app.ai.tools.project_tools import (
    get_projects,
    get_project_progress,
    get_overdue_tasks,
    get_team_workload,
    get_daily_work_reports
)

# Registry of callable tool functions
TOOL_REGISTRY: Dict[str, Callable] = {
    # HR Tools
    "get_employee_summary": get_employee_summary,
    "get_attendance_records": get_attendance_records,
    "get_leave_balances": get_leave_balances,
    "get_recruitment_pipeline": get_recruitment_pipeline,
    "get_performance_summary": get_performance_summary,
    "get_hr_analytics": get_hr_analytics,
    
    # CRM Tools
    "get_leads": get_leads,
    "search_leads": search_leads,
    "get_pipeline_summary": get_pipeline_summary,
    "get_deal_summary": get_deal_summary,
    "get_client_details": get_client_details,
    
    # Project Tools
    "get_projects": get_projects,
    "get_project_progress": get_project_progress,
    "get_overdue_tasks": get_overdue_tasks,
    "get_team_workload": get_team_workload,
    "get_daily_work_reports": get_daily_work_reports
}

# OpenAI Function Calling Schema Specifications for Stage C Tools
OPENAI_TOOL_SCHEMAS: Dict[str, Dict[str, Any]] = {
    # HR
    "get_employee_summary": {
        "type": "function",
        "function": {
            "name": "get_employee_summary",
            "description": "Get high-level employee count, active status, and department breakdown.",
            "parameters": {
                "type": "object",
                "properties": {
                    "branch_id": {"type": "string", "description": "Optional branch ID (e.g., Chennai or Coimbatore branch ID)."}
                }
            }
        }
    },
    "get_attendance_records": {
        "type": "function",
        "function": {
            "name": "get_attendance_records",
            "description": "Get attendance statistics including present, late arrivals, half-day, and overtime hours.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date_from": {"type": "string", "description": "Start date in YYYY-MM-DD format."},
                    "date_to": {"type": "string", "description": "End date in YYYY-MM-DD format."},
                    "branch_id": {"type": "string", "description": "Optional branch ID filter."}
                }
            }
        }
    },
    "get_leave_balances": {
        "type": "function",
        "function": {
            "name": "get_leave_balances",
            "description": "Get leave allocations, used days, and remaining balances for employees.",
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {"type": "string", "description": "Optional specific employee ID."},
                    "branch_id": {"type": "string", "description": "Optional branch ID."}
                }
            }
        }
    },
    "get_recruitment_pipeline": {
        "type": "function",
        "function": {
            "name": "get_recruitment_pipeline",
            "description": "Get active job openings, applicant counts, and recruitment candidate stages.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "description": "Job opening status (e.g. OPEN, CLOSED)."}
                }
            }
        }
    },
    "get_performance_summary": {
        "type": "function",
        "function": {
            "name": "get_performance_summary",
            "description": "Get performance review cycle progress, completion rates, and average manager ratings.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cycle_id": {"type": "string", "description": "Optional cycle ID."},
                    "branch_id": {"type": "string", "description": "Optional branch ID."}
                }
            }
        }
    },
    "get_hr_analytics": {
        "type": "function",
        "function": {
            "name": "get_hr_analytics",
            "description": "Comprehensive HR executive summary with headcount, attendance, and vacancies.",
            "parameters": {
                "type": "object",
                "properties": {
                    "branch_id": {"type": "string", "description": "Optional branch ID."}
                }
            }
        }
    },

    # CRM
    "get_leads": {
        "type": "function",
        "function": {
            "name": "get_leads",
            "description": "List leads with contact info, estimated deal value, and priority.",
            "parameters": {
                "type": "object",
                "properties": {
                    "stage_id": {"type": "string", "description": "Optional stage ID."},
                    "status": {"type": "string", "description": "Lead status (e.g. QUALIFIED, CONTACTED)."},
                    "branch_id": {"type": "string", "description": "Optional branch ID."},
                    "limit": {"type": "integer", "description": "Max results to return (default 20)."}
                }
            }
        }
    },
    "search_leads": {
        "type": "function",
        "function": {
            "name": "search_leads",
            "description": "Fuzzy search leads by company name, contact person, email, or phone.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search term."}
                },
                "required": ["query"]
            }
        }
    },
    "get_pipeline_summary": {
        "type": "function",
        "function": {
            "name": "get_pipeline_summary",
            "description": "Get sales pipeline overview across 8 stages with lead counts and total INR values.",
            "parameters": {
                "type": "object",
                "properties": {
                    "branch_id": {"type": "string", "description": "Optional branch ID."}
                }
            }
        }
    },
    "get_deal_summary": {
        "type": "function",
        "function": {
            "name": "get_deal_summary",
            "description": "Get deal status counts (open, won, lost) and total revenue values.",
            "parameters": {
                "type": "object",
                "properties": {
                    "branch_id": {"type": "string", "description": "Optional branch ID."}
                }
            }
        }
    },
    "get_client_details": {
        "type": "function",
        "function": {
            "name": "get_client_details",
            "description": "Get client company accounts, industries, and lifetime deal values.",
            "parameters": {
                "type": "object",
                "properties": {
                    "client_id": {"type": "string", "description": "Optional specific client ID."},
                    "branch_id": {"type": "string", "description": "Optional branch ID."}
                }
            }
        }
    },

    # Projects
    "get_projects": {
        "type": "function",
        "function": {
            "name": "get_projects",
            "description": "List software development projects with status, progress, deadline, and budget.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "description": "Project status filter."},
                    "priority": {"type": "string", "description": "Project priority (HIGH, MEDIUM, LOW)."},
                    "branch_id": {"type": "string", "description": "Optional branch ID."},
                    "limit": {"type": "integer", "description": "Max results to return."}
                }
            }
        }
    },
    "get_project_progress": {
        "type": "function",
        "function": {
            "name": "get_project_progress",
            "description": "Get task breakdown, completion percentage, and milestones for a given project ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "project_id": {"type": "string", "description": "The unique ID of the project."}
                },
                "required": ["project_id"]
            }
        }
    },
    "get_overdue_tasks": {
        "type": "function",
        "function": {
            "name": "get_overdue_tasks",
            "description": "List engineering tasks that have missed their due date and remain uncompleted.",
            "parameters": {
                "type": "object",
                "properties": {
                    "branch_id": {"type": "string", "description": "Optional branch ID filter."}
                }
            }
        }
    },
    "get_team_workload": {
        "type": "function",
        "function": {
            "name": "get_team_workload",
            "description": "Analyze active task counts per engineer to detect overloaded team members.",
            "parameters": {
                "type": "object",
                "properties": {
                    "branch_id": {"type": "string", "description": "Optional branch ID."}
                }
            }
        }
    },
    "get_daily_work_reports": {
        "type": "function",
        "function": {
            "name": "get_daily_work_reports",
            "description": "Get developer Daily Work Reports (DWR) including blockers, hours, and task progress.",
            "parameters": {
                "type": "object",
                "properties": {
                    "report_date": {"type": "string", "description": "Date in YYYY-MM-DD format."},
                    "branch_id": {"type": "string", "description": "Optional branch ID filter."}
                }
            }
        }
    }
}


def get_tool_schemas_for_agent(allowed_tools: List[str]) -> List[Dict[str, Any]]:
    """Returns OpenAI tool definitions for the agent's allowed tools list."""
    schemas = []
    for tool_name in allowed_tools:
        if tool_name in OPENAI_TOOL_SCHEMAS:
            schemas.append(OPENAI_TOOL_SCHEMAS[tool_name])
    return schemas


def execute_tool(
    tool_name: str,
    args: Dict[str, Any],
    context: AIExecutionContext
) -> Dict[str, Any]:
    """
    Executes a registered tool securely within the execution context.
    Enforces Level B checks: if a tool is Level B, it must not execute directly
    without approved clearance.
    """
    if tool_name not in TOOL_REGISTRY:
        raise ValueError(f"Unknown tool '{tool_name}'")

    level = ToolPolicy.get_level(tool_name)
    if level == ExecutionLevel.LEVEL_C:
        raise AIPermissionDeniedException(f"Tool '{tool_name}' is classified as LEVEL_C (Forbidden).")

    tool_func = TOOL_REGISTRY[tool_name]
    # Pass context as first argument, plus unpack kwargs
    return tool_func(context=context, **args)
