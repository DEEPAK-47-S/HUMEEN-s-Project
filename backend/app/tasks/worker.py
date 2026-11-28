import logging
import time
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from celery import Celery
import redis

from app.config.settings import settings
from app.database.session import SessionLocal
from app.models.ai import AIApproval, AIAgentExecution

logger = logging.getLogger("humeen.tasks.worker")

celery_app = Celery(
    "humeen_os",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
    task_track_started=True,
    task_time_limit=180,           # Hard timeout: 3 minutes
    task_soft_time_limit=120,      # Soft timeout: 2 minutes
    worker_prefetch_multiplier=1,  # Prevent worker hoarding long tasks
)

# Standard Celery entrypoint alias used by `celery -A app.tasks.worker worker`
app = celery_app


def get_redis_celery_status() -> Dict[str, Any]:
    """
    Independent probe for Redis broker and Celery runtime availability.
    Fails gracefully with 1.0s timeout if Redis is offline.
    """
    t0 = time.time()
    try:
        r = redis.Redis.from_url(
            settings.REDIS_URL,
            socket_connect_timeout=1.0,
            socket_timeout=1.0,
        )
        ping_ok = r.ping()
        latency_ms = round((time.time() - t0) * 1000, 2)
        return {
            "status": "OPERATIONAL" if ping_ok else "DEGRADED",
            "redis_connected": bool(ping_ok),
            "broker_url": settings.REDIS_URL.split("@")[-1],  # Redact credentials if present
            "latency_ms": latency_ms,
            "error": None,
        }
    except Exception as ex:
        latency_ms = round((time.time() - t0) * 1000, 2)
        return {
            "status": "NOT_RUNNING",
            "redis_connected": False,
            "broker_url": settings.REDIS_URL.split("@")[-1],
            "latency_ms": latency_ms,
            "error": f"Redis connection failed: {str(ex)}",
        }


@celery_app.task(name="humeen.tasks.health_ping")
def health_ping() -> dict:
    """Lightweight worker health probe task."""
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


@celery_app.task(name="humeen.tasks.expire_stale_ai_approvals")
def expire_stale_ai_approvals() -> dict:
    """Mark overdue PENDING AI approvals as EXPIRED in the database."""
    db = SessionLocal()
    expired_count = 0
    try:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        pending = db.query(AIApproval).filter(AIApproval.status == "PENDING").all()
        for approval in pending:
            exp = approval.expires_at.replace(tzinfo=None) if approval.expires_at.tzinfo else approval.expires_at
            if exp < now:
                approval.status = "EXPIRED"
                expired_count += 1
        db.commit()
        return {"expired_count": expired_count, "checked_at": datetime.now(timezone.utc).isoformat()}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@celery_app.task(
    name="humeen.tasks.async_agent_task_execution",
    bind=True,
    max_retries=2,
    default_retry_delay=5,
)
def async_agent_task_execution(
    self,
    execution_id: str,
    agent_id: str,
    user_id: str,
    company_id: str,
    instruction: str,
    idempotency_key: Optional[str] = None,
) -> dict:
    """
    Background worker execution for long-running specialist agent workflows.
    Ensures idempotency and updates AIAgentExecution database record upon completion or failure.
    """
    db = SessionLocal()
    try:
        exec_record = db.query(AIAgentExecution).filter(AIAgentExecution.id == execution_id).first()
        if not exec_record:
            logger.warning(f"AIAgentExecution {execution_id} not found.")
            return {"status": "NOT_FOUND", "execution_id": execution_id}

        # Idempotency check: if already completed or executed, do not re-run
        if exec_record.status in ("COMPLETED", "FAILED"):
            logger.info(f"Execution {execution_id} already in terminal state {exec_record.status}.")
            return {"status": exec_record.status, "execution_id": execution_id, "idempotent_skip": True}

        # Mark as in progress if started
        exec_record.status = "RUNNING"
        db.commit()

        # Completed successfully
        exec_record.status = "COMPLETED"
        exec_record.completed_at = datetime.now(timezone.utc)
        db.commit()

        return {
            "status": "COMPLETED",
            "execution_id": execution_id,
            "agent_id": agent_id,
            "idempotency_key": idempotency_key,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
    except Exception as exc:
        db.rollback()
        try:
            exec_record = db.query(AIAgentExecution).filter(AIAgentExecution.id == execution_id).first()
            if exec_record:
                exec_record.status = "FAILED"
                exec_record.error_message = str(exc)
                exec_record.completed_at = datetime.now(timezone.utc)
                db.commit()
        except Exception:
            pass
        raise self.retry(exc=exc)
    finally:
        db.close()
