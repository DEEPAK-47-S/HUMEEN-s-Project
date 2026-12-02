# HUMEEN OS — Increment 4 Requirement Traceability

- **Ref A p.10 (Sec 12: Proposal & Quotation Management):** `lead_proposals` table, backend-calculated `final_amount = quotation_amount - discount + tax`, statuses (`Draft`, `Sent`, `Under Discussion`, `Accepted`, `Rejected`, `Expired`), genuine ReportLab PDF download.
- **Ref A p.10–11 (Sec 13: Customer Conversion & Customer 360°):** `GET /api/v1/crm/clients/{client_id}/360` aggregating canonical `Client`, linked `Lead`, `LeadMeeting`s, `LeadProposal`s, `Project`s, and `Invoice`s.
