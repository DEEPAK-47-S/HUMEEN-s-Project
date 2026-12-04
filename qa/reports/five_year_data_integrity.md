# HUMEEN OS — Five-Year Historical Data Integrity (`humeen_erp`)

Direct SQL audit against local MySQL 8.4 (`humeen_erp`):

| Table | CH Count | CBE Count | Combined | Earliest Date | Latest Date |
|---|---:|---:|---:|---|---|
| `employees` | 17 | 8 | 25 | `2022-12-05` | `2026-07-11` |
| `invoices` | 87 | 62 | 149 | `2022-01-03` | `2026-11-04` |
| `payments` | 64 | 45 | 109 | `2022-02-09` | `2026-11-11` |
| `leads` | 171 | 122 | 293 | `2025-08-15 10:30:00` | `2026-12-04 08:59:25` |
| `projects` | 23 | 17 | 40 | `2025-03-10 09:00:00` | `2026-12-04 08:59:25` |
| `support_tickets` | 85 | 61 | 146 | `2026-12-04 08:26:06` | `2026-12-04 08:59:25` |

- **Foreign-Key Integrity**: `orphan_payments = 0`.
- **Gap Note**: `invoices` and `payments` span ~5 years (`2022-01` to `2026-11`); `employees`, `leads`, `projects`, and `support_tickets` have synthetic/baseline records but do not all backdate to `2021-12-04`.
