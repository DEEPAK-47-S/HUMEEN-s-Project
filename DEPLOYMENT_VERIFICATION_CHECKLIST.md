# HUMEEN OS — DEPLOYMENT VERIFICATION CHECKLIST

Use this checklist to verify your deployment before sharing the public demo link with clients:

- [ ] **Frontend Build Verification:**
  - Ran `npm run build` inside `frontend/` with zero TypeScript errors.
  - Verified `dist/` directory contains `index.html` and `assets/`.
  - Confirmed `_redirects` file is present in `dist/` for SPA route handling.
  
- [ ] **No Secrets in Bundles:**
  - Checked `dist/assets/*.js` for raw `sk-proj-` or database passwords. None present.
  
- [ ] **Railway Backend Service:**
  - Backend responds to `GET /api/v1/health` with HTTP 200.
  - CORS settings permit the `*.pages.dev` domain.
  
- [ ] **Database & Migrations:**
  - Alembic migrations (`alembic upgrade head`) completed cleanly.
  - Seeded initial demo users (`seed.py`).
  
- [ ] **Authentication Flow:**
  - Logged in as `founder@humeen.com` on the public URL.
  - JWT token saved in localStorage and sent via `Authorization: Bearer <token>`.
  
- [ ] **Mobile & Responsive Test:**
  - Opened public `pages.dev` URL on a mobile device.
  - Verified Mobile Bottom Navigation and "More" 18-module drawer.
