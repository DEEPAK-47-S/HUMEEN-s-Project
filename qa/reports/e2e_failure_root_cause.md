# HUMEEN OS — E2E Failure Root Cause (`qa/verify_rc_e2e.mjs`)

- **Symptom**: `qa/verify_rc_e2e.mjs` exited with code `1` (`Total console errors: 1`).
- **Root Cause**: In `frontend/src/pages/SettingsPage.tsx` (`SuperAdminDataFeedCard`, line 218), the batch history `.map((h) => ...)` used `key={h.id}` and `h.batch_tag`, which were `undefined` after switching `/auth/data-feed/history` to `/data-feeding/batches` (which returns `h.batch_id`). React logged `Warning: Each child in a list should have a unique "key" prop` as a console error.
- **Fix**: Updated `SettingsPage.tsx` to use `key={h.batch_id || h.id}` and `h.batch_id || h.batch_tag`.
- **Verification**: Re-ran `node qa/verify_rc_e2e.mjs` -> exited with code `0`, `Total console errors: 0`.
