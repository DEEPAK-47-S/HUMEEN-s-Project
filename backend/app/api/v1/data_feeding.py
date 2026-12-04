from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import List, Optional
from datetime import date
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, get_user_roles
from app.services.data_feeding_service import (
    preview_seed,
    execute_seed,
    list_batches,
    rollback_batch,
)

router = APIRouter()


class SeedRequest(BaseModel):
    years: int = 5
    branch_scope: str = "BOTH"
    modules: Optional[List[str]] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    confirmed: bool = False


def _require_admin_or_founder(current_user, db: Session):
    roles = get_user_roles(current_user, db)
    if "Super Admin" not in roles and "Founder" not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Super Admin or Founder can access Data Feeding.",
        )


@router.post("/preview")
def preview_data_feeding(
    req: SeedRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin_or_founder(current_user, db)
    return preview_seed(db, req.years, req.branch_scope, req.modules, req.start_date, req.end_date)


@router.post("/dry-run")
def dry_run_data_feeding(
    req: SeedRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin_or_founder(current_user, db)
    return execute_seed(db, current_user.id, req.years, req.branch_scope, req.modules, req.start_date, req.end_date, dry_run=True)


@router.post("/execute")
def execute_data_feeding(
    req: SeedRequest,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin_or_founder(current_user, db)
    if not req.confirmed:
        raise HTTPException(status_code=400, detail="Explicit confirmation (confirmed=true) is required.")
    return execute_seed(db, current_user.id, req.years, req.branch_scope, req.modules, req.start_date, req.end_date, dry_run=False)


@router.get("/batches")
def get_seed_batches(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin_or_founder(current_user, db)
    return {"batches": list_batches(db)}


@router.post("/batches/{batch_id}/rollback")
def rollback_seed_batch(
    batch_id: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin_or_founder(current_user, db)
    return rollback_batch(db, batch_id)
