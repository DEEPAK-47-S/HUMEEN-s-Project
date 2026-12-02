# HUMEEN OS — 11-Role Access Control Matrix

| Role | CRM | HRM & ATS | Finance & Accounting | Project Manager Portal | Employee Portal | Client Portal |
| --- | --- | --- | --- | --- | --- | --- |
| **1. Founder** | Full + 13 Reports | Full + 20 Reports | Full + 30 Reports + Journal | Full | Full | Full |
| **2. Super Admin** | Full + 13 Reports | Full + 20 Reports | Full + 30 Reports + Journal | Full | Full | Full |
| **3. Branch Manager** | Branch-scoped | Branch-scoped + 20 Reports | Branch-scoped + 30 Reports | Branch-scoped | Own | — |
| **4. HR Manager** | Read | Full + Exit + 20 Reports | — | — | Own | — |
| **5. Finance Manager** | Read | Payroll | Full + Journal + 30 Reports | — | Own | — |
| **6. Sales Manager** | Full + Lost + Proposals + 13 Reports | — | — | — | Own | — |
| **7. Project Manager** | — | — | — | Full (Assigned) | Own | — |
| **8. Team Leader** | — | — | — | Team-scoped | Own | — |
| **9. Employee** | `403` on 13 Reports / Lost | Own 360° `200`, Other `403`, Exit `403` | `403` on Journal & 30 Reports | Assigned Tasks | Own (`200`) | — |
| **10. Client** | — | — | Own Invoices | Client-visible only | — | Own (`client_id` scoped) |
| **11. DEMO_VIEWER** | Read-only (`403` on writes) | Read-only | Read-only | Read-only | Read-only | Read-only |
