import re
from typing import Any, Dict
from app.ai.exceptions import AIPermissionDeniedException
from app.ai.context import AIExecutionContext


class AIGuardrails:
    """Security guardrails ensuring AI models never breach backend boundaries."""

    FORBIDDEN_SQL_PATTERNS = [
        r"\bselect\b.*\bfrom\b",
        r"\binsert\b.*\binto\b",
        r"\bupdate\b.*\bset\b",
        r"\bdelete\b.*\bfrom\b",
        r"\bdrop\b\s+(table|database)",
        r"\balter\b\s+table",
        r"\bexec\b",
        r"\bunion\b.*\bselect\b"
    ]

    @classmethod
    def validate_input_query(cls, query: str):
        """Block prompt injection attempts seeking raw SQL execution."""
        clean_q = query.lower()
        for pattern in cls.FORBIDDEN_SQL_PATTERNS:
            if re.search(pattern, clean_q):
                raise AIPermissionDeniedException(
                    "Execution blocked: Direct SQL execution is strictly forbidden in HUMEEN OS AI."
                )

    @classmethod
    def validate_branch_access(cls, context: AIExecutionContext, target_branch_id: str):
        """Ensure non-founder agents cannot query outside their branch scope."""
        if context.is_founder:
            return True
        if context.branch_scope and context.branch_scope != target_branch_id:
            raise AIPermissionDeniedException(
                f"Cross-branch access violation: User is isolated to branch {context.branch_scope}"
            )
        return True
