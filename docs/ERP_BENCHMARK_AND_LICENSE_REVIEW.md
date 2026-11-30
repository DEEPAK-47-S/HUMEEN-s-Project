# HUMEEN OS — ERP Benchmark & License Review

**Document Version:** 1.0  
**Date:** 2026-11-29  
**Review Type:** Architecture, Open Source License Compliance, and Benchmark Analysis

---

## 1. Executive Summary

This document reviews the architectural and functional patterns of leading open-source ERP systems (ERPNext, Odoo Community, Dolibarr) and AI assistant frameworks (Frappe Flow) to establish clear engineering benchmarks for **HUMEEN OS**.

In strict accordance with intellectual property guidelines, **no proprietary or copyleft (GPL-3.0 / LGPL-3.0) source code has been copied into HUMEEN OS**. Instead, architectural design patterns, schema conventions, and permission enforcement models are adapted as original, clean-room implementations using HUMEEN OS's native stack: **FastAPI (Python 3.12), SQLAlchemy 2.x, MySQL 8.4, and React 18 / TypeScript / Vite**.

---

## 2. ERP System Benchmark Matrix

| ERP System | Core Strengths Analyzed | License | Adoption Decision in HUMEEN OS | Source / Reference |
| :--- | :--- | :---: | :--- | :--- |
| **ERPNext** (Frappe) | Unified DocType workflow, integrated CRM-to-Accounting, Project profitability, Asset lifecycle. | **GPL-3.0** | **Pattern Only.** Adopted schema conventions for connected business events (e.g. Lead $\to$ Client $\to$ Project) and multi-currency registers. *Zero source code copied.* | [ERPNext GitHub](https://github.com/frappe/erpnext) |
| **Odoo Community** | Multi-company & multi-branch isolation, record-level security rules, clean modular application structure. | **LGPL-3.0** | **Pattern Only.** Adopted multi-branch tenant scoping (`company_id` + `branch_id`) on all SQL queries and API endpoints. *Zero source code copied.* | [Odoo GitHub](https://github.com/odoo/odoo) |
| **Dolibarr** | Practical SME business forms, quote-to-invoice workflows, straightforward document linking. | **GPL-3.0** | **Pattern Only.** Adopted lightweight, zero-bloat UX for invoices, POs, and daily work reports. *Zero source code copied.* | [Dolibarr GitHub](https://github.com/Dolibarr/dolibarr) |
| **Frappe Flow** | Permission-aware AI assistant querying business DocTypes under active user's permissions. | **Beta** | **Pattern Only.** Implemented authenticated `AIExecutionContext` ensuring AI tools cannot exceed the human user's RBAC roles. *Zero source code copied.* | [Frappe Flow Docs](https://docs.frappe.io/framework/flow/introduction) |
| **shadcn/ui** | Accessible, composable Tailwind UI components. | **MIT** | Evaluated. Current Tailwind CSS + Lucide React implementation in HUMEEN OS is lightweight, responsive, and sufficient. | [shadcn/ui](https://github.com/shadcn-ui/ui) |
| **TanStack Table** | Headless table sorting, pagination, and filtering. | **MIT** | Available as reference for high-density enterprise grid rendering. | [TanStack Table](https://tanstack.com/table/latest) |

---

## 3. License Review & Intellectual Property Safeguards

1. **GPL-3.0 & LGPL-3.0 Isolation:**
   - ERPNext, Dolibarr, and Odoo contain GPL/LGPL licensed code. Copying their files, classes, or templates directly into HUMEEN OS would create complex copyleft obligations.
   - **Verification:** All HUMEEN OS backend services, models, and frontend components are 100% original code tailored to the HUMEEN OS architecture.

2. **Enterprise / Proprietary Code Restrictions:**
   - Odoo Enterprise and proprietary ERP modules are strictly avoided. No proprietary assets, icons, or subscription features have been scraped or incorporated.

3. **Permissive Open Source Libraries:**
   - HUMEEN OS relies exclusively on well-vetted, permissively licensed open-source packages:
     - FastAPI (MIT)
     - SQLAlchemy (MIT)
     - Pydantic (MIT)
     - Lucide React (ISC)
     - React & Vite (MIT)
     - Tailwind CSS (MIT)

---

## 4. Key Architectural Patterns Adopted in HUMEEN OS

1. **Role-Based Record Scoping (from Odoo & Frappe):**
   - Every database query automatically filters by `company_id` and, where applicable, `branch_id` and assigned roles. Technical administrators cannot view payroll or sensitive HR records without explicit domain roles.

2. **Connected Business Workflows (from ERPNext):**
   - Lead Qualification $\to$ Client Conversion $\to$ Project Provisioning.
   - Attendance Close $\to$ Payroll Review $\to$ Payslip Release.
   - Purchase Request $\to$ Purchase Order $\to$ Goods Receipt $\to$ Inventory Register.

3. **Human-in-the-Loop Governance (AI Benchmark):**
   - Read operations and safe drafting (Level A) execute automatically.
   - Financial transactions, role changes, and statutory payroll releases (Level B) create immutable approval records requiring an authorized second human to approve.
