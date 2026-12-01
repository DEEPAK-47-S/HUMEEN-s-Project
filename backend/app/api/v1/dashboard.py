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


@router.get("/founder-analytics", summary="Exclusive Founder Daily/Monthly/Yearly Analytics")
def get_founder_analytics(
    period: str = Query("monthly", pattern="^(daily|monthly|yearly)$"),
    branch_id: Optional[str] = Query(None),
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    from app.middleware.auth_middleware import require_roles
    require_roles(["Founder", "Super Admin"])(current_user=current_user, db=db)

    from app.models.finance import Invoice, Payment
    from app.models.support import SupportTicket

    today = date.today()
    if not end_date:
        end_date = today
    if not start_date:
        if period == "daily":
            start_date = end_date - timedelta(days=30)
        elif period == "monthly":
            start_date = end_date - timedelta(days=365)
        else:
            start_date = end_date - timedelta(days=365 * 3)

    inv_q = db.query(Invoice).filter(Invoice.issue_date >= start_date, Invoice.issue_date <= end_date)
    pay_q = db.query(Payment).filter(Payment.payment_date >= start_date, Payment.payment_date <= end_date)
    lead_q = db.query(Lead)
    emp_q = db.query(Employee)
    proj_q = db.query(Project)
    ticket_q = db.query(SupportTicket)

    if branch_id and branch_id.upper() != "ALL":
        inv_q = inv_q.filter(Invoice.branch_id == branch_id)
        pay_q = pay_q.filter(Payment.branch_id == branch_id)
        lead_q = lead_q.filter(Lead.branch_id == branch_id)
        emp_q = emp_q.filter(Employee.branch_id == branch_id)
        proj_q = proj_q.filter(Project.branch_id == branch_id)
        ticket_q = ticket_q.filter(SupportTicket.branch_id == branch_id)

    invoiced_revenue = float(sum((i.total_amount or 0) for i in inv_q.all()))
    paid_revenue = float(sum((p.amount or 0) for p in pay_q.all()))

    return {
        "period": period,
        "branch_filter": branch_id or "ALL",
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "currency": "INR",
        "timezone": "Asia/Kolkata",
        "summary": {
            "invoiced_revenue": invoiced_revenue,
            "paid_revenue": paid_revenue,
            "total_leads": lead_q.count(),
            "total_employees": emp_q.count(),
            "total_projects": proj_q.count(),
            "open_tickets": ticket_q.filter(SupportTicket.status == "Open").count(),
        },
    }
