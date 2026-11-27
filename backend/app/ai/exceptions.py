from typing import Optional

class AIException(Exception):
    """Base exception for all HUMEEN OS AI operations."""
    def __init__(self, message: str, code: str = "AI_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code


class AINotConfiguredException(AIException):
    def __init__(self, message: str = "OpenAI API is not configured on this server"):
        super().__init__(message, code="AI_NOT_CONFIGURED")


class AIDisabledException(AIException):
    def __init__(self, message: str = "OpenAI Multi-Agent subsystem is currently disabled"):
        super().__init__(message, code="AI_DISABLED")


class AIBudgetExceededException(AIException):
    def __init__(self, message: str = "Daily or monthly AI budget cap reached. New requests are blocked."):
        super().__init__(message, code="AI_BUDGET_EXCEEDED")


class AIAgentNotReadyException(AIException):
    def __init__(self, agent_id: str, message: Optional[str] = None):
        msg = message or f"Specialist agent '{agent_id}' is not operational or pending business module implementation."
        super().__init__(msg, code="AGENT_NOT_READY")


class AIPermissionDeniedException(AIException):
    def __init__(self, message: str = "Action blocked by AI RBAC or branch security policy"):
        super().__init__(message, code="AI_PERMISSION_DENIED")
