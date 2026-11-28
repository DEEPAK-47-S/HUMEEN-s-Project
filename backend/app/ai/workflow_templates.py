"""
HUMEEN OS — Stage F: Pre-built Company Workflow Templates
Practical end-to-end workflows using existing ERP services and tools.
"""
import json
import logging
from typing import List
from sqlalchemy.orm import Session

from app.ai.workflow_engine import WorkflowEngine

logger = logging.getLogger("humeen.workflow_templates")


def seed_company_workflows(db: Session, company_id: str, user_id: str) -> List[str]:
    """
    Seed a company with the standard set of autonomous workflow templates.
    Returns a list of created workflow IDs.
    All workflows are created in DRAFT status and must be explicitly activated.
    """
    created_ids = []

    # -----------------------------------------------------------------------
    # 1. New Lead Processing
    # -----------------------------------------------------------------------
    wf1 = WorkflowEngine.create_workflow(
        db=db,
        company_id=company_id,
        user_id=user_id,
        name="New Lead Processing",
        description=(
            "Automated new lead intake: search existing leads, create lead, "
            "move to qualification stage, and create follow-up task."
        ),
        trigger_type="MANUAL",
        category="CRM",
        priority="HIGH",
        max_run_duration_seconds=600,
    )

    s1_1 = WorkflowEngine.add_step(
        db=db, workflow_id=wf1.id, step_order=1,
        name="Search Existing Leads",
        agent_id="crm_specialist",
        tool_name="search_leads",
        params_template={"query": "{{lead_name}}"},
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s1_2 = WorkflowEngine.add_step(
        db=db, workflow_id=wf1.id, step_order=2,
        name="Create New Lead",
        agent_id="crm_specialist",
        tool_name="create_lead",
        params_template={
            "name": "{{lead_name}}",
            "email": "{{lead_email}}",
            "source": "{{lead_source}}",
            "phone": "{{lead_phone}}",
        },
        depends_on=[s1_1.id],
        execution_level="LEVEL_A",
    )
    WorkflowEngine.add_step(
        db=db, workflow_id=wf1.id, step_order=3,
        name="Create Follow-up Task",
        agent_id="project_specialist",
        tool_name="create_task",
        params_template={
            "project_id": "{{follow_up_project_id}}",
            "title": "Follow up: {{lead_name}}",
            "priority": "High",
        },
        depends_on=[s1_2.id],
        execution_level="LEVEL_A",
    )
    created_ids.append(wf1.id)

    # -----------------------------------------------------------------------
    # 2. Lead Follow-up Monitoring
    # -----------------------------------------------------------------------
    wf2 = WorkflowEngine.create_workflow(
        db=db,
        company_id=company_id,
        user_id=user_id,
        name="Lead Follow-up Monitoring",
        description="Identify overdue leads and create reminder tasks for the responsible team.",
        trigger_type="SCHEDULED",
        trigger_config={"cron": "0 9 * * *"},  # Daily at 9 AM
        category="CRM",
        priority="MEDIUM",
    )

    s2_1 = WorkflowEngine.add_step(
        db=db, workflow_id=wf2.id, step_order=1,
        name="Get All Leads",
        agent_id="crm_specialist",
        tool_name="get_leads",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s2_2 = WorkflowEngine.add_step(
        db=db, workflow_id=wf2.id, step_order=2,
        name="Get Pipeline Summary",
        agent_id="crm_specialist",
        tool_name="get_pipeline_summary",
        depends_on=[s2_1.id],
        execution_level="LEVEL_A",
    )
    WorkflowEngine.add_step(
        db=db, workflow_id=wf2.id, step_order=3,
        name="Compile Follow-up Report",
        agent_id="founder_orchestrator",
        tool_name="aggregate_results",
        depends_on=[s2_1.id, s2_2.id],
        execution_level="LEVEL_A",
    )
    created_ids.append(wf2.id)

    # -----------------------------------------------------------------------
    # 3. Project Deadline Monitoring
    # -----------------------------------------------------------------------
    wf3 = WorkflowEngine.create_workflow(
        db=db,
        company_id=company_id,
        user_id=user_id,
        name="Project Deadline Monitoring",
        description="Monitor overdue tasks and approaching deadlines, compile status report.",
        trigger_type="SCHEDULED",
        trigger_config={"cron": "0 8 * * 1-5"},  # Weekdays at 8 AM
        category="PROJECTS",
        priority="HIGH",
    )

    s3_1 = WorkflowEngine.add_step(
        db=db, workflow_id=wf3.id, step_order=1,
        name="Get Overdue Tasks",
        agent_id="project_specialist",
        tool_name="get_overdue_tasks",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s3_2 = WorkflowEngine.add_step(
        db=db, workflow_id=wf3.id, step_order=2,
        name="Get Project Progress",
        agent_id="project_specialist",
        tool_name="get_projects",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s3_3 = WorkflowEngine.add_step(
        db=db, workflow_id=wf3.id, step_order=3,
        name="Get Team Workload",
        agent_id="project_specialist",
        tool_name="get_team_workload",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    WorkflowEngine.add_step(
        db=db, workflow_id=wf3.id, step_order=4,
        name="Compile Deadline Report",
        agent_id="founder_orchestrator",
        tool_name="compile_report",
        depends_on=[s3_1.id, s3_2.id, s3_3.id],
        execution_level="LEVEL_A",
    )
    created_ids.append(wf3.id)

    # -----------------------------------------------------------------------
    # 4. HR Operations Digest
    # -----------------------------------------------------------------------
    wf4 = WorkflowEngine.create_workflow(
        db=db,
        company_id=company_id,
        user_id=user_id,
        name="HR Operations Digest",
        description="Daily HR summary: leave balances, attendance, employee headcount.",
        trigger_type="SCHEDULED",
        trigger_config={"cron": "30 8 * * 1-5"},  # Weekdays at 8:30 AM
        category="HR",
        priority="MEDIUM",
    )

    s4_1 = WorkflowEngine.add_step(
        db=db, workflow_id=wf4.id, step_order=1,
        name="Get Leave Balances",
        agent_id="hr_specialist",
        tool_name="get_leave_balances",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s4_2 = WorkflowEngine.add_step(
        db=db, workflow_id=wf4.id, step_order=2,
        name="Get Attendance Records",
        agent_id="hr_specialist",
        tool_name="get_attendance_records",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s4_3 = WorkflowEngine.add_step(
        db=db, workflow_id=wf4.id, step_order=3,
        name="Get Employee Summary",
        agent_id="hr_specialist",
        tool_name="get_employee_summary",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    WorkflowEngine.add_step(
        db=db, workflow_id=wf4.id, step_order=4,
        name="Compile HR Digest",
        agent_id="founder_orchestrator",
        tool_name="aggregate_results",
        depends_on=[s4_1.id, s4_2.id, s4_3.id],
        execution_level="LEVEL_A",
    )
    created_ids.append(wf4.id)

    # -----------------------------------------------------------------------
    # 5. Daily Founder Report
    # -----------------------------------------------------------------------
    wf5 = WorkflowEngine.create_workflow(
        db=db,
        company_id=company_id,
        user_id=user_id,
        name="Daily Founder Report",
        description=(
            "Executive daily summary: CRM pipeline, overdue tasks, leave balances, "
            "attendance, and HR analytics."
        ),
        trigger_type="SCHEDULED",
        trigger_config={"cron": "0 9 * * 1-5"},
        category="OPERATIONS",
        priority="HIGH",
    )

    s5_1 = WorkflowEngine.add_step(
        db=db, workflow_id=wf5.id, step_order=1,
        name="CRM Pipeline Summary",
        agent_id="crm_specialist",
        tool_name="get_pipeline_summary",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s5_2 = WorkflowEngine.add_step(
        db=db, workflow_id=wf5.id, step_order=2,
        name="Overdue Tasks",
        agent_id="project_specialist",
        tool_name="get_overdue_tasks",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s5_3 = WorkflowEngine.add_step(
        db=db, workflow_id=wf5.id, step_order=3,
        name="Leave Balances",
        agent_id="hr_specialist",
        tool_name="get_leave_balances",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s5_4 = WorkflowEngine.add_step(
        db=db, workflow_id=wf5.id, step_order=4,
        name="Attendance Records",
        agent_id="hr_specialist",
        tool_name="get_attendance_records",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    s5_5 = WorkflowEngine.add_step(
        db=db, workflow_id=wf5.id, step_order=5,
        name="HR Analytics",
        agent_id="hr_specialist",
        tool_name="get_hr_analytics",
        execution_level="LEVEL_A",
        is_parallel_safe=True,
    )
    WorkflowEngine.add_step(
        db=db, workflow_id=wf5.id, step_order=6,
        name="Compile Founder Report",
        agent_id="founder_orchestrator",
        tool_name="compile_report",
        depends_on=[s5_1.id, s5_2.id, s5_3.id, s5_4.id, s5_5.id],
        execution_level="LEVEL_A",
    )
    created_ids.append(wf5.id)

    # -----------------------------------------------------------------------
    # 6. Customer Support Workflow
    # -----------------------------------------------------------------------
    wf6 = WorkflowEngine.create_workflow(
        db=db,
        company_id=company_id,
        user_id=user_id,
        name="Customer Support Ticket Processing",
        description="Register support request as project task, assign to department, track resolution.",
        trigger_type="MANUAL",
        category="SUPPORT",
        priority="HIGH",
        max_run_duration_seconds=600,
    )

    s6_1 = WorkflowEngine.add_step(
        db=db, workflow_id=wf6.id, step_order=1,
        name="Create Support Task",
        agent_id="project_specialist",
        tool_name="create_task",
        params_template={
            "project_id": "{{support_project_id}}",
            "title": "Support: {{ticket_subject}}",
            "description": "{{ticket_description}}",
            "priority": "{{ticket_priority}}",
        },
        execution_level="LEVEL_A",
    )
    s6_2 = WorkflowEngine.add_step(
        db=db, workflow_id=wf6.id, step_order=2,
        name="Assign to Department",
        agent_id="project_specialist",
        tool_name="update_task",
        params_template={
            "task_id": "{{task_id}}",
            "assigned_to_employee_id": "{{assignee_id}}",
            "status": "Assigned",
        },
        depends_on=[s6_1.id],
        execution_level="LEVEL_A",
    )
    WorkflowEngine.add_step(
        db=db, workflow_id=wf6.id, step_order=3,
        name="Log Support Tracking",
        agent_id="founder_orchestrator",
        tool_name="aggregate_results",
        depends_on=[s6_1.id, s6_2.id],
        execution_level="LEVEL_A",
    )
    created_ids.append(wf6.id)

    logger.info(f"Seeded {len(created_ids)} workflow templates for company {company_id}")
    return created_ids
