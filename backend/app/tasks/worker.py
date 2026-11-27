import logging
from datetime import datetime, timezone
from celery import Celery

from app.config.settings import settings
from app.database.session import SessionLocal
from app.models.ai import AIApproval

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
)

# Standard Celery entrypoint alias used by `celery -A app.tasks.worker worker`
app = celery_app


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
        return {"expired_count": expired_count}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
