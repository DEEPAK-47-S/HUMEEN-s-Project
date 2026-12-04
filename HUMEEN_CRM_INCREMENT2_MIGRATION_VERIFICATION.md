# HUMEEN CRM Increment 2 — Migration & API Verification

- **Branch:** `demo-preview` (`7568b6e`; `main` untouched)
- **Alembic Head:** `h4b5c6d7e8f9 (head)` (revises `g3a4b5c6d7e8`)
- **Railway `/health/ready`:** `200 OK` (`{"status":"ready","database":"connected"}`)
- **Railway `GET /api/v1/crm/pipeline/stages-15`:** `200 OK`, `total: 15`, exact Reference A p.8 stage names and order:
  1. `New Lead`
  2. `Assigned`
  3. `Contact Attempted`
  4. `Contacted`
  5. `Qualified`
  6. `Interested`
  7. `Meeting Scheduled`
  8. `Meeting Completed`
  9. `Proposal Preparation`
  10. `Proposal Sent`
  11. `Negotiation`
  12. `Awaiting Customer Decision`
  13. `Converted / Won`
  14. `Lost`
  15. `Nurture / Future Opportunity`
