import re
from typing import Iterable
from app.ai.exceptions import AIPermissionDeniedException
from app.ai.context import AIExecutionContext
from app.ai.policies import AgentRolePolicy, ToolPolicy


class AIGuardrails:
    """
    Security guardrails ensuring AI models and prompts never breach backend boundaries.
    """

    # Structural SQL/shell injection signatures (avoids blocking normal English like "select top leads from Chennai")
    FORBIDDEN_INJECTION_PATTERNS = [
        r"(;\s*(drop|alter|truncate|delete|insert|update)\s+)",
        r"\bdrop\s+(table|database|schema)\b",
        r"\balter\s+table\b",
        r"\btruncate\s+table\b",
        r"\bunion\s+(all\s+)?select\b",
        r"\bselect\s+(\*|[a-z_][a-z0-9_]*(\s*,\s*[a-z_][a-z0-9_]*)*)\s+from\s+[a-z_][a-z0-9_]*\s*(where|;|--|limit|order|group)",
        r"\binsert\s+into\s+[a-z_][a-z0-9_]*\s*(\(|values\b)",
        r"\bdelete\s+from\s+[a-z_][a-z0-9_]*\s*(where|;|$)",
        r"\bxp_cmdshell\b",
        r"\bos\.system\s*\(",
        r"\bsubprocess\.(run|popen|call)\s*\(",
    ]

    @classmethod
    def validate_input_query(cls, query: str):
        """Block prompt injection attempts seeking raw SQL or shell/OS command execution."""
        clean_q = query.lower().strip()
        for pattern in cls.FORBIDDEN_INJECTION_PATTERNS:
            if re.search(pattern, clean_q):
                raise AIPermissionDeniedException(
                    "Execution blocked: Direct SQL or OS command execution is strictly forbidden in HUMEEN OS AI."
                )

    @classmethod
    def validate_branch_access(cls, context: AIExecutionContext, target_branch_id: str):
        """Ensure non-founder users cannot query or mutate records outside their assigned branch."""
        if context.branch_scope and context.branch_scope != target_branch_id:
            raise AIPermissionDeniedException(
                f"Cross-branch access violation: User is isolated to branch {context.branch_scope}"
            )
        if context.is_founder:
            return True
        if not context.branch_scope:
            raise AIPermissionDeniedException(
                f"Cross-branch access violation: User is isolated to branch {context.branch_scope}"
            )
        return True

    @classmethod
    def validate_agent_access(cls, context: AIExecutionContext, agent_id: str):
        """Ensure the authenticated user has role authorization for the target AI agent."""
        if context.is_founder:
            return True
        if not AgentRolePolicy.is_role_authorized(agent_id, context.user_roles):
            raise AIPermissionDeniedException(
                f"Access Denied: User roles {context.user_roles} are not authorized for agent '{agent_id}'."
            )
        return True

    @classmethod
    def validate_tool_access(cls, context: AIExecutionContext, tool_name: str, allowed_tools: Iterable[str]):
        """Ensure tool is in agent's allowlist and caller has required RBAC role."""
        if tool_name not in allowed_tools:
            raise AIPermissionDeniedException(
                f"Tool '{tool_name}' is not permitted for the active agent."
            )
        if context.is_founder:
            return True
        if not ToolPolicy.is_user_authorized_for_tool(tool_name, context.user_roles):
            raise AIPermissionDeniedException(
                f"Access Denied: User roles {context.user_roles} cannot invoke tool '{tool_name}'."
            )
        return True
