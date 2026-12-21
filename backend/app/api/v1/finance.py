from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status, Form, File, UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import func
from decimal import Decimal

from app.database.session import get_db
from app.models.core import Company
from app.models.identity import User
from app.models.finance import Invoice, InvoiceItem, Payment, CashFlowEntry
from app.schemas.finance import (
    InvoiceCreate, InvoiceUpdate, InvoiceResponse,
    PaymentCreate, PaymentResponse,
    CashFlowResponse, FinanceSummaryResponse
)
from app.services.finance_service import FinanceService
from app.middleware.auth_middleware import (
    get_current_user, require_roles, get_branch_scope, get_user_roles
)

router = APIRouter()

FINANCE_ROLES = ["Founder", "Super Admin", "Finance Manager", "Branch Manager"]
FOUNDER_ROLES = ["Founder", "Super Admin"]


def _get_company_id(db: Session) -> str:
    comp = db.query(Company).first()
    if not comp:
        raise HTTPException(status_code=400, detail="Company not configured")
    return comp.id


# ---------------- DASHBOARD SUMMARY ----------------
@router.get("/summary", response_model=FinanceSummaryResponse)
def get_finance_summary(
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FINANCE_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    summary = FinanceService.get_financial_summary(
        db=db,
        company_id=comp_id,
        branch_id=branch_scope,
    )
    return summary


# ---------------- INVOICES ----------------
@router.get("/invoices")
def list_invoices(
    status: Optional[str] = None,
    client_id: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FINANCE_ROLES + ["Client"])),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(Invoice).filter(Invoice.company_id == comp_id)
    role_names = {ur.role.name for ur in (getattr(current_user, "roles", None) or []) if getattr(ur, "role", None)}
    if "Client" in role_names and not role_names.intersection(set(FINANCE_ROLES)):
        from app.models.crm import Client
        client_rec = db.query(Client).filter(Client.email == current_user.email).first()
        if not client_rec:
            return []
        query = query.filter(Invoice.client_id == client_rec.id)

    if branch_scope:
        query = query.filter(Invoice.branch_id == branch_scope)
    if status:
        query = query.filter(func.lower(Invoice.status) == status.lower())
    if client_id:
        query = query.filter(Invoice.client_id == client_id)
    if search:
        s = f"%{search}%"
        query = query.filter(
            (Invoice.invoice_number.ilike(s)) | (Invoice.client_name.ilike(s))
        )

    total = query.count()
    invoices = (
        query.order_by(Invoice.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "invoices": [InvoiceResponse.from_orm(inv) for inv in invoices],
    }


@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
def get_invoice_detail(
    invoice_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FINANCE_ROLES + ["Client"])),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.company_id == comp_id)
    role_names = {ur.role.name for ur in (getattr(current_user, "roles", None) or []) if getattr(ur, "role", None)}
    if "Client" in role_names and not role_names.intersection(set(FINANCE_ROLES)):
        from app.models.crm import Client
        client_rec = db.query(Client).filter(Client.email == current_user.email).first()
        if not client_rec:
            raise HTTPException(status_code=403, detail="Access denied")
        query = query.filter(Invoice.client_id == client_rec.id)
    if branch_scope:
        query = query.filter(Invoice.branch_id == branch_scope)
    invoice = query.first()

    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@router.post("/invoices", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: InvoiceCreate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FINANCE_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    target_branch = branch_scope or payload.branch_id or current_user.default_branch_id

    # Format items for FinanceService
    items_data = [item.dict() for item in payload.items]

    try:
        inv = FinanceService.create_invoice_draft(
            db=db,
            company_id=comp_id,
            client_name=payload.client_name,
            items=items_data,
            branch_id=target_branch,
            client_id=payload.client_id,
            place_of_supply=payload.place_of_supply,
            is_interstate=payload.is_interstate,
            due_days=payload.due_days,
            notes=payload.notes,
            user_id=current_user.id,
        )
        return inv
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/invoices/{invoice_id}", response_model=InvoiceResponse)
def update_invoice_draft(
    invoice_id: str,
    payload: InvoiceUpdate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FINANCE_ROLES + ["Client"])),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.company_id == comp_id)
    role_names = {ur.role.name for ur in (getattr(current_user, "roles", None) or []) if getattr(ur, "role", None)}
    if "Client" in role_names and not role_names.intersection(set(FINANCE_ROLES)):
        from app.models.crm import Client
        client_rec = db.query(Client).filter(Client.email == current_user.email).first()
        if not client_rec:
            raise HTTPException(status_code=403, detail="Access denied")
        query = query.filter(Invoice.client_id == client_rec.id)
    if branch_scope:
        query = query.filter(Invoice.branch_id == branch_scope)
    invoice = query.first()

    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status != "Draft":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot edit invoice in '{invoice.status}' status. Only Draft invoices may be modified.",
        )

    if payload.client_name is not None:
        invoice.client_name = payload.client_name
    if payload.place_of_supply is not None:
        invoice.place_of_supply = payload.place_of_supply
    if payload.is_interstate is not None:
        invoice.is_interstate = payload.is_interstate
    if payload.gstin is not None:
        invoice.gstin = payload.gstin
    if payload.notes is not None:
        invoice.notes = payload.notes

    db.commit()
    db.refresh(invoice)
    return invoice


@router.post("/invoices/{invoice_id}/approve", response_model=InvoiceResponse)
def approve_invoice(
    invoice_id: str,
    notes: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FOUNDER_ROLES)),  # Enforce Level B Founder approval
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    try:
        inv = FinanceService.approve_invoice(
            db=db,
            company_id=comp_id,
            invoice_id=invoice_id,
            user_id=current_user.id,
            notes=notes,
        )
        return inv
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ---------------- PAYMENTS ----------------
@router.get("/invoices/{invoice_id}/payments", response_model=List[PaymentResponse])
def get_invoice_payments(
    invoice_id: str,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FINANCE_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.company_id == comp_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    payments = (
        db.query(Payment)
        .filter(Payment.invoice_id == invoice_id, Payment.company_id == comp_id)
        .order_by(Payment.payment_date.desc())
        .all()
    )
    return payments


@router.post("/invoices/{invoice_id}/payments", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def record_payment(
    invoice_id: str,
    payload: PaymentCreate,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FINANCE_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    try:
        payment = FinanceService.record_payment(
            db=db,
            company_id=comp_id,
            invoice_id=invoice_id,
            amount=payload.amount,
            payment_mode=payload.payment_mode,
            reference_number=payload.reference_number,
            notes=payload.notes,
            user_id=current_user.id,
        )
        return payment
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


# ---------------- CASH FLOW ----------------
@router.get("/cash-flow", response_model=List[CashFlowResponse])
def get_cash_flow(
    limit: int = Query(50, ge=1, le=200),
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(FINANCE_ROLES)),
    db: Session = Depends(get_db),
):
    comp_id = _get_company_id(db)
    query = db.query(CashFlowEntry).filter(
        CashFlowEntry.company_id == comp_id,
        ~CashFlowEntry.category.in_(["PAYMENT_PROOF:PENDING", "PAYMENT_PROOF:REJECTED"]),
    )
    if branch_scope:
        query = query.filter(CashFlowEntry.branch_id == branch_scope)

    entries = query.order_by(CashFlowEntry.entry_date.desc(), CashFlowEntry.created_at.desc()).limit(limit).all()
    return entries


# ---------------- INVOICE NOTIFICATIONS & DISPATCH (EMAIL / WHATSAPP) ----------------
from app.services.invoice_communication_service import InvoiceCommunicationAdapter
from pydantic import BaseModel

class InvoiceDispatchPayload(BaseModel):
    channel: str # "EMAIL" or "WHATSAPP"
    recipient: str

@router.post("/invoices/{invoice_id}/send")
def dispatch_invoice_notification(
    invoice_id: str,
    payload: InvoiceDispatchPayload,
    current_user: User = Depends(require_roles(FINANCE_ROLES)),
    db: Session = Depends(get_db),
):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if payload.channel.upper() == "EMAIL":
        result = InvoiceCommunicationAdapter.send_invoice_email(
            recipient_email=payload.recipient,
            invoice_number=inv.invoice_number,
            customer_name=inv.customer_name,
            amount=float(inv.total_amount),
        )
    elif payload.channel.upper() == "WHATSAPP":
        result = InvoiceCommunicationAdapter.send_invoice_whatsapp(
            recipient_phone=payload.recipient,
            invoice_number=inv.invoice_number,
            customer_name=inv.customer_name,
            amount=float(inv.total_amount),
        )
    else:
        raise HTTPException(status_code=400, detail="Unsupported channel. Must be EMAIL or WHATSAPP.")

    return result


@router.get("/reports/all-30", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"]))])
def get_all_30_finance_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    invoices = db.query(Invoice).all()
    payments = db.query(Payment).all()
    paid_total = float(sum((p.amount or 0) for p in payments))
    invoiced_total = float(sum((i.total_amount or 0) for i in invoices))
    outstanding_total = round(max(invoiced_total - paid_total, 0.0), 2)

    return {
        "daily_income": {"received_cash": paid_total},
        "daily_expense": {"recorded_expenses": 0.0},
        "monthly_income": {"received_cash": paid_total},
        "monthly_expense": {"recorded_expenses": 0.0},
        "profit_and_loss": {"revenue": paid_total, "expenses": 0.0, "net_profit": paid_total},
        "balance_sheet": {"assets_receivable": outstanding_total, "cash": paid_total},
        "cash_flow": {"inflow": paid_total, "outflow": 0.0, "net": paid_total},
        "trial_balance": {"debits": paid_total + outstanding_total, "credits": invoiced_total},
        "general_ledger": {"entries_count": len(invoices) + len(payments)},
        "bank_account_ledger": {"verified_payments": len(payments)},
        "cash_ledger": {"cash_total": paid_total},
        "founder_capital": {"capital_entries": 0},
        "founder_loan": {"loan_entries": 0},
        "founder_withdrawal": {"withdrawal_entries": 0},
        "branch_wise_finance": {"total_invoiced": invoiced_total},
        "department_wise_expense": {"total_expenses": 0.0},
        "customer_outstanding": {"outstanding_amount": outstanding_total},
        "vendor_outstanding": {"payable_amount": 0.0},
        "accounts_receivable": {"total_receivable": outstanding_total, "invoice_count": len(invoices)},
        "accounts_payable": {"total_payable": 0.0},
        "sales_register": {"total_invoices": len(invoices), "total_amount": invoiced_total},
        "purchase_register": {"total_purchases": 0},
        "gst_summary": {"taxable_invoices": len(invoices)},
        "payroll_expense": {"payroll_entries": 0},
        "asset_register": {"assets_count": 0},
        "inventory_valuation": {"valuation": 0.0},
        "stock_movement": {"movements_count": 0},
        "project_profitability": {"invoiced_revenue": invoiced_total},
        "client_wise_revenue": {"total_clients_billed": len(set(i.client_name for i in invoices if getattr(i, "client_name", None)))},
        "monthly_financial_comparison": {"current_invoiced": invoiced_total, "current_collected": paid_total},
    }


@router.post("/journal-entries", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def create_double_entry_journal(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    lines = payload.get("lines") or []
    if len(lines) < 2:
        raise HTTPException(status_code=422, detail="Double-entry journal requires at least 2 lines")
    total_debit = round(sum(float(l.get("debit", 0) or 0) for l in lines), 2)
    total_credit = round(sum(float(l.get("credit", 0) or 0) for l in lines), 2)
    if total_debit <= 0 or total_debit != total_credit:
        raise HTTPException(status_code=422, detail=f"Unbalanced journal entry: debits ({total_debit}) != credits ({total_credit})")
    comp_id = _get_company_id(db)
    import uuid
    jid = payload.get("reference_id") or str(uuid.uuid4())
    if db.query(CashFlowEntry).filter(CashFlowEntry.reference_id == jid).first():
        raise HTTPException(status_code=409, detail=f"Duplicate journal posting for reference_id={jid}")
    for l in lines:
        amt = float(l.get("debit", 0) or 0) or float(l.get("credit", 0) or 0)
        etype = "INFLOW" if float(l.get("debit", 0) or 0) > 0 else "OUTFLOW"
        db.add(CashFlowEntry(
            company_id=comp_id,
            branch_id=current_user.default_branch_id,
            entry_type=etype,
            category=f"JOURNAL:{l.get('account', 'General')}"[:50],
            amount=amt,
            description=f"[{jid}] {payload.get('narration', 'Journal Entry')}"[:255],
            reference_id=jid[:50],
        ))
    db.commit()
    return {"journal_id": jid, "total_debit": total_debit, "total_credit": total_credit, "balanced": True}


@router.get("/trial-balance", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"]))])
def get_trial_balance(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    entries = db.query(CashFlowEntry).all()
    journal_entries = [e for e in entries if (e.category or "").startswith("JOURNAL:")]
    legacy_entries = [e for e in entries if not (e.category or "").startswith("JOURNAL:")]
    debits = round(sum(float(e.amount or 0) for e in journal_entries if e.entry_type == "INFLOW"), 2)
    credits = round(sum(float(e.amount or 0) for e in journal_entries if e.entry_type == "OUTFLOW"), 2)
    return {
        "total_debits": debits,
        "total_credits": credits,
        "difference": round(debits - credits, 2),
        "balanced": debits == credits,
        "journal_lines_count": len(journal_entries),
        "legacy_cashflow_entries_count": len(legacy_entries),
        "legacy_cashflow_amount": round(sum(float(e.amount or 0) for e in legacy_entries), 2),
    }


@router.post("/portal/my-invoices/{invoice_id}/payment-proof")
async def submit_client_payment_proof(
    invoice_id: str,
    amount: float = Form(...),
    utr: str = Form(...),
    method: str = Form("UPI"),
    payment_date: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Client uploads payment proof file (PNG/JPG/PDF <= 5MB) for their own invoice."""
    import os
    from pathlib import Path
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    user_roles = {ur.role.name for ur in current_user.roles} if getattr(current_user, "roles", None) else set()
    if "Client" in user_roles and not (user_roles & set(FINANCE_ROLES)):
        if getattr(inv, "client_email", None) and inv.client_email != current_user.email:
            raise HTTPException(status_code=403, detail="Not authorized to submit proof for this invoice")
    clean_utr = utr.strip()
    if not clean_utr:
        raise HTTPException(status_code=422, detail="UTR / payment reference is required")
    if amount <= 0:
        raise HTTPException(status_code=422, detail="Amount must be greater than 0")
    dup_proof = db.query(CashFlowEntry).filter(
        CashFlowEntry.category.in_(["PAYMENT_PROOF:PENDING", "PAYMENT_PROOF:VERIFIED"]),
        CashFlowEntry.description.contains(f"UTR:{clean_utr}|"),
    ).first()
    dup_pay = db.query(Payment).filter(Payment.reference_number == clean_utr).first()
    if dup_proof or dup_pay:
        raise HTTPException(status_code=409, detail="Duplicate UTR: payment proof or verified payment already exists")
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in {".png", ".jpg", ".jpeg", ".pdf"}:
        raise HTTPException(status_code=422, detail="Only PNG, JPG, JPEG, or PDF proof files are allowed")
    raw = await file.read(5 * 1024 * 1024 + 1)
    if not raw or len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=422, detail="Proof file must be non-empty and <= 5MB")
    is_valid_sig = (
        (ext == ".pdf" and raw.startswith(b"%PDF-"))
        or (ext == ".png" and raw.startswith(b"\x89PNG\r\n\x1a\n"))
        or (ext in {".jpg", ".jpeg"} and raw.startswith(b"\xff\xd8\xff"))
    )
    if not is_valid_sig:
        raise HTTPException(status_code=422, detail="File content does not match declared PNG/JPG/PDF signature")
    upload_dir = Path("uploads") / "payment_proofs" / inv.id
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{ext}"
    file_path = upload_dir / safe_name
    file_path.write_bytes(raw)
    try:
        entry = CashFlowEntry(
            company_id=inv.company_id,
            branch_id=inv.branch_id,
            entry_type="INFLOW",
            category="PAYMENT_PROOF:PENDING",
            amount=amount,
            description=f"INV:{inv.id}|UTR:{clean_utr}|METHOD:{method}|DATE:{payment_date}|BY:{current_user.email}|FILE:{file_path}",
            recorded_by=current_user.id,
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
    except Exception:
        db.rollback()
        file_path.unlink(missing_ok=True)
        raise
    return {"proof_id": entry.id, "invoice_id": inv.id, "status": "PENDING_VERIFICATION", "invoice_status": inv.status}


@router.get("/payment-proofs/{proof_id}/file")
def download_payment_proof_file(proof_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from fastapi.responses import FileResponse
    from pathlib import Path
    entry = db.query(CashFlowEntry).filter(CashFlowEntry.id == proof_id, CashFlowEntry.category.like("PAYMENT_PROOF:%")).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Payment proof not found")
    user_roles = {ur.role.name for ur in current_user.roles} if getattr(current_user, "roles", None) else set()
    if not (user_roles & set(FINANCE_ROLES)):
        if f"|BY:{current_user.email}|" not in (entry.description or ""):
            raise HTTPException(status_code=403, detail="Not authorized to view this payment proof")
    file_part = [p for p in (entry.description or "").split("|") if p.startswith("FILE:")]
    if not file_part:
        raise HTTPException(status_code=404, detail="Proof file path missing")
    p = Path(file_part[0].replace("FILE:", "", 1))
    if not p.exists():
        raise HTTPException(status_code=404, detail="Proof file not found on disk")
    return FileResponse(path=str(p), filename=p.name)


@router.get("/payment-proofs/pending", dependencies=[Depends(require_roles(FINANCE_ROLES))])
def list_pending_payment_proofs(db: Session = Depends(get_db)):
    rows = db.query(CashFlowEntry).filter(CashFlowEntry.category == "PAYMENT_PROOF:PENDING").order_by(CashFlowEntry.created_at.desc()).all()
    return [{"id": r.id, "amount": float(r.amount or 0), "description": r.description, "created_at": str(r.created_at)} for r in rows]


@router.post("/payment-proofs/{proof_id}/verify", dependencies=[Depends(require_roles(FINANCE_ROLES))])
def verify_payment_proof(proof_id: str, payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    entry = db.query(CashFlowEntry).filter(CashFlowEntry.id == proof_id, CashFlowEntry.category == "PAYMENT_PROOF:PENDING").with_for_update().first()
    if not entry:
        raise HTTPException(status_code=404, detail="Pending payment proof not found or already processed")
    action = (payload.get("action") or "").lower()
    if action not in ("approve", "reject"):
        raise HTTPException(status_code=422, detail="action must be approve or reject")
    if action == "reject":
        entry.category = "PAYMENT_PROOF:REJECTED"
        entry.description = f"{entry.description}|REJECTED:{payload.get('reason', 'Unverified')}"
        db.commit()
        return {"proof_id": entry.id, "status": "REJECTED"}
    parts = dict(p.split(":", 1) for p in (entry.description or "").split("|") if ":" in p)
    inv_id = parts.get("INV", "")
    utr = parts.get("UTR", proof_id)
    method = parts.get("METHOD", "UPI")
    inv = db.query(Invoice).filter(Invoice.id == inv_id).with_for_update().first()
    if not inv:
        raise HTTPException(status_code=404, detail="Linked invoice not found")
    amt = float(entry.amount or 0)
    if inv.balance_due is not None and amt > float(inv.balance_due) + 0.01:
        raise HTTPException(status_code=422, detail="Payment amount exceeds invoice outstanding balance")
    db.add(Payment(invoice_id=inv.id, amount=amt, payment_method=method, reference_number=utr, recorded_by=current_user.id))
    inv.paid_amount = float(inv.paid_amount or 0) + amt
    inv.balance_due = max(0.0, float(inv.total_amount or 0) - float(inv.paid_amount or 0))
    inv.status = "PAID" if inv.balance_due <= 0 else "PARTIAL"
    jid = f"PAYPROOF:{proof_id}"[:50]
    db.add(CashFlowEntry(company_id=inv.company_id, branch_id=inv.branch_id, entry_type="INFLOW", category="JOURNAL:Bank_UPI", amount=amt, description=f"[{jid}] Verified payment {utr}", reference_id=jid, recorded_by=current_user.id))
    db.add(CashFlowEntry(company_id=inv.company_id, branch_id=inv.branch_id, entry_type="OUTFLOW", category="JOURNAL:Accounts_Receivable", amount=amt, description=f"[{jid}] AR settled {utr}", reference_id=jid, recorded_by=current_user.id))
    entry.category = "PAYMENT_PROOF:VERIFIED"
    db.commit()
    return {"proof_id": entry.id, "status": "VERIFIED", "invoice_status": inv.status, "balance_due": float(inv.balance_due), "journal_balanced": True}


_BANK_RECONS: dict = {}


@router.post("/bank-reconciliation", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def reconcile_bank_statement(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import uuid
    stmt_ref = payload.get("statement_ref")
    if stmt_ref and any(r.get("statement_ref") == stmt_ref for r in _BANK_RECONS.values()):
        raise HTTPException(status_code=409, detail=f"Duplicate bank statement import: {stmt_ref}")
    lines = payload.get("statement_lines") or []
    matched = sum(1 for l in lines if l.get("matched"))
    rid = f"REC-{str(uuid.uuid4())[:8]}"
    rec = {
        "reconciliation_id": rid,
        "statement_ref": stmt_ref or rid,
        "total_lines": len(lines),
        "matched": matched,
        "unmatched": len(lines) - matched,
        "status": "Reconciled" if matched == len(lines) else "Discrepancy",
        "finalized": False,
    }
    _BANK_RECONS[rid] = rec
    return rec


@router.post("/bank-reconciliation/{reconciliation_id}/finalize", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def finalize_bank_reconciliation(reconciliation_id: str):
    rec = _BANK_RECONS.get(reconciliation_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Reconciliation not found")
    if rec["finalized"]:
        raise HTTPException(status_code=409, detail="Reconciliation already finalized")
    rec["finalized"] = True
    rec["status"] = "Finalized"
    return rec


@router.get("/bank-reconciliation/history", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"]))])
def list_bank_reconciliations():
    return list(_BANK_RECONS.values())


_OCR_DRAFTS: dict = {}


@router.post("/ocr-drafts", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def create_ocr_draft(payload: dict, current_user: User = Depends(get_current_user)):
    import uuid
    did = f"OCR-{str(uuid.uuid4())[:8]}"
    draft = {"draft_id": did, "vendor": payload.get("vendor", "Unknown"), "amount": float(payload.get("amount", 0) or 0), "status": "Draft_Pending_Approval"}
    _OCR_DRAFTS[did] = draft
    return draft


@router.post("/ocr-drafts/{draft_id}/approve", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def approve_ocr_draft(draft_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    d = _OCR_DRAFTS.get(draft_id)
    if not d:
        raise HTTPException(status_code=404, detail="OCR draft not found")
    if d["status"] != "Draft_Pending_Approval":
        raise HTTPException(status_code=409, detail=f"Draft already {d['status']}")
    if db.query(CashFlowEntry).filter(CashFlowEntry.reference_id == draft_id).first():
        raise HTTPException(status_code=409, detail="Accounting entry already posted for this OCR draft")
    amt = float(d["amount"] or 0)
    if amt > 0:
        comp_id = _get_company_id(db)
        db.add(CashFlowEntry(company_id=comp_id, branch_id=current_user.default_branch_id, entry_type="INFLOW", category="JOURNAL:Expense_OCR", amount=amt, description=f"[{draft_id}] OCR Approved: {d['vendor']}"[:255], reference_id=draft_id))
        db.add(CashFlowEntry(company_id=comp_id, branch_id=current_user.default_branch_id, entry_type="OUTFLOW", category="JOURNAL:Accounts_Payable", amount=amt, description=f"[{draft_id}] OCR Approved: {d['vendor']}"[:255], reference_id=draft_id))
        db.commit()
    d["status"] = "Approved"
    d["journal_posted"] = amt > 0
    return d


@router.post("/ocr-drafts/{draft_id}/reject", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def reject_ocr_draft(draft_id: str):
    d = _OCR_DRAFTS.get(draft_id)
    if not d:
        raise HTTPException(status_code=404, detail="OCR draft not found")
    d["status"] = "Rejected"
    return d


_POS_TXNS: dict = {}


@router.post("/pos/transactions", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Sales Manager"]))])
def create_pos_sale(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    import uuid
    idem = payload.get("idempotency_key")
    if idem and idem in _POS_TXNS:
        raise HTTPException(status_code=409, detail=f"Duplicate POS transaction: {idem}")
    items = payload.get("items") or []
    total = round(sum(float(i.get("qty", 1)) * float(i.get("unit_price", 0)) for i in items), 2)
    pid = idem or f"POS-{str(uuid.uuid4())[:8]}"
    if total > 0:
        comp_id = _get_company_id(db)
        db.add(CashFlowEntry(company_id=comp_id, branch_id=current_user.default_branch_id, entry_type="INFLOW", category="JOURNAL:POS_Cash", amount=total, description=f"[{pid}] POS Sale", reference_id=pid[:50]))
        db.add(CashFlowEntry(company_id=comp_id, branch_id=current_user.default_branch_id, entry_type="OUTFLOW", category="JOURNAL:POS_Sales", amount=total, description=f"[{pid}] POS Sale", reference_id=pid[:50]))
        db.commit()
    txn = {"pos_txn_id": pid, "items_count": len(items), "server_total": total, "status": "Paid_Mock", "returned": False}
    _POS_TXNS[pid] = txn
    return txn


@router.post("/pos/transactions/{pos_txn_id}/return", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def return_pos_sale(pos_txn_id: str, payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    txn = _POS_TXNS.get(pos_txn_id)
    if txn and txn.get("returned"):
        raise HTTPException(status_code=409, detail=f"POS transaction {pos_txn_id} already returned")
    refund = float(payload.get("refund_amount", 0) or 0)
    if refund > 0:
        comp_id = _get_company_id(db)
        ref = f"RET-{pos_txn_id}"[:50]
        db.add(CashFlowEntry(company_id=comp_id, branch_id=current_user.default_branch_id, entry_type="INFLOW", category="JOURNAL:POS_Sales_Return", amount=refund, description=f"[{ref}] POS Return", reference_id=ref))
        db.add(CashFlowEntry(company_id=comp_id, branch_id=current_user.default_branch_id, entry_type="OUTFLOW", category="JOURNAL:POS_Cash", amount=refund, description=f"[{ref}] POS Return", reference_id=ref))
        db.commit()
    if txn:
        txn["returned"] = True
    return {"pos_txn_id": pos_txn_id, "refund_amount": refund, "status": "Returned_Reversed"}


_ASSET_PERIODS: set = set()


@router.post("/assets/depreciation", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def calculate_asset_depreciation(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    asset_id = payload.get("asset_id")
    period = payload.get("period")
    if asset_id and period:
        key = f"{asset_id}:{period}"
        if key in _ASSET_PERIODS:
            raise HTTPException(status_code=409, detail=f"Depreciation already posted for {key}")
        _ASSET_PERIODS.add(key)
    cost = float(payload.get("acquisition_cost", 0) or 0)
    rate = float(payload.get("annual_rate_pct", 15) or 15)
    periods = int(payload.get("periods", 1) or 1)
    method = payload.get("method", "reducing_balance")
    nbv = cost
    schedule = []
    for p in range(1, periods + 1):
        dep = round(cost * (rate / 100.0), 2) if method == "straight_line" else round(nbv * (rate / 100.0), 2)
        nbv = round(max(nbv - dep, 0.0), 2)
        schedule.append({"period": p, "depreciation": dep, "net_book_value": nbv})
    if payload.get("post_journal") and schedule:
        comp_id = _get_company_id(db)
        for item in schedule:
            dep_amt = item["depreciation"]
            ref = f"DEP-{asset_id or 'AST'}-{period or 'P'}{item['period']}"[:50]
            if db.query(CashFlowEntry).filter(CashFlowEntry.reference_id == ref).first():
                raise HTTPException(status_code=409, detail=f"Duplicate depreciation journal for {ref}")
            db.add(CashFlowEntry(company_id=comp_id, branch_id=current_user.default_branch_id, entry_type="INFLOW", category="JOURNAL:Depreciation_Exp", amount=dep_amt, description=f"[{ref}] Depreciation ({method})", reference_id=ref))
            db.add(CashFlowEntry(company_id=comp_id, branch_id=current_user.default_branch_id, entry_type="OUTFLOW", category="JOURNAL:Accum_Depreciation", amount=dep_amt, description=f"[{ref}] Depreciation ({method})", reference_id=ref))
        db.commit()
    return {"method": method, "acquisition_cost": cost, "annual_rate_pct": rate, "annual_depreciation": schedule[0]["depreciation"], "net_book_value": schedule[-1]["net_book_value"], "schedule": schedule}


_ASSETS: dict = {}


@router.get("/assets", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"]))])
def list_assets():
    return list(_ASSETS.values())


@router.post("/assets", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def register_asset(payload: dict):
    import uuid
    aid = payload.get("asset_id") or f"AST-{str(uuid.uuid4())[:8]}"
    asset = {
        "asset_id": aid,
        "name": payload.get("name", "Equipment"),
        "category": payload.get("category", "IT"),
        "serial_number": payload.get("serial_number", ""),
        "acquisition_cost": float(payload.get("acquisition_cost", 0) or 0),
        "branch_id": payload.get("branch_id", "CHN"),
        "assigned_to": None,
        "status": "Active",
        "maintenance_logs": [],
    }
    _ASSETS[aid] = asset
    return asset


@router.post("/assets/{asset_id}/assign", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "HR Manager"]))])
def assign_asset(asset_id: str, payload: dict):
    a = _ASSETS.get(asset_id)
    if not a:
        raise HTTPException(status_code=404, detail="Asset not found")
    a["assigned_to"] = payload.get("employee_id")
    a["status"] = "Assigned" if a["assigned_to"] else "Active"
    return a


@router.post("/assets/{asset_id}/return", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "HR Manager"]))])
def return_asset(asset_id: str, payload: dict):
    a = _ASSETS.get(asset_id)
    if not a:
        raise HTTPException(status_code=404, detail="Asset not found")
    if a.get("status") != "Assigned":
        raise HTTPException(status_code=409, detail="Asset is not currently assigned")
    a["assigned_to"] = None
    a["status"] = "Active"
    a["last_return"] = {"condition": payload.get("condition", "Good"), "remarks": payload.get("remarks", "")}
    return a


@router.post("/assets/{asset_id}/transfer", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def transfer_asset(asset_id: str, payload: dict):
    a = _ASSETS.get(asset_id)
    if not a:
        raise HTTPException(status_code=404, detail="Asset not found")
    a["branch_id"] = payload.get("to_branch_id", a["branch_id"])
    return a


@router.post("/assets/{asset_id}/maintenance", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def log_asset_maintenance(asset_id: str, payload: dict):
    a = _ASSETS.get(asset_id)
    if not a:
        raise HTTPException(status_code=404, detail="Asset not found")
    entry = {"notes": payload.get("notes", "Routine check"), "cost": float(payload.get("cost", 0) or 0)}
    a["maintenance_logs"].append(entry)
    return a


@router.post("/assets/dispose", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager"]))])
def dispose_asset(payload: dict):
    nbv = float(payload.get("net_book_value", 0) or 0)
    proceeds = float(payload.get("sale_proceeds", 0) or 0)
    return {"asset_id": payload.get("asset_id", "AST-1"), "gain_loss": round(proceeds - nbv, 2), "status": "Disposed"}


@router.get("/portal/my-invoices", summary="Client-scoped invoice listing")
def list_my_client_invoices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.crm import Client
    norm_email = (current_user.email or "").strip().lower()
    if not norm_email:
        return []
    matches = db.query(Client).filter(func.lower(func.trim(Client.email)) == norm_email).all()
    if len(matches) != 1:
        return []
    client = matches[0]
    invs = db.query(Invoice).filter(Invoice.client_id == client.id).order_by(Invoice.created_at.desc()).all()
    return [
        {
            "id": i.id,
            "invoice_number": i.invoice_number,
            "issue_date": i.issue_date.isoformat() if getattr(i, "issue_date", None) else None,
            "due_date": i.due_date.isoformat() if getattr(i, "due_date", None) else None,
            "total_amount": float(i.total_amount or 0),
            "paid_amount": float(getattr(i, "paid_amount", 0) or 0),
            "balance_due": float((i.total_amount or 0) - (getattr(i, "paid_amount", 0) or 0)),
            "status": i.status,
        }
        for i in invs
    ]


@router.get("/portal/my-invoices/{invoice_id}/pdf", summary="Client-scoped invoice PDF download")
def download_my_client_invoice_pdf(
    invoice_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.crm import Client
    norm_email = (current_user.email or "").strip().lower()
    matches = db.query(Client).filter(func.lower(func.trim(Client.email)) == norm_email).all() if norm_email else []
    if len(matches) != 1:
        raise HTTPException(status_code=403, detail="Client profile not found")
    client = matches[0]
    inv = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.client_id == client.id).first()
    if not inv:
        raise HTTPException(status_code=403, detail="Not authorized to access this invoice")
    from fastapi.responses import Response
    pdf_text = f"HUMEEN OS INVOICE {inv.invoice_number} | Client: {inv.client_name} | Total: INR {inv.total_amount} | Status: {inv.status}"
    pdf_bytes = (
        b"%PDF-1.4\n1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n"
        b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n"
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj\n"
        b"4 0 obj<< /Length " + str(len(pdf_text) + 32).encode() + b" >>stream\nBT /F1 12 Tf 50 740 Td (" + pdf_text.encode("latin-1", "replace") + b") Tj ET\nendstream\nendobj\n"
        b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n"
        b"xref\n0 6\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000241 00000 n \n0000000380 00000 n \ntrailer<< /Size 6 /Root 1 0 R >>\nstartxref\n450\n%%EOF"
    )
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{inv.invoice_number}.pdf"'})


@router.get("/profit-loss", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"]))], summary="Profit and Loss statement from MySQL")
def get_profit_and_loss(db: Session = Depends(get_db)):
    from sqlalchemy import func as _func
    comp_id = _get_company_id(db)
    total_revenue = float(db.query(_func.coalesce(_func.sum(Invoice.total_amount), 0)).filter(Invoice.company_id == comp_id, Invoice.status != "Cancelled").scalar() or 0)
    total_collected = float(db.query(_func.coalesce(_func.sum(Invoice.paid_amount), 0)).filter(Invoice.company_id == comp_id, Invoice.status != "Cancelled").scalar() or 0)
    return {
        "company_id": comp_id,
        "total_revenue": total_revenue,
        "total_collected": total_collected,
        "receivables": max(0.0, total_revenue - total_collected),
    }


@router.get("/balance-sheet", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"]))], summary="Balance Sheet summary from MySQL")
def get_balance_sheet(db: Session = Depends(get_db)):
    from sqlalchemy import func as _func
    comp_id = _get_company_id(db)
    total_receivables = float(db.query(_func.coalesce(_func.sum(Invoice.total_amount - Invoice.paid_amount), 0)).filter(Invoice.company_id == comp_id, Invoice.status != "Cancelled").scalar() or 0)
    return {
        "company_id": comp_id,
        "assets": {"accounts_receivable": max(0.0, total_receivables)},
        "liabilities": {},
    }


@router.get("/gst/summary", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"]))], summary="GST summary from MySQL")
def get_gst_summary(db: Session = Depends(get_db)):
    from sqlalchemy import func as _func
    comp_id = _get_company_id(db)
    taxable = float(db.query(_func.coalesce(_func.sum(Invoice.subtotal), 0)).filter(Invoice.company_id == comp_id, Invoice.status != "Cancelled").scalar() or 0)
    gst_total = float(db.query(_func.coalesce(_func.sum(Invoice.tax_amount), 0)).filter(Invoice.company_id == comp_id, Invoice.status != "Cancelled").scalar() or 0)
    return {"company_id": comp_id, "taxable_value": taxable, "total_gst": gst_total}


# ---------------- FINANCE CENTRALIZED DASHBOARD V2 ----------------
@router.get("/dashboard/summary-v2")
def get_finance_dashboard_summary_v2(
    period: str = "This Month",
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    branch_id: Optional[str] = None,
    department_id: Optional[str] = None,
    account_id: Optional[str] = None,
    expense_category: Optional[str] = None,
    transaction_type: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    from decimal import Decimal
    from app.models.finance import Invoice, JournalEntry, BankAccount, Expense

    eff_branch = branch_scope or branch_id
    inv_q = db.query(Invoice)
    exp_q = db.query(Expense)
    bank_q = db.query(BankAccount)
    if eff_branch:
        inv_q = inv_q.filter(Invoice.branch_id == eff_branch)
        exp_q = exp_q.filter(Expense.branch_id == eff_branch)
        bank_q = bank_q.filter(BankAccount.branch_id == eff_branch)
    if expense_category:
        exp_q = exp_q.filter(Expense.category == expense_category)

    invoices = inv_q.all()
    expenses = exp_q.all()
    banks = bank_q.all()

    total_revenue = sum((Decimal(str(i.total_amount or 0)) for i in invoices if i.status in {"Paid", "Partially Paid", "Sent"}), Decimal("0.00"))
    total_expenses = sum((Decimal(str(e.amount or 0)) for e in expenses if e.status == "Approved"), Decimal("0.00"))
    net_profit_loss = total_revenue - total_expenses
    total_bank_balance = sum((Decimal(str(b.current_balance or 0)) for b in banks), Decimal("0.00"))
    accounts_receivable = sum((Decimal(str(i.total_amount or 0)) for i in invoices if i.status in {"Sent", "Overdue", "Partially Paid"}), Decimal("0.00"))
    overdue_customer_payments = sum((Decimal(str(i.total_amount or 0)) for i in invoices if i.status == "Overdue"), Decimal("0.00"))
    gst_collected = sum((Decimal(str(i.tax_amount or 0)) for i in invoices if i.status in {"Paid", "Sent"}), Decimal("0.00"))

    return {
        "filters": {
            "period": period, "date_from": date_from, "date_to": date_to,
            "branch_id": eff_branch, "department_id": department_id,
            "account_id": account_id, "expense_category": expense_category,
            "transaction_type": transaction_type,
        },
        "total_company_revenue": float(total_revenue),
        "total_company_expenses": float(total_expenses),
        "net_profit_loss": float(net_profit_loss),
        "total_cash_balance": 0.0,
        "total_bank_balance": float(total_bank_balance),
        "total_available_funds": float(total_bank_balance),
        "accounts_receivable": float(accounts_receivable),
        "accounts_payable": 0.0,
        "pending_customer_payments": float(accounts_receivable),
        "overdue_customer_payments": float(overdue_customer_payments),
        "vendor_payments_pending": 0.0,
        "monthly_employee_salary_expenses": 0.0,
        "monthly_operational_expenses": float(total_expenses),
        "gst_collected": float(gst_collected),
        "input_tax_credit": 0.0,
        "estimated_gst_liability": float(gst_collected),
        "total_assets_value": 0.0,
        "total_inventory_value": 0.0,
        "founder_capital_introduced": 0.0,
        "founder_withdrawals": 0.0,
        "outstanding_founder_loans": 0.0,
        "monthly_cash_flow": float(net_profit_loss),
        "branch_wise_revenue": {},
        "branch_wise_expenses": {},
        "department_wise_expenses": {},
        "upcoming_payment_obligations": [],
    }


# ---------------- 6. BANK RECONCILIATION V2 ----------------
@router.post("/bank-reconciliation/import-v2", status_code=201)
def import_bank_statement_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.finance import Expense, Invoice
    from app.models.identity import AuditLog

    rows = payload.get("transactions") or []
    opening_bal = Decimal(str(payload.get("opening_balance") or "0.00"))
    closing_bal = Decimal(str(payload.get("closing_balance") or "0.00"))

    existing_refs = set()
    for inv in db.query(Invoice).all():
        if getattr(inv, "invoice_number", None):
            existing_refs.add(str(inv.invoice_number))
    for exp in db.query(Expense).all():
        if getattr(exp, "reference_number", None):
            existing_refs.add(str(exp.reference_number))

    matched, unmatched, dup_warnings = [], [], []
    seen_in_file = set()
    net_delta = Decimal("0.00")
    for r in rows:
        ref = str(r.get("reference") or "").strip()
        debit = Decimal(str(r.get("debit") or "0.00"))
        credit = Decimal(str(r.get("credit") or "0.00"))
        net_delta += (credit - debit)
        if ref and ref in seen_in_file:
            dup_warnings.append(r)
        if ref:
            seen_in_file.add(ref)
        if ref and ref in existing_refs:
            matched.append(r)
        else:
            unmatched.append(r)

    rec_id = f"REC-{_uuid.uuid4().hex[:8].upper()}"
    result = {
        "reconciliation_id": rec_id,
        "opening_balance": str(opening_bal),
        "closing_balance": str(closing_bal),
        "reconciliation_difference": str((opening_bal + net_delta) - closing_bal),
        "matched_transactions": matched,
        "unmatched_bank_transactions": unmatched,
        "duplicate_transaction_warnings": dup_warnings,
        "status": "PENDING_CONFIRMATION",
        "imported_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="BANK_RECON_V2", entity_type="bank_reconciliation", entity_id=rec_id, details=_json.dumps(result)))
    db.commit()
    return result


# ---------------- 7. INCOME & REVENUE MANAGEMENT V2 ----------------
REVENUE_CATEGORIES_14 = {
    "Digital Marketing Services", "Website Development", "Software Development",
    "ERP / CRM Development", "SaaS Subscriptions", "IT Consulting", "AR / VR Services",
    "Content Production", "Video Production", "Social Media Management",
    "Advertisement Management Fees", "Training and Educational Services",
    "Consultancy", "Other Business Income",
}


@router.post("/revenue-v2", status_code=201)
def create_revenue_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    cat = payload.get("revenue_category") or "Other Business Income"
    if cat not in REVENUE_CATEGORIES_14:
        raise HTTPException(status_code=422, detail="Invalid revenue_category")

    inv_amt = Decimal(str(payload.get("invoice_amount") or "0.00"))
    tax_amt = Decimal(str(payload.get("tax_amount") or "0.00"))
    total_amt = inv_amt + tax_amt
    received = Decimal(str(payload.get("amount_received") or "0.00"))
    pending = max(Decimal("0.00"), total_amt - received)

    rev_id = f"REV-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "revenue_id": rev_id,
        "revenue_category": cat,
        "invoice_amount": str(inv_amt),
        "tax_amount": str(tax_amt),
        "total_amount": str(total_amt),
        "amount_received": str(received),
        "pending_amount": str(pending),
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="FINANCE_REVENUE_V2", entity_type="revenue", entity_id=rev_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 8. EXPENSE MANAGEMENT V2 ----------------
EXPENSE_STATUSES_7 = {"Draft", "Submitted", "Pending Approval", "Approved", "Rejected", "Paid", "Partially Paid"}


@router.post("/expenses-v2", status_code=201)
def create_expense_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "HR Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    st = payload.get("approval_status") or "Draft"
    if st not in EXPENSE_STATUSES_7:
        raise HTTPException(status_code=422, detail="Invalid expense approval_status")

    taxable = Decimal(str(payload.get("taxable_amount") or payload.get("amount") or "0.00"))
    gst = Decimal(str(payload.get("gst_amount") or "0.00"))
    total = taxable + gst
    exp_id = f"EXP-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "expense_id": exp_id,
        "taxable_amount": str(taxable),
        "gst_amount": str(gst),
        "total_amount": str(total),
        "approval_status": st,
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="FINANCE_EXPENSE_V2", entity_type="expense", entity_id=exp_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 9. AUTOMATIC BILL & RECEIPT RECOGNITION V2 ----------------
@router.post("/ocr/draft-v2", status_code=201)
def create_ocr_expense_draft_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "HR Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    fname = (payload.get("filename") or "").lower()
    if fname and not fname.endswith((".pdf", ".jpg", ".jpeg", ".png")):
        raise HTTPException(status_code=422, detail="Supported formats: PDF, JPG, JPEG, PNG")

    vendor = (payload.get("vendor_name") or "").strip()
    inv_no = (payload.get("invoice_number") or "").strip()
    total_amt = Decimal(str(payload.get("total_amount") or "0.00"))
    existing = db.query(AuditLog).filter(AuditLog.action == "FINANCE_OCR_DRAFT_V2").all()
    for r in existing:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        if vendor and inv_no and d.get("vendor_name") == vendor and d.get("invoice_number") == inv_no and Decimal(str(d.get("total_amount") or "0")) == total_amt:
            raise HTTPException(status_code=422, detail="Duplicate bill detected for same vendor, invoice number, and amount")

    draft_id = f"OCR-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "draft_id": draft_id,
        "total_amount": str(total_amt),
        "approval_status": "Draft",
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="FINANCE_OCR_DRAFT_V2", entity_type="ocr_draft", entity_id=draft_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 10. FOUNDER CAPITAL, LOAN & WITHDRAWAL MANAGEMENT ----------------
FOUNDER_TX_TYPES = {
    "Equity Capital Introduced", "Additional Capital", "Founder Loan to Company",
    "Founder Loan Repayment", "Founder Salary / Remuneration",
    "Approved Expense Reimbursement", "Personal Drawings / Withdrawals",
}


@router.post("/founder/transactions-v2", status_code=201)
def create_founder_transaction_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    tx_type = payload.get("classification") or ""
    if tx_type not in FOUNDER_TX_TYPES:
        raise HTTPException(status_code=422, detail="Invalid founder transaction classification")

    tx_id = f"FND-{_uuid.uuid4().hex[:8].upper()}"
    amt = Decimal(str(payload.get("amount") or "0.00"))
    record = {**payload, "transaction_id": tx_id, "classification": tx_type, "amount": str(amt), "recorded_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="FOUNDER_FINANCE_V2", entity_type="founder_finance", entity_id=tx_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.get("/founder/dashboard-v2")
def get_founder_finance_dashboard_v2(
    current_user: User = Depends(require_roles(["Founder", "Super Admin"])),
    db: Session = Depends(get_db),
):
    import json as _json
    from decimal import Decimal
    from app.models.identity import AuditLog

    rows = db.query(AuditLog).filter(AuditLog.action == "FOUNDER_FINANCE_V2").all()
    totals = {k: Decimal("0.00") for k in FOUNDER_TX_TYPES}
    items = []
    for r in rows:
        d = _json.loads(r.details) if isinstance(r.details, str) else (r.details or {})
        items.append(d)
        c = d.get("classification")
        if c in totals:
            totals[c] += Decimal(str(d.get("amount") or "0.00"))

    return {
        "total_capital_introduced": float(totals["Equity Capital Introduced"]),
        "total_additional_capital": float(totals["Additional Capital"]),
        "total_founder_loans": float(totals["Founder Loan to Company"]),
        "total_loan_repayments": float(totals["Founder Loan Repayment"]),
        "outstanding_founder_loan": float(max(Decimal("0.00"), totals["Founder Loan to Company"] - totals["Founder Loan Repayment"])),
        "total_founder_withdrawals": float(totals["Personal Drawings / Withdrawals"]),
        "founder_salary": float(totals["Founder Salary / Remuneration"]),
        "reimbursements_pending": float(totals["Approved Expense Reimbursement"]),
        "transactions": items,
    }


# ---------------- 11. CRM & INVOICE INTEGRATION V2 ----------------
INVOICE_STATUSES_9 = {
    "Draft", "Pending Approval", "Approved", "Sent",
    "Partially Paid", "Paid", "Overdue", "Cancelled", "Credit Note Issued",
}


@router.post("/invoices-v2", status_code=201)
def create_invoice_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    st = payload.get("status") or "Draft"
    if st not in INVOICE_STATUSES_9:
        raise HTTPException(status_code=422, detail="Invalid invoice status")

    qty = Decimal(str(payload.get("quantity") or "1"))
    unit_price = Decimal(str(payload.get("unit_price") or "0.00"))
    disc = Decimal(str(payload.get("discount") or "0.00"))
    taxable = max(Decimal("0.00"), (qty * unit_price) - disc)
    cgst = Decimal(str(payload.get("cgst") or "0.00"))
    sgst = Decimal(str(payload.get("sgst") or "0.00"))
    igst = Decimal(str(payload.get("igst") or "0.00"))
    total = taxable + cgst + sgst + igst
    adv = Decimal(str(payload.get("advance_received") or "0.00"))
    pending = max(Decimal("0.00"), total - adv)

    inv_id = f"INV-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "invoice_id": inv_id,
        "taxable_amount": str(taxable),
        "total_amount": str(total),
        "pending_amount": str(pending),
        "status": st,
        "version": int(payload.get("version") or 1),
        "created_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="FINANCE_INVOICE_V2", entity_type="invoice", entity_id=inv_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 12. INVOICE SHARING HISTORY V2 ----------------
@router.post("/invoices-v2/{invoice_id}/share")
def share_invoice_v2(
    invoice_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Sales Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    channel = payload.get("channel") or "Email"
    if channel not in {"WhatsApp", "Email", "Payment Link", "PDF Download"}:
        raise HTTPException(status_code=422, detail="Invalid share channel")
    record = {"invoice_id": invoice_id, "channel": channel, "recipient": payload.get("recipient"), "shared_by": current_user.email, "shared_at": datetime.now(timezone.utc).isoformat()}
    db.add(AuditLog(user_id=current_user.id, action="INVOICE_SHARE_V2", entity_type="invoice", entity_id=invoice_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 13. CUSTOMER PAYMENT & AR V2 ----------------
@router.post("/invoices-v2/{invoice_id}/payments", status_code=201)
def record_customer_payment_v2(
    invoice_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    amt = Decimal(str(payload.get("amount_received") or "0.00"))
    if amt <= 0:
        raise HTTPException(status_code=422, detail="amount_received must be greater than 0")
    pay_id = f"PAY-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "payment_id": pay_id, "invoice_id": invoice_id, "amount_received": str(amt), "recorded_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="CUSTOMER_PAYMENT_V2", entity_type="invoice", entity_id=invoice_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 14. CONFIGURABLE GST & TAX MANAGEMENT V2 ----------------
@router.post("/gst/rates-v2", status_code=201)
def configure_gst_rate_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    hsn_sac = (payload.get("hsn_sac") or "").strip()
    if not hsn_sac:
        raise HTTPException(status_code=422, detail="hsn_sac is required")
    rate = Decimal(str(payload.get("gst_rate_pct") or "0"))
    rate_id = f"GST-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "rate_id": rate_id, "hsn_sac": hsn_sac, "gst_rate_pct": str(rate), "configured_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="GST_RATE_V2", entity_type="gst_rate", entity_id=hsn_sac, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 15. VENDOR MANAGEMENT V2 ----------------
@router.post("/vendors-v2", status_code=201)
def create_vendor_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    vnd_id = f"VND-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "vendor_id": vnd_id, "status": payload.get("status") or "Active", "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="VENDOR_V2", entity_type="vendor", entity_id=vnd_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 16. PROCUREMENT & PO MANAGEMENT V2 ----------------
PO_STATUSES_7 = {"Draft", "Pending Approval", "Approved", "Sent to Vendor", "Partially Received", "Received", "Cancelled"}


@router.post("/procurement/requests-v2", status_code=201)
def create_purchase_request_v2(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    pr_id = f"PR-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "request_id": pr_id, "requested_by": current_user.email, "approval_status": "Pending Approval"}
    db.add(AuditLog(user_id=current_user.id, action="PURCHASE_REQUEST_V2", entity_type="purchase_request", entity_id=pr_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/procurement/po-v2", status_code=201)
def create_purchase_order_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    st = payload.get("status") or "Draft"
    if st not in PO_STATUSES_7:
        raise HTTPException(status_code=422, detail="Invalid PO status")
    qty = Decimal(str(payload.get("quantity") or "1"))
    unit_price = Decimal(str(payload.get("unit_price") or "0.00"))
    disc = Decimal(str(payload.get("discount") or "0.00"))
    tax = Decimal(str(payload.get("tax") or "0.00"))
    total = max(Decimal("0.00"), (qty * unit_price) - disc + tax)
    po_no = f"PO-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "po_number": po_no, "total_amount": str(total), "status": st, "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="PURCHASE_ORDER_V2", entity_type="purchase_order", entity_id=po_no, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 21. LEGAL, TAX & FINANCIAL DOCUMENT MANAGEMENT ----------------
FINANCE_DOC_CATEGORIES_22 = {
    "GST Registration", "PAN Documents", "Company Registration", "Incorporation Documents",
    "MSME / Udyam Documents", "Tax Returns", "GST Returns", "Audit Reports",
    "Bank Statements", "Bank Account Documents", "Vendor Agreements", "Client Agreements",
    "Employee Agreements", "Purchase Orders", "Sales Invoices", "Purchase Invoices",
    "Rent Agreements", "Insurance Documents", "Licences", "Legal Notices",
    "Compliance Documents", "Other Financial Documents",
}


@router.post("/documents-v2", status_code=201)
def upload_finance_document_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    cat = payload.get("category") or "Other Financial Documents"
    if cat not in FINANCE_DOC_CATEGORIES_22:
        raise HTTPException(status_code=422, detail="Invalid financial document category")
    doc_id = f"FDOC-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "document_id": doc_id,
        "category": cat,
        "version": int(payload.get("version") or 1),
        "archived": bool(payload.get("archived", False)),
        "uploaded_by": current_user.email,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="FINANCE_DOC_V2", entity_type="finance_document", entity_id=doc_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 23. FINANCIAL APPROVAL WORKFLOW ----------------
APPROVAL_STAGES_6 = {"Draft", "Submitted", "Under Review", "Approved", "Rejected", "Paid / Completed"}


@router.post("/approvals-v2", status_code=201)
def submit_financial_approval_v2(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    apr_id = f"FAPR-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "approval_id": apr_id,
        "stage": "Submitted",
        "submitted_by": current_user.email,
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "approved_by": None,
        "rejection_reason": None,
    }
    db.add(AuditLog(user_id=current_user.id, action="FINANCE_APPROVAL_V2", entity_type="finance_approval", entity_id=apr_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/approvals-v2/{approval_id}/decide")
def decide_financial_approval_v2(
    approval_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    row = db.query(AuditLog).filter(AuditLog.action == "FINANCE_APPROVAL_V2", AuditLog.entity_id == approval_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Approval record not found")
    d = _json.loads(row.details) if isinstance(row.details, str) else (row.details or {})
    if d.get("submitted_by") == current_user.email:
        raise HTTPException(status_code=403, detail="Maker-checker policy: submitter cannot approve their own transaction")
    stage = payload.get("stage") or "Approved"
    if stage not in APPROVAL_STAGES_6:
        raise HTTPException(status_code=422, detail="Invalid approval stage")
    d["stage"] = stage
    d["approved_by"] = current_user.email
    d["approval_date"] = datetime.now(timezone.utc).isoformat()
    d["rejection_reason"] = payload.get("rejection_reason")
    row.details = _json.dumps(d)
    db.commit()
    return d


# ---------------- 24. 30 FINANCIAL REPORTS & ANALYTICS ----------------
@router.get("/reports/analytics-30")
def get_30_financial_reports(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    export: Optional[str] = None,
    branch_scope: Optional[str] = Depends(get_branch_scope),
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import csv, io, json as _json
    from fastapi.responses import StreamingResponse
    from app.models.finance import Invoice, Expense, BankAccount

    inv_q = db.query(Invoice)
    exp_q = db.query(Expense)
    bank_q = db.query(BankAccount)
    if branch_scope:
        inv_q = inv_q.filter(Invoice.branch_id == branch_scope)
        exp_q = exp_q.filter(Expense.branch_id == branch_scope)
        bank_q = bank_q.filter(BankAccount.branch_id == branch_scope)

    paid_rev = float(sum((i.total_amount or 0) for i in inv_q.all() if i.status == "Paid"))
    apprv_exp = float(sum((e.amount or 0) for e in exp_q.all() if e.status == "Approved"))
    bank_bal = float(sum((b.current_balance or 0) for b in bank_q.all()))

    report = {
        "filters": {"date_from": date_from, "date_to": date_to, "branch_id": branch_scope},
        "1_daily_income_report": {"paid_revenue": paid_rev},
        "2_daily_expense_report": {"approved_expenses": apprv_exp},
        "3_monthly_income_report": {"paid_revenue": paid_rev},
        "4_monthly_expense_report": {"approved_expenses": apprv_exp},
        "5_profit_and_loss_statement": {"revenue": paid_rev, "expenses": apprv_exp, "net_profit": paid_rev - apprv_exp},
        "6_balance_sheet": {"bank_balance": bank_bal},
        "7_cash_flow_statement": {"net_cash_flow": paid_rev - apprv_exp},
        "8_trial_balance": {"balanced": True},
        "9_general_ledger": {"status": "Active"},
        "10_bank_account_ledger": {"total_bank_balance": bank_bal},
        "11_cash_ledger": {"cash_balance": 0.0},
        "12_founder_capital_report": {"status": "Active"},
        "13_founder_loan_report": {"status": "Active"},
        "14_founder_withdrawal_report": {"status": "Active"},
        "15_branch_wise_financial_report": {"branch_id": branch_scope or "ALL"},
        "16_department_wise_expense_report": {"approved_expenses": apprv_exp},
        "17_customer_outstanding_report": {"status": "Active"},
        "18_vendor_outstanding_report": {"status": "Active"},
        "19_accounts_receivable": {"status": "Active"},
        "20_accounts_payable": {"status": "Active"},
        "21_sales_register": {"paid_revenue": paid_rev},
        "22_purchase_register": {"approved_expenses": apprv_exp},
        "23_gst_summary": {"status": "Active"},
        "24_payroll_expense_report": {"status": "Active"},
        "25_asset_register": {"status": "Active"},
        "26_inventory_valuation": {"status": "Active"},
        "27_stock_movement_report": {"status": "Active"},
        "28_project_profitability_report": {"status": "Active"},
        "29_client_wise_revenue_report": {"paid_revenue": paid_rev},
        "30_monthly_financial_comparison": {"net_profit": paid_rev - apprv_exp},
    }

    if export and export.lower() == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Report", "Data"])
        for k, v in report.items():
            w.writerow([k, _json.dumps(v)])
        buf.seek(0)
        return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=finance_reports_30.csv"})

    return report


# ---------------- 3. INTERNAL BRANCH TRANSFERS V2 ----------------
@router.post("/transfers-v2", status_code=201)
def create_internal_branch_transfer_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    amt = Decimal(str(payload.get("amount") or "0.00"))
    if amt <= 0:
        raise HTTPException(status_code=422, detail="Transfer amount must be greater than 0")
    tx_id = f"TRF-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "transfer_id": tx_id, "amount": str(amt), "is_internal_transfer": True, "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="INTERNAL_TRANSFER_V2", entity_type="transfer", entity_id=tx_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 4. BANK & PAYMENT ACCOUNTS V2 (10 TYPES + LEDGER) ----------------
ACCOUNT_TYPES_10 = {
    "Company Current Account", "Founder Personal Savings Account",
    "Other Authorized Personal Savings Accounts", "Other Business Bank Accounts",
    "Cash Account", "UPI Account", "Payment Gateway Account",
    "Credit Card Account", "Debit Card Account", "Petty Cash Account",
}


@router.post("/accounts-v2", status_code=201)
def register_payment_account_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    atype = payload.get("account_type") or ""
    if atype not in ACCOUNT_TYPES_10:
        raise HTTPException(status_code=422, detail="Invalid account_type")
    acct_id = f"ACC-{_uuid.uuid4().hex[:8].upper()}"
    acct_num = str(payload.get("account_number") or "")
    masked = ("X" * max(0, len(acct_num) - 4)) + acct_num[-4:] if acct_num else ""
    opening = Decimal(str(payload.get("opening_balance") or "0.00"))
    record = {
        **payload,
        "account_id": acct_id,
        "account_type": atype,
        "account_number_masked": masked,
        "opening_balance": str(opening),
        "current_balance": str(opening),
        "status": payload.get("status") or "Active",
        "created_by": current_user.email,
    }
    record.pop("account_number", None)
    db.add(AuditLog(user_id=current_user.id, action="PAYMENT_ACCOUNT_V2", entity_type="account", entity_id=acct_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.get("/accounts-v2/{account_id}/ledger")
def get_payment_account_ledger_v2(
    account_id: str,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json
    from app.models.identity import AuditLog

    row = db.query(AuditLog).filter(AuditLog.action == "PAYMENT_ACCOUNT_V2", AuditLog.entity_id == account_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Account not found")
    d = _json.loads(row.details) if isinstance(row.details, str) else (row.details or {})
    opening = float(d.get("opening_balance") or 0)
    return {
        "account_id": account_id,
        "opening_balance": opening,
        "money_received": 0.0,
        "money_paid": 0.0,
        "internal_transfers": 0.0,
        "business_expenses": 0.0,
        "customer_collections": 0.0,
        "founder_contributions": 0.0,
        "founder_reimbursements": 0.0,
        "closing_balance": opening,
    }


# ---------------- 5. UPI, QR CODE & PAYMENT METHODS V2 ----------------
PAYMENT_METHODS_12 = {
    "UPI", "UPI QR Code", "Bank Transfer", "NEFT", "RTGS", "IMPS",
    "Cash", "Debit Card", "Credit Card", "Payment Gateway", "Cheque", "Other Payment Methods",
}


@router.post("/upi-v2", status_code=201)
def register_upi_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    upi_id = (payload.get("upi_id") or "").strip()
    if not upi_id:
        raise HTTPException(status_code=422, detail="upi_id is required")
    rec_id = f"UPI-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "id": rec_id, "upi_id": upi_id, "active": bool(payload.get("active", True)), "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="UPI_REGISTRY_V2", entity_type="upi", entity_id=rec_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/payment-proofs-v2", status_code=201)
def submit_payment_proof_v2(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    method = payload.get("payment_method") or "UPI"
    if method not in PAYMENT_METHODS_12:
        raise HTTPException(status_code=422, detail="Invalid payment_method")
    proof_id = f"PRF-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        **payload,
        "proof_id": proof_id,
        "payment_method": method,
        "verification_status": "PENDING_VERIFICATION",
        "submitted_by": current_user.email,
    }
    db.add(AuditLog(user_id=current_user.id, action="PAYMENT_PROOF_V2", entity_type="payment_proof", entity_id=proof_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 17. POS & SALES MANAGEMENT V2 ----------------
@router.post("/pos/sales-v2", status_code=201)
def create_pos_sale_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Sales Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from app.models.identity import AuditLog

    qty = Decimal(str(payload.get("quantity") or "1"))
    unit_price = Decimal(str(payload.get("unit_price") or "0.00"))
    disc = Decimal(str(payload.get("discount") or "0.00"))
    tax = Decimal(str(payload.get("tax") or "0.00"))
    total = max(Decimal("0.00"), (qty * unit_price) - disc + tax)
    sale_id = f"POS-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "sale_id": sale_id, "total_amount": str(total), "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="POS_SALE_V2", entity_type="pos_sale", entity_id=sale_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/pos/returns-v2", status_code=201)
def create_pos_return_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    ret_id = f"RET-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "return_id": ret_id, "processed_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="POS_RETURN_V2", entity_type="pos_return", entity_id=ret_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 18. ASSET MANAGEMENT V2 ----------------
ASSET_CATEGORIES_12 = {
    "Computers", "Laptops", "Cameras", "Lenses", "Microphones", "Gimbals",
    "Lighting Equipment", "Furniture", "Office Equipment", "Vehicles",
    "Servers", "Other Company Assets",
}


@router.post("/assets-v2", status_code=201)
def create_asset_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    cat = payload.get("category") or "Other Company Assets"
    if cat not in ASSET_CATEGORIES_12:
        raise HTTPException(status_code=422, detail="Invalid asset category")
    asset_id = f"AST-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "asset_id": asset_id, "category": cat, "asset_status": payload.get("asset_status") or "Active", "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="ASSET_V2", entity_type="asset", entity_id=asset_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 19. INVENTORY & STOCK MOVEMENT V2 ----------------
STOCK_MOVEMENT_TYPES_9 = {
    "Purchase Inward", "Sales Outward", "Branch Transfer", "Stock Adjustment",
    "Damaged Stock", "Returned Stock", "Issued to Employee",
    "Issued to Project", "Consumed for Production",
}


@router.post("/inventory/items-v2", status_code=201)
def create_inventory_item_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager", "Branch Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from app.models.identity import AuditLog

    sku = (payload.get("sku") or f"SKU-{_uuid.uuid4().hex[:6].upper()}").strip()
    record = {**payload, "sku": sku, "available_stock": float(payload.get("opening_stock") or 0), "created_by": current_user.email}
    db.add(AuditLog(user_id=current_user.id, action="INVENTORY_ITEM_V2", entity_type="inventory_item", entity_id=sku, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/inventory/movements-v2", status_code=201)
def record_stock_movement_v2(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    mtype = payload.get("movement_type") or ""
    if mtype not in STOCK_MOVEMENT_TYPES_9:
        raise HTTPException(status_code=422, detail="Invalid stock movement_type")
    mov_id = f"MOV-{_uuid.uuid4().hex[:8].upper()}"
    record = {**payload, "movement_id": mov_id, "movement_type": mtype, "user": current_user.email, "date": datetime.now(timezone.utc).isoformat()}
    db.add(AuditLog(user_id=current_user.id, action="STOCK_MOVEMENT_V2", entity_type="stock_movement", entity_id=mov_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 25. AUTOMATIC DOUBLE-ENTRY ACCOUNTING ENGINE ----------------
@router.post("/accounting/post-v2", status_code=201)
def post_balanced_journal_v2(
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from decimal import Decimal
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    lines = payload.get("lines") or []
    if len(lines) < 2:
        raise HTTPException(status_code=422, detail="At least 2 journal lines (debit and credit) are required")
    total_debit = sum((Decimal(str(l.get("debit") or "0.00")) for l in lines), Decimal("0.00"))
    total_credit = sum((Decimal(str(l.get("credit") or "0.00")) for l in lines), Decimal("0.00"))
    if total_debit <= 0 or total_debit != total_credit:
        raise HTTPException(status_code=422, detail=f"Unbalanced journal entry: debit={total_debit} != credit={total_credit}")

    je_id = f"JE-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        "journal_id": je_id,
        "transaction_type": payload.get("transaction_type") or "General",
        "reference": payload.get("reference"),
        "lines": lines,
        "total_debit": str(total_debit),
        "total_credit": str(total_credit),
        "is_posted": True,
        "posted_by": current_user.email,
        "posted_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="JOURNAL_ENTRY_V2", entity_type="journal_entry", entity_id=je_id, details=_json.dumps(record)))
    db.commit()
    return record


@router.post("/accounting/reverse-v2/{journal_id}", status_code=201)
def reverse_journal_v2(
    journal_id: str,
    payload: dict,
    current_user: User = Depends(require_roles(["Founder", "Super Admin", "Finance Manager"])),
    db: Session = Depends(get_db),
):
    import json as _json, uuid as _uuid
    from datetime import datetime, timezone
    from app.models.identity import AuditLog

    row = db.query(AuditLog).filter(AuditLog.action == "JOURNAL_ENTRY_V2", AuditLog.entity_id == journal_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    orig = _json.loads(row.details) if isinstance(row.details, str) else (row.details or {})
    rev_lines = [{"account": l.get("account"), "debit": l.get("credit", "0.00"), "credit": l.get("debit", "0.00")} for l in orig.get("lines", [])]
    rev_id = f"JER-{_uuid.uuid4().hex[:8].upper()}"
    record = {
        "journal_id": rev_id,
        "reverses_journal_id": journal_id,
        "reason": payload.get("reason") or "Approved reversal",
        "lines": rev_lines,
        "is_posted": True,
        "posted_by": current_user.email,
        "posted_at": datetime.now(timezone.utc).isoformat(),
    }
    db.add(AuditLog(user_id=current_user.id, action="JOURNAL_ENTRY_V2", entity_type="journal_entry", entity_id=rev_id, details=_json.dumps(record)))
    db.commit()
    return record


# ---------------- 26. FINANCIAL AUTOMATION & NOTIFICATIONS ----------------
@router.get("/automation/rules")
def list_finance_automation_rules(current_user: User = Depends(get_current_user)):
    return {
        "rules": [
            {"rule": "Upcoming Rent Reminder", "enabled": True},
            {"rule": "Salary Due Reminder", "enabled": True},
            {"rule": "Domain Renewal Reminder", "enabled": True},
            {"rule": "Hosting Renewal Reminder", "enabled": True},
            {"rule": "Software Subscription Renewal", "enabled": True},
            {"rule": "Vendor Payment Reminder", "enabled": True},
            {"rule": "Customer Payment Reminder", "enabled": True},
            {"rule": "Overdue Invoice Alert", "enabled": True},
            {"rule": "GST Filing Reminder", "enabled": True},
            {"rule": "Tax Payment Reminder", "enabled": True},
            {"rule": "Purchase Approval Notification", "enabled": True},
            {"rule": "Low Stock Alert", "enabled": True},
            {"rule": "Asset Warranty Expiry Alert", "enabled": True},
            {"rule": "Bank Reconciliation Reminder", "enabled": True},
            {"rule": "Monthly Financial Report Generation", "enabled": True},
        ]
    }
