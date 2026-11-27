import uuid
from typing import Optional, Dict
from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.ai import AIUsageRecord


class UsageService:
    # Standard pricing model estimates ($ per 1M tokens)
    MODEL_PRICING = {
        "gpt-4o": {
            "input_per_m": Decimal("5.00"),
            "output_per_m": Decimal("15.00")
        },
        "gpt-4o-mini": {
            "input_per_m": Decimal("0.15"),
            "output_per_m": Decimal("0.60")
        }
    }

    @classmethod
    def estimate_cost(cls, model: str, tokens_input: int, tokens_output: int) -> Decimal:
        pricing = cls.MODEL_PRICING.get(model, cls.MODEL_PRICING["gpt-4o"])
        input_cost = (Decimal(tokens_input) / Decimal(1_000_000)) * pricing["input_per_m"]
        output_cost = (Decimal(tokens_output) / Decimal(1_000_000)) * pricing["output_per_m"]
        return round(input_cost + output_cost, 4)

    @staticmethod
    def record_usage(
        db: Session,
        company_id: str,
        user_id: Optional[str],
        agent_id: str,
        model: str,
        tokens_input: int,
        tokens_output: int,
        endpoint: str = "responses",
        conversation_id: Optional[str] = None,
        execution_id: Optional[str] = None,
        request_success: bool = True,
        error_type: Optional[str] = None
    ) -> AIUsageRecord:
        cost = UsageService.estimate_cost(model, tokens_input, tokens_output)
        record = AIUsageRecord(
            id=str(uuid.uuid4()),
            company_id=company_id,
            user_id=user_id,
            conversation_id=conversation_id,
            execution_id=execution_id,
            agent_id=agent_id,
            model=model,
            endpoint=endpoint,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            tokens_total=tokens_input + tokens_output,
            estimated_cost=cost,
            request_success=request_success,
            error_type=error_type
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    # Backward-compatible alias
    log_usage = record_usage
