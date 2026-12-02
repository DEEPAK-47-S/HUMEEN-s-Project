# Payslip PDF Reference Comparison Report

- **Endpoint Verified:** `GET /api/v1/hr/payroll/payslip/{employee_code}/pdf`
- **HTTP Status:** `200 OK`
- **Content-Type:** `application/pdf`
- **Content-Disposition:** `attachment; filename="Payslip_CH-000002_December_2026.pdf"`
- **Binary Header:** `%PDF-` (`3706` bytes)
- **Cross-Employee IDOR Check:** `CH-000002` requesting `CBE-000003` -> `403 Forbidden` (PASS)
- **Playwright Browser Download (`desktop-chromium` & `mobile-chromium`):** `2 passed (22.0s)` on `demo-preview` (`fd184f5`)
- **Layout Elements Implemented:** Blue-square Humeen logo + Company Name & Address (left), `Payslip For the Month` (right), `EMPLOYEE SUMMARY` (left), green-accented `Total Net Pay` card with `Paid Days` / `LOP Days` (right), two-column `EARNINGS` & `DEDUCTIONS` rounded table with `Gross Earnings` / `Total Deductions`, full-width `TOTAL NET PAYABLE` band, Indian Rupee `Amount In Words`, centered `-- This is a system-generated document. --` footer.
