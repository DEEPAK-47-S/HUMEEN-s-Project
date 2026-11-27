# HUMEEN OS — AI Usage Tracking & Budget Caps (Stage B)

## 1. Budget Gating Architecture

Before any model call or agent turn begins, `BudgetService.check_budget_or_raise` verifies company spend against the configured limits:

```
[Incoming Request] ──> [BudgetService.check_budget_or_raise()]
                                │
        ┌───────────────────────┴───────────────────────┐
        ▼                                               ▼
[Daily Spent < Limit AND                        [Daily Spent >= Limit OR
 Monthly Spent < Limit]                          Monthly Spent >= Limit]
        │                                               │
        ▼                                               ▼
[Proceed to Agent Turn]                        [Raise AIBudgetExceededException]
                                               (HTTP 429 / Structured Block)
```

---

## 2. Default Budget Caps
- **Daily Budget Cap**: `$10.00 USD` (configurable via `OPENAI_DAILY_BUDGET`)
- **Monthly Budget Cap**: `$100.00 USD` (configurable via `OPENAI_MONTHLY_BUDGET`)

---

## 3. Cost Estimation Algorithm
Costs are tracked in `AIUsageRecord` using model pricing configuration:
- `gpt-4o`: `$5.00` per 1M input tokens, `$15.00` per 1M output tokens.
- `gpt-4o-mini`: `$0.15` per 1M input tokens, `$0.60` per 1M output tokens.
- Formula:
  $$\text{Cost} = \left(\frac{\text{Input Tokens}}{1,000,000} \times \text{Input Rate}\right) + \left(\frac{\text{Output Tokens}}{1,000,000} \times \text{Output Rate}\right)$$
- If an unlisted model ID is used, the system falls back to `gpt-4o` standard rates and tags the estimation.
