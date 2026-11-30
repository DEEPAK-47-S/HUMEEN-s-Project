import uuid
import time
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.ai import AIAgentExecution, AIToolExecution, AIAgentEvent
from app.ai.config import ai_config
from app.ai.registry import agent_registry, IMPLEMENTED_AGENT_IDS
from app.ai.context import AIExecutionContext
from app.ai.guardrails import AIGuardrails
from app.ai.policies import ToolPolicy, ExecutionLevel
from app.ai.exceptions import (
    AIAgentNotReadyException,
    AIPermissionDeniedException,
    AIApprovalRequiredException,
    AIDisabledException,
    AIProviderException,
)
from app.ai.schemas.conversation import ConversationCreate
from app.ai.services.conversation_service import ConversationService
from app.ai.services.execution_service import ExecutionService
from app.ai.services.usage_service import UsageService
from app.ai.services.approval_service import ApprovalService
from app.ai.provider import OpenAIProviderProtocol, LiveOpenAIResponsesProvider
from app.ai.tools import execute_tool, APPROVED_LEVEL_B_EXECUTORS
from app.ai.agents.hr_agent import HRAgent, AttendanceAgent, LeaveAgent, RecruitmentAgent
from app.ai.agents.crm_agent import CRMAgent, PipelineAgent
from app.ai.agents.venture_agent import ClientAgent, DealAgent
from app.ai.agents.project_agent import ProjectAgent, TaskDeliveryAgent
from app.ai.agents.finance_agent import FinanceAgent, InvoiceAgent, PaymentAgent
from app.ai.agents.security_agent import SecurityGovernanceAgent, AuditComplianceAgent
from app.ai.agents.operations_agent import OperationsAgent, InventoryAgent
from app.ai.agents.support_agent import SupportAgent, SLAAgent
from app.ai.agents.automation_agent import AutomationAgent
from app.ai.orchestrator import FounderOrchestrator

logger = logging.getLogger("humeen.ai.runner")

AGENT_DEFINITIONS = {
    FounderOrchestrator.AGENT_ID: FounderOrchestrator,
    FounderOrchestrator.NEXUS_AGENT_ID: FounderOrchestrator,
    CRMAgent.AGENT_ID: CRMAgent,
    PipelineAgent.AGENT_ID: PipelineAgent,
    ClientAgent.AGENT_ID: ClientAgent,
    DealAgent.AGENT_ID: DealAgent,
    FinanceAgent.AGENT_ID: FinanceAgent,
    InvoiceAgent.AGENT_ID: InvoiceAgent,
    PaymentAgent.AGENT_ID: PaymentAgent,
    HRAgent.AGENT_ID: HRAgent,
    AttendanceAgent.AGENT_ID: AttendanceAgent,
    LeaveAgent.AGENT_ID: LeaveAgent,
    RecruitmentAgent.AGENT_ID: RecruitmentAgent,
    ProjectAgent.AGENT_ID: ProjectAgent,
    TaskDeliveryAgent.AGENT_ID: TaskDeliveryAgent,
    SecurityGovernanceAgent.AGENT_ID: SecurityGovernanceAgent,
    AuditComplianceAgent.AGENT_ID: AuditComplianceAgent,
    OperationsAgent.AGENT_ID: OperationsAgent,
    InventoryAgent.AGENT_ID: InventoryAgent,
    SupportAgent.AGENT_ID: SupportAgent,
    SLAAgent.AGENT_ID: SLAAgent,
    AutomationAgent.AGENT_ID: AutomationAgent,
}

DELEGATION_TARGETS = {
    "dispatch_hr_agent": HRAgent.AGENT_ID,
    "dispatch_crm_agent": CRMAgent.AGENT_ID,
    "dispatch_venture_agent": ClientAgent.AGENT_ID,
    "dispatch_project_agent": ProjectAgent.AGENT_ID,
    "dispatch_finance_agent": FinanceAgent.AGENT_ID,
    "dispatch_support_agent": SupportAgent.AGENT_ID,
    "dispatch_operations_agent": OperationsAgent.AGENT_ID,
    "dispatch_security_agent": SecurityGovernanceAgent.AGENT_ID,
    "dispatch_automation_agent": AutomationAgent.AGENT_ID,
}


class AIRunner:
    """
    Production execution engine for HUMEEN OS AI agents powered by the OpenAI Responses API.
    Handles RBAC, conversation history, multi-turn function calling, specialist delegation,
    real API token usage tracking, and Level B approval governance.
    """

    _provider_override: Optional[OpenAIProviderProtocol] = None

    @classmethod
    def set_provider_override(cls, provider: Optional[OpenAIProviderProtocol]):
        """Test hook to inject a deterministic OpenAI provider across FastAPI routes without live API calls."""
        cls._provider_override = provider

    @classmethod
    def execute_agent(
        cls,
        db: Session,
        context: AIExecutionContext,
        agent_id: str,
        message: str,
        provider: Optional[OpenAIProviderProtocol] = None,
    ) -> Dict[str, Any]:
        # 1. Guardrails & Role Check BEFORE creating any records
        AIGuardrails.validate_input_query(message)
        AIGuardrails.validate_agent_access(context, agent_id)

        if agent_id not in IMPLEMENTED_AGENT_IDS:
            raise AIAgentNotReadyException(
                agent_id, f"Agent '{agent_id}' is not implemented and cannot execute."
            )

        # 2. Conversation Ownership / Initialization
        if not context.conversation_id:
            title = message[:50] + ("..." if len(message) > 50 else "")
            conv = ConversationService.create_conversation(
                db=db,
                user=context.user,
                company_id=context.company_id,
                payload=ConversationCreate(
                    title=title,
                    agent_id=agent_id,
                    branch_id=context.branch_scope,
                ),
            )
            context.conversation_id = conv.id
        else:
            # Verify existing conversation belongs to caller + company
            ConversationService.get_conversation(
                db=db,
                conversation_id=context.conversation_id,
                user_id=context.user.id,
                company_id=context.company_id,
            )

        # Record inbound User message
        ConversationService.add_message(
            db=db,
            conversation_id=context.conversation_id,
            user_id=context.user.id,
            role="user",
            content=message,
            agent_id=agent_id,
        )

        # 3. Handle Unconfigured State Honestly (zero-key safe mode)
        resolved_provider = provider or cls._provider_override
        if not resolved_provider and not ai_config.OPENAI_ENABLED:
            raise AIDisabledException()

        if resolved_provider is None and not ai_config.is_configured():
            msg = "AI_NOT_CONFIGURED: OpenAI API key is missing. No external AI execution was performed."
            ConversationService.add_message(
                db=db,
                conversation_id=context.conversation_id,
                user_id=None,
                role="assistant",
                content=msg,
                agent_id=agent_id,
            )
            return {
                "status": "NOT_CONFIGURED",
                "conversation_id": context.conversation_id,
                "execution_id": None,
                "agent_id": agent_id,
                "response": msg,
                "tool_calls": [],
                "duration_ms": 0,
            }

        # 4. Initialize OpenAI provider & prepare execution record
        active_provider = resolved_provider or LiveOpenAIResponsesProvider()

        # Load recent conversation history cleanly for LLM context
        history_rows = ConversationService.get_messages(
            db=db,
            conversation_id=context.conversation_id,
            user_id=context.user.id,
            company_id=context.company_id,
        )
        history_items = [
            {"role": m.role, "content": m.content}
            for m in history_rows[-20:]
            if m.role in ("user", "assistant")
        ]

        result = cls._run_agent_execution(
            db=db,
            context=context,
            agent_id=agent_id,
            instruction=message,
            input_items=history_items,
            provider=active_provider,
            bypass_config_check=(resolved_provider is not None),
        )

        # Persist assistant reply onto conversation
        ConversationService.add_message(
            db=db,
            conversation_id=context.conversation_id,
            user_id=None,
            role="assistant",
            content=result["response"],
            agent_id=agent_id,
            model=result.get("model"),
            tool_calls_json=json.dumps(result["tool_calls"], default=str) if result["tool_calls"] else None,
            tokens_input=result.get("tokens_input", 0),
            tokens_output=result.get("tokens_output", 0),
        )

        return result

    @classmethod
    def _run_agent_execution(
        cls,
        db: Session,
        context: AIExecutionContext,
        agent_id: str,
        instruction: str,
        input_items: List[Dict[str, Any]],
        provider: OpenAIProviderProtocol,
        bypass_config_check: bool = False,
    ) -> Dict[str, Any]:
        start_time = time.time()

        execution = ExecutionService.prepare_execution(
            db=db,
            context=context,
            agent_id=agent_id,
            instruction=instruction,
            bypass_config_check=bypass_config_check,
        )
        child_ctx = AIExecutionContext(
            user=context.user,
            company_id=context.company_id,
            branch_scope=context.branch_scope,
            is_founder=context.is_founder,
            user_roles=list(context.user_roles),
            conversation_id=context.conversation_id,
            execution_id=execution.id,
            parent_execution_id=context.parent_execution_id,
            db=db,
        )

        agent_cls = AGENT_DEFINITIONS[agent_id]
        model_name = ai_config.OPENAI_DEFAULT_MODEL
        max_turns = min(
            getattr(ai_config, "OPENAI_AGENT_MAX_TURNS", 10),
            15 if agent_id == FounderOrchestrator.AGENT_ID else 10,
        )
        tool_schemas = agent_cls.get_tool_schemas()

        tool_logs: List[Dict[str, Any]] = []
        total_in = 0
        total_out = 0
        turns_used = 0
        prev_response_id: Optional[str] = None
        turn_input: List[Dict[str, Any]] = input_items
        final_text = ""
        pending_approval_id: Optional[str] = None

        try:
            for turn in range(1, max_turns + 1):
                turns_used = turn
                cls._log_event(db, execution.id, agent_id, "TURN_START", {"turn": turn, "model": model_name})

                resp = provider.create_response(
                    model=model_name,
                    instructions=agent_cls.SYSTEM_PROMPT,
                    input_items=turn_input,
                    tools=tool_schemas,
                    previous_response_id=prev_response_id,
                )

                model_name = resp.model or model_name
                total_in += resp.usage.input_tokens
                total_out += resp.usage.output_tokens
                prev_response_id = resp.id

                # Terminal text output reached (no tool calls)
                if not resp.tool_calls:
                    final_text = resp.output_text
                    cls._log_event(db, execution.id, agent_id, "TURN_COMPLETE", {"turn": turn, "tool_calls": 0})
                    break

                # Execute each requested tool call sequentially & collect outputs
                next_outputs: List[Dict[str, Any]] = []
                for tc in resp.tool_calls:
                    cls._log_event(db, execution.id, agent_id, "TOOL_CALL", {"tool": tc.name, "call_id": tc.call_id})

                    try:
                        parsed_args = json.loads(tc.arguments) if tc.arguments else {}
                        if not isinstance(parsed_args, dict):
                            raise ValueError("Tool arguments JSON must decode to an object.")
                    except Exception as parse_err:
                        err_out = {"error": f"Invalid arguments JSON: {parse_err}"}
                        cls._record_tool_row(db, execution.id, agent_id, tc.name, {}, None, str(parse_err), "FAILED", "LEVEL_A", 0)
                        tool_logs.append({"tool": tc.name, "args": tc.arguments, "result": err_out, "status": "FAILED"})
                        next_outputs.append({
                            "type": "function_call_output",
                            "call_id": tc.call_id,
                            "output": json.dumps(err_out),
                        })
                        continue

                    # Verify allowlist & RBAC
                    try:
                        AIGuardrails.validate_tool_access(child_ctx, tc.name, agent_cls.ALLOWED_TOOLS)
                    except AIPermissionDeniedException as perm_ex:
                        cls._record_tool_row(
                            db, execution.id, agent_id, tc.name, parsed_args, None, str(perm_ex), "PERMISSION_DENIED", "LEVEL_C", 0
                        )
                        raise

                    policy_level = ToolPolicy.get_level(tc.name)
                    if policy_level == ExecutionLevel.LEVEL_C:
                        msg = f"Forbidden tool '{tc.name}' blocked by Level C policy."
                        cls._record_tool_row(db, execution.id, agent_id, tc.name, parsed_args, None, msg, "BLOCKED", "LEVEL_C", 0)
                        raise AIPermissionDeniedException(msg)

                    # LEVEL B INTERCEPTION -> Queue real persisted AIApproval request
                    if policy_level == ExecutionLevel.LEVEL_B:
                        if tc.name not in APPROVED_LEVEL_B_EXECUTORS:
                            err_out = {"error": f"Tool '{tc.name}' is NOT_IMPLEMENTED and unavailable for execution."}
                            cls._record_tool_row(db, execution.id, agent_id, tc.name, parsed_args, err_out, err_out["error"], "FAILED", "LEVEL_B", 0)
                            tool_logs.append({"tool": tc.name, "args": parsed_args, "result": err_out, "status": "FAILED"})
                            next_outputs.append({
                                "type": "function_call_output",
                                "call_id": tc.call_id,
                                "output": json.dumps(err_out),
                            })
                            continue

                        approval = ApprovalService.create_approval_request(
                            db=db,
                            company_id=child_ctx.company_id,
                            execution_id=execution.id,
                            requesting_agent_id=agent_id,
                            requesting_user_id=child_ctx.user.id,
                            action_type=tc.name.upper(),
                            action_description=f"Agent '{agent_id}' requested Level B execution of '{tc.name}'",
                            payload={
                                "tool_name": tc.name,
                                "args": parsed_args,
                                "branch_scope": child_ctx.branch_scope,
                            },
                            risk_level="HIGH",
                        )
                        pending_approval_id = approval.id
                        cls._record_tool_row(
                            db, execution.id, agent_id, tc.name, parsed_args,
                            {"approval_id": approval.id, "status": "WAITING_APPROVAL"},
                            None, "BLOCKED", "LEVEL_B", 0,
                        )
                        cls._log_event(db, execution.id, agent_id, "APPROVAL_REQUESTED", {
                            "approval_id": approval.id, "tool": tc.name
                        })
                        execution.status = "WAITING_APPROVAL"
                        final_text = (
                            f"Action Requires Executive Approval (Level B)\n\n"
                            f"- Tool Requested: `{tc.name}`\n"
                            f"- Approval ID: `{approval.id}`\n"
                            f"- Status: `PENDING`\n"
                            f"An authorized Founder must approve this request in the AI Approvals queue before execution."
                        )
                        tool_logs.append({
                            "tool": tc.name,
                            "args": parsed_args,
                            "result": {"status": "WAITING_APPROVAL", "approval_id": approval.id},
                            "duration_ms": 0,
                        })
                        break

                    # ORCHESTRATOR DELEGATION HANDOFF
                    if tc.name in DELEGATION_TARGETS:
                        t_del = time.time()
                        target_agent = DELEGATION_TARGETS[tc.name]
                        sub_query = parsed_args.get("query") or instruction
                        requested_branch = parsed_args.get("branch_id")
                        if requested_branch:
                            AIGuardrails.validate_branch_access(child_ctx, requested_branch)

                        sub_ctx = AIExecutionContext(
                            user=child_ctx.user,
                            company_id=child_ctx.company_id,
                            branch_scope=requested_branch or child_ctx.branch_scope,
                            is_founder=child_ctx.is_founder,
                            user_roles=list(child_ctx.user_roles),
                            conversation_id=child_ctx.conversation_id,
                            parent_execution_id=execution.id,
                            db=db,
                        )
                        cls._log_event(db, execution.id, agent_id, "HANDOFF", {"target_agent": target_agent, "query": sub_query})
                        try:
                            sub_res = cls._run_agent_execution(
                                db=db,
                                context=sub_ctx,
                                agent_id=target_agent,
                                instruction=sub_query,
                                input_items=[{"role": "user", "content": sub_query}],
                                provider=provider,
                                bypass_config_check=bypass_config_check,
                            )
                            dur_del = int((time.time() - t_del) * 1000)
                            cls._record_tool_row(
                                db, execution.id, agent_id, tc.name, parsed_args, sub_res, None, "SUCCESS", "LEVEL_A", dur_del
                            )
                            tool_logs.append({"tool": tc.name, "args": parsed_args, "result": sub_res, "duration_ms": dur_del})
                            if sub_res.get("status") == "WAITING_APPROVAL":
                                pending_approval_id = sub_res.get("approval_id")
                                execution.status = "WAITING_APPROVAL"
                                final_text = sub_res["response"]
                                break
                            next_outputs.append({
                                "type": "function_call_output",
                                "call_id": tc.call_id,
                                "output": json.dumps(sub_res, default=str),
                            })
                        except Exception as sub_ex:
                            dur_del = int((time.time() - t_del) * 1000)
                            err_out = {"error": str(sub_ex), "status": "FAILED", "agent": target_agent}
                            cls._record_tool_row(
                                db, execution.id, agent_id, tc.name, parsed_args, err_out, str(sub_ex), "FAILED", "LEVEL_A", dur_del
                            )
                            tool_logs.append({"tool": tc.name, "args": parsed_args, "result": err_out, "duration_ms": dur_del})
                            next_outputs.append({
                                "type": "function_call_output",
                                "call_id": tc.call_id,
                                "output": json.dumps(err_out),
                            })
                        continue

                    # ORCHESTRATOR EXECUTIVE SUMMARY OR STANDARD REGISTERED TOOL
                    t0 = time.time()
                    try:
                        if tc.name == "generate_executive_summary":
                            tool_out = FounderOrchestrator.generate_executive_summary(child_ctx, **parsed_args)
                        else:
                            tool_out = execute_tool(
                                tc.name, parsed_args, child_ctx, allowed_tools=agent_cls.ALLOWED_TOOLS
                            )
                        dur = int((time.time() - t0) * 1000)
                        cls._record_tool_row(db, execution.id, agent_id, tc.name, parsed_args, tool_out, None, "SUCCESS", "LEVEL_A", dur)
                        tool_logs.append({"tool": tc.name, "args": parsed_args, "result": tool_out, "duration_ms": dur})
                        next_outputs.append({
                            "type": "function_call_output",
                            "call_id": tc.call_id,
                            "output": json.dumps(tool_out, default=str),
                        })
                    except AIPermissionDeniedException as perm_ex:
                        dur = int((time.time() - t0) * 1000)
                        cls._record_tool_row(db, execution.id, agent_id, tc.name, parsed_args, None, str(perm_ex), "PERMISSION_DENIED", "LEVEL_A", dur)
                        raise
                    except Exception as tool_ex:
                        dur = int((time.time() - t0) * 1000)
                        err_out = {"error": str(tool_ex)}
                        cls._record_tool_row(db, execution.id, agent_id, tc.name, parsed_args, err_out, str(tool_ex), "FAILED", "LEVEL_A", dur)
                        tool_logs.append({"tool": tc.name, "args": parsed_args, "result": err_out, "duration_ms": dur})
                        next_outputs.append({
                            "type": "function_call_output",
                            "call_id": tc.call_id,
                            "output": json.dumps(err_out),
                        })

                if execution.status == "WAITING_APPROVAL":
                    break

                turn_input = next_outputs
            else:
                if not final_text:
                    raise AIProviderException(f"Agent execution halted: exceeded maximum turns ({max_turns}).")

            duration_ms = int((time.time() - start_time) * 1000)
            est_cost = UsageService.estimate_cost(model_name, total_in, total_out)

            if execution.status != "WAITING_APPROVAL":
                execution.status = "COMPLETED"
                execution.completed_at = datetime.now(timezone.utc)
            execution.output = final_text
            execution.turns_count = turns_used
            execution.tool_calls_count = len(tool_logs)
            execution.tokens_input = total_in
            execution.tokens_output = total_out
            execution.duration_ms = duration_ms
            execution.estimated_cost = est_cost if est_cost is not None else execution.estimated_cost

            UsageService.record_usage(
                db=db,
                company_id=child_ctx.company_id,
                user_id=child_ctx.user.id,
                conversation_id=child_ctx.conversation_id,
                execution_id=execution.id,
                agent_id=agent_id,
                model=model_name,
                endpoint="responses",
                tokens_input=total_in,
                tokens_output=total_out,
                request_success=True,
            )

            db.commit()

            return {
                "status": execution.status,
                "conversation_id": child_ctx.conversation_id,
                "execution_id": execution.id,
                "approval_id": pending_approval_id,
                "agent_id": agent_id,
                "model": model_name,
                "response": final_text,
                "tool_calls": tool_logs,
                "tokens_input": total_in,
                "tokens_output": total_out,
                "duration_ms": duration_ms,
            }

        except Exception as ex:
            db.rollback()
            exec_row = db.query(AIAgentExecution).filter(AIAgentExecution.id == execution.id).first()
            if exec_row:
                exec_row.status = "FAILED"
                exec_row.error_message = str(ex)
                exec_row.turns_count = turns_used
                exec_row.tokens_input = total_in
                exec_row.tokens_output = total_out
                exec_row.duration_ms = int((time.time() - start_time) * 1000)
                exec_row.completed_at = datetime.now(timezone.utc)
                db.commit()
            if total_in or total_out:
                UsageService.record_usage(
                    db=db,
                    company_id=child_ctx.company_id,
                    user_id=child_ctx.user.id,
                    conversation_id=child_ctx.conversation_id,
                    execution_id=execution.id,
                    agent_id=agent_id,
                    model=model_name,
                    endpoint="responses",
                    tokens_input=total_in,
                    tokens_output=total_out,
                    request_success=False,
                    error_type=type(ex).__name__,
                )
            logger.error(f"Agent execution failed [{agent_id}]: {ex}", exc_info=True)
            raise

    @staticmethod
    def _record_tool_row(
        db: Session,
        execution_id: str,
        agent_id: str,
        tool_name: str,
        args: Any,
        result: Any,
        error: Optional[str],
        status: str,
        policy: str,
        duration_ms: int,
    ):
        db.add(AIToolExecution(
            id=str(uuid.uuid4()),
            execution_id=execution_id,
            agent_id=agent_id,
            tool_name=tool_name,
            input_args_json=json.dumps(args, default=str),
            output_result_json=json.dumps(result, default=str) if result is not None else None,
            error=error,
            status=status,
            execution_policy=policy,
            duration_ms=duration_ms,
        ))
        db.commit()

    @staticmethod
    def _log_event(db: Session, execution_id: str, agent_id: str, event_type: str, details: Dict[str, Any]):
        db.add(AIAgentEvent(
            id=str(uuid.uuid4()),
            execution_id=execution_id,
            event_type=event_type,
            agent_id=agent_id,
            details_json=json.dumps(details, default=str),
        ))
        db.commit()
