from datetime import datetime, timezone, date
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.ai import AIUsageRecord
from app.ai.config import ai_config
from app.ai.exceptions import AIBudgetExceededException
from app.ai.schemas.usage import BudgetStatusResponse


class BudgetService:
    @staticmethod
    def get_budget_status(db: Session, company_id: str) -> BudgetStatusResponse:
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).replace(tzinfo=None)
        month_start = today_start.replace(day=1)

        # Aggregate daily spent
        daily_spent_query = db.query(
            func.coalesce(func.sum(AIUsageRecord.estimated_cost), Decimal("0.0000")),
            func.count(AIUsageRecord.id),
            func.coalesce(func.sum(AIUsageRecord.tokens_total), 0)
        ).filter(
            AIUsageRecord.company_id == company_id,
            AIUsageRecord.created_at >= today_start
        ).first()

        daily_spent = daily_spent_query[0] if daily_spent_query else Decimal("0.0000")
        daily_reqs = daily_spent_query[1] if daily_spent_query else 0
        daily_tokens = daily_spent_query[2] if daily_spent_query else 0

        # Aggregate monthly spent
        monthly_spent_query = db.query(
            func.coalesce(func.sum(AIUsageRecord.estimated_cost), Decimal("0.0000"))
        ).filter(
            AIUsageRecord.company_id == company_id,
            AIUsageRecord.created_at >= month_start
        ).first()

        monthly_spent = monthly_spent_query[0] if monthly_spent_query else Decimal("0.0000")

        daily_budget = ai_config.OPENAI_DAILY_BUDGET
        monthly_budget = ai_config.OPENAI_MONTHLY_BUDGET

        daily_remaining = max(Decimal("0.0000"), daily_budget - daily_spent)
        monthly_remaining = max(Decimal("0.0000"), monthly_budget - monthly_spent)

        limit_exceeded = (daily_spent >= daily_budget) or (monthly_spent >= monthly_budget)

        return BudgetStatusResponse(
            daily_budget_usd=daily_budget,
            daily_spent_usd=daily_spent,
            daily_remaining_usd=daily_remaining,
            monthly_budget_usd=monthly_budget,
            monthly_spent_usd=monthly_spent,
            monthly_remaining_usd=monthly_remaining,
            budget_limit_exceeded=limit_exceeded,
            total_requests_today=daily_reqs,
            total_tokens_today=daily_tokens
        )

    @staticmethod
    def check_budget_or_raise(db: Session, company_id: str):
        """Block execution if the daily or monthly limit is exceeded."""
        status = BudgetService.get_budget_status(db, company_id)
        if status.budget_limit_exceeded:
            raise AIBudgetExceededException(
                f"Budget limit reached. Daily: ${status.daily_spent_usd:.2f}/${status.daily_budget_usd:.2f}, "
                f"Monthly: ${status.monthly_spent_usd:.2f}/${status.monthly_budget_usd:.2f}."
            )
