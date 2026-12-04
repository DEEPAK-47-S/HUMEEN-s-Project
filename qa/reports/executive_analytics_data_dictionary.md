# HUMEEN OS — Executive Analytics Data Dictionary

| Metric | Source Table(s) | Branch Filter | Definition |
|---|---|---|---|
| `total_employees` | `employees` | `Employee.branch_id == branch_scope` | Total employee rows in scope |
| `active_employees` | `employees` | `Employee.branch_id == branch_scope` | `Employee.status == 'Active'` |
| `total_leads` | `leads` | `Lead.branch_id == branch_scope` | Total CRM leads in scope |
| `total_projects` | `projects` | `Project.branch_id == branch_scope` | Total projects in scope |
| `open_tickets` | `support_tickets` | `SupportTicket.branch_id == branch_scope` | `status IN ('OPEN', 'IN_PROGRESS')` |
| `total_receivables` | `invoices` | `Invoice.branch_id == branch_scope` | Sum of `balance_due` on unpaid/sent invoices |
| `operating_cash` | `payments` | `Payment.branch_id == branch_scope` | Sum of completed `Payment.amount` |
