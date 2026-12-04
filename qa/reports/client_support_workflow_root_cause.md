# HUMEEN OS — Client Support Ticket 403 Root Cause

- **Test**: `test_client_a_b_support_ticket_isolation` (`POST /api/v1/support/tickets` as `qa.client.a@example.com`)
- **Root Cause**: `backend/app/api/v1/support.py` (`create_ticket`, lines 171-175) resolves `Client` by `Client.email == current_user.email` and returns `403 Access denied` if no `clients` row exists. `qa.client.a@example.com` and `qa.client.b@example.com` had `users` rows but no corresponding `clients` rows in `humeen_erp`.
- **Fix**: Provisioned `clients` rows for `qa.client.a@example.com` and `qa.client.b@example.com` in `humeen_erp` (`CH` branch).
- **Verification**: `pytest qa/scenario_1500_tests/test_multi_user_workflows.py -v` -> **`3 passed in 1.82s`** (Client A creates ticket, Client B receives `403/404`, synthetic ticket cleaned up).
