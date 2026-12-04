# HUMEEN OS — MySQL 8.4 CI Failure Analysis (Run `47386387958`)

**Commit**: `088c963` | **MySQL**: `8.4.13` | **Results**: `72 passed, 29 failed, 8 errors`

## Root Cause Summary
1. **Unseeded `humeen_test` Database (28+ failures/errors)**:
   - `backend-mysql-ci.yml` ran `alembic upgrade head` but did not seed the baseline synthetic QA/demo users (`priya.d@humeen.com`, `kavitha.r@humeen.com`, etc.) or baseline company/branch records, causing `Login failed` (`401`) and `AttributeError: 'NoneType' object has no attribute 'id'`.
2. **Missing Fixtures in `test_payment_proof_accounting.py` (3 errors)**:
   - `auth_headers_client_a`, `auth_headers_client_b`, `auth_headers_finance`, and `sample_invoice_a` were referenced without local fixture definitions.
3. **Infrastructure-Dependent Test (`test_workflow_scheduler_operational_status`, 1 failure)**:
   - Asserted `'BLOCKED_BY_INFRASTRUCTURE' == 'OPERATIONAL'` when Redis/Celery worker is not running in the CI container.
