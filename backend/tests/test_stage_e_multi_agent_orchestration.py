import json
import uuid
from typing import Dict, Any, List, Optional, Callable
import pytest
from fastapi.testclient import TestClient

from app.database.session import SessionLocal
from app.main import app
from app.models.core import Company, Branch
from app.models.identity import User
from app.models.ai import AIAgentExecution, AIToolExecution, AIAgentEvent, AIConversation, AIMessage
from app.ai.config import ai_config
from app.ai.context import AIExecutionContext
from app.ai.exceptions import AIPermissionDeniedException
from app.ai.provider import ProviderResponse, ProviderToolCall, ProviderUsage
from app.ai.runner import AIRunner
from app.ai.orchestrator import FounderOrchestrator
from app.ai.agents.hr_agent import HRAgent
from app.ai.agents.crm_agent import CRMAgent
from app.ai.agents.project_agent import ProjectAgent

client = TestClient(app)


class MockOpenAIResponsesProvider:
    """Deterministic mock provider conforming to OpenAIProviderProtocol for unit testing."""
    def __init__(self, handler: Callable[[Dict[str, Any]], ProviderResponse]):
        self.handler = handler
        self.calls: List[Dict[str, Any]] = []

    def create_response(
        self,
        model: str,
        instructions: str,
        input_items: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        previous_response_id: Optional[str] = None,
    ) -> ProviderResponse:
        call_info = {
            "model": model,
            "instructions": instructions,
            "input_items": input_items,
            "tools": tools,
            "previous_response_id": previous_response_id,
            "turn_index": len(self.calls) + 1,
        }
        self.calls.append(call_info)
        return self.handler(call_info)


@pytest.fixture(autouse=True)
def restore_ai_runtime():
    orig_enabled = ai_config.OPENAI_ENABLED
    orig_key = ai_config.OPENAI_API_KEY
    yield
    AIRunner.set_provider_override(None)
    ai_config.OPENAI_ENABLED = orig_enabled
    ai_config.OPENAI_API_KEY = orig_key


def _login(email: str, password: str = "founder12345") -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_orchestration_hr_specialist_delegation():
    """Verify Founder Orchestrator delegates to HR Specialist, executes tool, and returns answer."""
    ai_config.OPENAI_ENABLED = True
    ai_config.OPENAI_API_KEY = "sk-stage-e-orch-test"

    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        def handler(call_info: Dict[str, Any]) -> ProviderResponse:
            instr = call_info["instructions"]
            turn = call_info["turn_index"]

            # Founder Orchestrator turn 1 -> dispatches to HR agent
            if FounderOrchestrator.AGENT_ID in instr or "Founder" in instr:
                if turn == 1:
                    return ProviderResponse(
                        id="resp_orch_1",
                        model="gpt-4o",
                        output_text="",
                        tool_calls=[ProviderToolCall("call_1", "dispatch_hr_agent", "dispatch_hr_agent", json.dumps({"query": "Check employee headcount"}))],
                        usage=ProviderUsage(100, 30, 130),
                    )
                else:
                    return ProviderResponse(
                        id="resp_orch_2",
                        model="gpt-4o",
                        output_text="Executive Briefing: We currently have 4 verified employees across Chennai and Coimbatore.",
                        tool_calls=[],
                        usage=ProviderUsage(120, 40, 160),
                    )
            # HR Specialist turn -> executes get_employee_summary
            elif HRAgent.AGENT_ID in instr or "HR" in instr:
                if turn == 2:
                    return ProviderResponse(
                        id="resp_hr_1",
                        model="gpt-4o",
                        output_text="",
                        tool_calls=[ProviderToolCall("call_2", "get_employee_summary", "get_employee_summary", json.dumps({}))],
                        usage=ProviderUsage(80, 25, 105),
                    )
                else:
                    return ProviderResponse(
                        id="resp_hr_2",
                        model="gpt-4o",
                        output_text="HR Summary: Total headcount is 4. Active: 4, Probation: 0.",
                        tool_calls=[],
                        usage=ProviderUsage(90, 35, 125),
                    )
            return ProviderResponse(id="fallback", model="gpt-4o", output_text="Done", tool_calls=[], usage=ProviderUsage(10, 10, 20))

        provider = MockOpenAIResponsesProvider(handler)
        AIRunner.set_provider_override(provider)

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=None,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        res = AIRunner.execute_agent(
            db=db,
            context=context,
            agent_id="founder_orchestrator",
            message="Founder Query: What is our total headcount across all branches?",
        )

        assert res["status"] == "COMPLETED"
        assert "headcount" in res["response"].lower() or "employees" in res["response"].lower()
        assert res["execution_id"] is not None

        # Verify parent and child execution records in DB
        parent_exec = db.query(AIAgentExecution).filter(AIAgentExecution.id == res["execution_id"]).first()
        assert parent_exec is not None
        assert parent_exec.agent_id == "founder_orchestrator"
        assert parent_exec.status == "COMPLETED"

        child_exec = db.query(AIAgentExecution).filter(AIAgentExecution.parent_execution_id == parent_exec.id).first()
        assert child_exec is not None
        assert child_exec.agent_id == "hr_specialist"
        assert child_exec.status == "COMPLETED"

        # Verify tool execution records
        tools = db.query(AIToolExecution).filter(AIToolExecution.execution_id == parent_exec.id).all()
        assert any(t.tool_name == "dispatch_hr_agent" for t in tools)
    finally:
        db.close()


def test_orchestration_crm_specialist_delegation():
    """Verify Founder Orchestrator delegates to CRM Specialist, executes pipeline summary, and persists."""
    ai_config.OPENAI_ENABLED = True
    ai_config.OPENAI_API_KEY = "sk-stage-e-crm-test"

    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        def handler(call_info: Dict[str, Any]) -> ProviderResponse:
            instr = call_info["instructions"]
            turn = call_info["turn_index"]

            if FounderOrchestrator.AGENT_ID in instr or "Founder" in instr:
                if turn == 1:
                    return ProviderResponse(
                        id="c_orch_1",
                        model="gpt-4o",
                        output_text="",
                        tool_calls=[ProviderToolCall("c_tc1", "dispatch_crm_agent", "dispatch_crm_agent", json.dumps({"query": "Check CRM pipeline"}))],
                        usage=ProviderUsage(100, 30, 130),
                    )
                else:
                    return ProviderResponse(
                        id="c_orch_2",
                        model="gpt-4o",
                        output_text="Sales Pipeline Report: Active pipeline has healthy deal velocity.",
                        tool_calls=[],
                        usage=ProviderUsage(120, 35, 155),
                    )
            elif CRMAgent.AGENT_ID in instr or "CRM" in instr:
                if turn == 2:
                    return ProviderResponse(
                        id="c_crm_1",
                        model="gpt-4o",
                        output_text="",
                        tool_calls=[ProviderToolCall("c_tc2", "get_pipeline_summary", "get_pipeline_summary", json.dumps({}))],
                        usage=ProviderUsage(80, 25, 105),
                    )
                else:
                    return ProviderResponse(
                        id="c_crm_2",
                        model="gpt-4o",
                        output_text="CRM Pipeline contains active deals with total value calculated.",
                        tool_calls=[],
                        usage=ProviderUsage(90, 30, 120),
                    )
            return ProviderResponse(id="fb", model="gpt-4o", output_text="Done", tool_calls=[], usage=ProviderUsage(10, 10, 20))

        provider = MockOpenAIResponsesProvider(handler)
        AIRunner.set_provider_override(provider)

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=None,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        res = AIRunner.execute_agent(
            db=db,
            context=context,
            agent_id="founder_orchestrator",
            message="Founder Query: What is the current status of our sales pipeline?",
        )

        assert res["status"] == "COMPLETED"
        assert res["execution_id"] is not None
        parent_exec = db.query(AIAgentExecution).filter(AIAgentExecution.id == res["execution_id"]).first()
        assert parent_exec.status == "COMPLETED"
    finally:
        db.close()


def test_orchestration_project_specialist_delegation():
    """Verify Founder Orchestrator delegates to Project Specialist, queries projects, and returns answer."""
    ai_config.OPENAI_ENABLED = True
    ai_config.OPENAI_API_KEY = "sk-stage-e-proj-test"

    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        def handler(call_info: Dict[str, Any]) -> ProviderResponse:
            instr = call_info["instructions"]
            turn = call_info["turn_index"]

            if FounderOrchestrator.AGENT_ID in instr or "Founder" in instr:
                if turn == 1:
                    return ProviderResponse(
                        id="p_orch_1",
                        model="gpt-4o",
                        output_text="",
                        tool_calls=[ProviderToolCall("p_tc1", "dispatch_project_agent", "dispatch_project_agent", json.dumps({"query": "List engineering projects"}))],
                        usage=ProviderUsage(100, 30, 130),
                    )
                else:
                    return ProviderResponse(
                        id="p_orch_2",
                        model="gpt-4o",
                        output_text="Project Status: Engineering projects are on track.",
                        tool_calls=[],
                        usage=ProviderUsage(110, 30, 140),
                    )
            elif ProjectAgent.AGENT_ID in instr or "Project" in instr:
                if turn == 2:
                    return ProviderResponse(
                        id="p_proj_1",
                        model="gpt-4o",
                        output_text="",
                        tool_calls=[ProviderToolCall("p_tc2", "get_projects", "get_projects", json.dumps({}))],
                        usage=ProviderUsage(80, 25, 105),
                    )
                else:
                    return ProviderResponse(
                        id="p_proj_2",
                        model="gpt-4o",
                        output_text="Active projects found: Enterprise Core ERP, AI Module.",
                        tool_calls=[],
                        usage=ProviderUsage(90, 30, 120),
                    )
            return ProviderResponse(id="fb", model="gpt-4o", output_text="Done", tool_calls=[], usage=ProviderUsage(10, 10, 20))

        provider = MockOpenAIResponsesProvider(handler)
        AIRunner.set_provider_override(provider)

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=None,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        res = AIRunner.execute_agent(
            db=db,
            context=context,
            agent_id="founder_orchestrator",
            message="Founder Query: List all active engineering projects.",
        )

        assert res["status"] == "COMPLETED"
        assert res["execution_id"] is not None
    finally:
        db.close()


def test_orchestration_unauthorized_delegation():
    """Verify non-founder employee cannot invoke Founder Orchestrator (RBAC 403)."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        kavitha = db.query(User).filter(User.email == "kavitha.r@humeen.com").first()

        context = AIExecutionContext(
            user=kavitha,
            company_id=company.id,
            branch_scope=None,
            is_founder=False,
            user_roles=["Employee"],
            db=db,
        )

        with pytest.raises(AIPermissionDeniedException) as ex:
            AIRunner.execute_agent(
                db=db,
                context=context,
                agent_id="founder_orchestrator",
                message="Show me company finances",
            )
        assert "not authorized for agent 'founder_orchestrator'" in str(ex.value)
    finally:
        db.close()


def test_orchestration_agent_failure_and_recovery():
    """Verify clean recovery and logging when a delegated specialist fails or raises an error."""
    ai_config.OPENAI_ENABLED = True
    ai_config.OPENAI_API_KEY = "sk-stage-e-err-test"

    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.code == "HUMEEN").first()
        founder = db.query(User).filter(User.email == "founder@humeen.com").first()

        def handler(call_info: Dict[str, Any]) -> ProviderResponse:
            instr = call_info["instructions"]
            turn = call_info["turn_index"]

            if FounderOrchestrator.AGENT_ID in instr or "Founder" in instr:
                if turn == 1:
                    # Orchestrator delegates with bad/malformed arguments
                    return ProviderResponse(
                        id="err_orch_1",
                        model="gpt-4o",
                        output_text="",
                        tool_calls=[ProviderToolCall("err_tc1", "dispatch_hr_agent", "dispatch_hr_agent", json.dumps({"query": "Check invalid branch", "branch_id": "nonexistent-branch-id"}))],
                        usage=ProviderUsage(100, 30, 130),
                    )
                else:
                    return ProviderResponse(
                        id="err_orch_2",
                        model="gpt-4o",
                        output_text="The HR Specialist encountered an invalid branch scope error, but our core systems remain stable.",
                        tool_calls=[],
                        usage=ProviderUsage(110, 30, 140),
                    )
            elif HRAgent.AGENT_ID in instr or "HR" in instr:
                return ProviderResponse(
                    id="err_hr_1",
                    model="gpt-4o",
                    output_text="Error: Branch not found",
                    tool_calls=[],
                    usage=ProviderUsage(50, 10, 60),
                )
            return ProviderResponse(id="fb", model="gpt-4o", output_text="Done", tool_calls=[], usage=ProviderUsage(10, 10, 20))

        provider = MockOpenAIResponsesProvider(handler)
        AIRunner.set_provider_override(provider)

        context = AIExecutionContext(
            user=founder,
            company_id=company.id,
            branch_scope=None,
            is_founder=True,
            user_roles=["Founder"],
            db=db,
        )

        res = AIRunner.execute_agent(
            db=db,
            context=context,
            agent_id="founder_orchestrator",
            message="Check branch status",
        )

        # Execution should complete gracefully despite the branch error
        assert res["status"] == "COMPLETED"
        assert res["execution_id"] is not None
        assert "remains stable" in res["response"] or "error" in res["response"].lower()
    finally:
        db.close()
