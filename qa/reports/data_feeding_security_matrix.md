# HUMEEN OS — Data Feeding Security Matrix (`/execute` & `/rollback`)

Tested against `http://127.0.0.1:8000/api/v1/data-feeding/*` using a real temporary batch (`SYNTH-20261204092323-674cfd`, rolled back after test):

| Email | Role | `/execute` (`confirmed=false`) | `/rollback` |
|---|---|---|---|
| `qa.founder@example.com` | Founder | `400` (authorized, requires confirmation) | Authorized |
| `qa.admin@example.com` | Super Admin | `400` (authorized, requires confirmation) | `200` (`deleted: 12`) |
| `qa.branchmanager@example.com` | Branch Manager | `403` | `403` |
| `qa.hr@example.com` | HR Manager | `403` | `403` |
| `qa.finance@example.com` | Finance Manager | `403` | `403` |
| `qa.sales@example.com` | Sales Manager | `403` | `403` |
| `qa.projectmanager@example.com` | Project Manager | `403` | `403` |
| `qa.teamlead@example.com` | Team Lead | `403` | `403` |
| `qa.employee.a@example.com` | Employee | `403` | `403` |
| `qa.employee.b@example.com` | Employee | `403` | `403` |
| `qa.client.a@example.com` | Client | `403` | `403` |
| `qa.client.b@example.com` | Client | `403` | `403` |
| `qa.demoviewer@example.com` | DEMO_VIEWER | `403` | `403` |
