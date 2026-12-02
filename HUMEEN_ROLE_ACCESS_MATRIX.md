# HUMEEN OS — 11-Role Access Control Matrix (Live Railway Verified)

| Role | CRM13 | HR20 | FIN30 | Journal Post | Additional Verified Checks |
| --- | --- | --- | --- | --- | --- |
| **1. Founder** | `200` | `200` | `200` | `200` | Full access + Exit `200` |
| **2. Super Admin** | `200` | `200` | `200` | `200` | Full access |
| **3. Branch Manager** | `200` | `200` | `200` | `403` | Branch-scoped |
| **4. HR Manager** | `403` | `200` | `403` | `403` | HR-scoped |
| **5. Finance Manager** | `200` | `403` | `200` | `200` | Finance-scoped |
| **6. Sales Manager** | `200` | `403` | `403` | `403` | CRM-scoped |
| **7. Project Manager** | `403` | `403` | `403` | `403` | Project-scoped |
| **8. Team Lead** | `403` | `403` | `403` | `403` | Team-scoped |
| **9. Employee** | `403` | `403` | `403` | `403` | Own 360° `200`, Other 360° `403`, Exit `403` |
| **10. Client** | — | — | `403` | — | Foreign 360° `403`, Foreign Project `403`, Foreign Hierarchy `403` |
| **11. DEMO_VIEWER** | — | — | — | `403` | `GET /crm/leads=200`, `GET /projects=200`, `GET /employees=200`; `POST` leads/segments/journal `403` |
