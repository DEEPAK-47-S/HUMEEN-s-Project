# HUMEEN OS — Shared Data Foundation (Phase 1)

**Database:** MySQL 8.4 ONLY (SQLAlchemy + Alembic)
**Migration:** `g3a4b5c6d7e8_phase1_shared_foundation.py` (revises `f2839f85ff3b`)

## Canonical Entities Reused
- `Company`, `LegalEntity`, `Branch` (`CH` / `@humeench.com`, `CBE` / `@humeencbe.com`), `Department`, `Designation` (`core.py`)
- `User`, `Role`, `Permission`, `UserRole`, `RolePermission`, `UserSession`, `AuditLog` (`identity.py`)
- `Employee`, `EmployeeProfile` (`employee.py`)
- `LeadSource`, `SalesPipeline`, `PipelineStage`, `Lead`, `LeadActivity`, `LeadFollowUp`, `Client`, `ClientContact`, `Deal`, `Contract`, `SalesNote` (`crm.py`)
- `Project`, `ProjectMember`, `ProjectMilestone`, `ProjectTask`, `ProjectSubtask`, `TaskDependency`, `TaskComment`, `TaskAttachment`, `TaskTimeEntry`, `ProjectApproval`, `DailyWorkReport`, `ProjectBudget` (`projects.py`)
- `Invoice`, `InvoiceItem`, `Payment`, `CashFlowEntry` (`finance.py`)
- `Vendor`, `PurchaseRequest`, `PurchaseRequestItem`, `PurchaseOrder`, `InventoryItem`, `StockMovement` (`procurement.py`)

## Canonical Entities Added (`backend/app/models/shared.py`)
- `ProjectService` (`project_services`): completes `Project -> Service -> Phase -> Milestone -> Task -> Subtask` hierarchy.
- `ProjectPhase` (`project_phases`): ordered phases linked to `projects` and `project_services`.
- `CalendarEvent` (`calendar_events`): centralized calendar with `INTERNAL` vs `CLIENT_VISIBLE` visibility.
- `Notification` (`notifications`): deduplicated (`source_event_id` unique) event-driven notifications.
