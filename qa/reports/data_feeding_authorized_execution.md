# HUMEEN OS — Data Feeding Authorized Execution & Rollback

- **Founder (`qa.founder@example.com`)**:
  - `POST /api/v1/data-feeding/execute` (`confirmed=true`, `1y CH support`) -> `200 OK` (`SYNTH-20261204092849-b75232`)
  - `POST /api/v1/data-feeding/batches/SYNTH-20261204092849-b75232/rollback` -> `200 OK` (`deleted: 12`)
- **Super Admin (`qa.admin@example.com`)**:
  - `POST /api/v1/data-feeding/execute` (`confirmed=true`, `1y CH support`) -> `200 OK` (`SYNTH-20261204092850-4a0e6a`)
  - `POST /api/v1/data-feeding/batches/SYNTH-20261204092850-4a0e6a/rollback` -> `200 OK` (`deleted: 12`)
- **Unauthorized Roles**: All `11` non-Founder/Super Admin QA roles received `403 Forbidden` on both `/execute` and `/rollback`.
