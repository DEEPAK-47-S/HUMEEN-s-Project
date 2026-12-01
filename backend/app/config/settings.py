import os
import secrets
from dotenv import load_dotenv

load_dotenv()

class Settings:
    PROJECT_NAME: str = os.getenv("PROJECT_NAME", "HUMEEN OS")
    VERSION: str = os.getenv("VERSION", "1.0.0")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")

    # Database (MySQL-only architecture)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    if not DATABASE_URL:
        raise RuntimeError(
            "CRITICAL: DATABASE_URL must be configured with a MySQL connection string "
            "(e.g. mysql+pymysql://user:password@localhost:3306/humeen_os). SQLite is not supported."
        )

    # JWT Security — Require explicit SECRET_KEY in production
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    if not SECRET_KEY:
        if ENVIRONMENT == "production":
            raise RuntimeError("CRITICAL: SECRET_KEY must be set in production environment!")
        # Ephemeral dev fallback if .env is missing
        SECRET_KEY = "dev_only_" + secrets.token_hex(16)

    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

    # Redis & Celery
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")

    # OpenAI AI & Voice
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL_REASONING: str = os.getenv("OPENAI_MODEL_REASONING", "gpt-4o")
    OPENAI_MODEL_VOICE: str = os.getenv("OPENAI_MODEL_VOICE", "gpt-4o-realtime-preview")

settings = Settings()
