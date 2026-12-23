from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional, Dict, Any
from datetime import date, timedelta

from app.database.session import get_db
from app.models.core import Company, Branch, Department
from app.models.employee import Employee
from app.models.crm import Lead
from app.models.projects import Project
from app.models.leave import LeaveApplication
from app.models.support import SupportTicket
from app.services.finance_service import FinanceService
from app.middleware.auth_middleware import get_current_user, get_branch_scope, get_user_roles

router = APIRouter()

@router.get("/overview", summary="Real-time Executive Dashboard Overview")
def get_dashboard_overview(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    roles = get_user_roles(current_user, db)
    comp = db.query(Company).first()
    comp_id = comp.id if comp else "default-company"
    
    # Live counts from database
    emp_query = db.query(Employee)
    lead_query = db.query(Lead)
    proj_query = db.query(Project)
    leave_query = db.query(LeaveApplication)
    ticket_query = db.query(SupportTicket).filter(SupportTicket.status.in_(["OPEN", "IN_PROGRESS"]))
    
    if branch_scope:
        emp_query = emp_query.filter(Employee.branch_id == branch_scope)
        lead_query = lead_query.filter(Lead.branch_id == branch_scope)
        proj_query = proj_query.filter(Project.branch_id == branch_scope)
        ticket_query = ticket_query.filter(SupportTicket.branch_id == branch_scope)
    
    total_employees = emp_query.count()
    active_employees = emp_query.filter(Employee.status == "Active").count()
    total_leads = lead_query.count()
    total_projects = proj_query.count()
    pending_leaves = leave_query.filter(LeaveApplication.status == "Pending").count()
    open_tickets = ticket_query.count()

    # Financial telemetry from real database ledger
    fin_summary = FinanceService.get_financial_summary(db, comp_id, branch_scope)
    
    # Branch statistics
    branches = db.query(Branch).filter(Branch.is_active == True).all()
    branch_stats = []
    for b in branches:
        count = db.query(Employee).filter(Employee.branch_id == b.id).count()
        branch_stats.append({
            "branch_id": b.id,
            "branch_name": b.name,
            "branch_code": b.code,
            "headcount": count
        })

    # Department statistics
    departments = db.query(Department).all()
    dept_stats = []
    for d in departments:
        count = db.query(Employee).filter(Employee.department_id == d.id).count()
        dept_stats.append({
            "department_id": d.id,
            "department_name": d.name,
            "headcount": count
        })

    return {
        "user_email": current_user.email,
        "roles": roles,
        "branch_scope": branch_scope or "ALL_BRANCHES",
        "metrics": {
            "total_employees": total_employees,
            "active_employees": active_employees,
            "total_branches": len(branches),
            "total_departments": len(departments),
            "total_leads": total_leads,
            "total_projects": total_projects,
            "pending_leaves": pending_leaves,
            "total_receivables": fin_summary["total_receivables"],
            "operating_cash": fin_summary["net_operating_cash"],
            "open_tickets": open_tickets,
        },
        "branch_distribution": branch_stats,
        "department_distribution": dept_stats
    }


@router.get("/founder-analytics", summary="Exclusive Founder Daily/Monthly/Yearly & Historical As-Of Analytics")
def get_founder_analytics(
    period: str = Query("monthly", pattern="^(daily|weekly|monthly|yearly)$"),
    branch_id: Optional[str] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    as_of: Optional[str] = Query(None, description="ISO timestamp in Asia/Kolkata for historical snapshot"),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    from datetime import datetime
    from fastapi import HTTPException
    roles = get_user_roles(current_user, db)
    allowed_analytics_roles = {"Founder", "Super Admin", "Branch Manager", "HR Manager", "Finance Manager", "Sales Manager", "Project Manager"}
    if not allowed_analytics_roles.intersection(set(roles)):
        raise HTTPException(status_code=403, detail="Analytics access denied for this role.")
    if "Founder" not in roles and "Super Admin" not in roles:
        branch_id = current_user.default_branch_id

    from app.models.finance import Invoice, Payment
    from app.models.support import SupportTicket
    from app.models.identity import AuditLog

    branch_ids: Optional[List[str]] = None
    if branch_id and branch_id.upper() != "ALL":
        b_matches = db.query(Branch).filter((Branch.id == branch_id) | (Branch.code == branch_id.upper())).all()
        branch_ids = [b.id for b in b_matches] if b_matches else [branch_id]

    as_of_dt: Optional[datetime] = None
    if as_of:
        try:
            as_of_dt = datetime.fromisoformat(as_of.replace("Z", ""))
        except ValueError:
            as_of_dt = None

    today = as_of_dt.date() if as_of_dt else date.today()
    if not end_date:
        end_date = today
    if not start_date:
        if period == "daily":
            start_date = end_date - timedelta(days=30)
        elif period == "weekly":
            start_date = end_date - timedelta(days=28)
        elif period == "monthly":
            start_date = end_date - timedelta(days=365)
        else:
            start_date = end_date - timedelta(days=365 * 5)

    inv_q = db.query(Invoice).filter(Invoice.issue_date >= start_date, Invoice.issue_date <= end_date)
    pay_q = db.query(Payment).filter(Payment.payment_date >= start_date, Payment.payment_date <= end_date)
    lead_q = db.query(Lead)
    emp_q = db.query(Employee)
    proj_q = db.query(Project)
    ticket_q = db.query(SupportTicket)
    audit_q = db.query(AuditLog)

    if as_of_dt:
        lead_q = lead_q.filter(Lead.created_at <= as_of_dt)
        emp_q = emp_q.filter(Employee.created_at <= as_of_dt)
        proj_q = proj_q.filter(Project.created_at <= as_of_dt)
        ticket_q = ticket_q.filter(SupportTicket.created_at <= as_of_dt)
        audit_q = audit_q.filter(AuditLog.created_at <= as_of_dt)

    if branch_ids:
        inv_q = inv_q.filter(Invoice.branch_id.in_(branch_ids))
        pay_q = pay_q.filter(Payment.branch_id.in_(branch_ids))
        lead_q = lead_q.filter(Lead.branch_id.in_(branch_ids))
        emp_q = emp_q.filter(Employee.branch_id.in_(branch_ids))
        proj_q = proj_q.filter(Project.branch_id.in_(branch_ids))
        ticket_q = ticket_q.filter(SupportTicket.branch_id.in_(branch_ids))

    invoices = inv_q.all()
    payments = pay_q.all()
    employees = emp_q.all()
    projects = proj_q.all()
    leads = lead_q.all()
    tickets = ticket_q.all()

    invoiced_revenue = float(sum((i.total_amount or 0) for i in invoices))
    paid_revenue = float(sum((p.amount or 0) for p in payments))

    branches = {b.id: b.code for b in db.query(Branch).all()}
    depts = {d.id: d.name for d in db.query(Department).all()}

    def count_by(items, key_fn):
        counts: Dict[str, int] = {}
        for item in items:
            raw_k = key_fn(item)
            if raw_k is None:
                k = "Unassigned"
            elif hasattr(raw_k, "value"):
                k = str(raw_k.value)
            elif hasattr(raw_k, "name"):
                k = str(raw_k.name)
            else:
                k = str(raw_k)
            counts[k] = counts.get(k, 0) + 1
        return [{"name": k, "value": v} for k, v in counts.items()]

    rev_by_branch: Dict[str, float] = {}
    for i in invoices:
        b_code = branches.get(i.branch_id, "HQ")
        rev_by_branch[b_code] = rev_by_branch.get(b_code, 0.0) + float(i.total_amount or 0)

    def _bucket_key(d: Optional[date]) -> str:
        if not d:
            return "Unknown"
        if period == "daily":
            return d.strftime("%Y-%m-%d")
        if period == "yearly":
            return d.strftime("%Y")
        return d.strftime("%Y-%m")

    trend_map: Dict[str, Dict[str, float]] = {}
    for i in invoices:
        bk = _bucket_key(getattr(i, "issue_date", None))
        if bk not in trend_map:
            trend_map[bk] = {"invoiced": 0.0, "collected": 0.0}
        trend_map[bk]["invoiced"] += float(i.total_amount or 0)
    for p in payments:
        bk = _bucket_key(getattr(p, "payment_date", None))
        if bk not in trend_map:
            trend_map[bk] = {"invoiced": 0.0, "collected": 0.0}
        trend_map[bk]["collected"] += float(p.amount or 0)
    revenue_trend = [
        {"label": k, "invoiced": round(v["invoiced"], 2), "collected": round(v["collected"], 2)}
        for k, v in sorted(trend_map.items())
        if k != "Unknown"
    ]

    timeline_rows = audit_q.order_by(AuditLog.created_at.desc()).limit(25).all()
    timeline_events = [
        {
            "id": ev.id,
            "timestamp": ev.created_at.isoformat() if ev.created_at else None,
            "action": ev.action,
            "entity_type": ev.entity_type,
            "entity_id": ev.entity_id,
            "actor_id": ev.user_id,
            "details": ev.details,
        }
        for ev in timeline_rows
    ]

    return {
        "period": period,
        "branch_filter": branch_id or "ALL",
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "as_of": as_of_dt.isoformat() if as_of_dt else None,
        "currency": "INR",
        "timezone": "Asia/Kolkata",
        "historical_note": None if (not as_of_dt or timeline_events or employees) else "Historical data unavailable for this period",
        "summary": {
            "invoiced_revenue": invoiced_revenue,
            "paid_revenue": paid_revenue,
            "total_leads": len(leads),
            "total_employees": len(employees),
            "total_projects": len(projects),
            "open_tickets": sum(1 for t in tickets if t.status == "Open"),
        },
        "pie_charts": {
            "revenue_by_branch": [{"name": k, "value": v} for k, v in rev_by_branch.items()],
            "employees_by_branch": count_by(employees, lambda e: branches.get(e.branch_id, "CH")),
            "employees_by_department": count_by(employees, lambda e: depts.get(e.department_id, "General")),
            "projects_by_status": count_by(projects, lambda p: p.status.strip().title() if isinstance(p.status, str) else p.status),
            "leads_by_stage": count_by(leads, lambda l: l.stage),
            "invoices_by_status": count_by(invoices, lambda i: i.status),
            "tickets_by_status": count_by(tickets, lambda t: t.status),
        },
        "revenue_trend": revenue_trend,
        "timeline_events": timeline_events,
    }
