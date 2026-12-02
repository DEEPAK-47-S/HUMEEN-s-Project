# HUMEEN OS — Advanced CRM Implementation Report (Increment 1)

- **Branch:** `demo-preview` (`17daa49`; `main` untouched)
- **Score 85 vs 90 Explanation:** Both scores are deterministic from the 7-criteria 100-point formula (`20+20+15+15+10+10+10`): the backend smoke test sent `90` (`20+20+15+15+10+5+5`), while `CrmPage.tsx` sent `85` (`20+15+15+10+10+10+5`).
- **Playwright Initial Failure (`task-13801`):** Failed due to a Playwright strict-mode violation (`getByText(/85\/100/)` matched both the success banner and the row badge). Fixed by targeting `getByText('85/100 · Hot')`, after which `task-13806` passed (`2 passed (22.1s)`).
- **Live Boundary & Duplicate-Positive Results:**
  - `DUP_POS`: `True` (`1` match)
  - `ZERO`: `0` / `Cold` / `Pending Qualification`
  - `WARM_50`: `50` / `Warm` / `Qualified`
  - `MAX_100`: `100` / `Hot` / `Qualified`
  - `OVERRIDE`: `10` / `Cold` / `Qualified` (`override_reason: "Strategic partner"`)
