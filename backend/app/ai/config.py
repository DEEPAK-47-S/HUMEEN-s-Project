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

    def get_masked_key(self) -> Optional[str]:
        """Return masked key for safe display (e.g. sk-...9a4f)."""
        key = getattr(self, "OPENAI_API_KEY", None)
        if not key or not key.strip():
            return None
        stripped = key.strip()
        if len(stripped) <= 8:
            return "sk-••••••••"
        return f"{stripped[:3]}••••••••{stripped[-4:]}"

    def update_config(
        self,
        api_key: Optional[str] = None,
        is_enabled: Optional[bool] = None,
        default_model: Optional[str] = None,
        reasoning_model: Optional[str] = None,
        realtime_model: Optional[str] = None,
        realtime_enabled: Optional[bool] = None,
        daily_budget: Optional[Decimal] = None,
        monthly_budget: Optional[Decimal] = None,
    ):
        """Update runtime AI settings and persist to backend .env safely."""
        env_updates = {}
        if api_key is not None and api_key.strip():
            self.OPENAI_API_KEY = api_key.strip()
            env_updates["OPENAI_API_KEY"] = self.OPENAI_API_KEY
        if is_enabled is not None:
            self.OPENAI_ENABLED = bool(is_enabled)
            env_updates["OPENAI_ENABLED"] = "true" if self.OPENAI_ENABLED else "false"
        if default_model:
            self.OPENAI_DEFAULT_MODEL = default_model
            env_updates["OPENAI_DEFAULT_MODEL"] = default_model
        if reasoning_model:
            self.OPENAI_REASONING_MODEL = reasoning_model
            env_updates["OPENAI_REASONING_MODEL"] = reasoning_model
        if realtime_model:
            self.OPENAI_REALTIME_MODEL = realtime_model
            env_updates["OPENAI_REALTIME_MODEL"] = realtime_model
        if realtime_enabled is not None:
            self.OPENAI_REALTIME_ENABLED = bool(realtime_enabled)
            env_updates["OPENAI_REALTIME_ENABLED"] = "true" if self.OPENAI_REALTIME_ENABLED else "false"
        if daily_budget is not None:
            self.OPENAI_DAILY_BUDGET = Decimal(str(daily_budget))
            env_updates["OPENAI_DAILY_BUDGET"] = str(self.OPENAI_DAILY_BUDGET)
        if monthly_budget is not None:
            self.OPENAI_MONTHLY_BUDGET = Decimal(str(monthly_budget))
            env_updates["OPENAI_MONTHLY_BUDGET"] = str(self.OPENAI_MONTHLY_BUDGET)

        # Update .env if present
        env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env")
        if os.path.exists(env_path) and env_updates:
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                new_lines = []
                keys_written = set()
                for line in lines:
                    key = line.split("=")[0].strip() if "=" in line else ""
                    if key in env_updates:
                        new_lines.append(f"{key}={env_updates[key]}\n")
                        keys_written.add(key)
                    else:
                        new_lines.append(line)
                for k, v in env_updates.items():
                    if k not in keys_written:
                        new_lines.append(f"{k}={v}\n")
                with open(env_path, "w", encoding="utf-8") as f:
                    f.writelines(new_lines)
            except Exception:
                pass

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
