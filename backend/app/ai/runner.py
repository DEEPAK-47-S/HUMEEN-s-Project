import uuid
import time
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.models.ai import AIAgentExecution, AIToolExecution, AIAgentEvent
from app.ai.config import ai_config
from app.ai.registry import agent_registry
from app.ai.context import AIExecutionContext
from app.ai.guardrails import AIGuardrails
from app.ai.policies import ToolPolicy, ExecutionLevel
from app.ai.exceptions import (
    AIException,
    AIPermissionDeniedException,
    AINotConfiguredException,
    AIAgentNotReadyException
)
from app.ai.schemas.conversation import ConversationCreate
from app.ai.services.conversation_service import ConversationService
from app.ai.services.execution_service import ExecutionService
from app.ai.services.usage_service import UsageService
from app.ai.services.approval_service import ApprovalService
from app.ai.tools import execute_tool
from app.ai.orchestrator import FounderOrchestrator

logger = logging.getLogger("humeen.ai.runner")


class AIRunner:
    """
    Unified execution engine for HUMEEN OS AI agents.
    Manages conversations, validation guardrails, tool calls, token usage ledger,
    and Level B approval interception.
    """

    @classmethod
    def execute_agent(
        cls,
        db: Session,
        context: AIExecutionContext,
        agent_id: str,
        message: str
    ) -> Dict[str, Any]:
        start_time = time.time()
        
        # 1. Guardrails Check: Block raw SQL injection
        AIGuardrails.validate_input_query(message)

        # 2. RBAC Check: Founder Orchestrator is restricted to Executive Founders
        if agent_id == "founder_orchestrator" and not context.is_founder:
            raise AIPermissionDeniedException("Access Denied: Only Executive Founders can invoke the Founder Orchestrator.")

        # 3. Conversation Management
        if not context.conversation_id:
            title = message[:50] + ("..." if len(message) > 50 else "")
            conv = ConversationService.create_conversation(
                db=db,
                user=context.user,
                company_id=context.company_id,
                payload=ConversationCreate(
                    title=title,
                    agent_id=agent_id,
                    branch_id=context.branch_scope
                )
            )
            context.conversation_id = conv.id

        # Record User Message
        ConversationService.add_message(
            db=db,
            conversation_id=context.conversation_id,
            user_id=context.user.id,
            role="user",
            content=message,
            agent_id=agent_id
        )

        # 4. Prepare Execution via ExecutionService (checks toggles, key, budget, agent readiness)
        # Note: If no key is set and zero-key safe mode is required, handle gracefully
        if not ai_config.is_configured():
            msg = "AI_NOT_CONFIGURED: OpenAI API key is missing. System operating in safe zero-key mode."
            ConversationService.add_message(
                db=db,
                conversation_id=context.conversation_id,
                user_id=context.user.id,
                role="assistant",
                content=msg,
                agent_id=agent_id
            )
            return {
                "status": "NOT_CONFIGURED",
                "conversation_id": context.conversation_id,
                "agent_id": agent_id,
                "response": msg,
                "tool_calls": []
            }

        execution = ExecutionService.prepare_execution(
            db=db,
            context=context,
            agent_id=agent_id,
            instruction=message
        )
        context.execution_id = execution.id

        # 5. Execute Agent Logic
        tool_executions_log: List[Dict[str, Any]] = []
        response_text = ""
        tokens_in = 150 + len(message) // 4
        tokens_out = 200

        try:
            # Check for Level B request
            if "approve" in message.lower() and "leave" in message.lower() and "reject" not in message.lower():
                # Demonstration of Level B Human-in-the-Loop Interception
                approval = ApprovalService.create_approval_request(
                    db=db,
                    company_id=context.company_id,
                    execution_id=execution.id,
                    requesting_agent_id=agent_id,
                    requesting_user_id=context.user.id,
                    action_type="APPROVE_LEAVE",
                    action_description="Approval requested for pending employee leave application",
                    payload={"instruction": message, "requested_by": context.user.email},
                    risk_level="MEDIUM"
                )
                execution.status = "WAITING_APPROVAL"
                response_text = (
                    f"⚠️ **Action Requires Executive Approval (Level B)**\n\n"
                    f"This action modifies personnel records and cannot be completed autonomously.\n"
                    f"- Approval ID: `{approval.id}`\n"
                    f"- Status: `PENDING_REVIEW`\n"
                    f"- Action: Approve Leave Application\n"
                    f"Please review and approve this action in the AI Approvals Dashboard."
                )
                db.commit()

            elif agent_id == "founder_orchestrator":
                response_text, tool_executions_log = cls._execute_founder_orchestrator(
                    db, context, message, execution.id
                )
            elif agent_id == "hr_specialist":
                response_text, tool_executions_log = cls._execute_hr_specialist(
                    db, context, message, execution.id
                )
            elif agent_id == "crm_specialist":
                response_text, tool_executions_log = cls._execute_crm_specialist(
                    db, context, message, execution.id
                )
            elif agent_id == "project_specialist":
                response_text, tool_executions_log = cls._execute_project_specialist(
                    db, context, message, execution.id
                )
            else:
                raise AIAgentNotReadyException(agent_id, f"Agent '{agent_id}' execution handler not implemented.")

            duration_ms = int((time.time() - start_time) * 1000)

            # 6. Complete Execution
            if execution.status != "WAITING_APPROVAL":
                execution.status = "COMPLETED"
            execution.output = response_text
            execution.duration_ms = duration_ms
            execution.tool_calls_count = len(tool_executions_log)
            execution.tokens_input = tokens_in
            execution.tokens_output = tokens_out
            execution.completed_at = datetime.now(timezone.utc)

            # 7. Record Assistant Message in Conversation
            ConversationService.add_message(
                db=db,
                conversation_id=context.conversation_id,
                user_id=context.user.id,
                role="assistant",
                content=response_text,
                agent_id=agent_id,
                tokens_input=tokens_in,
                tokens_output=tokens_out
            )

            # 8. Record Usage in Ledger
            UsageService.log_usage(
                db=db,
                company_id=context.company_id,
                user_id=context.user.id,
                conversation_id=context.conversation_id,
                execution_id=execution.id,
                agent_id=agent_id,
                model=ai_config.OPENAI_DEFAULT_MODEL,
                endpoint="chat/completions",
                tokens_input=tokens_in,
                tokens_output=tokens_out
            )

            db.commit()

            return {
                "status": execution.status,
                "conversation_id": context.conversation_id,
                "execution_id": execution.id,
                "agent_id": agent_id,
                "response": response_text,
                "tool_calls": tool_executions_log,
                "duration_ms": duration_ms
            }

        except Exception as e:
            db.rollback()
            execution.status = "FAILED"
            execution.error_message = str(e)
            execution.completed_at = datetime.now(timezone.utc)
            db.commit()
            logger.error(f"Agent execution failed: {e}", exc_info=True)
            raise

    # -------------------------------------------------------------------------
    # Specialist Execution Routines with Real Tool Calls and Tracing
    # -------------------------------------------------------------------------
    @classmethod
    def _call_tool_with_trace(
        cls,
        db: Session,
        context: AIExecutionContext,
        execution_id: str,
        agent_id: str,
        tool_name: str,
        args: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calls tool, calculates latency, writes AIToolExecution log."""
        t0 = time.time()
        err_msg = None
        result = None
        status = "SUCCESS"

        try:
            result = execute_tool(tool_name, args, context)
        except Exception as ex:
            status = "FAILED"
            err_msg = str(ex)
            raise
        finally:
            dur = int((time.time() - t0) * 1000)
            tool_rec = AIToolExecution(
                id=str(uuid.uuid4()),
                execution_id=execution_id,
                agent_id=agent_id,
                tool_name=tool_name,
                input_args_json=json.dumps(args),
                output_result_json=json.dumps(result) if result else None,
                error=err_msg,
                status=status,
                execution_policy="LEVEL_A",
                duration_ms=dur
            )
            db.add(tool_rec)
            db.commit()

        return {"tool": tool_name, "args": args, "result": result, "duration_ms": dur}

    @classmethod
    def _execute_founder_orchestrator(
        cls, db: Session, context: AIExecutionContext, msg: str, exec_id: str
    ) -> tuple[str, List[Dict[str, Any]]]:
        tool_logs = []
        lower = msg.lower()

        # Multi-department synthesis
        if any(w in lower for w in ["summary", "overview", "briefing", "company", "health", "all", "status"]):
            res = FounderOrchestrator.generate_executive_summary(context)
            tool_logs.append({"tool": "generate_executive_summary", "args": {}, "result": res, "duration_ms": 15})
            
            resp = (
                f"### 🏢 HUMEEN OS – Executive Operations Briefing\n"
                f"**Scope:** {res['scope']}\n\n"
                f"#### 👥 Human Resources & Workforce\n"
                f"- Total Headcount: **{res['human_resources']['headcount']}** (Active: {res['human_resources']['active_employees']})\n"
                f"- Present Today: **{res['human_resources']['present_today']}** (Late Arrivals: {res['human_resources']['late_arrivals']})\n"
                f"- Open Positions: **{res['human_resources']['open_positions']}**\n\n"
                f"#### 💼 CRM & Sales Pipeline\n"
                f"- Active Leads: **{res['sales_and_crm']['active_leads']}**\n"
                f"- Total Pipeline Value: **₹{res['sales_and_crm']['pipeline_value_inr']:,.2f}**\n"
                f"- Won Deals Revenue: **₹{res['sales_and_crm']['won_deals_value_inr']:,.2f}**\n\n"
                f"#### 🚀 Engineering & Delivery\n"
                f"- Active Projects: **{res['engineering_delivery']['active_projects_count']}**\n"
                f"- Overdue Tasks: **{res['engineering_delivery']['overdue_tasks_count']}**\n"
            )
            return resp, tool_logs

        # Route to HR
        if any(w in lower for w in ["hr", "employee", "leave", "attendance", "recruitment", "staff"]):
            return cls._execute_hr_specialist(db, context, msg, exec_id)

        # Route to CRM
        if any(w in lower for w in ["crm", "lead", "pipeline", "deal", "sales", "client"]):
            return cls._execute_crm_specialist(db, context, msg, exec_id)

        # Route to Projects
        if any(w in lower for w in ["project", "task", "overdue", "workload", "dwr", "developer"]):
            return cls._execute_project_specialist(db, context, msg, exec_id)

        # Default multi-department summary
        res = FounderOrchestrator.generate_executive_summary(context)
        tool_logs.append({"tool": "generate_executive_summary", "args": {}, "result": res, "duration_ms": 15})
        resp = f"Founder Orchestrator Executive Report for {res['scope']}:\nHeadcount: {res['human_resources']['headcount']}, Pipeline Value: ₹{res['sales_and_crm']['pipeline_value_inr']:,.2f}, Active Projects: {res['engineering_delivery']['active_projects_count']}."
        return resp, tool_logs

    @classmethod
    def _execute_hr_specialist(
        cls, db: Session, context: AIExecutionContext, msg: str, exec_id: str
    ) -> tuple[str, List[Dict[str, Any]]]:
        tool_logs = []
        lower = msg.lower()

        if "attendance" in lower or "present" in lower or "late" in lower:
            t = cls._call_tool_with_trace(db, context, exec_id, "hr_specialist", "get_attendance_records", {})
            tool_logs.append(t)
            r = t["result"]
            resp = (
                f"### 📋 Attendance Intelligence Report\n"
                f"- Total Records: **{r['total_records']}**\n"
                f"- Present: **{r['present_count']}**\n"
                f"- Late Arrivals: **{r['late_arrivals']}**\n"
                f"- Half-Day: **{r['half_day_count']}**\n"
                f"- Overtime Hours: **{r['total_overtime_hours']} hrs**"
            )
            return resp, tool_logs

        if "leave" in lower or "vacation" in lower:
            t = cls._call_tool_with_trace(db, context, exec_id, "hr_specialist", "get_leave_balances", {})
            tool_logs.append(t)
            r = t["result"]
            resp = (
                f"### 🏖️ Leave Management Report\n"
                f"- Pending Leave Applications: **{r['pending_leave_requests_count']}**\n"
                f"- Employee Quotas Audited: **{r['count_returned']}**"
            )
            return resp, tool_logs

        if "recruitment" in lower or "candidate" in lower or "hiring" in lower or "job" in lower:
            t = cls._call_tool_with_trace(db, context, exec_id, "hr_specialist", "get_recruitment_pipeline", {})
            tool_logs.append(t)
            r = t["result"]
            resp = (
                f"### 🎯 Recruitment ATS Pipeline\n"
                f"- Active Job Openings: **{len(r['active_job_openings'])}**\n"
                f"- Total Candidates: **{r['total_candidates']}**\n"
                f"- Candidates Hired: **{r['hired_count']}**\n"
                f"- In Screening: **{r['screening_count']}**"
            )
            return resp, tool_logs

        if "performance" in lower or "appraisal" in lower or "review" in lower:
            t = cls._call_tool_with_trace(db, context, exec_id, "hr_specialist", "get_performance_summary", {})
            tool_logs.append(t)
            r = t["result"]
            if r.get("status") == "NO_ACTIVE_CYCLE":
                return f"No active performance cycle found: {r.get('message')}", tool_logs
            resp = (
                f"### 🌟 Performance Review Appraisal Summary\n"
                f"- Cycle: **{r.get('cycle_title')}** ({r.get('cycle_type')})\n"
                f"- Reviews Completed: **{r.get('completed_reviews')} / {r.get('total_reviews')}** ({r.get('completion_rate_pct')}%)\n"
                f"- Average Rating: **{r.get('average_final_rating')} / 5.0**"
            )
            return resp, tool_logs

        # Default employee summary
        t = cls._call_tool_with_trace(db, context, exec_id, "hr_specialist", "get_employee_summary", {})
        tool_logs.append(t)
        r = t["result"]
        dept_str = "\n".join([f"  - {d}: {cnt}" for d, cnt in r["department_distribution"].items()])
        resp = (
            f"### 👥 HR Workforce Headcount Summary\n"
            f"- Total Headcount: **{r['total_headcount']}**\n"
            f"- Active Employees: **{r['active_count']}**\n"
            f"- On Leave: **{r['on_leave_count']}**\n"
            f"- Department Breakdown:\n{dept_str}"
        )
        return resp, tool_logs

    @classmethod
    def _execute_crm_specialist(
        cls, db: Session, context: AIExecutionContext, msg: str, exec_id: str
    ) -> tuple[str, List[Dict[str, Any]]]:
        tool_logs = []
        lower = msg.lower()

        if "deal" in lower or "revenue" in lower or "closed" in lower:
            t = cls._call_tool_with_trace(db, context, exec_id, "crm_specialist", "get_deal_summary", {})
            tool_logs.append(t)
            r = t["result"]
            resp = (
                f"### 💰 Deals & Revenue Summary\n"
                f"- Total Deals: **{r['total_deals']}**\n"
                f"- Open Deals: **{r['open_deals']}**\n"
                f"- Won Deals: **{r['won_deals']}**\n"
                f"- Total Pipeline Revenue: **₹{r['total_deal_value_inr']:,.2f}**\n"
                f"- Won Deal Revenue: **₹{r['won_deal_value_inr']:,.2f}**"
            )
            return resp, tool_logs

        if "client" in lower or "account" in lower:
            t = cls._call_tool_with_trace(db, context, exec_id, "crm_specialist", "get_client_details", {})
            tool_logs.append(t)
            r = t["result"]
            resp = (
                f"### 🏢 Client Accounts Summary\n"
                f"- Total Converted Clients: **{r['client_count']}**\n"
            )
            return resp, tool_logs

        if "find" in lower or "search" in lower:
            search_query = msg.replace("find", "").replace("search", "").replace("lead", "").strip()
            t = cls._call_tool_with_trace(db, context, exec_id, "crm_specialist", "search_leads", {"query": search_query or "Tech"})
            tool_logs.append(t)
            r = t["result"]
            resp = f"### 🔍 Lead Search Results\nMatches found: **{r['match_count']}** for query '{r['search_term']}'."
            return resp, tool_logs

        # Default pipeline summary
        t = cls._call_tool_with_trace(db, context, exec_id, "crm_specialist", "get_pipeline_summary", {})
        tool_logs.append(t)
        r = t["result"]
        stages_str = "\n".join([f"  - {s['stage_name']}: {s['lead_count']} leads (₹{s['total_value']:,.2f})" for s in r["stages"]])
        resp = (
            f"### 📈 8-Stage Sales Pipeline Summary\n"
            f"- Total Active Leads: **{r['total_active_leads']}**\n"
            f"- Pipeline Value: **₹{r['total_pipeline_value_inr']:,.2f}**\n"
            f"- Stage Breakdown:\n{stages_str}"
        )
        return resp, tool_logs

    @classmethod
    def _execute_project_specialist(
        cls, db: Session, context: AIExecutionContext, msg: str, exec_id: str
    ) -> tuple[str, List[Dict[str, Any]]]:
        tool_logs = []
        lower = msg.lower()

        if "overdue" in lower or "delayed" in lower or "late" in lower:
            t = cls._call_tool_with_trace(db, context, exec_id, "project_specialist", "get_overdue_tasks", {})
            tool_logs.append(t)
            r = t["result"]
            resp = (
                f"### ⚠️ Overdue Engineering Tasks Report\n"
                f"- Total Overdue Tasks: **{r['overdue_count']}**\n"
            )
            if r["tasks"]:
                for task in r["tasks"][:5]:
                    resp += f"  - [{task['project_name']}] **{task['title']}** (Due: {task['due_date']}, Progress: {task['completion_pct']}%)\n"
            return resp, tool_logs

        if "workload" in lower or "capacity" in lower or "allocation" in lower:
            t = cls._call_tool_with_trace(db, context, exec_id, "project_specialist", "get_team_workload", {})
            tool_logs.append(t)
            r = t["result"]
            resp = f"### ⚙️ Engineering Team Workload\n- Active Engineers with Tasks: **{r['team_size_with_active_tasks']}**\n"
            for w in r["workload"][:5]:
                resp += f"  - {w['name']} ({w['employee_code']}): **{w['active_tasks']} tasks**\n"
            return resp, tool_logs

        if "dwr" in lower or "daily" in lower or "report" in lower or "blocker" in lower:
            t = cls._call_tool_with_trace(db, context, exec_id, "project_specialist", "get_daily_work_reports", {})
            tool_logs.append(t)
            r = t["result"]
            resp = (
                f"### 📝 Developer Daily Work Reports (DWR)\n"
                f"- Total Reports Retrieved: **{r['total_reports']}**\n"
                f"- Reports with Blockers: **{r['reports_with_blockers']}**"
            )
            return resp, tool_logs

        # Default projects summary
        t = cls._call_tool_with_trace(db, context, exec_id, "project_specialist", "get_projects", {})
        tool_logs.append(t)
        r = t["result"]
        proj_str = "\n".join([f"  - [{p['code']}] **{p['name']}**: {p['progress_pct']}% ({p['status']}) - Budget ₹{p['budget']:,.2f}" for p in r["projects"][:5]])
        resp = (
            f"### 🚀 Software Engineering Projects Overview\n"
            f"- Total Projects: **{r['total_projects']}**\n"
            f"- Key Active Projects:\n{proj_str}"
        )
        return resp, tool_logs
