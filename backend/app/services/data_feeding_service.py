import uuid
import json
from datetime import date, datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.models.core import Company, Branch, Department
from app.models.employee import Employee
from app.models.crm import Lead
from app.models.projects import Project
from app.models.finance import Invoice, Payment
from app.models.support import SupportTicket

AVAILABLE_MODULES = ["employees", "crm", "projects", "finance", "support"]


def ensure_batch_tables(db: Session) -> None:
    db.execute(text("""
        CREATE TABLE IF NOT EXISTS synthetic_seed_batches (
            batch_id VARCHAR(64) PRIMARY KEY,
            created_by VARCHAR(64) NOT NULL,
            years INT NOT NULL,
            branch_scope VARCHAR(16) NOT NULL,
            modules_json TEXT NOT NULL,
            summary_json TEXT NOT NULL,
            status VARCHAR(32) NOT NULL DEFAULT 'COMPLETED',
            created_at DATETIME NOT NULL
        )
    """))
    db.execute(text("""
        CREATE TABLE IF NOT EXISTS synthetic_seed_batch_items (
            id INT AUTO_INCREMENT PRIMARY KEY,
            batch_id VARCHAR(64) NOT NULL,
            table_name VARCHAR(64) NOT NULL,
            record_id VARCHAR(64) NOT NULL,
            INDEX idx_batch_id (batch_id)
        )
    """))
    db.commit()


def _resolve_branches(db: Session, branch_scope: str) -> List[Branch]:
    q = db.query(Branch).filter(Branch.is_active == True)
    if branch_scope.upper() in ("CH", "CBE"):
        q = q.filter(Branch.code == branch_scope.upper())
    return q.all()


def preview_seed(
    db: Session,
    years: int = 5,
    branch_scope: str = "BOTH",
    modules: Optional[List[str]] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Dict[str, Any]:
    mods = [m for m in (modules or AVAILABLE_MODULES) if m in AVAILABLE_MODULES]
    branches = _resolve_branches(db, branch_scope)
    b_count = len(branches)
    months = max(1, years * 12)
    counts = {
        "employees": (4 * b_count) if "employees" in mods else 0,
        "crm": (months * 2 * b_count) if "crm" in mods else 0,
        "projects": (years * 3 * b_count) if "projects" in mods else 0,
        "finance": (months * b_count) if "finance" in mods else 0,
        "support": (months * b_count) if "support" in mods else 0,
    }
    return {
        "years": years,
        "branch_scope": branch_scope.upper(),
        "branches": [b.code for b in branches],
        "modules": mods,
        "estimated_counts": counts,
        "total_estimated": sum(counts.values()),
        "start_date": str(start_date or (date.today() - timedelta(days=365 * years))),
        "end_date": str(end_date or date.today()),
    }


def execute_seed(
    db: Session,
    user_id: str,
    years: int = 5,
    branch_scope: str = "BOTH",
    modules: Optional[List[str]] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    dry_run: bool = False,
) -> Dict[str, Any]:
    ensure_batch_tables(db)
    plan = preview_seed(db, years, branch_scope, modules, start_date, end_date)
    if dry_run:
        return {"dry_run": True, "status": "VALIDATED", **plan}

    batch_id = f"SYNTH-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
    branches = _resolve_branches(db, branch_scope)
    comp = db.query(Company).first()
    comp_id = comp.id if comp else "default-company"
    dept = db.query(Department).first()
    dept_id = dept.id if dept else None

    end_dt = end_date or date.today()
    start_dt = start_date or (end_dt - timedelta(days=365 * years))
    total_days = max(1, (end_dt - start_dt).days)
    mods = plan["modules"]

    created_counts: Dict[str, int] = {m: 0 for m in mods}
    tracked_items: List[tuple] = []

    for b in branches:
        if "employees" in mods:
            for i in range(4):
                eid = str(uuid.uuid4())
                emp = Employee(
                    id=eid,
                    branch_id=b.id,
                    department_id=dept_id,
                    employee_code=f"{b.code}-{batch_id[-4:]}-{i+1}",
                    first_name=f"Synth{b.code}{i+1}",
                    last_name="Demo",
                    email=f"synth.{b.code.lower()}.{batch_id[-6:].lower()}.{i+1}@humeen.demo",
                    status="Active",
                    date_of_joining=start_dt + timedelta(days=int(total_days * (i + 1) / 5)),
                )
                db.add(emp)
                tracked_items.append(("employees", eid))
                created_counts["employees"] += 1

        if "crm" in mods:
            months = max(1, years * 12)
            for m_idx in range(months * 2):
                lid = str(uuid.uuid4())
                lead = Lead(
                    id=lid,
                    company_id=comp_id,
                    branch_id=b.id,
                    business_name=f"[{batch_id}] {b.code} Enterprise Lead {m_idx+1}",
                    contact_person=f"Contact {b.code} {m_idx+1}",
                    email=f"lead.{b.code.lower()}.{m_idx+1}.{batch_id[-4:].lower()}@client.demo",
                    status="WON" if m_idx % 3 == 0 else "QUALIFIED",
                    estimated_value=150000 + (m_idx * 12500),
                )
                db.add(lead)
                tracked_items.append(("leads", lid))
                created_counts["crm"] += 1

        if "projects" in mods:
            for p_idx in range(years * 3):
                pid = str(uuid.uuid4())
                proj = Project(
                    id=pid,
                    company_id=comp_id,
                    branch_id=b.id,
                    name=f"[{batch_id}] {b.code} Project {p_idx+1}",
                    code=f"PRJ-{b.code}-{batch_id[-4:]}-{p_idx+1}",
                    status="COMPLETED" if p_idx % 2 == 0 else "IN_PROGRESS",
                    budget=500000 + (p_idx * 50000),
                    progress=100 if p_idx % 2 == 0 else 65,
                )
                db.add(proj)
                tracked_items.append(("projects", pid))
                created_counts["projects"] += 1

        if "finance" in mods:
            months = max(1, years * 12)
            for f_idx in range(months):
                inv_id = str(uuid.uuid4())
                inv_date = start_dt + timedelta(days=int(total_days * (f_idx + 1) / (months + 1)))
                amount = 100000.0 + (f_idx * 5000.0)
                gst = round(amount * 0.18, 2)
                is_paid = (f_idx % 4 != 0)
                total_amt = amount + gst
                inv = Invoice(
                    id=inv_id,
                    company_id=comp_id,
                    branch_id=b.id,
                    invoice_number=f"INV-{b.code}-{batch_id[-4:]}-{f_idx+1:03d}",
                    client_name=f"{b.code} Synthetic Client {f_idx+1}",
                    issue_date=inv_date,
                    due_date=inv_date + timedelta(days=30),
                    subtotal=amount,
                    tax_amount=gst,
                    total_amount=total_amt,
                    paid_amount=total_amt if is_paid else 0.0,
                    balance_due=0.0 if is_paid else total_amt,
                    status="PAID" if is_paid else "SENT",
                )
                db.add(inv)
                tracked_items.append(("invoices", inv_id))
                created_counts["finance"] += 1

                if f_idx % 4 != 0:
                    pay_id = str(uuid.uuid4())
                    pay = Payment(
                        id=pay_id,
                        company_id=comp_id,
                        branch_id=b.id,
                        invoice_id=inv_id,
                        payment_number=f"PAY-{b.code}-{batch_id[-4:]}-{f_idx+1:03d}",
                        amount=amount + gst,
                        payment_date=inv_date + timedelta(days=7),
                        payment_mode="BANK_TRANSFER",
                        reference_number=f"REF-{batch_id[-4:]}-{f_idx+1:03d}",
                        status="COMPLETED",
                    )
                    db.add(pay)
                    tracked_items.append(("payments", pay_id))

        if "support" in mods:
            months = max(1, years * 12)
            for s_idx in range(months):
                tid = str(uuid.uuid4())
                tkt = SupportTicket(
                    id=tid,
                    company_id=comp_id,
                    branch_id=b.id,
                    ticket_number=f"TKT-{b.code}-{batch_id[-4:]}-{s_idx+1:03d}",
                    title=f"[{batch_id}] {b.code} Support Ticket {s_idx+1}",
                    description="Synthetic demo support ticket",
                    status="RESOLVED" if s_idx % 2 == 0 else "OPEN",
                    priority="MEDIUM",
                )
                db.add(tkt)
                tracked_items.append(("support_tickets", tid))
                created_counts["support"] += 1

    db.flush()
    for tbl, rid in tracked_items:
        db.execute(
            text("INSERT INTO synthetic_seed_batch_items (batch_id, table_name, record_id) VALUES (:b, :t, :r)"),
            {"b": batch_id, "t": tbl, "r": rid},
        )
    db.execute(
        text("""
            INSERT INTO synthetic_seed_batches (batch_id, created_by, years, branch_scope, modules_json, summary_json, status, created_at)
            VALUES (:b, :u, :y, :bs, :m, :s, 'COMPLETED', :c)
        """),
        {
            "b": batch_id,
            "u": user_id,
            "y": years,
            "bs": branch_scope.upper(),
            "m": json.dumps(mods),
            "s": json.dumps(created_counts),
            "c": datetime.utcnow(),
        },
    )
    db.commit()
    return {"dry_run": False, "batch_id": batch_id, "status": "COMPLETED", "created_counts": created_counts}


def list_batches(db: Session) -> List[Dict[str, Any]]:
    ensure_batch_tables(db)
    rows = db.execute(text("SELECT batch_id, created_by, years, branch_scope, modules_json, summary_json, status, created_at FROM synthetic_seed_batches ORDER BY created_at DESC")).fetchall()
    return [
        {
            "batch_id": r[0],
            "created_by": r[1],
            "years": r[2],
            "branch_scope": r[3],
            "modules": json.loads(r[4]),
            "summary": json.loads(r[5]),
            "status": r[6],
            "created_at": str(r[7]),
        }
        for r in rows
    ]


def rollback_batch(db: Session, batch_id: str) -> Dict[str, Any]:
    ensure_batch_tables(db)
    items = db.execute(
        text("SELECT table_name, record_id FROM synthetic_seed_batch_items WHERE batch_id = :b"),
        {"b": batch_id},
    ).fetchall()
    if not items:
        return {"batch_id": batch_id, "status": "NOT_FOUND_OR_EMPTY", "deleted": 0}

    by_table: Dict[str, List[str]] = {}
    for tbl, rid in items:
        by_table.setdefault(tbl, []).append(rid)

    # Delete child payments before invoices
    order = ["payments", "invoices", "support_tickets", "projects", "leads", "employees"]
    deleted = 0
    for tbl in order:
        ids = by_table.get(tbl, [])
        if ids:
            for rid in ids:
                res = db.execute(text(f"DELETE FROM `{tbl}` WHERE id = :rid"), {"rid": rid})
                deleted += res.rowcount or 0

    db.execute(text("DELETE FROM synthetic_seed_batch_items WHERE batch_id = :b"), {"b": batch_id})
    db.execute(text("UPDATE synthetic_seed_batches SET status = 'ROLLED_BACK' WHERE batch_id = :b"), {"b": batch_id})
    db.commit()
    return {"batch_id": batch_id, "status": "ROLLED_BACK", "deleted": deleted}
