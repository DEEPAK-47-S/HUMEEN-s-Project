# HUMEEN OS — Increment 5 Requirement Traceability

Source: `HUMEEN ERP – ADVANCED CRM MODULE.pdf`, Pages 11–13 (Sections 14, 16, 18).

## 13 Database-Backed CRM Reports (Ref A, p.13, Sec 18)
1. `Lead Source Report`
2. `Qualified vs Unqualified Report`
3. `Lead Conversion Report`
4. `Lost Lead Report`
5. `Lost Reason Analysis`
6. `Follow-up Report`
7. `Meeting Report`
8. `Sales Revenue Report`
9. `Industry-wise Lead Report`
10. `Service-wise Lead Report`
11. `Customer Retention Report`
12. `Future Targeting Report`
13. `Pipeline Performance Report`

## CRM Segments & Automation (Ref A, p.11–12, Sec 14 & 16)
- `crm_segments` table + `GET/POST /api/v1/crm/segments` + `GET /api/v1/crm/segments/{id}/evaluate`
- Idempotent event-driven notifications via `notifications.source_event_id`
