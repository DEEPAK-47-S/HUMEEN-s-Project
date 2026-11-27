from typing import Optional


class AIException(Exception):
    """Base exception for AI subsystem failures."""
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class AINotConfiguredException(AIException):
    def __init__(self, message: str = "OpenAI API key is not configured."):
        super().__init__("AI_NOT_CONFIGURED", message, status_code=503)


class AIDisabledException(AIException):
    def __init__(self, message: str = "OpenAI AI subsystem is currently disabled."):
        super().__init__("AI_DISABLED", message, status_code=503)


class AIBudgetExceededException(AIException):
    def __init__(self, message: str = "OpenAI daily or monthly budget cap exceeded."):
        super().__init__("AI_BUDGET_EXCEEDED", message, status_code=429)


class AIAgentNotReadyException(AIException):
    def __init__(self, agent_id: str, message: Optional[str] = None):
        msg = message or f"Agent '{agent_id}' is not currently active."
        super().__init__("AI_AGENT_NOT_READY", msg, status_code=400)


class AIPermissionDeniedException(AIException):
    def __init__(self, message: str = "Permission denied for requested AI operation."):
        super().__init__("AI_PERMISSION_DENIED", message, status_code=403)


class AIApprovalRequiredException(AIException):
    def __init__(self, tool_name: str, approval_id: str, message: Optional[str] = None):
        msg = message or f"Level B approval required before executing '{tool_name}'."
        self.tool_name = tool_name
        self.approval_id = approval_id
        super().__init__("AI_APPROVAL_REQUIRED", msg, status_code=202)


class AIRateLimitException(AIException):
    def __init__(self, message: str = "OpenAI API rate limit reached. Please retry later."):
        super().__init__("AI_RATE_LIMIT", message, status_code=429)


class AITimeoutException(AIException):
    def __init__(self, message: str = "OpenAI request timed out."):
        super().__init__("AI_TIMEOUT", message, status_code=504)


class AIProviderException(AIException):
    def __init__(self, message: str = "OpenAI provider error occurred."):
        super().__init__("AI_PROVIDER_ERROR", message, status_code=502)
