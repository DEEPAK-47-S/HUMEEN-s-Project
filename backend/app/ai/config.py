import os
from decimal import Decimal
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


class AIConfig:
    # Feature toggle
    OPENAI_ENABLED: bool = os.getenv("OPENAI_ENABLED", "false").lower() in ("true", "1", "yes")

    # API credentials (strictly backend-only)
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")

    # Models
    OPENAI_DEFAULT_MODEL: str = os.getenv("OPENAI_DEFAULT_MODEL", "gpt-4o")
    OPENAI_REASONING_MODEL: str = os.getenv("OPENAI_REASONING_MODEL", "gpt-4o")
    OPENAI_REALTIME_MODEL: str = os.getenv("OPENAI_REALTIME_MODEL", "gpt-4o-realtime-preview")

    # Execution limits
    OPENAI_AGENT_MAX_TURNS: int = int(os.getenv("OPENAI_AGENT_MAX_TURNS", "10"))
    OPENAI_MAX_RETRIES: int = int(os.getenv("OPENAI_MAX_RETRIES", "2"))
    OPENAI_TIMEOUT_SECONDS: int = int(os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))

    # Budgets (USD)
    OPENAI_DAILY_BUDGET: Decimal = Decimal(os.getenv("OPENAI_DAILY_BUDGET", "10.00"))
    OPENAI_MONTHLY_BUDGET: Decimal = Decimal(os.getenv("OPENAI_MONTHLY_BUDGET", "100.00"))

    # Voice & Realtime
    OPENAI_REALTIME_ENABLED: bool = os.getenv("OPENAI_REALTIME_ENABLED", "false").lower() in ("true", "1", "yes")

    def is_configured(self) -> bool:
        """Check if OpenAI API key is present and non-empty."""
        key = getattr(self, "OPENAI_API_KEY", None)
        return bool(key and key.strip())

    def get_health_status(self) -> str:
        """
        Return honest AI subsystem health status without external network calls:
        - AI_DISABLED: Feature toggle OPENAI_ENABLED is false
        - AI_NOT_CONFIGURED: OPENAI_API_KEY is missing/empty
        - AI_READY: Feature enabled and OpenAI key configured with implemented agents
        """
        if not getattr(self, "OPENAI_ENABLED", False):
            return "AI_DISABLED"
        if not self.is_configured():
            return "AI_NOT_CONFIGURED"
        return "AI_READY"


ai_config = AIConfig()
